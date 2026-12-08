{ lib, calamares, calamares-nixos-extensions, python3, symlinkJoin, makeWrapper }:
let
  source = lib.cleanSourceWith {
    src = ../.;
    filter = path: type:
      !(lib.hasPrefix "result" (baseNameOf path)) &&
      !(builtins.elem (baseNameOf path) [ ".git" "__pycache__" "build" "tests" "docs" ".pytest_cache" "nixi-source" ]);
  };
  extensions = calamares-nixos-extensions.overrideAttrs (old: {
    pname = "femboy-calamares-extensions";
    nativeBuildInputs = (old.nativeBuildInputs or []) ++ [ python3 ];
    postPatch = ''
      cp ${../installer/patch_upstream.py} patch_upstream.py
      python3 patch_upstream.py modules/nixos/main.py
      cp ${../installer/femboy_install.py} modules/nixos/femboy_install.py
      substituteInPlace modules/nixos/femboy_install.py --replace-fail @FEMBOY_SOURCE@ ${source}
      cp ${../installer/settings.conf} config/settings.conf
      cp ${../installer/modules}/*.conf config/modules/
      cp -r ${../installer/modules/femboycheck} modules/femboycheck
      mkdir -p branding/femboy
      cp ${../installer/branding}/* branding/femboy/
      cp ${../assets/brand/femboy-os.svg} branding/femboy/logo.svg
      cp ${../assets/wallpapers}/*.png branding/femboy/
      cp ${../assets/nixi/poses/pose-01.png} branding/femboy/pose-01.png
      # Retain upstream's license-selection page and its runtime API.
      cp branding/nixos/notesqml@unfree.qml branding/femboy/
      # Calamares can instantiate a QML page before it has a parent.  The
      # upstream page dereferences parent during construction, producing
      # warnings and an occasionally collapsed unfree-software step.
      substituteInPlace branding/femboy/notesqml@unfree.qml \
        --replace-fail 'width: parent.width' 'width: parent ? parent.width : 900' \
        --replace-fail 'height: parent.height' 'height: parent ? parent.height : 500'
    '';
  });
in symlinkJoin {
  name = "femboy-installer-0.3.0";
  paths = [ calamares extensions ];
  nativeBuildInputs = [ makeWrapper ];
  postBuild = ''
    rm $out/bin/calamares
    # polkit only lets pkexec keep DISPLAY for programs named by an action, and
    # upstream's action names the unwrapped binary, not this wrapper.
    mkdir -p $out/share/polkit-1/actions
    cat > $out/share/polkit-1/actions/org.femboyos.installer.policy <<EOF
    <?xml version="1.0" encoding="UTF-8"?>
    <!DOCTYPE policyconfig PUBLIC "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN" "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
    <policyconfig>
      <action id="org.femboyos.installer">
        <description>Run the Femboy OS installer</description>
        <message>Authentication is required to run the Femboy OS installer</message>
        <icon_name>femboy-os</icon_name>
        <defaults><allow_any>no</allow_any><allow_inactive>no</allow_inactive><allow_active>auth_admin</allow_active></defaults>
        <annotate key="org.freedesktop.policykit.exec.path">$out/bin/calamares</annotate>
        <annotate key="org.freedesktop.policykit.exec.allow_gui">true</annotate>
      </action>
    </policyconfig>
    EOF
    makeWrapper ${calamares}/bin/calamares $out/bin/calamares \
      --set QT_QUICK_BACKEND software \
      --set QT_STYLE_OVERRIDE Fusion \
      --prefix XDG_DATA_DIRS : ${extensions}/share \
      --prefix XDG_CONFIG_DIRS : ${extensions}/etc \
      --add-flags --xdg-config
  '';
  passthru = { inherit extensions; };
}
