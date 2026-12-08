"""Run under an isolated Xvfb session with the welcome package's environment."""
import importlib.util
import os
from pathlib import Path
import sys
import traceback

spec = importlib.util.spec_from_file_location("welcome", sys.argv[1])
welcome = importlib.util.module_from_spec(spec)
spec.loader.exec_module(welcome)
app = welcome.Welcome()
failed = []


def inspect():
    try:
        window = app.get_active_window()
        assert window is not None, "No window was created"
        assert window.get_width() >= 500, f"Window width is {window.get_width()}"
        # Render the actual GTK widget tree, not a mockup.
        snapshot = welcome.Gtk.Snapshot()
        paintable = welcome.Gtk.WidgetPaintable.new(window)
        paintable.snapshot(snapshot, window.get_width(), window.get_height())
        node = snapshot.to_node()
        texture = window.get_renderer().render_texture(node, None)
        texture.save_to_png(sys.argv[2])
        print("Welcome window rendered:", window.get_width(), window.get_height())
    except Exception as error:
        traceback.print_exc()
        failed.append(str(error))
        print("GUI smoke failed:", error, file=sys.stderr)
    app.quit()
    return False


app.connect("activate", lambda *_: welcome.GLib.timeout_add(2500, inspect))
app.run([sys.argv[0]])
sys.exit(bool(failed))
