"""Drive Nixi's real GTK window under Xvfb and save renders of each screen.

usage: nixi_gui_smoke.py OUTPUT_DIR
Exits non-zero if any step raises or leaves the UI in an unexpected state.
"""
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/nixi"))
from nixi import gui  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
failures = []


def shot(window, name):
    snapshot = gui.Gtk.Snapshot()
    paintable = gui.Gtk.WidgetPaintable.new(window)
    paintable.snapshot(snapshot, window.get_width(), window.get_height())
    node = snapshot.to_node()
    texture = window.get_renderer().render_texture(node, None)
    texture.save_to_png(str(out / f"{name}.png"))
    print("rendered", name, window.get_width(), window.get_height())


def step(fn):
    try:
        fn()
    except Exception:
        traceback.print_exc()
        failures.append(fn.__name__)
    return False


app = gui.NixiApp()
state = {}


def schedule(sequence):
    delay = 1200
    for fn in sequence:
        gui.GLib.timeout_add(delay, step, fn)
        delay += 700


def start():
    window = app.get_active_window()
    state["w"] = window
    assert window is not None and window.get_width() > 600
    assert window.mascot.faces, "mascot artwork was not found"

    def chat():
        window.chat.entry.set_text("привет")

    def chat_shot():
        shot(window, "1-chat")

    def learn_home():
        window.stack.set_visible_child_name("learn")
        assert window.learn.get_child_by_name("home") is not None

    def learn_shot():
        shot(window, "2-learn")

    def lesson():
        window.learn.start_lesson("linux-nav-1")
        assert window.learn.get_visible_child_name() == "lesson"

    def read_next():
        window.learn.on_action()  # the intro card

    def wrong_answer():
        window.learn.choice = 1
        window.learn.on_action()
        assert window.learn.state["checked"] and window.learn.state["correct"] == 0

    def wrong_shot():
        shot(window, "3-lesson-wrong")

    def next_exercise():
        window.learn.on_action()

    def right_command():
        window.learn.entry.set_text("ls")
        window.learn.on_action()
        assert window.learn.state["correct"] == 1

    def right_shot():
        shot(window, "4-lesson-right")

    def settings():
        window.stack.set_visible_child_name("settings")

    def settings_shot():
        shot(window, "5-settings")

    def finish():
        app.quit()

    schedule([chat, chat_shot, learn_home, learn_shot, lesson, read_next, wrong_answer, wrong_shot, next_exercise,
              right_command, right_shot, settings, settings_shot, finish])


app.connect("activate", lambda *_: gui.GLib.timeout_add(500, step, start))
app.run([sys.argv[0]])
if failures:
    print("FAILED STEPS:", failures, file=sys.stderr)
    sys.exit(1)
print("Nixi GUI smoke passed")
