{ lib
, stdenv
, fetchurl
, autoPatchelfHook
, makeWrapper
, alsa-lib
, atk
, cairo
, cups
, dbus
, expat
, fontconfig
, freetype
, gdk-pixbuf
, glib
, gtk3
, libdrm
, libnotify
, libpulseaudio
, libX11
, libxcb
, libXcomposite
, libXdamage
, libXext
, libXfixes
, libXi
, libXrandr
, libXtst
, libxkbcommon
, libxcursor
, libxscrnsaver
, libxrender
, mesa
, nspr
, nss
, pango
, pciutils
, pipewire
, udev
, wayland
, xorg
, zlib
}:
stdenv.mkDerivation {
  pname = "zen-browser";
  version = "1.25.1b";

  src = fetchurl {
    url = "https://github.com/zen-browser/desktop/releases/download/1.25.1b/zen.linux-x86_64.tar.xz";
    hash = "sha256-NmzFRPa0sEGBXn9HUu3CtJHmqLCpQ9K8sE/nzZRa/yk=";
  };

  sourceRoot = "zen";
  nativeBuildInputs = [ autoPatchelfHook makeWrapper ];
  buildInputs = [
    alsa-lib atk cairo cups dbus expat fontconfig freetype gdk-pixbuf glib gtk3
    libdrm libnotify libpulseaudio libX11 libxcb libXcomposite libXdamage libXext
    libXfixes libXi libXrandr libXtst libxkbcommon mesa nspr nss pango pciutils
    pipewire udev wayland libxcursor libxscrnsaver libxrender zlib
  ];
  dontStrip = true;

  installPhase = ''
    runHook preInstall
    mkdir -p $out/lib/zen-browser $out/bin $out/share/applications \
      $out/share/icons/hicolor/128x128/apps
    cp -R . $out/lib/zen-browser/
    mkdir -p $out/lib/zen-browser/distribution
    cat > $out/lib/zen-browser/distribution/policies.json <<'EOF'
    {
      "policies": {
        "Preferences": {
          "font.name.sans-serif.x-western": { "Value": "Comfortaa", "Status": "default" },
          "font.name.serif.x-western": { "Value": "Comfortaa", "Status": "default" },
          "font.name.monospace.x-western": { "Value": "Comfortaa", "Status": "default" },
          "font.name.sans-serif.ru": { "Value": "Comfortaa", "Status": "default" },
          "font.name.serif.ru": { "Value": "Comfortaa", "Status": "default" },
          "font.name.monospace.ru": { "Value": "Comfortaa", "Status": "default" }
        }
      }
    }
    EOF
    makeWrapper $out/lib/zen-browser/zen $out/bin/zen-browser \
      --set MOZ_ENABLE_WAYLAND 1 \
      --set MOZ_USE_XINPUT2 1
    install -Dm644 $out/lib/zen-browser/browser/chrome/icons/default/default128.png \
      $out/share/icons/hicolor/128x128/apps/zen-browser.png
    cat > $out/share/applications/zen-browser.desktop <<EOF
    [Desktop Entry]
    Name=Zen Browser
    Comment=Calm, pastel web browsing for Femboy OS
    Exec=zen-browser %u
    Icon=zen-browser
    Terminal=false
    Type=Application
    Categories=Network;WebBrowser;
    MimeType=text/html;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;
    StartupWMClass=zen
    EOF
    runHook postInstall
  '';

  meta = {
    description = "Beautiful, privacy-focused Firefox-based browser";
    homepage = "https://zen-browser.app/";
    license = lib.licenses.mpl20;
    mainProgram = "zen-browser";
    platforms = [ "x86_64-linux" ];
  };
}
