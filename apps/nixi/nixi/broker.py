"""Tool broker: the only way a model can touch the computer.

Every call is classified (allow / confirm / deny), logged, and — for file
writes — made undoable. The model never receives root: privileged commands go
through pkexec and always ask the human, whatever the mode.
"""
from dataclasses import dataclass, field
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import time

from . import config

MAX_OUTPUT = 20000
READ_LIMIT = 200_000

# Read-only programs that may run unattended. Arguments are still screened.
SAFE_COMMANDS = {
    "ls", "pwd", "whoami", "id", "date", "uname", "uptime", "df", "du", "free",
    "lsblk", "lscpu", "lspci", "lsusb", "ps", "wc", "head", "tail", "grep", "rg",
    "fd", "echo", "hostnamectl", "nixos-version", "which", "file", "stat", "sort",
    "uniq", "cut", "tr", "basename", "dirname", "realpath",
}
SAFE_SUBCOMMANDS = {
    "git": {"status", "log", "diff", "branch", "show"},
    "systemctl": {"status", "list-units", "list-unit-files", "is-active", "is-enabled"},
    "nmcli": {"general", "device", "connection"},
    "ip": {"a", "addr", "address", "link", "route"},
    "wpctl": {"status"},
    "nix": {"--version", "flake"},
    "journalctl": None,  # read-only, any flags except --vacuum-*/--rotate
    "bluetoothctl": {"devices", "show"},
    "femboy-update": {"list"},
}
SHELL_META = re.compile(r"[;&<>`\n]|\$\(|\$\{")

# Never run, in any mode.
HARD_DENY = [
    (r"\brm\b(?=[^|;&]*\s-[a-zA-Z]*[rR])(?=[^|;&]*\s(/|/\*|~|~/\*?|\$HOME/?|/home/?|/etc/?|/usr/?|/boot/?|/nix/?)(\s|$))", "recursive delete of a system or home root"),
    (r"\bmkfs(\.\w+)?\b", "formatting a filesystem"),
    (r"\b(wipefs|sfdisk|fdisk|parted|sgdisk|cryptsetup|blkdiscard)\b", "disk partitioning tools"),
    (r"\bdd\b[^|;&]*\bof=/dev/", "writing raw data to a device"),
    (r">\s*/dev/(sd|nvme|vd|mmcblk)", "redirecting into a block device"),
    (r":\(\)\s*\{", "fork bomb"),
    (r"\b(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", "piping downloads into a shell"),
    (r"\bchmod\b[^|;&]*-[a-zA-Z]*R[^|;&]*\s/(\s|$)", "recursive permission change on /"),
    (r"\b(sudo|su|doas)\b", "direct root access (use the privileged tool, which asks you)"),
    (r"nixi\.key|\.key\b.*femboy-os|/etc/shadow|\.ssh/|\.gnupg|\.netrc|\.codex/auth|\.claude/\.credentials", "touching credential files"),
    (r"\b(printenv|env)\b[^|;&]*\b\w*(KEY|TOKEN|SECRET|PASSWORD)\w*", "reading secrets from the environment"),
]

# Allowed, but a human must approve even in auto mode.
ALWAYS_CONFIRM = [
    (r"\bnix-collect-garbage\b|\bnix\s+store\s+gc\b|--delete-older-than|--delete-generations", "deletes old system generations"),
    (r"\bnixos-rebuild\b|\bfemboy-update\s+(switch|rollback)\b|switch-to-configuration", "changes the running system"),
    (r"\b(reboot|poweroff|shutdown|halt)\b|systemctl\s+(reboot|poweroff|suspend|hibernate)", "turns the machine off or restarts it"),
    (r"\bgit\s+push\b|\bgit\s+reset\s+--hard\b|\bgit\s+clean\b", "publishes or discards git work"),
    (r"\brm\s+-[a-zA-Z]*[rR]", "recursive delete"),
    (r"\bsystemctl\s+(stop|disable|mask|kill)\b", "stops a service"),
    (r"\b(umount|mount|losetup)\b", "mounts or unmounts storage"),
    (r"\beval\b|\bbase64\b|\bxxd\s+-r|\$'|\\x[0-9a-fA-F]{2}|\b(ba|z|da)?sh\s+-c\b|\bpython3?\s+-c\b|\bperl\s+-e\b|\bexec\b|\bsource\b|\\[a-z]", "hides what it runs, so a human must read it"),
]

SENSITIVE_GLOBS = [
    "~/.ssh", "~/.ssh/*", "~/.gnupg", "~/.gnupg/*", "~/.netrc", "~/.local/share/keyrings",
    "~/.local/share/keyrings/*", "~/.config/femboy-os/*.key", "~/.config/gh/hosts.yml",
    "~/.codex/auth.json", "~/.claude/.credentials.json", "~/.mozilla", "~/.mozilla/*",
    "/etc/shadow", "/etc/gshadow", "/etc/ssh/ssh_host_*", "/etc/nixos/secrets", "/etc/nixos/secrets/*",
]

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{16,}"),
    re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[=:]\s*\S+"),
]


def redact(text):
    for pattern in SECRET_PATTERNS:
        text = pattern.sub("[redacted]", text)
    return text


@dataclass
class Decision:
    action: str  # allow | confirm | deny
    reason: str = ""
    summary: str = ""
    risk: str = "read"  # read | write | command | privileged | network


@dataclass
class Result:
    ok: bool
    output: str
    undo_id: str = ""
    denied: bool = False


@dataclass
class Request:
    """What the human is asked to approve."""
    id: str
    tool: str
    summary: str
    reason: str
    risk: str
    detail: dict = field(default_factory=dict)


TOOLS = {
    "read_file": {
        "description": "Read a UTF-8 text file. Credential files are refused.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
    },
    "list_dir": {
        "description": "List a directory's entries.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
    },
    "write_file": {
        "description": "Create or overwrite a text file. The previous content is saved so the user can undo.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                       "required": ["path", "content"]},
    },
    "run_command": {
        "description": "Run a bash command as the normal user (no sudo). Read-only commands run immediately; others need the user's approval.",
        "parameters": {"type": "object", "properties": {"command": {"type": "string"}, "timeout": {"type": "integer"}},
                       "required": ["command"]},
    },
    "run_privileged": {
        "description": "Run a command as root through pkexec. Always asks the user and shows a system password prompt.",
        "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]},
    },
    "generate_image": {
        "description": "Generate a picture with the configured image API and save it under ~/Pictures/Nixi.",
        "parameters": {"type": "object", "properties": {"prompt": {"type": "string"}, "size": {"type": "string"}},
                       "required": ["prompt"]},
    },
}


class Broker:
    def __init__(self, mode="ask", state=None, home=None, images=None, runner=None):
        if mode not in config.MODES:
            raise ValueError(mode)
        self.mode = mode
        self.state = Path(state) if state else config.state_dir()
        self.home = Path(home) if home else Path(os.environ.get("HOME", str(Path.home())))
        self.images = images
        self.runner = runner or self._run
        self._counter = 0

    # ----- helpers -------------------------------------------------------
    def schemas(self):
        return [{"name": name, **spec} for name, spec in TOOLS.items()]

    def _expand(self, raw):
        path = Path(os.path.expanduser(str(raw).replace("$HOME", str(self.home))))
        if not path.is_absolute():
            path = self.home / path
        return Path(os.path.realpath(path))

    def is_sensitive(self, path):
        real = str(Path(os.path.realpath(path)))
        for pattern in SENSITIVE_GLOBS:
            expanded = pattern.replace("~", str(self.home), 1) if pattern.startswith("~") else pattern
            if fnmatch.fnmatch(real, expanded) or real == expanded or real.startswith(expanded.rstrip("*") + "/"):
                return True
        return False

    def _next_id(self, prefix):
        self._counter += 1
        return f"{prefix}-{int(time.time() * 1000)}-{self._counter}"

    # ----- classification ------------------------------------------------
    def classify_command(self, command):
        text = command.strip()
        if not text:
            return Decision("deny", "Empty command")
        for pattern, why in HARD_DENY:
            if re.search(pattern, text):
                return Decision("deny", f"Blocked: {why}", text, "command")
        for pattern, why in ALWAYS_CONFIRM:
            if re.search(pattern, text):
                return Decision("confirm", f"Needs your approval: {why}", text, "command")
        if self._is_safe(text):
            return Decision("allow", "Read-only command", text, "read")
        if self.mode == "auto":
            return Decision("allow", "Auto mode", text, "command")
        return Decision("confirm", "This command may change something", text, "command")

    def _is_safe(self, text):
        if SHELL_META.search(text):
            return False
        for segment in text.split("|"):
            try:
                tokens = shlex.split(segment)
            except ValueError:
                return False
            if not tokens:
                return False
            program = os.path.basename(tokens[0])
            if program in SAFE_COMMANDS:
                pass
            elif program in SAFE_SUBCOMMANDS:
                allowed = SAFE_SUBCOMMANDS[program]
                if allowed is not None and (len(tokens) < 2 or tokens[1] not in allowed):
                    return False
                if program == "journalctl" and any(t.startswith(("--vacuum", "--rotate", "--flush")) for t in tokens):
                    return False
            else:
                return False
            for token in tokens[1:]:
                if token.startswith("-"):
                    continue
                if ("/" in token or token.startswith(("~", "."))) and self.is_sensitive(self._expand(token)):
                    return False
        return True

    def plan(self, name, args):
        if name not in TOOLS:
            return Decision("deny", f"Unknown tool: {name}")
        try:
            if name in ("read_file", "list_dir"):
                path = self._expand(args["path"])
                if self.is_sensitive(path):
                    return Decision("deny", "Credential and secret files are off limits", str(path))
                return Decision("allow", "Read-only", str(path), "read")
            if name == "write_file":
                path = self._expand(args["path"])
                if self.is_sensitive(path):
                    return Decision("deny", "Credential and secret files are off limits", str(path))
                size = len(args["content"].encode())
                summary = f"Write {size} bytes to {path}"
                if self.mode == "auto":
                    return Decision("allow", "Auto mode; previous content is saved for undo", summary, "write")
                return Decision("confirm", "Creates or replaces a file (undoable)", summary, "write")
            if name == "run_command":
                return self.classify_command(args["command"])
            if name == "run_privileged":
                verdict = self.classify_command(args["command"])
                if verdict.action == "deny":
                    return verdict
                return Decision("confirm", "Runs as root; you will also see a system password prompt", args["command"], "privileged")
            if name == "generate_image":
                if self.images is None:
                    return Decision("deny", "No image provider is configured")
                summary = f"Send the prompt to the image service: {args['prompt'][:120]}"
                if self.mode == "auto":
                    return Decision("allow", "Auto mode", summary, "network")
                return Decision("confirm", "The prompt leaves this computer", summary, "network")
        except KeyError as missing:
            return Decision("deny", f"Missing argument: {missing}")
        return Decision("deny", "Unsupported")

    # ----- execution -----------------------------------------------------
    def _clean_env(self):
        blocked = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|AUTH|CREDENTIAL)", re.I)
        env = {k: v for k, v in os.environ.items() if not blocked.search(k)}
        env["HOME"] = str(self.home)
        env.setdefault("LANG", "C.UTF-8")
        return env

    def _run(self, argv, timeout):
        try:
            done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                                  cwd=self.home, env=self._clean_env())
        except subprocess.TimeoutExpired:
            return 124, f"Timed out after {timeout}s"
        return done.returncode, (done.stdout + done.stderr)

    def execute(self, name, args):
        if name == "read_file":
            path = self._expand(args["path"])
            data = path.read_bytes()[:READ_LIMIT]
            return Result(True, data.decode("utf-8", errors="replace"))
        if name == "list_dir":
            path = self._expand(args["path"])
            entries = sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir())
            return Result(True, "\n".join(entries[:500]))
        if name == "write_file":
            return self._write(args)
        if name in ("run_command", "run_privileged"):
            timeout = max(1, min(int(args.get("timeout") or 60), 600))
            argv = ["bash", "-c", args["command"]]
            if name == "run_privileged":
                argv = ["pkexec", "bash", "-c", args["command"]]
            code, output = self.runner(argv, timeout)
            output = output[-MAX_OUTPUT:] if len(output) > MAX_OUTPUT else output
            return Result(code == 0, f"exit {code}\n{output}")
        if name == "generate_image":
            path = self.images(args["prompt"], args.get("size"))
            return Result(True, f"Saved image: {path}")
        return Result(False, "Unsupported")

    def _write(self, args):
        path = self._expand(args["path"])
        undo_id = self._next_id("undo")
        folder = self.state / "undo" / undo_id
        folder.mkdir(parents=True, exist_ok=True)
        existed = path.exists()
        meta = {"path": str(path), "existed": existed}
        if existed:
            if path.is_dir():
                return Result(False, f"{path} is a directory")
            (folder / "previous").write_bytes(path.read_bytes())
            meta["mode"] = path.stat().st_mode & 0o7777
        (folder / "meta.json").write_text(json.dumps(meta))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(args["content"])
        return Result(True, f"Wrote {path}", undo_id=undo_id)

    def undo(self, undo_id):
        if not re.fullmatch(r"undo-\d+-\d+", undo_id):
            raise ValueError("Bad undo id")
        folder = self.state / "undo" / undo_id
        meta = json.loads((folder / "meta.json").read_text())
        path = Path(meta["path"])
        if meta["existed"]:
            path.write_bytes((folder / "previous").read_bytes())
            os.chmod(path, meta.get("mode", 0o644))
        else:
            path.unlink(missing_ok=True)
        self._audit({"event": "undo", "undo_id": undo_id, "path": str(path)})
        return f"Restored {path}"

    def list_undo(self):
        base = self.state / "undo"
        return sorted(p.name for p in base.iterdir()) if base.is_dir() else []

    # ----- audit and the public entry point --------------------------------
    def _audit(self, entry):
        self.state.mkdir(parents=True, exist_ok=True)
        log = self.state / "audit.jsonl"
        entry = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **entry}
        fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _loggable(self, name, args):
        safe = dict(args)
        if name == "write_file":
            content = safe.pop("content", "")
            safe["content_sha256"] = hashlib.sha256(content.encode()).hexdigest()
            safe["content_bytes"] = len(content.encode())
        return {k: redact(v) if isinstance(v, str) else v for k, v in safe.items()}

    def call(self, name, args, confirm):
        """Plan, ask if needed, execute, and always leave an audit entry."""
        decision = self.plan(name, args)
        log = {"event": "tool", "tool": name, "args": self._loggable(name, args),
               "decision": decision.action, "reason": decision.reason, "mode": self.mode}
        if decision.action == "deny":
            self._audit({**log, "outcome": "denied"})
            return Result(False, decision.reason, denied=True)
        if decision.action == "confirm":
            request = Request(self._next_id("req"), name, redact(decision.summary), decision.reason,
                              decision.risk, {"args": self._loggable(name, args)})
            if not confirm(request):
                self._audit({**log, "outcome": "declined"})
                return Result(False, "The user declined this action.", denied=True)
            log["approved"] = True
        try:
            result = self.execute(name, args)
        except Exception as error:  # reported to the model, never raised into the loop
            self._audit({**log, "outcome": "error", "error": redact(str(error))})
            return Result(False, f"Error: {error}")
        self._audit({**log, "outcome": "ok" if result.ok else "failed", "undo_id": result.undo_id})
        return result
