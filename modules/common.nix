{ lib, pkgs, ... }:

{
  nix.settings.experimental-features = [ "nix-command" "flakes" ];

  boot.loader.systemd-boot.enable = lib.mkForce false;
  boot.loader.efi.canTouchEfiVariables = lib.mkDefault true;
  boot.loader.grub = {
    enable = lib.mkDefault true;
    efiSupport = true;
    device = "nodev";
    configurationLimit = 12;
    # `boot.loader.timeout` is the current option shared by GRUB/systemd-boot.
    timeoutStyle = "menu";
    theme = pkgs.callPackage ../packages/grub-theme.nix { };
  };
  boot.loader.timeout = lib.mkDefault 8;
  system.nixos.distroName = "Femboy OS";
  system.nixos.distroId = "femboy-os";

  networking.networkmanager.enable = true;
  time.timeZone = lib.mkDefault "Europe/Moscow";

  i18n.defaultLocale = lib.mkDefault "ru_RU.UTF-8";

  console.keyMap = lib.mkDefault "us";
  services.xserver.xkb = {
    layout = lib.mkDefault "us,ru";
    options = lib.mkDefault "grp:alt_shift_toggle";
  };

  hardware.graphics.enable = true;

  services.pipewire = {
    enable = true;
    alsa.enable = true;
    alsa.support32Bit = true;
    pulse.enable = true;
  };
  security.rtkit.enable = true;

  programs.git.enable = true;
  programs.localsend = { enable = true; openFirewall = true; };
  networking.firewall.enable = true;
  hardware.bluetooth.enable = true;
  hardware.bluetooth.powerOnBoot = false;
  services.blueman.enable = true;
  services.printing.enable = true;
  services.fwupd.enable = true;
  services.flatpak.enable = true;
  services.fstrim.enable = true;
  services.power-profiles-daemon.enable = lib.mkDefault true;
  zramSwap.enable = true;
  services.earlyoom.enable = lib.mkDefault true;
  security.polkit.enable = true;
  services.upower.enable = true;
  services.gvfs.enable = true;
  services.udisks2.enable = true;
  nix.settings.auto-optimise-store = true;
  # Generations remain available until the user explicitly removes them.
  nix.gc.automatic = false;

  environment.systemPackages = with pkgs; [
    catppuccin-cursors.mochaMauve
    curl
    fd
    fastfetch
    jq
    ripgrep
    wl-clipboard
    xdg-utils
    btop
    unzip
    p7zip
    loupe
    papers
    file-roller
    gnome-text-editor
    kitty
    (callPackage ../packages/nekobox.nix { })
    (writeShellApplication {
      name = "femboy-wallpaper";
      runtimeInputs = [ glib coreutils gnused procps ];
      text = builtins.readFile ../scripts/femboy-wallpaper.sh;
    })
  ];

  environment.etc."xdg/kitty/kitty.conf".text = ''
    # Femboy OS · Nixi Lavender terminal
    font_family Comfortaa
    font_size 12
    background #151019
    foreground #F7F0FA
    selection_background #6F4A8A
    selection_foreground #FFF8FF
    cursor #E2B8FF
    cursor_shape beam
    cursor_blink_interval 0.6
    window_padding_width 16
    confirm_os_window_close 0
    background_opacity 0.96
    dim_opacity 0.75
    active_border_color #D3B7F0
    inactive_border_color #3A2D45
    tab_bar_style powerline
    active_tab_background #6F4A8A
    active_tab_foreground #FFF8FF
    inactive_tab_background #241B2D
    inactive_tab_foreground #CDBBD7
    color0 #241B2D
    color1 #F28BA8
    color2 #B6E3A8
    color3 #F6D68A
    color4 #AFCBFF
    color5 #D3B7F0
    color6 #A9E8E2
    color7 #F7F0FA
    color8 #6E5B79
    color9 #FF9FBC
    color10 #C9F0B8
    color11 #FFE5A8
    color12 #C8DBFF
    color13 #E6C7FF
    color14 #C4F5F0
    color15 #FFFFFF
  '';

  # Approved Nixi artwork used by fastfetch in Kitty.  Keep it outside the
  # shell script so users can replace the asset without changing shell logic.
  environment.etc."femboy-os/nixi-fastfetch.png".source = ../assets/nixi-source/nixi-master-longhair.png;

  # Show fastfetch only in interactive Kitty shells with the approved Nixi art.
  environment.interactiveShellInit = ''
    if [[ $- == *i* ]] && [[ "''${TERM-}" == "xterm-kitty" ]] && command -v fastfetch >/dev/null 2>&1; then
      fastfetch --kitty /etc/femboy-os/nixi-fastfetch.png \
        --logo-width 24 --logo-height 12 --logo-padding-right 2
    fi
  '';

  environment.variables = {
    TERMINAL = "kitty";
    # Safe defaults for older integrated graphics; Caelestia also consumes these.
    WLR_NO_HARDWARE_CURSORS = "1";
    MOZ_ENABLE_WAYLAND = "1";
    MOZ_USE_XINPUT2 = "1";
    # The Nix package uses this exact lowercase directory name.  The old
    # mixed-case value made GTK/X11 fall back to a white square cursor.
    XCURSOR_THEME = "catppuccin-mocha-mauve-cursors";
    XCURSOR_SIZE = "24";
    XCURSOR_PATH = lib.mkForce "${pkgs.catppuccin-cursors.mochaMauve}/share/icons:$HOME/.icons:$HOME/.local/share/icons";
    # Older Intel graphics can render the hardware cursor as a white square.
    # Force Mutter to use the software cursor in the live session as well.
    MUTTER_DEBUG_DISABLE_HW_CURSORS = "1";
  };

  fonts.packages = with pkgs; [
    comfortaa
    noto-fonts
    noto-fonts-cjk-sans
    noto-fonts-color-emoji
    nerd-fonts.jetbrains-mono
  ];

  system.stateVersion = lib.mkDefault "25.11";
}
