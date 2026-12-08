#!/usr/bin/env bash
set -euo pipefail

wallpaper="${1:-${FBO_WALLPAPER:-}}"
[[ -n "$wallpaper" && -f "$wallpaper" ]] || exit 0
desktop="${XDG_CURRENT_DESKTOP:-} ${DESKTOP_SESSION:-}"

case "$desktop" in
  *GNOME*|*gnome*)
    command -v gsettings >/dev/null 2>&1 || exit 0
    gsettings set org.gnome.desktop.background picture-uri "file://$wallpaper" || true
    gsettings set org.gnome.desktop.background picture-uri-dark "file://$wallpaper" || true
    ;;
  *KDE*|*kde*|*PLASMA*|*plasma*)
    command -v plasma-apply-wallpaperimage >/dev/null 2>&1 || exit 0
    plasma-apply-wallpaperimage "$wallpaper" || true
    ;;
  *COSMIC*|*cosmic*)
    config="$HOME/.config/cosmic/com.system76.CosmicBackground/v1/all"
    for _ in {1..10}; do
      [[ -f "$config" ]] && break
      sleep 1
    done
    [[ -f "$config" ]] || exit 0
    # COSMIC stores the selected image as source: Path("...") in RON.
    # The generated path contains no '|', so it is safe as a sed replacement.
    sed -E -i "s|source: Path\\(\"[^\"]*\"\\)|source: Path(\"$wallpaper\")|g" "$config"
    command -v cosmic-bg >/dev/null 2>&1 && pkill -x cosmic-bg 2>/dev/null || true
    ;;
  *HYPRLAND*|*Hyprland*|*hyprland*)
    # Caelestia runs on Hyprland.  hyprpaper reads the static config at
    # startup, but the Welcome app may change the selected image later.
    # Refresh the live daemon as well so the change is visible immediately.
    if command -v hyprctl >/dev/null 2>&1; then
      hyprctl hyprpaper preload "$wallpaper" >/dev/null 2>&1 || true
      hyprctl hyprpaper wallpaper ",${wallpaper}" >/dev/null 2>&1 || true
    fi
    ;;
esac
