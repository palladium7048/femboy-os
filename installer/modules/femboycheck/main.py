from pathlib import Path
import libcalamares


def pretty_name():
    return "Проверка Femboy OS / Femboy OS preflight"


def run():
    if not Path("/sys/firmware/efi").is_dir():
        return ("UEFI required", "Перезагрузите установочный USB в режиме UEFI. Диски не изменены.")
    profile = libcalamares.globalstorage.value("packagechooser_desktop")
    if profile not in ("gnome", "cosmic", "caelestia", "plasma6"):
        return ("Choose a desktop", "Выберите GNOME, COSMIC, Caelestia или KDE Plasma.")
    selected = libcalamares.globalstorage.value("packagechooser_packages") or "repo-nixpkgs"
    if isinstance(selected, str):
        selected = [item for item in selected.split(",") if item]
    allowed = {
        "steam", "lutris", "heroic", "mangohud", "protonup-qt", "prismlauncher",
        "vscode", "neovim", "gcc", "rustup", "python3", "nodejs",
        "gimp", "inkscape", "krita", "blender", "ollama", "jupyter",
        "vlc", "shotcut", "obs-studio", "mpv", "amberol", "vesktop",
        "repo-nixpkgs", "repo-nix-community", "repo-cuda",
        "bundle-gaming", "bundle-development", "bundle-design", "bundle-ai",
        "bundle-media", "bundle-communication",
    }
    if any(item not in allowed for item in selected):
        return ("Invalid app selection", "Неверно выбран пакет или репозиторий.")
    if not Path("/etc/femboy-os/nixpkgs-source").is_dir():
        return ("Missing installation source", "Исходники системы отсутствуют. Проверьте целостность ISO.")
    return None
