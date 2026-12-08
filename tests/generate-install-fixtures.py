"""Exercise the patched upstream job with disk/process operations replaced.

Produces real configuration.nix files for a separate Nix evaluation. It never
mounts, partitions, sets passwords or invokes nixos-install.
"""
import io
import json
from pathlib import Path
import shutil
import sys
import types
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "installer"))
import femboy_install
from patch_upstream import patch as patch_upstream

upstream = Path(sys.argv[1])
destination = Path(sys.argv[2]).resolve()
destination.mkdir(parents=True, exist_ok=True)

for profile in ("gnome", "cosmic", "caelestia", "plasma6"):
    target = destination / profile
    config = target / "etc/nixos"
    config.mkdir(parents=True)
    shutil.copyfile(ROOT / "hosts/femboy/hardware-configuration.nix", config / "hardware-configuration.nix")
    values = {
        "rootMountPoint": str(target), "firmwareType": "efi", "bootLoader": None,
        "partitions": [{"mountPoint": "/", "fs": "ext4", "fsName": "ext4", "claimed": True}],
        "packagechooser_packagechooser": profile, "hostname": "femboy-test",
        "locationRegion": "Europe", "locationZone": "Moscow",
        "localeConf": {"LANG": "ru_RU.UTF-8", "LC_TIME": "ru_RU.UTF-8"},
        "username": "tester", "fullname": 'Test "name" ${notInterpolation}',
        "nixos_allow_unfree": False,
    }
    def write_output(args, unused=None, data=None):
        if args[:2] == ["cp", "/dev/stdin"]:
            path = Path(args[2]).resolve()
            assert path.is_relative_to(destination)
            path.write_text(data)
        else:
            raise AssertionError(args)
    fake = types.ModuleType("libcalamares")
    fake.utils = types.SimpleNamespace(gettext_path=lambda: "/tmp", gettext_languages=lambda: ["en"],
        debug=lambda *_: None, warning=lambda *_: None, error=lambda *_: None, host_env_process_output=write_output)
    fake.job = types.SimpleNamespace(working_path=str(ROOT / "installer"), setprogress=lambda *_: None)
    fake.globalstorage = types.SimpleNamespace(value=lambda key: values.get(key))
    sys.modules["libcalamares"] = fake
    namespace = {"__file__": str(upstream)}
    exec(compile(patch_upstream(upstream.read_text()), str(upstream), "exec"), namespace)
    def prepare(root, selected, text):
        with patch("femboy_install.os.path.ismount", return_value=True):
            return femboy_install.prepare_target(root, selected, text, source=ROOT,
                nixpkgs=upstream.parents[6], lock=False)
    namespace["prepare_target"] = prepare
    process = types.SimpleNamespace(stdout=io.BytesIO(b""), wait=lambda: 0)
    with patch("subprocess.check_output", return_value=b""), patch("subprocess.getoutput", return_value="27.05.20261201.c555305"), patch("subprocess.Popen", return_value=process) as popen:
        result = namespace["run"]()
        assert result is None, result
        command = popen.call_args.args[0]
        assert "--flake" in command
        assert command[command.index("--flake") + 1] == str(config) + "#femboy"
    shutil.copyfile(ROOT / "flake.lock", config / "flake.lock")
    print(profile, config)
