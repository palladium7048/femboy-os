{ config, lib, pkgs, ... }:
let
  tokens = builtins.fromJSON (builtins.readFile ../theme/tokens.json);
  selected = tokens.profiles.${config.femboy.theme.profile};
  hex = c: lib.removePrefix "#" c;
  wallpaper = if builtins.hasAttr "wallpaper" selected then selected.wallpaper else "nixi-terminal-night.png";
  artwork = pkgs.callPackage ../packages/artwork.nix { };
  wallpaperPath = "${artwork}/share/backgrounds/femboy-os/${wallpaper}";
  # Native Hyprland config; swap in the chosen profile's border colour.
  hyprlandConfig = pkgs.writeText "hyprland.conf"
    (builtins.replaceStrings [ "b897daff" ] [ "${hex selected.border}ff" ] (builtins.readFile ../theme/hyprland.conf));
in

{
  config = lib.mkIf (builtins.elem "caelestia" config.femboy.desktop.enabled) {

  programs.hyprland = {
    enable = true;
    withUWSM = true;
    xwayland.enable = true;
  };

  xdg.portal = {
    enable = true;
    extraPortals = [ pkgs.xdg-desktop-portal-hyprland ];
  };

  environment.systemPackages = with pkgs; [
    brightnessctl
    grim
    hypridle
    hyprlock
    hyprpaper
    kitty
    vlc
    playerctl
    quickshell
    slurp
    caelestia-shell
    caelestia-cli
    nautilus
    networkmanagerapplet
  ];
  security.pam.services.hyprlock = {};
  environment.etc."xdg/hypr/hyprland.conf".source = hyprlandConfig;
  environment.etc."xdg/hypr/hyprpaper.conf".text = ''
    preload = ${wallpaperPath}
    wallpaper = ,${wallpaperPath}
    splash = false
  '';
  environment.variables.FBO_WALLPAPER = wallpaperPath;
  environment.etc."xdg/hypr/hyprlock.conf".text = ''
    background {
      monitor =
      color = rgba(2d1748ff)
    }
    input-field {
      monitor =
      size = 320, 56
      outline_thickness = 2
      outer_color = rgba(${hex selected.border}ff)
      inner_color = rgba(4e3a62ff)
      font_color = rgba(fcf8ffff)
      placeholder_text = Password / Пароль
      position = 0, -40
      halign = center
      valign = center
    }
  '';
  environment.etc."xdg/hypr/hypridle.conf".text = ''
    general {
      lock_cmd = pidof hyprlock || hyprlock
      before_sleep_cmd = loginctl lock-session
      after_sleep_cmd = hyprctl dispatch dpms on
    }
    listener {
      timeout = 600
      on-timeout = loginctl lock-session
    }
  '';
  };
}
