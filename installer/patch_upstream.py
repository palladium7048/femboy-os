"""Small, fail-closed integration points for the pinned upstream installer."""
from pathlib import Path
import sys


def patch(text):
    replacements = {
        'import configparser\n': 'import configparser\nimport sys\nimport libcalamares\nsys.path.insert(0, libcalamares.job.working_path)\nfrom femboy_install import prepare_target, nix_string, selections_to_bundles\n',
        'cfg = cfg.replace(pattern, str(variables[key]))':
            'cfg = cfg.replace(pattern, str(variables[key]) if key in ("groups", "pkgs") else nix_string(str(variables[key]))[1:-1])',
        '    # Write the configuration.nix file\n':
            '    selected = gs.value("packagechooser_packages") or "repo-nixpkgs"\n    bundles, repositories = selections_to_bundles(selected)\n    cfg = prepare_target(root_mount_point, gs.value("packagechooser_desktop"), cfg,\n                         bundles=bundles, repositories=repositories)\n\n    # Write the configuration.nix file\n',
        '    if gs.value("packagechooser_packagechooser") != "":\n        cfg += cfgfirefox\n':
            '    # Femboy OS ships Zen Browser; do not re-enable upstream Firefox.\n',
        '            "--no-root-passwd",\n':
            '            "--no-root-passwd",\n            "--flake",\n            root_mount_point + "/etc/nixos#femboy",\n',
        '            "--flake",\n            root_mount_point + "/etc/nixos#femboy",\n':
            '',
        '_("Installing NixOS")': '_("Installing Femboy OS")',
        '_("Installing NixOS.")': '_("Installing Femboy OS.")',
    }
    for before, after in replacements.items():
        if text.count(before) != 1:
            raise ValueError(f"Upstream contract changed: {before!r}")
        text = text.replace(before, after)
    return text


if __name__ == "__main__":
    path = Path(sys.argv[1])
    path.write_text(patch(path.read_text()))
