#!/usr/bin/env python3
"""Boot a Femboy OS ISO headless and run shell commands in the guest over serial.

usage: iso_serial.py ISO QEMU_SYSTEM_X86_64 COMMANDS_FILE [--gui]
With --gui the display manager runs (GNOME starts) and the line "@shot NAME" saves
build/previews/serial/NAME.png from the guest screen.
COMMANDS_FILE holds one shell command per line. Prints each command's output and
exit status. The kernel and initrd are read straight from the ISO, with the
display manager masked so the guest stays a plain text session.
"""
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time

BOOT_TIMEOUT = 240
ANSI = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[A-Za-z]")


def extract_boot(iso, directory):
    subprocess.run(["bsdtar", "-xf", iso, "-C", directory, "EFI/BOOT/grub.cfg"], check=True)
    grub = (Path(directory) / "EFI/BOOT/grub.cfg").read_text()
    match = re.search(r"linux (/boot//nix/store/\S+/bzImage) \$\{isoboot\} (init=\S+ [^\n]*?)\n\s*initrd (\S+)", grub)
    if not match:
        sys.exit("cannot find the boot entry in grub.cfg")
    kernel, params, initrd = match.groups()
    params = re.sub(r"\bsplash\b", "", params)
    for member in (kernel, initrd):
        subprocess.run(["bsdtar", "-xf", iso, "-C", directory, member.replace("//", "/").lstrip("/")], check=True)
    return (Path(directory) / kernel.replace("//", "/").lstrip("/"),
            Path(directory) / initrd.replace("//", "/").lstrip("/"), params.split("copytoram")[0].strip())


class Serial:
    def __init__(self, path):
        self.sock = socket.socket(socket.AF_UNIX)
        for _ in range(100):
            try:
                self.sock.connect(path)
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise RuntimeError("serial socket never appeared")
        self.sock.settimeout(1)
        self.buffer = ""

    def read_until(self, pattern, timeout):
        end = time.time() + timeout
        regex = re.compile(pattern)
        while time.time() < end:
            try:
                chunk = self.sock.recv(65536)
            except socket.timeout:
                chunk = b""
            if chunk:
                self.buffer += chunk.decode("utf-8", errors="replace")
            clean = ANSI.sub("", self.buffer)
            match = regex.search(clean)
            if match:
                text, self.buffer = clean[:match.start()], clean[match.end():]
                return text, match
        raise TimeoutError(f"waiting for {pattern!r}; tail: {self.buffer[-300:]!r}")

    def send(self, text):
        self.sock.sendall(text.encode())


def main():
    iso, qemu, commands = sys.argv[1:4]
    gui = "--gui" in sys.argv[4:]
    project = Path(__file__).resolve().parents[1]
    lines = [l for l in Path(commands).read_text().splitlines() if l.strip() and not l.startswith("#")]
    with tempfile.TemporaryDirectory(prefix="femboy-serial.") as scratch:
        kernel, initrd, params = extract_boot(iso, scratch)
        sock = os.path.join(scratch, "serial.sock")
        proc = subprocess.Popen([
            qemu, "-enable-kvm", "-cpu", "host", "-smp", "4", "-m", "4096", "-machine", "q35",
            "-kernel", str(kernel), "-initrd", str(initrd), "-append", params + " console=ttyS0 plymouth.enable=0" + ("" if gui else " systemd.mask=display-manager.service"),
            "-cdrom", iso, "-display", "none", "-nic", "user", "-no-reboot", "-vga", "virtio",
            "-monitor", f"unix:{scratch}/mon.sock,server=on,wait=off",
            "-chardev", f"socket,id=ser,path={sock},server=on,wait=off", "-serial", "chardev:ser"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        failed = 0
        try:
            serial = Serial(sock)
            print("booting…", flush=True)
            serial.read_until(r"\]\$ ", BOOT_TIMEOUT)
            time.sleep(2)
            serial.send("\n")
            serial.read_until(r"\]\$ ", 30)
            serial.send("PS1='READY> '; stty -echo; export TERM=dumb\n")
            serial.read_until(r"READY> ", 30)
            for number, command in enumerate(lines):
                if command.startswith("@shot "):
                    out = project / "build/previews/serial"
                    out.mkdir(parents=True, exist_ok=True)
                    name = command.split()[1]
                    mon = socket.socket(socket.AF_UNIX)
                    mon.connect(os.path.join(scratch, "mon.sock"))
                    mon.sendall(f"screendump {scratch}/{name}.ppm\n".encode())
                    time.sleep(2)
                    mon.close()
                    subprocess.run(["magick", f"{scratch}/{name}.ppm", str(out / f"{name}.png")], check=True)
                    print(f"[screenshot {name}]", flush=True)
                    continue
                if command.startswith("@wait "):
                    time.sleep(float(command.split()[1]))
                    continue
                serial.send(f"echo __B{number}__; {command}\necho __E{number}__:$?\n")
                text, match = serial.read_until(rf"__E{number}__:(\d+)", 120)
                body = text.split(f"__B{number}__", 1)[-1].strip("\r\n")
                status = int(match.group(1))
                print(f"$ {command}\n{body}\n[exit {status}]\n", flush=True)
                failed += status != 0
        finally:
            proc.terminate()
            proc.wait(10)
        sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
