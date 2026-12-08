#!/usr/bin/env bash
set -euo pipefail

destination="${1:-}"
if [[ -z "$destination" ]]; then
  echo "Usage: femboy-backup /run/media/\$USER/drive/femboy-backups" >&2
  exit 2
fi
if [[ "$destination" == "/" || "$destination" == "$HOME" || "$destination" == "$HOME/" ]]; then
  echo 'Refusing to use a broad or source directory as backup destination.' >&2
  exit 2
fi
mkdir -p "$destination"
stamp=$(date +%Y-%m-%d_%H-%M-%S)
target="$destination/$stamp"
mkdir -p "$target/home/$USER" "$target/etc"
rsync -a --human-readable --info=progress2 \
  --exclude='.cache/' --exclude='.local/share/Trash/' --exclude='.local/state/femboy-os/nixi/audit.jsonl' \
  "$HOME/" "$target/home/$USER/"
if [[ -d /etc/nixos ]]; then
  rsync -a --human-readable /etc/nixos/ "$target/etc/nixos/"
fi
printf 'Backup written to %s\n' "$target"
