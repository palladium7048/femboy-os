{ stdenvNoCC, python3, wrapGAppsHook4, gtk4, libadwaita, gobject-introspection, makeWrapper, callPackage }:
let python = python3.withPackages (p: [ p.pygobject3 ]);
    artwork = callPackage ./artwork.nix { };
in stdenvNoCC.mkDerivation {
  pname = "femboy-welcome";
  version = "0.3.0";
  src = ../apps/welcome;
  nativeBuildInputs = [ wrapGAppsHook4 gobject-introspection makeWrapper ];
  buildInputs = [ gtk4 libadwaita ];
  dontBuild = true;
  installPhase = ''
    mkdir -p $out/bin $out/share/femboy-os $out/share/applications
    cp -r . $out/share/femboy-os/welcome
    makeWrapper ${python}/bin/python3 $out/bin/femboy-welcome \
      --add-flags $out/share/femboy-os/welcome/main.py \
      --set FBO_ARTWORK ${artwork}/share
    cp org.femboyos.Welcome.desktop $out/share/applications/
  '';
}
