"""Configuration and paths. Secrets never live in the Nix store or in logs."""
import os
from pathlib import Path
import stat
import tomllib

PROVIDERS = ("openai-compat", "anthropic", "claude-code", "codex")
MODES = ("ask", "auto")

DEFAULTS = {
    "assistant": {"provider": "openai-compat", "mode": "ask", "language": "auto"},
    "providers": {
        "openai-compat": {
            "base_url": "https://api.openai.com/v1",
            "model": "",
            "api_key_env": "NIXI_API_KEY",
        },
        "anthropic": {
            "base_url": "https://api.anthropic.com",
            "model": "",
            "api_key_env": "NIXI_ANTHROPIC_KEY",
        },
        "claude-code": {"command": "claude", "model": ""},
        "codex": {"command": "codex", "model": ""},
    },
    "images": {
        "base_url": "https://api.openai.com/v1",
        "model": "",
        "api_key_env": "NIXI_IMAGE_KEY",
        "size": "1024x1024",
    },
}


def _home():
    return Path(os.environ.get("HOME", str(Path.home())))


def config_dir():
    return Path(os.environ.get("XDG_CONFIG_HOME", _home() / ".config")) / "femboy-os"


def state_dir():
    return Path(os.environ.get("XDG_STATE_HOME", _home() / ".local/state")) / "femboy-os" / "nixi"


def runtime_dir():
    base = os.environ.get("XDG_RUNTIME_DIR")
    return Path(base) if base else Path("/tmp") / f"nixi-{os.getuid()}"


def socket_path():
    return runtime_dir() / "nixi.sock"


def config_path():
    return config_dir() / "nixi.toml"


def key_file(name):
    return config_dir() / f"{name}.key"


def _merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load(path=None):
    path = Path(path) if path else config_path()
    data = {}
    if path.is_file():
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    cfg = _merge(DEFAULTS, data)
    if cfg["assistant"]["provider"] not in PROVIDERS:
        raise ValueError(f"Unknown provider: {cfg['assistant']['provider']}")
    if cfg["assistant"]["mode"] not in MODES:
        raise ValueError(f"Unknown mode: {cfg['assistant']['mode']}")
    return cfg


class SecretError(Exception):
    pass


def read_secret(env_name, file_name):
    """Environment first, then a private 0600 key file. Never echoed anywhere."""
    value = os.environ.get(env_name)
    if value:
        return value.strip()
    path = key_file(file_name)
    if path.is_file():
        mode = path.stat().st_mode
        if mode & (stat.S_IRWXG | stat.S_IRWXO):
            raise SecretError(f"{path} must be private: run chmod 600 {path}")
        return path.read_text().strip()
    raise SecretError(f"No API key: set {env_name} or write it to {path} (mode 600)")


def store_secret(file_name, value):
    path = key_file(file_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(value.strip() + "\n")
    os.chmod(path, 0o600)
    return path


def write_config(cfg, path=None):
    """Write only non-default, non-secret settings in a small TOML file."""
    path = Path(path) if path else config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []

    def emit(table, values):
        lines.append(f"[{table}]")
        for key, value in values.items():
            if isinstance(value, bool):
                lines.append(f"{key} = {'true' if value else 'false'}")
            elif isinstance(value, (int, float)):
                lines.append(f"{key} = {value}")
            else:
                escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
                lines.append(f'{key} = "{escaped}"')
        lines.append("")

    emit("assistant", cfg["assistant"])
    for name, values in cfg["providers"].items():
        emit(f"providers.{name}", values)
    emit("images", cfg["images"])
    path.write_text("\n".join(lines))
    os.chmod(path, 0o600)
    return path
