{ runCommand }:
runCommand "femboy-plymouth-theme" { } ''
  mkdir -p $out/share/plymouth/themes/femboy
  cp ${../assets/wallpapers/nixi-terminal-night.png} $out/share/plymouth/themes/femboy/background.png
  cp ${../assets/nixi/icon.png} $out/share/plymouth/themes/femboy/nixi.png
  cat > $out/share/plymouth/themes/femboy/femboy.plymouth <<'EOF'
  [Plymouth Theme]
  Name=Femboy OS · Nixi
  Description=Femboy OS mascot boot splash
  ModuleName=script

  [script]
  ImageDir=/share/plymouth/themes/femboy
  ScriptFile=/share/plymouth/themes/femboy/femboy.script
  EOF
  cat > $out/share/plymouth/themes/femboy/femboy.script <<'EOF'
  background = Image("background.png");
  mascot = Image("nixi.png");
  fun refresh_callback() {
    background.SetX(0);
    background.SetY(0);
    mascot.SetX(Window.GetX() + (Window.GetWidth() - mascot.GetWidth()) / 2);
    mascot.SetY(Window.GetY() + (Window.GetHeight() - mascot.GetHeight()) / 2);
  }
  Plymouth.SetRefreshFunction(refresh_callback);
  refresh_callback();
  EOF
''
