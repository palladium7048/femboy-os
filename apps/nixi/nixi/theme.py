"""Colour profile shared with the rest of Femboy OS (/etc/femboy-os/theme.json)."""
import json
import os
from pathlib import Path
import re

DEFAULT_PRIMARY = "#D3B7F0"
HEX = re.compile(r"#[0-9a-fA-F]{6}")


def theme_path():
    return Path(os.environ.get("FBO_THEME_FILE", "/etc/femboy-os/theme.json"))


def load(path=None):
    """Return {"name", "primary", "dark"}; any problem falls back to lavender."""
    fallback = {"name": "lavender", "primary": DEFAULT_PRIMARY, "dark": True}
    try:
        data = json.loads(Path(path or theme_path()).read_text())
        selected = data["selected"]
        primary = selected["primary"]
        if not isinstance(primary, str) or not HEX.fullmatch(primary):
            return fallback
        return {"name": str(data.get("active", "dark-lavender")), "primary": primary, "dark": bool(selected.get("dark", True))}
    except (OSError, ValueError, KeyError, TypeError):
        return fallback


def foreground(primary):
    """Readable text colour on top of the accent."""
    r, g, b = (int(primary[i:i + 2], 16) / 255 for i in (1, 3, 5))
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#1d1a20" if luminance > 0.55 else "#ffffff"


def css(theme=None):
    theme = theme or load()
    primary = theme["primary"].lower()
    return (f"@define-color accent_color {primary};\n@define-color accent_bg_color {primary};\n"
            f"@define-color accent_fg_color {foreground(primary)};\n")
