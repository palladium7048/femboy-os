#!/usr/bin/env bash
set -u

ok() { printf '  ✓ %s\n' "$1"; }
warn() { printf '  ! %s\n' "$1"; }
fail() { printf '  ✗ %s\n' "$1"; }

echo 'Femboy OS · Nixi hardware check'
echo
printf 'System\n'
if [[ -d /sys/firmware/efi ]]; then ok 'UEFI session'; else warn 'Legacy BIOS session — installation media expects UEFI'; fi
printf '  Kernel: '; uname -sr
printf '  Memory: '; awk '/MemTotal/ {printf "%.1f GiB\n", $2/1024/1024}' /proc/meminfo
printf '  Root: '; df -h / | awk 'NR==2 {print $4 " free on " $1}'
root_free_kib=$(df --output=avail -k / | tail -n 1 | tr -d '[:space:]')
if [[ -n "$root_free_kib" && "$root_free_kib" -lt $((1024 * 1024)) ]]; then
  fail 'Less than 1 GiB remains on /; updates and installs may fail'
elif [[ -n "$root_free_kib" && "$root_free_kib" -lt $((6 * 1024 * 1024)) ]]; then
  warn 'Less than 6 GiB remains on /; femboy-update build will refuse to start'
else
  ok 'Enough free space for a system build'
fi

printf '\nGraphics\n'
if command -v lspci >/dev/null 2>&1; then
  lspci | grep -Ei 'vga|3d|display' || warn 'No PCI graphics device reported'
else
  warn 'lspci is unavailable'
fi
if [[ "${WLR_NO_HARDWARE_CURSORS:-}" == 1 ]]; then ok 'Hardware cursor workaround enabled'; else warn 'Hardware cursor workaround is not enabled'; fi

printf '\nDesktop services\n'
for unit in NetworkManager pipewire wireplumber; do
  if systemctl is-active --quiet "$unit" 2>/dev/null || systemctl --user is-active --quiet "$unit" 2>/dev/null; then
    ok "$unit is active"
  else
    warn "$unit is not active in this session"
  fi
done
if command -v wpctl >/dev/null 2>&1 && wpctl status >/dev/null 2>&1; then ok 'PipeWire responds'; else warn 'PipeWire is not responding'; fi
if command -v nmcli >/dev/null 2>&1 && nmcli general status >/dev/null 2>&1; then ok 'NetworkManager responds'; else warn 'NetworkManager is not responding'; fi

printf '\nFemboy OS\n'
for command_name in zen-browser kitty vlc femboy-nixi femboy-update femboy-desktop femboy-wallpaper; do
  if command -v "$command_name" >/dev/null 2>&1; then ok "$command_name is installed"; else warn "$command_name is unavailable"; fi
done
if [[ "${XCURSOR_THEME:-}" == *[Cc][Aa][Tt][Pp][Pp][Uu][Cc][Cc][Ii][Nn]* ]]; then ok 'Lavender cursor is selected'; else warn 'Lavender cursor is not selected'; fi
echo
echo 'Share this report when asking for help. It contains no credentials or personal files.'
