{ config, lib, pkgs, ... }:

{
  config = lib.mkIf (builtins.elem "plasma6" config.femboy.desktop.enabled) {
    services.desktopManager.plasma6.enable = true;
    programs.kdeconnect.enable = true;

  environment.systemPackages = with pkgs; [
    kdePackages.dolphin
    kdePackages.konsole
    kdePackages.kate
    kdePackages.gwenview
    kdePackages.spectacle
    kdePackages.ark
  ];

  # Femboy OS Plasma defaults: dark lavender surfaces, Comfortaa UI and
  # explicit cursor name matching the package directory.
  environment.etc."skel/.config/kdeglobals".text = ''
    [General]
    ColorScheme=Femboy Lavender Dark
    Name=Femboy OS
    font=Comfortaa,11,-1,5,50,0,0,0,0,0
    [Colors:Window]
    BackgroundNormal=23,18,27
    ForegroundNormal=244,236,248
    [Colors:View]
    BackgroundNormal=33,26,37
    ForegroundNormal=244,236,248
    [Colors:Selection]
    BackgroundNormal=128,100,168
    ForegroundNormal=255,255,255
    [Icons]
    Theme=Papirus
    [KDE]
    widgetStyle=Breeze
    [WM]
    activeBackground=42,33,49
    activeForeground=246,239,255
  '';
  environment.etc."skel/.config/kwinrc".text = ''
    [Compositing]
    Enabled=true
    AnimationSpeed=3
    [KDE]
    AnimationDurationFactor=0.8
    [MouseBindings]
    CommandAllKey=Meta
    CommandAll1=Move
    CommandAll2=ContextMenu
    CommandAll3=Resize
  '';
  environment.etc."skel/.config/kcminputrc".text = ''
    [Mouse]
    cursorTheme=catppuccin-mocha-mauve-cursors
    cursorSize=24
  '';
  };
}
