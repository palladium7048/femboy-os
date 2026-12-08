{ runCommand, lib }:
runCommand "femboy-os-artwork-0.3.0" { } ''
  mkdir -p $out/share/{backgrounds/femboy-os,gnome-background-properties,icons/hicolor/scalable/apps,femboy-os}
  cp ${../assets/wallpapers}/*.png $out/share/backgrounds/femboy-os/
  cp ${../assets/brand/femboy-os.svg} $out/share/icons/hicolor/scalable/apps/femboy-os.svg
  cp -r ${../assets/nixi} $out/share/femboy-os/nixi
  cat > $out/share/gnome-background-properties/femboy-os.xml <<EOF
  <?xml version="1.0" encoding="UTF-8"?>
  <!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">
  <wallpapers>
  ${lib.concatMapStrings (name: ''
    <wallpaper deleted="false"><name>Femboy OS · ${name}</name>
    <filename>$out/share/backgrounds/femboy-os/${name}.png</filename>
    <options>zoom</options><shade_type>solid</shade_type><pcolor>#F4ECF8</pcolor><scolor>#8064A8</scolor>
    </wallpaper>
  '') [ "lavender-dawn" "velvet-moon" "nixi-starlight" "alpine-dusk" "nixi-moonlight" "nixi-night-study" "nixi-terminal-night" "nixi-rose-evening" "nixi-sky-window" "nixi-mint-garden" "nixi-peach-sunset" "nixi-berry-night" ]}
  </wallpapers>
  EOF
''
