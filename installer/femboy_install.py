"""Copy the distribution into the mounted target before upstream nixos-install.

Partitioning, hardware detection, password setup and progress reporting remain
upstream Calamares responsibilities. This module never partitions a disk.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess

PROFILES = frozenset(("gnome", "cosmic", "caelestia", "plasma6"))
BUNDLE_VALUES = {
    "gaming": frozenset(("all", "steam", "lutris", "heroic", "mangohud", "protonup-qt", "prismlauncher")),
    "development": frozenset(("all", "vscode", "neovim", "gcc", "rustup", "python3", "nodejs")),
    "design": frozenset(("all", "gimp", "inkscape", "krita", "blender")),
    "ai": frozenset(("all", "ollama", "jupyter")),
    "media": frozenset(("all", "vlc", "shotcut", "obs-studio", "mpv", "amberol")),
    "communication": frozenset(("all", "vesktop")),
}
REPOSITORY_VALUES = frozenset(("nixpkgs", "nix-community", "cuda"))
REPOSITORY_URLS = {
    "nixpkgs": "https://cache.nixos.org",
    "nix-community": "https://nix-community.cachix.org",
    "cuda": "https://cache.nixos-cuda.org",
}
PACKAGE_CATALOG = {
    "gaming": ["steam", "lutris", "heroic", "mangohud", "protonup-qt", "prismlauncher"],
    "development": ["vscode", "neovim", "gcc", "rustup", "python3", "nodejs"],
    "design": ["gimp", "inkscape", "krita", "blender"],
    "ai": ["ollama", "jupyter"],
    "media": ["vlc", "shotcut", "obs-studio", "mpv", "amberol"],
    "communication": ["vesktop"],
}
FLAT_PACKAGE_IDS = frozenset(item for values in PACKAGE_CATALOG.values() for item in values)
FLAT_SELECTION_IDS = frozenset(
    FLAT_PACKAGE_IDS
    | {"repo-nixpkgs", "repo-nix-community", "repo-cuda"}
    | {"bundle-" + category for category in PACKAGE_CATALOG}
)
SOURCE = Path("@FEMBOY_SOURCE@")
MIN_BOOT_FREE = 512 * 1024 * 1024


def nix_string(value):
    """JSON strings are Nix strings after disabling Nix interpolation."""
    return json.dumps(value, ensure_ascii=False).replace("${", "\\${")


def selections_to_bundles(selected):
    """Convert the single installer page's flat checkbox list to old bundle data."""
    if selected is None:
        selected = []
    if isinstance(selected, str):
        selected = [item for item in selected.split(",") if item]
    selected = list(dict.fromkeys(selected))
    if any(item not in FLAT_SELECTION_IDS for item in selected):
        raise ValueError("Unsupported package or repository selection")
    bundles = {}
    for category, packages in PACKAGE_CATALOG.items():
        if "bundle-" + category in selected:
            bundles[category] = ["all"]
        else:
            bundles[category] = [item for item in packages if item in selected]
    repositories = [item.removeprefix("repo-") for item in selected
                    if item.startswith("repo-")]
    return bundles, repositories or ["nixpkgs"]


def target_flake(nixpkgs=None):
    return '''{
  description = "My Femboy OS system";
  inputs.nixpkgs.url = %s;
  outputs = { nixpkgs, ... }: {
    nixosConfigurations.femboy = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [ ./configuration.nix ({ ... }: {
        nix.registry.nixpkgs.flake = nixpkgs;
        nix.nixPath = [ "nixpkgs=${nixpkgs}" ];
      }) ];
    };
  };
}
''' % nix_string("github:NixOS/nixpkgs/nixos-unstable")


def bundle_module(bundles, repositories=None):
    chosen = {}
    packages = []
    for category, allowed in BUNDLE_VALUES.items():
        value = (bundles or {}).get(category, []) or []
        if isinstance(value, str):
            value = [value]
        if "all" in value:
            value = PACKAGE_CATALOG[category]
        if any(item not in allowed for item in value):
            raise ValueError(f"Unsupported {category} package")
        chosen[category] = bool(value)
        packages.extend(value)
    values = " ".join(f"{name} = {'true' if enabled else 'false'};"
                      for name, enabled in chosen.items())
    package_values = " ".join(json.dumps(item) for item in dict.fromkeys(packages))
    selected_repositories = repositories or ["nixpkgs"]
    if isinstance(selected_repositories, str):
        selected_repositories = [selected_repositories]
    if any(item not in REPOSITORY_VALUES for item in selected_repositories):
        raise ValueError("Unsupported repository")
    repository_urls = [REPOSITORY_URLS["nixpkgs"]]
    repository_urls.extend(REPOSITORY_URLS[item] for item in selected_repositories if item != "nixpkgs")
    repository_values = " ".join(json.dumps(item) for item in dict.fromkeys(repository_urls))
    return "\n      ({ ... }: { nixpkgs.config.allowUnfree = true; femboy.apps = { " + values + f" packages = [ {package_values} ]; " + f"}}; nix.settings.substituters = [ {repository_values} ]; }})"


def has_nvidia():
    for vendor in Path("/sys/bus/pci/devices").glob("*/vendor"):
        try:
            if vendor.read_text().strip().lower() == "0x10de":
                return True
        except OSError:
            pass
    return False


def prepare_target(root, profile, configuration, source=SOURCE,
                   nixpkgs=Path("/etc/femboy-os/nixpkgs-source"), lock=True,
                   bundles=None, repositories=None):
    if profile not in PROFILES:
        raise ValueError("Unsupported desktop profile")
    target = Path(root).resolve()
    if target == Path("/") or not target.is_dir() or not os.path.ismount(target):
        raise ValueError("Installation target must be a mounted directory other than /")
    config = target / "etc/nixos"
    if not (config / "hardware-configuration.nix").is_file():
        raise ValueError("Hardware configuration has not been generated")
    # Calamares has mounted the selected ESP by the time this module runs.
    # Refuse to start the expensive Nix copy if GRUB/initrd cannot fit.
    boot = target / "boot"
    if boot.exists() and os.path.ismount(boot):
        stat = os.statvfs(boot)
        free = stat.f_bavail * stat.f_frsize
        if free < MIN_BOOT_FREE:
            free_mib = free // (1024 * 1024)
            raise ValueError(
                f"EFI /boot has only {free_mib} MiB free; at least 512 MiB is required. "
                "Choose or create a larger EFI partition before installing."
            )
    # Refuse symlink traversal out of the selected target.
    if not config.resolve().is_relative_to(target):
        raise ValueError("Configuration directory escapes installation target")
    destination = config / "femboy-os"
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Target already contains a Femboy OS configuration; preserve it before retrying")
    marker = "./hardware-configuration.nix"
    if configuration.count(marker) != 1:
        raise ValueError("Unexpected upstream configuration format")
    desktop_imports = "\n".join(
        f"      ./femboy-os/profiles/{desktop}.nix"
        for desktop in sorted(PROFILES)
    )
    configuration = configuration.replace(marker, marker +
        "\n      ./femboy-os/modules/default.nix\n" + desktop_imports +
        "\n      ./femboy-desktops.nix\n      ./femboy-install.nix")
    install_module = bundle_module(bundles, repositories)
    if has_nvidia():
        install_module = install_module[:-2] + '''\n  services.xserver.videoDrivers = [ "nvidia" ];\n  hardware.nvidia.open = false;\n  hardware.nvidia.modesetting.enable = true;\n})'''
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("result*", "__pycache__", ".git", "build"))
    (config / "femboy-desktops.nix").write_text(
        "{ ... }: { femboy.desktop.enabled = [ " + json.dumps(profile) + " ]; }\n"
    )
    (config / "femboy-install.nix").write_text(install_module + "\n")
    # Store content is read-only. Installed configuration must be user-editable.
    for current, dirs, files in os.walk(destination):
        os.chmod(current, 0o755)
        for name in files:
            path = Path(current) / name
            if not path.is_symlink():
                os.chmod(path, 0o644)
    (config / "flake.nix").write_text(target_flake(nixpkgs.resolve()))
    if lock:
        subprocess.run(["nix", "--extra-experimental-features", "nix-command flakes",
                        "flake", "lock", str(config), "--override-input", "nixpkgs",
                        "path:" + str(nixpkgs.resolve())], check=True)
        lock_path = config / "flake.lock"
        data = json.loads(lock_path.read_text())
        data["nodes"]["nixpkgs"]["original"] = {
            "owner": "NixOS", "repo": "nixpkgs", "ref": "nixos-unstable", "type": "github"
        }
        lock_path.write_text(json.dumps(data, indent=2) + "\n")
    return configuration
