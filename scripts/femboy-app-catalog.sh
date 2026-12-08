#!/usr/bin/env bash
set -eu

cat <<'EOF'
Femboy OS · Nix-first application catalog

Install from Nixpkgs first; pass a Flatpak ID only when Nixpkgs has no package:

  femboy-app-install vlc org.videolan.VLC
  femboy-app-install blender org.blender.Blender
  femboy-app-install some-new-app org.example.SomeNewApp

Curated packages:
  localsend  kitty  vlc  shotcut  obs-studio  mpv  steam  lutris
  vscode  neovim  rustup  python3  gimp  inkscape  krita  blender
  ollama  jupyter  vesktop  prismlauncher
EOF
