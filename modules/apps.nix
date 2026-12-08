{ config, lib, pkgs, ... }:
let
  cfg = config.femboy.apps;
  zen = pkgs.callPackage ../packages/zen-browser.nix { };
  appCenter = pkgs.callPackage ../packages/appcenter.nix { };
  appInstaller = pkgs.writeShellScriptBin "femboy-app-install" ''
    set -eu
    nix_name="''${1:?Nix package attribute is required}"
    flatpak_name="''${2:-}"
    if nix profile install --extra-experimental-features 'nix-command flakes' "nixpkgs#$nix_name"; then
      echo "Installed $nix_name from Nixpkgs."
      exit 0
    fi
    if [ -z "$flatpak_name" ]; then
      echo "No Flatpak fallback was declared for $nix_name." >&2
      exit 1
    fi
    flatpak remotes --user | awk '{print $1}' | grep -qx flathub || \
      flatpak remote-add --if-not-exists --user flathub https://flathub.org/repo/flathub.flatpakrepo
    flatpak install --user --noninteractive flathub "$flatpak_name"
  '';
  appCatalog = pkgs.writeShellApplication {
    name = "femboy-app-catalog";
    runtimeInputs = with pkgs; [ coreutils ];
    text = builtins.readFile ../scripts/femboy-app-catalog.sh;
  };
  selected = with pkgs; lib.flatten [
    (lib.optional cfg.gaming [ steam lutris heroic mangohud protonup-qt prismlauncher ])
    (lib.optional cfg.development [ vscode neovim gcc rustup python3 nodejs ])
    (lib.optional cfg.design [ gimp inkscape krita blender ])
    (lib.optional cfg.ai [ ollama jupyter ])
    (lib.optional cfg.media [ vlc shotcut obs-studio mpv amberol ])
    (lib.optional cfg.communication [ vesktop ])
  ];
  packageCatalog = with pkgs; {
    steam = steam; lutris = lutris; heroic = heroic; mangohud = mangohud;
    protonup-qt = protonup-qt; prismlauncher = prismlauncher;
    vscode = vscode; neovim = neovim; gcc = gcc; rustup = rustup;
    python3 = python3; nodejs = nodejs;
    gimp = gimp; inkscape = inkscape; krita = krita; blender = blender;
    ollama = ollama; jupyter = jupyter;
    vlc = vlc; shotcut = shotcut; obs-studio = obs-studio; mpv = mpv; amberol = amberol;
    vesktop = vesktop;
  };
  selectedPackages = map (name: builtins.getAttr name packageCatalog) cfg.packages;
in {
  options.femboy.apps = {
    gaming = lib.mkEnableOption "the gaming app set";
    development = lib.mkEnableOption "the programming app set";
    design = lib.mkEnableOption "the design app set";
    ai = lib.mkEnableOption "the local AI app set";
    media = lib.mkEnableOption "the media creation app set";
    communication = lib.mkEnableOption "the communication app set";
    packages = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [];
      description = "Individual applications selected in the installer.";
    };
  };

  config = {
    programs.firefox.enable = lib.mkForce false;
    programs.steam.enable = lib.mkIf cfg.gaming true;
    environment.systemPackages = [ zen appCenter pkgs.flatpak appInstaller appCatalog ] ++ selected ++ selectedPackages;
    # Optional caches are added by the installer only when their repositories
    # are explicitly selected. Never make a fresh install depend on CUDA TLS.
    nix.settings.substituters = [ "https://cache.nixos.org" ];
    nix.settings.trusted-public-keys = [
      "cache.nixos.org-1:6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY="
      "nix-community.cachix.org-1:mB9FSh9qf2dCimDSUo8Zy7bkq5CX+/rkCWyvRCYg3Fs="
      "cache.nixos-cuda.org:74DUi4Ye579gUqzH4ziL9IyiJBlDpMRn9MBN8oNan9M="
    ];
    environment.variables.BROWSER = "zen-browser";
  };
}
