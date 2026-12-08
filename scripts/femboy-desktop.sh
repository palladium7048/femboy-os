#!/usr/bin/env bash
set -euo pipefail

selector=/etc/nixos/femboy-desktops.nix
config=/etc/nixos
backup_dir=/var/lib/femboy-os/desktop-backups
usage() {
  cat <<'EOF'
Usage: femboy-desktop list
       femboy-desktop sessions
       femboy-desktop add <gnome|cosmic|caelestia|plasma6>
       femboy-desktop remove <gnome|cosmic|caelestia|plasma6>
       femboy-desktop only <gnome|cosmic|caelestia|plasma6>

add/remove change the installed desktop set; only leaves one profile enabled.
After rebuilding, choose the active session in GDM's session menu.
EOF
}

valid_profile() {
  case "$1" in
    gnome|cosmic|caelestia|plasma6) return 0 ;;
    *) return 1 ;;
  esac
}

[[ -f "$selector" ]] || { echo "Missing $selector; this is not an installed Femboy OS configuration." >&2; exit 1; }
mapfile -t current < <(grep -oE '"(gnome|cosmic|caelestia|plasma6)"' "$selector" | tr -d '"' | awk '!seen[$0]++')
[[ ${#current[@]} -gt 0 ]] || { echo 'No desktop profile is enabled.' >&2; exit 1; }

list_desktops() {
  printf 'Installed desktop profiles:\n'
  printf '  %s\n' "${current[@]}"
}

list_sessions() {
  local found=0 file name
  for file in /run/current-system/sw/share/{wayland-sessions,xsessions}/*.desktop; do
    [[ -e "$file" ]] || continue
    name=$(basename "$file" .desktop)
    printf '%s\n' "$name"
    found=1
  done
  (( found )) || echo 'No session files found.'
}

[[ $# -ge 1 ]] || { usage; exit 2; }
case "$1" in
  list) list_desktops; exit 0 ;;
  sessions) list_sessions; exit 0 ;;
esac
[[ $# -eq 2 ]] || { usage; exit 2; }
action=$1
profile=$2
valid_profile "$profile" || { echo "Unknown desktop profile: $profile" >&2; exit 2; }
[[ $EUID -eq 0 ]] || { echo 'Run this command with sudo.' >&2; exit 1; }
[[ -f "$config/flake.nix" ]] || { echo "$config/flake.nix is missing." >&2; exit 1; }
available_kib=$(df --output=avail -k /nix/store | tail -n 1 | tr -d '[:space:]')
minimum_kib=$((6 * 1024 * 1024))
if [[ -z "$available_kib" || "$available_kib" -lt "$minimum_kib" ]]; then
  echo 'Not enough free space for a safe desktop change: need at least 6 GiB on /nix/store.' >&2
  echo 'Run sudo nix store gc, then retry this command.' >&2
  exit 1
fi

next=("${current[@]}")
case "$action" in
  add|enable)
    if ! printf '%s\n' "${next[@]}" | grep -Fxq "$profile"; then next+=("$profile"); fi
    ;;
  remove|disable)
    ((${#next[@]} > 1)) || { echo 'At least one desktop must remain enabled.' >&2; exit 1; }
    mapfile -t next < <(printf '%s\n' "${next[@]}" | grep -Fxv "$profile" || true)
    ((${#next[@]} > 0)) || { echo 'At least one desktop must remain enabled.' >&2; exit 1; }
    ;;
  only|switch)
    next=("$profile")
    ;;
  *) usage; exit 2 ;;
esac

install -d -m 700 "$backup_dir"
backup="$backup_dir/$(date +%Y%m%d-%H%M%S)"
cp -a "$selector" "$backup"
tmp=$(mktemp "$selector.XXXXXX")
trap 'rm -f -- "$tmp"' EXIT
quoted=''
for item in "${next[@]}"; do quoted+="\"$item\" "; done
printf '{ ... }: { femboy.desktop.enabled = [ %s]; }\n' "$quoted" > "$tmp"
chmod 644 "$tmp"
mv -f "$tmp" "$selector"

if ! nixos-rebuild switch --flake "$config#femboy"; then
  cp -a "$backup" "$selector"
  echo "Rebuild failed; restored $selector from $backup." >&2
  exit 1
fi
echo "Enabled desktop profiles: ${next[*]}"
echo 'Select the running desktop from the session menu on the next login.'
