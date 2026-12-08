#!/usr/bin/env bash
set -euo pipefail

[[ -n "${FBO_WALLPAPER:-}" && -f "$FBO_WALLPAPER" ]] || exit 0
desktop="${XDG_CURRENT_DESKTOP:-} ${DESKTOP_SESSION:-}"

case "$desktop" in
  *GNOME*|*gnome*)
    command -v gsettings >/dev/null 2>&1 || exit 0
    gsettings set org.gnome.desktop.background picture-uri "file://$FBO_WALLPAPER" || true
    gsettings set org.gnome.desktop.background picture-uri-dark "file://$FBO_WALLPAPER" || true
    ;;
  *KDE*|*kde*|*PLASMA*|*plasma*)
    command -v plasma-apply-wallpaperimage >/dev/null 2>&1 || exit 0
    plasma-apply-wallpaperimage "$FBO_WALLPAPER" || true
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
    sed -E -i "s|source: Path\\(\"[^\"]*\"\\)|source: Path(\"$FBO_WALLPAPER\")|g" "$config"
    command -v cosmic-bg >/dev/null 2>&1 && pkill -x cosmic-bg 2>/dev/null || true
    ;;
esac
