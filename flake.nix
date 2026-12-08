{
  description = "Femboy OS — pastel Material 3-inspired NixOS desktop profiles";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      commonModules = [ ./modules/default.nix ];
      hostModules = commonModules ++ [
        ./hosts/femboy/hardware-configuration.nix
      ];
      isoModules = commonModules ++ [
        (nixpkgs.outPath + "/nixos/modules/installer/cd-dvd/installation-cd-graphical-base.nix")
        ./profiles/iso.nix
      ];
    in {
      packages.${system} = {
        default = self.nixosConfigurations.femboy-iso.config.system.build.isoImage;
        iso = self.nixosConfigurations.femboy-iso.config.system.build.isoImage;
        artwork = pkgs.callPackage ./packages/artwork.nix { };
        nekobox = pkgs.callPackage ./packages/nekobox.nix { };
        welcome = pkgs.callPackage ./packages/welcome.nix { };
        appcenter = pkgs.callPackage ./packages/appcenter.nix { };
        nixi = pkgs.callPackage ./packages/nixi.nix { };
        installer = pkgs.callPackage ./packages/installer.nix { };
        zen-browser = pkgs.callPackage ./packages/zen-browser.nix { };
        grub-theme = pkgs.callPackage ./packages/grub-theme.nix { };
        plymouth-theme = pkgs.callPackage ./packages/plymouth-theme.nix { };
      };
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [ python3 nixfmt shellcheck qemu xorriso ];
      };
      nixosConfigurations = {
        femboy-gnome = nixpkgs.lib.nixosSystem {
          inherit system;
          modules = hostModules ++ [ { femboy.desktop.enabled = [ "gnome" ]; } ./profiles/gnome.nix ];
        };

        femboy-cosmic = nixpkgs.lib.nixosSystem {
          inherit system;
          modules = hostModules ++ [ { femboy.desktop.enabled = [ "cosmic" ]; } ./profiles/cosmic.nix ];
        };

        femboy-caelestia = nixpkgs.lib.nixosSystem {
          inherit system;
          modules = hostModules ++ [ { femboy.desktop.enabled = [ "caelestia" ]; } ./profiles/caelestia.nix ];
        };

        femboy-plasma = nixpkgs.lib.nixosSystem {
          inherit system;
          modules = hostModules ++ [ { femboy.desktop.enabled = [ "plasma6" ]; } ./profiles/plasma6.nix ];
        };

        femboy-iso = nixpkgs.lib.nixosSystem {
          inherit system;
          specialArgs = { inherit nixpkgs; };
          modules = isoModules;
        };
      };
    };
}
