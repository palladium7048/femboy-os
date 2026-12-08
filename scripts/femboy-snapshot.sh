#!/usr/bin/env bash
set -euo pipefail

mode="${1:-list}"
target="${FBO_SNAPSHOT_TARGET:-/var/lib/femboy-os/snapshots}"
fstype=$(findmnt -no FSTYPE / 2>/dev/null || true)
if [[ "$fstype" != btrfs ]]; then
  echo "Root filesystem is $fstype; Btrfs snapshots are unavailable. Use femboy-backup instead." >&2
  exit 1
fi
mkdir -p "$target"
case "$mode" in
  list)
    btrfs subvolume list "$target" 2>/dev/null || find "$target" -maxdepth 1 -mindepth 1 -type d -printf '%f\n'
    ;;
  create)
    stamp=$(date +%Y-%m-%d_%H-%M-%S)
    destination="$target/$stamp"
    [[ ! -e "$destination" ]] || { echo "Snapshot already exists: $destination" >&2; exit 1; }
    echo "Creating read-only snapshot at $destination"
    btrfs subvolume snapshot -r / "$destination"
    ;;
  *)
    echo 'Usage: sudo femboy-snapshot [list|create]' >&2
    exit 2
    ;;
esac
