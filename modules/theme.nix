{ config, lib, pkgs, ... }:
let
  artwork = pkgs.callPackage ../packages/artwork.nix { };
  tokens = builtins.fromJSON (builtins.readFile ../theme/tokens.json);
  cfg = config.femboy.theme;
  selected = tokens.profiles.${cfg.profile};
  wallpaper = if builtins.hasAttr "wallpaper" selected then selected.wallpaper else "nixi-terminal-night.png";
  surface = if builtins.hasAttr "surface" selected then selected.surface else tokens.palette.surface;
  # What apps read at runtime: every token plus the chosen profile, flattened.
  active = pkgs.writeText "femboy-theme.json" (builtins.toJSON (tokens // { active = cfg.profile; inherit selected; }));
in {
  options.femboy.theme.profile = lib.mkOption {
    type = lib.types.enum (builtins.attrNames tokens.profiles);
    default = "dark-lavender";
    description = "Colour profile. Every profile keeps a purple base tone; it drives the GNOME accent, Hyprland borders, Welcome and Nixi.";
  };

  config = {
    environment.systemPackages = [ artwork pkgs.papirus-icon-theme pkgs.adw-gtk3 ];
    environment.etc."femboy-os/theme.json".source = active;
    environment.variables = {
      FBO_THEME = cfg.profile;
      FBO_THEME_FILE = "/etc/femboy-os/theme.json";
      FBO_PRIMARY = selected.primary;
      FBO_SURFACE = surface;
      # One canonical wallpaper path for every desktop profile.  Individual
      # desktop integrations may consume it without duplicating theme logic.
      FBO_WALLPAPER = "${artwork}/share/backgrounds/femboy-os/${wallpaper}";
      GTK_THEME = "adw-gtk3";
      QT_STYLE_OVERRIDE = "adwaita";
    };
    environment.etc."xdg/autostart/femboy-wallpaper.desktop".text = ''
      [Desktop Entry]
      Type=Application
      Name=Femboy OS wallpaper
      Exec=femboy-wallpaper
      NoDisplay=true
      X-GNOME-Autostart-enabled=true
    '';
    qt = { enable = true; platformTheme = "gnome"; style = "adwaita"; };
    programs.dconf.enable = true;
    programs.dconf.profiles.user.databases = [{
      settings = {
        "org/gnome/desktop/interface" = {
          color-scheme = if selected.dark then "prefer-dark" else "default";
          accent-color = selected.gnomeAccent;
          gtk-theme = "adw-gtk3";
          icon-theme = "Papirus";
          cursor-theme = "catppuccin-mocha-mauve-cursors";
          cursor-size = lib.gvariant.mkInt32 24;
          font-name = "Comfortaa 11";
          document-font-name = "Comfortaa 11";
          monospace-font-name = "Comfortaa 11";
          clock-show-weekday = true;
          enable-animations = false;
        };
        "org/gnome/desktop/background" = {
          # Keep light and dark sessions on the same selected wallpaper.
          # The previous light-mode fallback silently ignored the chosen theme.
          picture-uri = "file://${artwork}/share/backgrounds/femboy-os/${wallpaper}";
          picture-uri-dark = "file://${artwork}/share/backgrounds/femboy-os/${wallpaper}";
          picture-options = "zoom";
        };
        "org/gnome/desktop/screensaver".picture-uri = "file://${artwork}/share/backgrounds/femboy-os/${wallpaper}";
        "org/gnome/desktop/wm/preferences".button-layout = "appmenu:minimize,maximize,close";
        "org/gnome/desktop/peripherals/touchpad".tap-to-click = true;
        "org/gnome/mutter".dynamic-workspaces = true;
        "org/gnome/shell".favorite-apps = [
          "org.femboyos.Welcome.desktop" "org.femboyos.Nixi.desktop" "org.femboyos.AppCenter.desktop" "zen-browser.desktop"
          "org.gnome.Nautilus.desktop" "kitty.desktop" "LocalSend.desktop" "nekobox.desktop"
        ];
      };
    }];
    environment.etc."xdg/gtk-3.0/settings.ini".text = ''
      [Settings]
      gtk-theme-name=adw-gtk3
      gtk-icon-theme-name=Papirus
      gtk-cursor-theme-name=catppuccin-mocha-mauve-cursors
      gtk-cursor-theme-size=24
      gtk-font-name=Comfortaa 11
    '';
    environment.etc."femboy-os/cosmic-theme.json".text = builtins.toJSON selected;
    environment.etc."femboy-os/caelestia-theme.json".text = builtins.toJSON selected;
    boot.plymouth = {
      enable = lib.mkDefault true;
      theme = "femboy";
      themePackages = [ (pkgs.callPackage ../packages/plymouth-theme.nix { }) ];
    };
  };
}
