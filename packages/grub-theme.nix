{ runCommand }:
runCommand "femboy-os-grub-theme" { } ''
  mkdir -p $out
  cp ${../assets/wallpapers/nixi-terminal-night.png} $out/nixi-terminal-night.png
  cat > $out/theme.txt <<'EOF'
  title-text: "Femboy OS"
  desktop-image: "nixi-terminal-night.png"
  desktop-color: "#151019"
  terminal-font: ""
  terminal-box: ""
  + boot_menu {
    left = 18%
    top = 31%
    width = 64%
    height = 42%
    item_font = "DejaVu Sans 18"
    item_color = "#E8DDF0"
    selected_item_color = "#FFFFFF"
    item_height = 54
    item_padding = 16
    icon_width = 0
    icon_height = 0
    item_icon_space = 0
  }
  + label {
    text = "✦  NIXI BOOT MENU"
    color = "#E2B8FF"
    font = "DejaVu Sans Bold 14"
    left = 18%
    top = 23%
  }
  + label {
    text = "Femboy OS  ·  тёмная lavender-система"
    color = "#CDBBD7"
    font = "DejaVu Sans 11"
    left = 18%
    top = 76%
  }
  + label {
    text = "↑ ↓ выбрать   Enter загрузить   E изменить   C консоль"
    color = "#9E8DA8"
    font = "DejaVu Sans 10"
    left = 18%
    top = 80%
  }
  EOF
''
