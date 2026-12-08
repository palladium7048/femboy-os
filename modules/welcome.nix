{ pkgs, ... }:
let welcome = pkgs.callPackage ../packages/welcome.nix { }; in {
  environment.systemPackages = [ welcome ];
  environment.etc."xdg/autostart/org.femboyos.Welcome.desktop".text = ''
    [Desktop Entry]
    Type=Application
    Name=Welcome to Femboy OS
    Exec=${welcome}/bin/femboy-welcome --first-run
    Icon=femboy-os
    X-GNOME-Autostart-enabled=true
  '';
}
