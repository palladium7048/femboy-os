"""Model back-ends. API providers return one assistant turn at a time; the CLI
providers (Claude Code, Codex) run their own agent loop under their own
sandboxes and return a final answer.

Neutral message format used throughout:
  {"role": "user", "content": str}
  {"role": "assistant", "content": str, "tool_calls": [{"id", "name", "args"}]}
  {"role": "tool", "tool_call_id": str, "name": str, "content": str}
"""
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import subprocess
import tempfile
import urllib.error
import urllib.request

from . import config
from .broker import redact


class ProviderError(Exception):
    pass


@dataclass
class Turn:
    text: str = ""
    tool_calls: list = field(default_factory=list)


def _post(url, headers, payload, timeout=180):
    if not url.startswith(("https://", "http://")):
        raise ProviderError("Provider URL must be http(s)")
    request = urllib.request.Request(url, json.dumps(payload).encode(),
                                     {"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        body = redact(error.read().decode("utf-8", errors="replace"))[:600]
        error.close()
        raise ProviderError(f"HTTP {error.code} from provider: {body}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ProviderError(f"Cannot reach provider: {error}") from None
    except json.JSONDecodeError:
        raise ProviderError("Provider returned something that is not JSON") from None


class OpenAICompat:
    """Any OpenAI Chat Completions endpoint: OpenAI itself or a proxy/gateway."""
    interactive_tools = True

    def __init__(self, settings):
        self.base = settings["base_url"].rstrip("/")
        self.model = settings["model"]
        self.env = settings["api_key_env"]
        if not self.model:
            raise ProviderError("Set providers.openai-compat.model in ~/.config/femboy-os/nixi.toml")

    def chat(self, system, messages, tools):
        key = config.read_secret(self.env, "openai-compat")
        wire = [{"role": "system", "content": system}]
        for m in messages:
            if m["role"] == "assistant" and m.get("tool_calls"):
                wire.append({"role": "assistant", "content": m.get("content") or None, "tool_calls": [
                    {"id": c["id"], "type": "function",
                     "function": {"name": c["name"], "arguments": json.dumps(c["args"])}} for c in m["tool_calls"]]})
            elif m["role"] == "tool":
                wire.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]})
            else:
                wire.append({"role": m["role"], "content": m["content"]})
        payload = {"model": self.model, "messages": wire}
        if tools:
            payload["tools"] = [{"type": "function", "function": t} for t in tools]
        data = _post(f"{self.base}/chat/completions", {"Authorization": f"Bearer {key}"}, payload)
        try:
            message = data["choices"][0]["message"]
        except (KeyError, IndexError, TypeError):
            raise ProviderError("Unexpected response shape from provider") from None
        calls = []
        for call in message.get("tool_calls") or []:
            try:
                args = json.loads(call["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            calls.append({"id": call["id"], "name": call["function"]["name"], "args": args})
        return Turn(message.get("content") or "", calls)


class Anthropic:
    interactive_tools = True

    def __init__(self, settings):
        self.base = settings["base_url"].rstrip("/")
        self.model = settings["model"]
        self.env = settings["api_key_env"]
        if not self.model:
            raise ProviderError("Set providers.anthropic.model in ~/.config/femboy-os/nixi.toml")

    def chat(self, system, messages, tools):
        key = config.read_secret(self.env, "anthropic")
        wire = []
        for m in messages:
            if m["role"] == "assistant":
                blocks = [{"type": "text", "text": m["content"]}] if m.get("content") else []
                blocks += [{"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["args"]}
                           for c in m.get("tool_calls", [])]
                wire.append({"role": "assistant", "content": blocks or [{"type": "text", "text": "…"}]})
            elif m["role"] == "tool":
                block = {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
                if wire and wire[-1]["role"] == "user" and isinstance(wire[-1]["content"], list):
                    wire[-1]["content"].append(block)
                else:
                    wire.append({"role": "user", "content": [block]})
            else:
                wire.append({"role": "user", "content": m["content"]})
        payload = {"model": self.model, "max_tokens": 4096, "system": system, "messages": wire}
        if tools:
            payload["tools"] = [{"name": t["name"], "description": t["description"],
                                 "input_schema": t["parameters"]} for t in tools]
        data = _post(f"{self.base}/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01"}, payload)
        text, calls = [], []
        for block in data.get("content", []):
            if block.get("type") == "text":
                text.append(block["text"])
            elif block.get("type") == "tool_use":
                calls.append({"id": block["id"], "name": block["name"], "args": block.get("input", {})})
        return Turn("".join(text), calls)


class _Cli:
    interactive_tools = False
    default_command = ""

    def __init__(self, settings, mode):
        self.command = settings.get("command") or self.default_command
        self.model = settings.get("model", "")
        self.mode = mode

    def _run(self, argv, timeout=900):
        env = {k: v for k, v in os.environ.items() if not k.startswith("NIXI_")}
        try:
            done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=env,
                                  cwd=Path.home(), stdin=subprocess.DEVNULL)
        except FileNotFoundError:
            raise ProviderError(f"`{self.command}` is not installed or not in PATH") from None
        except subprocess.TimeoutExpired:
            raise ProviderError(f"`{self.command}` timed out") from None
        return done


class ClaudeCode(_Cli):
    default_command = "claude"

    def ask(self, system, prompt):
        # Non-interactive Claude Code denies tools that need approval, so in
        # "ask" mode it stays read-only; "auto" lets it edit files.
        argv = [self.command, "-p", prompt, "--append-system-prompt", system,
                "--permission-mode", "acceptEdits" if self.mode == "auto" else "default"]
        if self.model:
            argv += ["--model", self.model]
        done = self._run(argv)
        if done.returncode != 0:
            raise ProviderError(redact((done.stderr or done.stdout).strip()[-600:]) or "Claude Code failed")
        return done.stdout.strip()


class Codex(_Cli):
    default_command = "codex"

    def ask(self, system, prompt):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch) / "answer.txt"
            argv = [self.command, "exec", "--skip-git-repo-check", "--sandbox",
                    "workspace-write" if self.mode == "auto" else "read-only",
                    "-C", str(Path.home()), "-o", str(out)]
            if self.model:
                argv += ["-m", self.model]
            argv.append(f"{system}\n\n---\n\n{prompt}")
            done = self._run(argv)
            if done.returncode != 0:
                raise ProviderError(redact((done.stderr or done.stdout).strip()[-600:]) or "Codex failed")
            return out.read_text().strip() if out.exists() else done.stdout.strip()


def make(cfg):
    name = cfg["assistant"]["provider"]
    settings = cfg["providers"][name]
    if name == "openai-compat":
        return OpenAICompat(settings)
    if name == "anthropic":
        return Anthropic(settings)
    if name == "claude-code":
        return ClaudeCode(settings, cfg["assistant"]["mode"])
    if name == "codex":
        return Codex(settings, cfg["assistant"]["mode"])
    raise ProviderError(f"Unknown provider {name}")
