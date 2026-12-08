{ config, lib, ... }:

{
  config = lib.mkIf (builtins.elem "cosmic" config.femboy.desktop.enabled) {
    services.desktopManager.cosmic.enable = true;
  };
}
