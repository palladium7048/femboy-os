#!/usr/bin/env bash
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
package=$1
xvfb=$2
scratch=$(mktemp -d /tmp/femboy-installer.XXXXXXXX)
export XDG_CONFIG_HOME="$scratch/config" XDG_CACHE_HOME="$scratch/cache"
export XDG_STATE_HOME="$scratch/state" XDG_DATA_HOME="$scratch/data" XDG_RUNTIME_DIR="$scratch/runtime"
mkdir -p "$XDG_RUNTIME_DIR" "$project/build/previews"
chmod 700 "$XDG_RUNTIME_DIR"
"$xvfb" :99 -screen 0 1280x900x24 -dpi 96 -nolisten tcp &
display_pid=$!
trap 'kill "${installer_pid:-}" "$display_pid" 2>/dev/null || true' EXIT
export DISPLAY=:99 QT_QPA_PLATFORM=xcb QT_QPA_PLATFORMTHEME='' QT_STYLE_OVERRIDE=Fusion
export QT_SCALE_FACTOR=1 LANG=ru_RU.UTF-8 XDG_CURRENT_DESKTOP=GNOME
export QT_QUICK_BACKEND=software QT_XCB_GL_INTEGRATION=none
unset WAYLAND_DISPLAY
# Never run the installer as root on the development host. No buttons are pressed.
dbus-run-session --config-file="$project/tests/dbus-session.conf" -- \
  "$package/bin/calamares" --debug > "$project/build/installer-smoke.log" 2>&1 &
installer_pid=$!
sleep 8
kill -0 "$installer_pid"
window=$("$project/build/test-tools/bin/xdotool" search --onlyvisible --class calamares | head -1)
"$project/build/test-tools/bin/xdotool" windowmove "$window" 0 0
magick import -window "$window" "$project/build/previews/installer.png"
if rg 'Module.*not found|Failed to load module|SyntaxError|ImportError|Error loading QML' "$project/build/installer-smoke.log"; then
  exit 1
fi
echo 'Installer remained running; captured actual welcome screen.'
