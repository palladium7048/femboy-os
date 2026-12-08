#!/usr/bin/env bash
# usage: run-nixi-gui-smoke.sh XVFB_BINARY [PYTHON] — uses a throwaway HOME, never touches real data.
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
xvfb=$1
python=${2:-python3}
scratch=$(mktemp -d /tmp/nixi-gui.XXXXXXXX)
export HOME="$scratch/home" XDG_CONFIG_HOME="$scratch/config" XDG_CACHE_HOME="$scratch/cache"
export XDG_STATE_HOME="$scratch/state" XDG_DATA_HOME="$scratch/data" XDG_RUNTIME_DIR="$scratch/runtime"
mkdir -p "$HOME" "$XDG_RUNTIME_DIR" "$project/build/previews/nixi"
chmod 700 "$XDG_RUNTIME_DIR"
"$xvfb" :97 -screen 0 1400x900x24 -dpi 96 -nolisten tcp &
display_pid=$!
trap 'kill "$display_pid" 2>/dev/null || true; rm -rf "$scratch"' EXIT
export DISPLAY=:97 GDK_BACKEND=x11 GSK_RENDERER=cairo GTK_A11Y=none LANG=ru_RU.UTF-8
export GDK_SCALE=1 GDK_DPI_SCALE=1 PYTHONDONTWRITEBYTECODE=1
unset WAYLAND_DISPLAY
sleep 1
dbus-run-session --config-file="$project/tests/dbus-session.conf" -- \
  "$python" "$project/tests/nixi_gui_smoke.py" "$project/build/previews/nixi"
