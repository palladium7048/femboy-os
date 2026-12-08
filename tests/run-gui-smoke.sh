#!/usr/bin/env bash
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
package=$1
xvfb=$2
scratch=$(mktemp -d /tmp/femboy-gui.XXXXXXXX)
export XDG_CONFIG_HOME="$scratch/config" XDG_CACHE_HOME="$scratch/cache"
export XDG_STATE_HOME="$scratch/state" XDG_DATA_HOME="$scratch/data" XDG_RUNTIME_DIR="$scratch/runtime"
mkdir -p "$XDG_RUNTIME_DIR" "$project/build/previews"
chmod 700 "$XDG_RUNTIME_DIR"
"$xvfb" :98 -screen 0 1280x900x24 -dpi 96 -nolisten tcp &
display_pid=$!
trap 'kill "$display_pid" 2>/dev/null || true' EXIT
export DISPLAY=:98 GDK_BACKEND=x11 GSK_RENDERER=cairo GTK_A11Y=none
export LANG=ru_RU.UTF-8 XDG_CURRENT_DESKTOP=GNOME GDK_SCALE=1 GDK_DPI_SCALE=1
unset WAYLAND_DISPLAY
# Reuse the built package's exact GI dependencies, without running its launcher.
# The wrapper paths are resolved at runtime by Nix; ShellCheck cannot follow
# these intentionally dynamic source paths.
# shellcheck disable=SC1090
source <(sed '/^exec /d' "$package/bin/femboy-welcome")
# shellcheck disable=SC1090
source <(sed '/^exec /d' "$package/bin/.femboy-welcome-wrapped")
python=$(sed -n 's/^exec "\([^"]*\/bin\/python3\)".*/\1/p' "$package/bin/.femboy-welcome-wrapped")
dbus-run-session --config-file="$project/tests/dbus-session.conf" -- "$python" \
  "$project/tests/gui_smoke.py" "$project/apps/welcome/main.py" "$project/build/previews/welcome.png"
