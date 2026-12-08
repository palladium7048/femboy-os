#!/usr/bin/env bash
set -euo pipefail

# Build a candidate first; never switch or reboot without an explicit action.
mode="${1:-build}"
source_file=/etc/femboy-os/update-source
case "$mode" in
  build|switch|rollback|list|doctor|check|source) ;;
  *) echo 'Usage: sudo femboy-update [build|switch|rollback|list|doctor|check|source [git-url|clear]]'; exit 2 ;;
esac
if [[ "$mode" == doctor ]]; then
  command -v femboy-doctor >/dev/null && exec femboy-doctor
  echo 'femboy-doctor is not installed.' >&2
  exit 1
fi
if [[ "$mode" == check ]]; then
  [[ -f /etc/nixos/flake.nix ]] || { echo '/etc/nixos/flake.nix is missing.' >&2; exit 1; }
  exec nix flake check --no-build /etc/nixos
fi
if [[ "$mode" == source ]]; then
  [[ $EUID -eq 0 ]] || { echo 'Run with sudo.' >&2; exit 1; }
  case "${2:-show}" in
    show)
      if [[ -s "$source_file" ]]; then cat "$source_file"; else echo 'No remote source configured; using installed source.'; fi
      ;;
    clear)
      rm -f -- "$source_file"
      echo 'Remote source cleared; updates will use the installed source.'
      ;;
    *)
      git ls-remote --exit-code "$2" HEAD >/dev/null
      install -d -m 755 "$(dirname "$source_file")"
      printf '%s\n' "$2" > "$source_file"
      chmod 644 "$source_file"
      echo "Remote source configured: $2"
      ;;
  esac
  exit 0
fi
if [[ "$EUID" -ne 0 ]]; then
  echo 'Run with sudo. Default action builds a candidate without activation.' >&2
  exit 1
fi
exec 9>/run/lock/femboy-update.lock
flock -n 9 || { echo 'Another update is running.' >&2; exit 1; }
case "$mode" in
  list) nix-env --list-generations --profile /nix/var/nix/profiles/system; exit ;;
  rollback) nixos-rebuild switch --rollback; exit ;;
esac
[[ -f /etc/nixos/flake.nix ]] || { echo '/etc/nixos/flake.nix is missing.' >&2; exit 1; }
install -d -m 700 /var/lib/femboy-os/updates
if [[ "$mode" == build ]]; then
  available_kib=$(df --output=avail -k /nix/store | tail -n 1 | tr -d '[:space:]')
  minimum_kib=$((6 * 1024 * 1024))
  if [[ -z "$available_kib" || "$available_kib" -lt "$minimum_kib" ]]; then
    echo "Not enough free space for a safe system build: need at least 6 GiB on /nix/store." >&2
    echo "Free some space, then retry: sudo femboy-update build" >&2
    exit 1
  fi
  candidate=$(mktemp -d /var/lib/femboy-os/updates/candidate.XXXXXXXX)
  # A failed build must not leave a large, unusable configuration copy behind.
  cleanup_candidate() { rm -rf -- "$candidate"; }
  trap cleanup_candidate EXIT
  cp -a /etc/nixos/. "$candidate/"
  if [[ -s "$source_file" ]]; then
    remote_source=$(head -n 1 "$source_file")
    rm -rf -- "$candidate/femboy-os"
    git clone --depth=1 "$remote_source" "$candidate/femboy-os"
    [[ -f "$candidate/femboy-os/flake.nix" ]] || {
      echo 'Remote source does not contain a flake.nix at its root.' >&2
      exit 1
    }
    echo "Building Femboy OS source from: $remote_source"
  else
    echo 'No remote source configured; building the installed Femboy OS source.'
  fi
  nix flake update nixpkgs --flake "$candidate"
  nix build "path:$candidate#nixosConfigurations.femboy.config.system.build.toplevel" \
    --out-link "$candidate/result"
  nix store diff-closures /run/current-system "$candidate/result"
  ln -sfn "$candidate" /var/lib/femboy-os/updates/ready
  trap - EXIT
  echo 'Candidate built. Review the closure diff; activate with sudo femboy-update switch.'
else
  candidate=$(readlink -e /var/lib/femboy-os/updates/ready) || { echo 'Build a candidate first.' >&2; exit 1; }
  [[ -L "$candidate/result" ]] || { echo 'Candidate is not built.' >&2; exit 1; }
  read -r -p 'Activate the built generation? Type yes: ' answer
  [[ "$answer" == yes ]] || exit 1
  backup=$(mktemp -d /var/lib/femboy-os/updates/previous.XXXXXXXX)
  cp -a /etc/nixos/. "$backup/"
  # Switch exactly the reviewed store closure, without rebuilding a moving input.
  nix-env --profile /nix/var/nix/profiles/system --set "$candidate/result"
  "$candidate/result/bin/switch-to-configuration" switch
  if [[ -s "$source_file" ]]; then
    source_stage=$(mktemp -d /etc/nixos/.femboy-os-source.XXXXXXXX)
    cp -a "$candidate/femboy-os/." "$source_stage/"
    mv /etc/nixos/femboy-os "$backup/femboy-os"
    mv "$source_stage" /etc/nixos/femboy-os
  fi
  cp "$candidate/flake.lock" /etc/nixos/flake.lock
  echo "Activated. Configuration backup: $backup. Rollback: sudo femboy-update rollback"
fi
