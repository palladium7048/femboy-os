import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "installer"))
from femboy_install import prepare_target, nix_string, target_flake, selections_to_bundles, bundle_module
from patch_upstream import patch as patch_upstream


class InstallerTests(unittest.TestCase):
    def test_flat_package_selection_becomes_bundles_and_repositories(self):
        bundles, repositories = selections_to_bundles("repo-nixpkgs,repo-cuda,steam,vlc,bundle-design")
        self.assertEqual(repositories, ["nixpkgs", "cuda"])
        self.assertEqual(bundles["gaming"], ["steam"])
        self.assertEqual(bundles["media"], ["vlc"])
        self.assertEqual(bundles["design"], ["all"])

    def test_flat_package_selection_rejects_unknown_ids(self):
        with self.assertRaises(ValueError):
            selections_to_bundles("repo-nixpkgs,not-a-package")

    def test_nvidia_module_does_not_duplicate_allow_unfree(self):
        module = bundle_module({"gaming": ["steam"]}, ["nixpkgs"])
        nvidia_module = module[:-2] + "\n  services.xserver.videoDrivers = [ \"nvidia\" ];\n})"
        self.assertEqual(nvidia_module.count("nixpkgs.config.allowUnfree"), 1)

    def test_nix_string_blocks_interpolation_and_quotes(self):
        value = nix_string('Name "quoted" ${builtins.abort "oops"}\n\\')
        self.assertIn('\\${', value)
        self.assertIn('\\"', value)
        self.assertNotIn('\n', value)

    def test_root_is_never_an_install_target(self):
        with self.assertRaises(ValueError):
            prepare_target("/", "gnome", "./hardware-configuration.nix", lock=False)

    def test_invalid_profile_is_rejected_before_writes(self):
        with self.assertRaises(ValueError):
            prepare_target("/tmp", "../../evil", "", lock=False)

    def test_unmounted_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                prepare_target(root, "gnome", "", lock=False)

    def test_nearly_full_boot_partition_is_rejected_before_copy(self):
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "target"
            config = target / "etc/nixos"
            config.mkdir(parents=True)
            (config / "hardware-configuration.nix").write_text("{}")
            (target / "boot").mkdir()
            source = Path(root) / "source"
            source.mkdir()
            (source / "test.nix").write_text("{}")
            stat = type("Stat", (), {"f_bavail": 1, "f_frsize": 4096})()
            with patch("femboy_install.os.path.ismount", return_value=True), \
                 patch("femboy_install.os.statvfs", return_value=stat), \
                 self.assertRaisesRegex(ValueError, "EFI /boot"):
                prepare_target(target, "gnome", "imports = [ ./hardware-configuration.nix ];",
                               source=source, nixpkgs=source, lock=False)
            self.assertFalse((config / "femboy-os").exists())

    def test_each_desktop_is_imported_and_source_is_editable(self):
        for profile in ("gnome", "cosmic", "caelestia"):
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as root:
                target = Path(root) / "target"
                config = target / "etc/nixos"
                config.mkdir(parents=True)
                (config / "hardware-configuration.nix").write_text("{}")
                source = Path(root) / "source"
                source.mkdir()
                (source / "test.nix").write_text("{}")
                (source / "test.nix").chmod(0o444)
                with patch("femboy_install.os.path.ismount", return_value=True):
                    result = prepare_target(target, profile, "imports = [ ./hardware-configuration.nix ];",
                                            source=source, nixpkgs=source, lock=False)
                    self.assertIn(f"./femboy-os/profiles/{profile}.nix", result)
                    for desktop in ("gnome", "cosmic", "caelestia", "plasma6"):
                        self.assertIn(f"./femboy-os/profiles/{desktop}.nix", result)
                    self.assertIn("./femboy-os/modules/default.nix", result)
                    self.assertIn(f'femboy.desktop.enabled = [ "{profile}" ]',
                                  (config / "femboy-desktops.nix").read_text())
                    self.assertTrue((config / "femboy-os/test.nix").stat().st_mode & 0o200)
                    self.assertIn("nixosConfigurations.femboy", (config / "flake.nix").read_text())
                    with self.assertRaises(FileExistsError):
                        prepare_target(target, profile, "imports = [ ./hardware-configuration.nix ];",
                                       source=source, nixpkgs=source, lock=False)

    def test_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "target"
            (root / "etc").mkdir(parents=True)
            outside = Path(directory) / "outside"
            outside.mkdir()
            (outside / "hardware-configuration.nix").write_text("{}")
            (root / "etc/nixos").symlink_to(outside)
            with patch("femboy_install.os.path.ismount", return_value=True), self.assertRaises(ValueError):
                prepare_target(root, "gnome", "./hardware-configuration.nix", lock=False)

    def test_upstream_change_does_not_silently_drop_integration(self):
        with self.assertRaises(ValueError):
            patch_upstream("upstream changed")

    def test_target_tracks_updates_but_keeps_registry(self):
        text = target_flake()
        self.assertIn("github:NixOS/nixpkgs/nixos-unstable", text)
        self.assertIn("nix.registry.nixpkgs.flake = nixpkgs", text)


if __name__ == "__main__":
    unittest.main()
