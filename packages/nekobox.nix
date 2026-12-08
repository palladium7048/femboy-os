{ lib, stdenv, fetchurl, dpkg, autoPatchelfHook, libsForQt5, makeWrapper }:
stdenv.mkDerivation {
  pname = "nekobox";
  version = "4.0.1";
  src = fetchurl {
    url = "https://github.com/MatsuriDayo/nekoray/releases/download/4.0.1/nekoray-4.0.1-2024-12-12-debian-x64.deb";
    hash = "sha256-zcGXVzcsj7aax49uv7GUQtd32hXGTCYlH/Z8mWON3r4=";
  };
  nativeBuildInputs = [ dpkg autoPatchelfHook libsForQt5.wrapQtAppsHook makeWrapper ];
  buildInputs = [ libsForQt5.qtbase libsForQt5.qtsvg libsForQt5.qtx11extras stdenv.cc.cc.lib ];
  unpackPhase = "dpkg-deb -x $src .";
  dontBuild = true;
  dontWrapQtApps = true;
  installPhase = ''
    mkdir -p $out/lib/nekobox $out/bin $out/share/applications $out/share/icons/hicolor/256x256/apps
    cp -r opt/nekoray/* $out/lib/nekobox/
    chmod +x $out/lib/nekobox/nekobox $out/lib/nekobox/nekobox_core
    cp opt/nekoray/nekobox.png $out/share/icons/hicolor/256x256/apps/nekobox.png
    makeQtWrapper $out/lib/nekobox/nekobox $out/bin/nekobox \
      --add-flags '-appdata'
    cat > $out/share/applications/nekobox.desktop <<EOF
    [Desktop Entry]
    Type=Application
    Name=NekoBox
    Comment=Proxy profile manager (original 4.0.1)
    Exec=nekobox
    Icon=nekobox
    Categories=Network;
    Terminal=false
    EOF
  '';
  meta = {
    description = "Original NekoBox for PC (archived upstream)";
    homepage = "https://github.com/MatsuriDayo/nekoray";
    license = lib.licenses.gpl3Plus;
    platforms = [ "x86_64-linux" ];
    mainProgram = "nekobox";
    sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
  };
}
