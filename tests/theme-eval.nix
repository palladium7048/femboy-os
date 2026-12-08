{ flake, profile }:
let
  c = (flake.nixosConfigurations.femboy-caelestia.extendModules { modules = [ { femboy.theme.profile = profile; } ]; }).config;
  dconf = (builtins.head (builtins.filter (d: d ? settings && d.settings ? "org/gnome/desktop/interface" && d.settings."org/gnome/desktop/interface" ? accent-color) c.programs.dconf.profiles.user.databases)).settings."org/gnome/desktop/interface";
  hypr = builtins.readFile c.environment.etc."xdg/hypr/hyprland.conf".source;
  border = builtins.head (builtins.match ".*col.active_border = rgba\\(([0-9a-f]+)\\).*" hypr);
  theme = builtins.fromJSON (builtins.readFile c.environment.etc."femboy-os/theme.json".source);
in "${c.environment.variables.FBO_THEME} scheme=${dconf.color-scheme} accent=${dconf.accent-color} border=${border} json=${theme.selected.primary}"
