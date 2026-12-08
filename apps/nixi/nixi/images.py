"""Image generation through any OpenAI-compatible /images/generations endpoint."""
import base64
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request

from . import config
from .providers import ProviderError, _post

MAX_IMAGE_BYTES = 40 * 1024 * 1024


def pictures_dir():
    return Path(os.environ.get("HOME", str(Path.home()))) / "Pictures" / "Nixi"


def make_generator(cfg, destination=None):
    settings = cfg["images"]

    def generate(prompt, size=None):
        if not settings["model"]:
            raise ProviderError("Set images.model in ~/.config/femboy-os/nixi.toml")
        key = config.read_secret(settings["api_key_env"], "images")
        payload = {"model": settings["model"], "prompt": prompt, "n": 1,
                   "size": size or settings["size"]}
        data = _post(settings["base_url"].rstrip("/") + "/images/generations",
                     {"Authorization": f"Bearer {key}"}, payload, timeout=300)
        try:
            item = data["data"][0]
        except (KeyError, IndexError, TypeError):
            raise ProviderError("Unexpected response from the image service") from None
        if item.get("b64_json"):
            blob = base64.b64decode(item["b64_json"])
        elif item.get("url", "").startswith("https://"):
            try:
                with urllib.request.urlopen(item["url"], timeout=120) as response:
                    blob = response.read(MAX_IMAGE_BYTES + 1)
            except (urllib.error.URLError, OSError) as error:
                raise ProviderError(f"Cannot download the image: {error}") from None
        else:
            raise ProviderError("The image service returned neither data nor an https URL")
        if len(blob) > MAX_IMAGE_BYTES:
            raise ProviderError("Image is unreasonably large; refusing to save it")
        folder = Path(destination) if destination else pictures_dir()
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"nixi-{time.strftime('%Y%m%d-%H%M%S')}.png"
        path.write_bytes(blob)
        return str(path)

    return generate
