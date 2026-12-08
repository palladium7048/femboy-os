{ config, lib, pkgs, ... }:

{
  config = lib.mkIf (builtins.elem "gnome" config.femboy.desktop.enabled) {
    services.desktopManager.gnome.enable = true;

  # Keep the first profile focused; the complete GNOME application set will be
  # selected deliberately once the Femboy OS theme layer exists.
  services.gnome.core-apps.enable = true;

  # Femboy OS has its own Welcome app; skip the stock GNOME tour.
    environment.gnome.excludePackages = [ pkgs.gnome-tour ];
  };
}
