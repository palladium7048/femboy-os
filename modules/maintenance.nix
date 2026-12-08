{ pkgs, ... }:
{
  environment.systemPackages = [
    (pkgs.writeShellApplication {
    name = "femboy-update";
    runtimeInputs = with pkgs; [ nix nixos-rebuild coreutils util-linux git ];
    text = builtins.readFile ../scripts/femboy-update.sh;
    })
    (pkgs.writeShellApplication {
      name = "femboy-desktop";
      runtimeInputs = with pkgs; [ coreutils gnugrep gawk nix nixos-rebuild util-linux ];
      text = builtins.readFile ../scripts/femboy-desktop.sh;
    })
    (pkgs.writeShellApplication {
      name = "femboy-doctor";
      runtimeInputs = with pkgs; [ coreutils gawk pciutils procps systemd util-linux ];
      text = builtins.readFile ../scripts/femboy-doctor.sh;
    })
    (pkgs.writeShellApplication {
      name = "femboy-backup";
      runtimeInputs = with pkgs; [ coreutils rsync ];
      text = builtins.readFile ../scripts/femboy-backup.sh;
    })
    (pkgs.writeShellApplication {
      name = "femboy-snapshot";
      runtimeInputs = with pkgs; [ btrfs-progs coreutils util-linux ];
      text = builtins.readFile ../scripts/femboy-snapshot.sh;
    })
    (pkgs.writeShellApplication {
      name = "femboy-recovery";
      runtimeInputs = with pkgs; [ coreutils nix btrfs-progs util-linux ];
      text = builtins.readFile ../scripts/femboy-recovery.sh;
    })
  ];
}
