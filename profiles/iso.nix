{ lib, pkgs, nixpkgs, ... }:

{
  imports = [ ./gnome.nix ];
  services.displayManager.autoLogin = { enable = true; user = "nixos"; };
  services.displayManager.gdm.autoSuspend = false;
  services.openssh.enable = lib.mkForce false;
  system.stateVersion = "27.05";
  # The live installer is Russian-first; the locale selector still allows
  # switching to another language before installation.
  environment.variables = {
    LANG = "ru_RU.UTF-8";
    LANGUAGE = "ru:en";
    LC_ALL = "ru_RU.UTF-8";
  };
  security.polkit.enablePkexecWrapper = true;
  # The live user is already passwordless; do not ask for a password to start the installer.
  security.polkit.extraConfig = ''
    polkit.addRule(function(action, subject) {
      if (action.id == "org.femboyos.installer" && subject.isInGroup("wheel")) {
        return polkit.Result.YES;
      }
    });
  '';
  programs.partition-manager.enable = true;
  environment.systemPackages = [ (pkgs.callPackage ../packages/installer.nix { }) pkgs.glibcLocales ];
  i18n.supportedLocales = [ "all" ];
  # Include the exact input in the ISO; the target flake is seeded from this path.
  environment.etc."femboy-os/nixpkgs-source".source = nixpkgs.outPath;
  environment.etc."femboy-os/live".text = "Femboy OS 0.3 · Dark Lavender\n";

  image.fileName = "femboy-os-0.3-dark-lavender-x86_64.iso";
  image.baseName = lib.mkForce "femboy-os-0.3-dark-lavender-x86_64";
  isoImage.volumeID = "FEMBOY_OS";
  isoImage.makeEfiBootable = true;
  isoImage.makeUsbBootable = true;
  isoImage.squashfsCompression = "zstd -Xcompression-level 6";

  boot.zfs.forceImportRoot = false;
  boot.loader.systemd-boot.enable = lib.mkForce false;
  boot.loader.grub.enable = lib.mkForce false;
  boot.loader.efi.canTouchEfiVariables = lib.mkForce false;

  environment.etc."femboy-os/installer-profile".text = "gnome-live";
}
