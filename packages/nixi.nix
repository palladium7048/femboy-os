{ lib, stdenvNoCC, python3, wrapGAppsHook4, gtk4, libadwaita, gobject-introspection, makeWrapper, callPackage }:
let
  python = python3.withPackages (p: [ p.pygobject3 ]);
  artwork = callPackage ./artwork.nix { };
  source = lib.cleanSourceWith {
    src = ../apps/nixi;
    filter = path: type: !(builtins.elem (baseNameOf path) [ "__pycache__" ".pytest_cache" ]);
  };
in stdenvNoCC.mkDerivation {
  pname = "nixi";
  version = "0.3.0";
  src = source;
  nativeBuildInputs = [ wrapGAppsHook4 gobject-introspection makeWrapper ];
  buildInputs = [ gtk4 libadwaita ];
  dontBuild = true;
  installPhase = ''
    mkdir -p $out/lib $out/bin $out/share/applications
    cp -r . $out/lib/nixi-src
    mkdir -p $out/lib/python
    ln -s $out/lib/nixi-src/nixi $out/lib/python/nixi
    for entry in "nixi:nixi.cli" "femboy-agentd:nixi.server" "femboy-nixi:nixi.gui"; do
      name=''${entry%%:*}; module=''${entry#*:}
      makeWrapper ${python}/bin/python3 $out/bin/$name \
        --add-flags "-m $module" \
        --prefix PYTHONPATH : $out/lib/python \
        --set PYTHONDONTWRITEBYTECODE 1 \
        --set FBO_ARTWORK ${artwork}/share
    done
    cp ${./nixi.desktop} $out/share/applications/org.femboyos.Nixi.desktop
    install -Dm644 ${../assets/nixi/icon.png} $out/share/icons/hicolor/512x512/apps/org.femboyos.Nixi.png
  '';
  meta = {
    description = "Nixi — the Femboy OS assistant and tutor";
    mainProgram = "nixi";
    platforms = [ "x86_64-linux" ];
  };
}
