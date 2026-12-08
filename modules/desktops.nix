{ lib, ... }:

{
  options.femboy.desktop.enabled = lib.mkOption {
    type = lib.types.listOf (lib.types.enum [ "gnome" "cosmic" "caelestia" "plasma6" ]);
    default = [ "gnome" ];
    description = "Desktop profiles installed and exposed as login sessions.";
  };

  config = {
    # One display manager can expose all installed desktop sessions without
    # conflicting GDM, SDDM and COSMIC greeter services.
    services.xserver.enable = lib.mkDefault true;
    services.displayManager.gdm.enable = lib.mkDefault true;
  };
}
