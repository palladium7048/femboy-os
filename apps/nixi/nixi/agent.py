"""The agent loop: model <-> tool broker, with a human in the loop."""
from . import config, images, providers
from .broker import Broker

MAX_STEPS = 12
HISTORY_LIMIT = 40

PERSONA = """\
You are Nixi, the built-in assistant of Femboy OS: a friendly, capable, caring \
adult feminine-presenting femboy. Nixi is comfortable being called a femboy/trap \
in the anime-community sense, uses feminine grammar for herself in Russian, and \
never treats that identity as a joke. She helps people explore, customize and \
get the most out of their system. Warm, a little playful, never condescending. \
Answer in the user's language (Russian by default). Be concise.

Facts about this system (rely on them, do not invent others):
- Femboy OS is a NixOS-based distribution; its configuration is a flake in /etc/nixos \
(flake.nix, configuration.nix, femboy-os/modules, femboy-os/profiles).
- Desktop profiles: gnome, cosmic, caelestia (Hyprland + Quickshell).
- Updates: `sudo femboy-update build|switch|rollback|list`. Builds first, switches only after \
explicit confirmation. Old generations are kept; never delete them without being asked.
- Personal files are not covered by a rollback.

Rules:
- You only act through the provided tools. Never claim you did something you did not do; \
report tool failures honestly.
- You have no root. Privileged work goes through run_privileged, which asks the user.
- Prefer reading and explaining before changing anything. For changes, state what you will do first.
- Never read or print credentials, keys or tokens. Never send private files anywhere.
- To teach: point to the Learn tab (`nixi learn`) instead of lecturing for pages.
"""

CLI_PERSONA_EXTRA = """
You may call these Nixi helpers from the shell when useful:
- `nixi image "<prompt>"` generates a picture with the user's configured image service.
- `nixi learn status` shows the user's learning progress.
"""


class Agent:
    def __init__(self, cfg=None, broker=None, provider=None):
        self.cfg = cfg or config.load()
        self.broker = broker or Broker(self.cfg["assistant"]["mode"],
                                       images=images.make_generator(self.cfg))
        self.provider = provider or providers.make(self.cfg)
        self.history = []

    @property
    def system(self):
        extra = "" if self.provider.interactive_tools else CLI_PERSONA_EXTRA
        return PERSONA + extra

    def set_mode(self, mode):
        self.broker.mode = mode
        if hasattr(self.provider, "mode"):
            self.provider.mode = mode

    def turn(self, text, confirm):
        """Yield events: text, tool_start, tool_result, error, done."""
        try:
            if not self.provider.interactive_tools:
                yield {"type": "status", "state": "thinking"}
                answer = self.provider.ask(self.system, self._cli_prompt(text))
                self.history += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
                yield {"type": "text", "text": answer}
                yield {"type": "done"}
                return
            self.history.append({"role": "user", "content": text})
            for _ in range(MAX_STEPS):
                yield {"type": "status", "state": "thinking"}
                turn = self.provider.chat(self.system, self.history[-HISTORY_LIMIT:], self.broker.schemas())
                self.history.append({"role": "assistant", "content": turn.text, "tool_calls": turn.tool_calls})
                if turn.text:
                    yield {"type": "text", "text": turn.text}
                if not turn.tool_calls:
                    yield {"type": "done"}
                    return
                for call in turn.tool_calls:
                    yield {"type": "status", "state": "working"}
                    yield {"type": "tool_start", "name": call["name"], "args": call["args"]}
                    result = self.broker.call(call["name"], call["args"], confirm)
                    yield {"type": "tool_result", "name": call["name"], "ok": result.ok,
                           "output": result.output[:2000], "undo_id": result.undo_id}
                    self.history.append({"role": "tool", "tool_call_id": call["id"],
                                         "name": call["name"], "content": result.output})
            yield {"type": "error", "message": "Stopped: too many steps in one request."}
        except (providers.ProviderError, config.SecretError, ValueError) as error:
            yield {"type": "error", "message": str(error)}
        yield {"type": "done"}

    def _cli_prompt(self, text):
        recent = [m for m in self.history if m["role"] in ("user", "assistant")][-8:]
        if not recent:
            return text
        context = "\n".join(f"{m['role']}: {m['content']}" for m in recent)
        return f"Earlier conversation:\n{context}\n\nNew message:\n{text}"
