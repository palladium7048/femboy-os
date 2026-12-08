#!/usr/bin/env bash
set -euo pipefail

echo 'Femboy OS recovery'
echo
echo 'Available system generations:'
nix-env --list-generations --profile /nix/var/nix/profiles/system
echo
echo 'Available Btrfs snapshots:'
if [[ "$(findmnt -no FSTYPE / 2>/dev/null || true)" == btrfs ]]; then
  btrfs subvolume list /var/lib/femboy-os/snapshots 2>/dev/null || true
else
  echo 'No Btrfs snapshot store is available.'
fi
echo
echo 'To boot an older system, choose it in GRUB.'
echo 'To activate the previous generation from a running system: sudo femboy-update rollback'
