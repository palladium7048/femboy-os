#!/usr/bin/env python3
"""Small Nix-first application center for Femboy OS."""
import os
import subprocess
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, Gtk, Gdk

APPS = {
    "Избранное": [
        ("Zen Browser", "zen-browser", ""),
        ("LocalSend", "localsend", "org.localsend.localsend_app"),
        ("Kitty", "kitty", "net.kovidgoyal.kitty"),
    ],
    "Видео и звук": [
        ("VLC", "vlc", "org.videolan.VLC"),
        ("Shotcut", "shotcut", "org.shotcut.Shotcut"),
        ("OBS Studio", "obs-studio", "com.obsproject.Studio"),
        ("MPV", "mpv", "io.mpv.Mpv"),
    ],
    "Игры": [
        ("Steam", "steam", "com.valvesoftware.Steam"),
        ("Lutris", "lutris", "net.lutris.Lutris"),
        ("Heroic", "heroic", "com.heroicgameslauncher.hgl"),
        ("Prism Launcher", "prismlauncher", "org.prismlauncher.PrismLauncher"),
    ],
    "Разработка": [
        ("VS Code", "vscode", "com.visualstudio.code"),
        ("Neovim", "neovim", "io.neovim.nvim"),
        ("Rustup", "rustup", "org.rust-lang.rustup"),
        ("Jupyter", "jupyter", "org.jupyter.JupyterLab"),
    ],
    "Дизайн и ИИ": [
        ("GIMP", "gimp", "org.gimp.GIMP"),
        ("Inkscape", "inkscape", "org.inkscape.Inkscape"),
        ("Krita", "krita", "org.kde.krita"),
        ("Blender", "blender", "org.blender.Blender"),
        ("Ollama", "ollama", "com.ollama.Ollama"),
    ],
    "Связь и сеть": [
        ("Vesktop", "vesktop", "dev.vencord.Vesktop"),
    ],
}


class Center(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.femboyos.AppCenter")
        self.connect("activate", self.activate)

    def activate(self, *_):
        if self.get_active_window():
            self.get_active_window().present()
            return
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK)
        css = Gtk.CssProvider()
        css.load_from_path(os.path.join(os.path.dirname(__file__), "style.css"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        window = Adw.ApplicationWindow(application=self, title="Femboy OS · Apps", default_width=820, default_height=680)
        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title="App Center", subtitle="Nixpkgs first · Flatpak fallback"))
        toolbar.add_top_bar(header)
        scroll = Gtk.ScrolledWindow()
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=24, margin_bottom=28, margin_start=28, margin_end=28)
        intro = Gtk.Label(label="Установи нужное без охоты по сайтам. Сначала пробуем Nixpkgs; Flatpak используется только если пакета нет.", xalign=0, wrap=True)
        intro.add_css_class("dim-label")
        content.append(intro)
        search = Gtk.SearchEntry(placeholder_text="Поиск приложений…")
        search.connect("search-changed", self.filter_apps)
        content.append(search)
        self.app_rows = []
        self.app_groups = []
        for category, apps in APPS.items():
            group = Adw.PreferencesGroup(title=category)
            for name, nix_name, flatpak_name in apps:
                source = "Nixpkgs · Flatpak при необходимости" if flatpak_name else "Nixpkgs"
                row = Adw.ActionRow(title=name, subtitle=source)
                button = Gtk.Button(label="Установить")
                button.add_css_class("suggested-action")
                button.connect("clicked", self.install, nix_name, flatpak_name)
                row.add_suffix(button)
                group.add(row)
                self.app_rows.append((row, f"{name} {nix_name} {category}".lower()))
            content.append(group)
            self.app_groups.append((group, category))
        scroll.set_child(content)
        toolbar.set_content(scroll)
        window.set_content(toolbar)
        window.present()

    def install(self, _button, nix_name, flatpak_name):
        terminal = os.environ.get("TERMINAL", "kitty")
        try:
            args = [terminal, "--", "femboy-app-install", nix_name]
            if flatpak_name:
                args.append(flatpak_name)
            subprocess.Popen(args, start_new_session=True)
        except OSError:
            pass

    def filter_apps(self, entry):
        query = entry.get_text().strip().lower()
        visible_categories = set()
        for row, haystack in self.app_rows:
            visible = not query or query in haystack
            row.set_visible(visible)
            if visible:
                for category in APPS:
                    if category.lower() in haystack:
                        visible_categories.add(category)
        for group, category in self.app_groups:
            group.set_visible(not query or category in visible_categories)


if __name__ == "__main__":
    raise SystemExit(Center().run())
