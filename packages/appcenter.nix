{ stdenvNoCC, python3, wrapGAppsHook4, gtk4, libadwaita, gobject-introspection, makeWrapper }:
let python = python3.withPackages (p: [ p.pygobject3 ]); in
stdenvNoCC.mkDerivation {
  pname = "femboy-app-center";
  version = "0.3.0";
  src = ../apps/appcenter;
  nativeBuildInputs = [ wrapGAppsHook4 gobject-introspection makeWrapper ];
  buildInputs = [ gtk4 libadwaita ];
  dontBuild = true;
  installPhase = ''
    mkdir -p $out/bin $out/share/femboy-os/appcenter $out/share/applications
    cp -r . $out/share/femboy-os/appcenter
    makeWrapper ${python}/bin/python3 $out/bin/femboy-app-center \
      --add-flags $out/share/femboy-os/appcenter/main.py
    cp org.femboyos.AppCenter.desktop $out/share/applications/
  '';
}
