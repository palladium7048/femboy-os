#!/usr/bin/env python3
"""Local welcome center. No network service, telemetry or privileged shell."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk, Gdk

ART = Path(os.environ.get("FBO_ARTWORK", "/run/current-system/sw/share"))
STATE = Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local/state"))) / "femboy-os"
LIVE = Path("/etc/femboy-os/live").exists()
RU = os.environ.get("LANG", "ru").startswith("ru")


def tr(ru, en):
    return ru if RU else en


def profile_colour():
    """Primary colour and dark flag from the system colour profile; lavender if unreadable."""
    try:
        selected = json.loads(Path(os.environ.get("FBO_THEME_FILE", "/etc/femboy-os/theme.json")).read_text())["selected"]
        primary = selected["primary"]
        if len(primary) == 7 and primary.startswith("#") and int(primary[1:], 16) >= 0:
            return primary.lower(), bool(selected.get("dark"))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return "#d3b7f0", True


def readable_on(primary):
    r, g, b = (int(primary[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return "#1d1a20" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.55 else "#ffffff"


def label(text, css=None):
    widget = Gtk.Label(label=text, xalign=0, wrap=True)
    if css:
        widget.add_css_class(css)
    return widget


class Welcome(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.femboyos.Welcome", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.connect("activate", self.activate)

    def activate(self, *_):
        if self.get_active_window():
            self.get_active_window().present()
            return
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK)
        css = Gtk.CssProvider()
        css.load_from_path(str(Path(__file__).with_name("style.css")))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        primary, dark = profile_colour()
        accent = Gtk.CssProvider()
        accent.load_from_string(f"@define-color accent_color {primary};\n@define-color accent_bg_color {primary};\n@define-color accent_fg_color {readable_on(primary)};\n")
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), accent, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        if not dark:
            Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.DEFAULT)
        window = Adw.ApplicationWindow(application=self, title="Femboy OS", default_width=1080, default_height=760)
        self.window = window
        self.toasts = Adw.ToastOverlay()
        window.set_content(self.toasts)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title="Femboy OS", subtitle="0.3 · Dark Lavender"))
        outer.append(header)
        switcher = Adw.ViewSwitcher()
        stack = Adw.ViewStack()
        switcher.set_stack(stack)
        header.set_title_widget(switcher)
        for title, icon, child in [
            (tr("Начало", "Welcome"), "go-home-symbolic", self.home()),
            (tr("Оформление", "Appearance"), "applications-graphics-symbolic", self.appearance()),
            (tr("Первые шаги", "First steps"), "help-browser-symbolic", self.guide()),
            (tr("Система", "System"), "preferences-system-symbolic", self.system()),
        ]:
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
            clamp = Adw.Clamp(maximum_size=960, tightening_threshold=760)
            clamp.set_child(child)
            scroll.set_child(clamp)
            stack.add_titled_with_icon(scroll, title, title, icon)
        outer.append(stack)
        self.toasts.set_child(outer)
        window.present()

    def page(self, eyebrow, title, subtitle):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                      margin_top=24, margin_bottom=32, margin_start=28, margin_end=28)
        box.append(label(eyebrow, "eyebrow"))
        box.append(label(title, "page-title"))
        box.append(label(subtitle, "subtitle"))
        return box

    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=text))

    def launch(self, argv):
        # A few packages use different executable names across nixpkgs
        # revisions.  Keep the user-facing button working across both.
        alternatives = {
            "localsend_app": ("localsend_app", "localsend"),
        }
        command = next((name for name in alternatives.get(argv[0], (argv[0],)) if shutil.which(name)), None)
        if command is None:
            self.toast(tr("Приложение недоступно в этой сессии", "Application is unavailable in this session"))
            return
        try:
            subprocess.Popen([command, *argv[1:]], start_new_session=True)
        except OSError as error:
            self.toast(str(error))

    def button(self, text, callback, primary=False):
        button = Gtk.Button(label=text)
        if primary:
            button.add_css_class("suggested-action")
        button.connect("clicked", lambda *_: callback())
        return button

    def nixi_tip(self):
        """A small Clippy-like Nixi hello that stays useful and out of the way."""
        card = Gtk.Box(spacing=12, margin_top=2, margin_bottom=4, margin_start=2, margin_end=2)
        card.add_css_class("nixi-tip")
        picture = Gtk.Picture.new_for_filename(str(ART / "femboy-os/nixi/icon.png"))
        picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        picture.set_size_request(78, 78)
        card.append(picture)
        copy = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True, valign=Gtk.Align.CENTER)
        copy.append(label("Nixi", "nixi-tip-name"))
        copy.append(label(tr("Привет! Я рядом, если захочешь освоиться, настроить систему или просто спросить.",
                             "Hi! I'm here if you want to explore, configure your system or ask anything."), "nixi-tip-text"))
        card.append(copy)
        ask = self.button(tr("Познакомиться", "Meet Nixi"), lambda: self.launch(["femboy-nixi"]))
        ask.add_css_class("flat")
        ask.set_valign(Gtk.Align.CENTER)
        card.append(ask)
        return card

    def row(self, title, subtitle, icon, callback=None):
        row = Adw.ActionRow(title=title, subtitle=subtitle)
        row.set_subtitle_lines(3)
        row.add_prefix(Gtk.Image(icon_name=icon))
        if callback:
            row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            row.set_activatable(True)
            row.connect("activated", lambda *_: callback())
        return row

    def home(self):
        box = self.page("YOUR SPACE. YOUR PACE.", tr("Устраивайся поудобнее.", "Make yourself at home."),
                        tr("Мягкий снаружи. Продуманный внутри. Это твой Femboy OS.", "Soft on the outside. Thoughtful underneath. Your Femboy OS."))
        picture = Gtk.Picture.new_for_filename(str(ART / "backgrounds/femboy-os/nixi-moonlight.png"))
        picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        # Keep the first screen useful on 1366x768 laptops.  The page remains
        # scrollable, but the first "Ready when you are" section should not be
        # pushed entirely below the fold by an oversized hero image.
        picture.set_size_request(-1, 240)
        picture.add_css_class("hero")
        box.append(picture)
        box.append(self.nixi_tip())
        actions = Gtk.Box(spacing=12)
        if LIVE:
            actions.append(self.button(tr("Установить Femboy OS", "Install Femboy OS"), lambda: self.launch(["pkexec", "calamares"]), True))
            actions.append(self.button(tr("Настроить Wi‑Fi", "Set up Wi‑Fi"), lambda: self.launch(["gnome-control-center", "wifi"])))
            box.append(label(tr("Сейчас ты в Live-среде. Для установки нужны UEFI, интернет и от 32 ГБ на целевом диске.", "You are in the live session. Installation needs UEFI, internet and at least 32 GB on the target disk."), "dim-label"))
        else:
            actions.append(self.button(tr("Открыть файлы", "Open files"), lambda: self.launch(["xdg-open", str(Path.home())]), True))
            actions.append(self.button(tr("Настройки рабочего стола", "Desktop settings"), self.settings))
        box.append(actions)
        group = Adw.PreferencesGroup(title=tr("Уже в комплекте", "Ready when you are"))
        group.add(self.row("Nixi", tr("Ассистент и учитель: спроси, поучись Linux, Python и Rust, попроси помочь с системой.", "Assistant and tutor: ask, learn Linux, Python and Rust, get help with the system."), "user-available-symbolic", lambda: self.launch(["femboy-nixi"])))
        group.add(self.row("LocalSend", tr("Отправляй файлы между телефоном и компьютером по локальной сети.", "Share files with your phone and computers on the local network."), "folder-publicshare-symbolic", lambda: self.launch(["localsend_app"])))
        group.add(self.row("NekoBox", tr("Твои профили подключений. Оригинальная версия 4.0.1.", "Your connection profiles. Original version 4.0.1."), "network-vpn-symbolic", lambda: self.launch(["nekobox"])))
        group.add(self.row("Zen Browser", tr("Спокойный веб с пастельным настроением.", "Calm web browsing with a pastel mood."), "web-browser-symbolic", lambda: self.launch(["zen-browser"])))
        group.add(self.row(tr("Каталог приложений", "App catalog"), tr("Nixpkgs сначала; Flatpak только как запасной вариант.", "Nixpkgs first; Flatpak only as a fallback."), "system-software-install-symbolic", lambda: self.launch(["femboy-app-center"])))
        box.append(group)
        check = Gtk.CheckButton(label=tr("Показывать это окно при входе", "Show this window on login"))
        check.set_active(not (STATE / "welcome-dismissed").exists())
        def remember(widget):
            STATE.mkdir(parents=True, exist_ok=True)
            if widget.get_active():
                (STATE / "welcome-dismissed").unlink(missing_ok=True)
            else:
                (STATE / "welcome-dismissed").touch()
        check.connect("toggled", remember)
        box.append(check)
        return box

    def settings(self):
        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
        self.launch(["cosmic-settings"] if "cosmic" in desktop else ["gnome-control-center"])

    def set_wallpaper(self, name):
        path = ART / "backgrounds/femboy-os" / name
        if shutil.which("femboy-wallpaper"):
            subprocess.Popen(["femboy-wallpaper", str(path)], start_new_session=True)
            self.toast(tr("Обои изменены", "Wallpaper changed"))
        else:
            self.launch(["xdg-open", str(path.parent)])
            self.toast(tr("Выбери эти обои в настройках своего рабочего стола", "Choose this wallpaper in your desktop settings"))

    def appearance(self):
        box = self.page("MAKE IT YOURS", tr("Тёмная база. Твой оттенок.", "Dark by default. Your shade."),
                        tr("Выбери акцент, обои и режим. Всё можно изменить снова.", "Choose an accent, wallpaper and mode. You can change everything again."))
        profiles = Adw.PreferencesGroup(title=tr("Цветовая тема", "Colour theme"),
                                        description=tr("Акцент применяется сразу в GNOME и GTK.", "The accent applies immediately in GNOME and GTK."))
        for name, accent in [("Lavender", "purple"), ("Rose", "pink"), ("Sky", "blue")]:
            row = Adw.ActionRow(title=name, subtitle=accent.capitalize())
            row.add_prefix(Gtk.Image(icon_name="color-select-symbolic"))
            row.set_activatable(True)
            row.connect("activated", lambda _, value=accent: self.set_accent(value))
            profiles.add(row)
        box.append(profiles)
        flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=2, min_children_per_line=1, column_spacing=16, row_spacing=16)
        for filename, title in [("nixi-terminal-night.png", "Nixi · Terminal night"), ("nixi-rose-evening.png", "Nixi · Rose evening"), ("nixi-sky-window.png", "Nixi · Sky window"), ("nixi-mint-garden.png", "Nixi · Mint garden"), ("nixi-peach-sunset.png", "Nixi · Peach sunset"), ("nixi-berry-night.png", "Nixi · Berry night"), ("nixi-moonlight.png", "Nixi · Moonlight"), ("nixi-night-study.png", "Nixi · Night study"), ("lavender-dawn.png", "Lavender dawn"), ("velvet-moon.png", "Velvet moon"), ("nixi-starlight.png", "Nixi · Starlight"), ("alpine-dusk.png", "Alpine dusk")]:
            tile = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            picture = Gtk.Picture.new_for_filename(str(ART / "backgrounds/femboy-os" / filename))
            picture.set_content_fit(Gtk.ContentFit.COVER)
            picture.set_size_request(280, 150)
            tile.append(picture)
            tile.append(label(title, "heading"))
            button = Gtk.Button(child=tile)
            button.add_css_class("wallpaper-tile")
            button.connect("clicked", lambda _, name=filename: self.set_wallpaper(name))
            flow.append(button)
        box.append(flow)
        controls = Gtk.Box(spacing=12)
        for text, value in [(tr("Светлая", "Light"), "default"), (tr("Тёмная", "Dark"), "prefer-dark")]:
            controls.append(self.button(text, lambda v=value: self.color_scheme(v)))
        box.append(controls)
        box.append(label(tr("GNOME: акцент Purple, курсор Mocha Mauve. Для COSMIC и Caelestia доступны собственные настройки оболочки.", "GNOME: Purple accent, Mocha Mauve cursor. COSMIC and Caelestia use their own shell settings."), "dim-label"))
        return box

    def set_accent(self, value):
        if "gnome" not in os.environ.get("XDG_CURRENT_DESKTOP", "").lower():
            self.settings()
            return
        Gio.Settings.new("org.gnome.desktop.interface").set_string("accent-color", value)
        self.toast(tr("Акцент изменён", "Accent changed"))

    def color_scheme(self, value):
        if "gnome" not in os.environ.get("XDG_CURRENT_DESKTOP", "").lower():
            self.settings()
            return
        Gio.Settings.new("org.gnome.desktop.interface").set_string("color-scheme", value)

    def guide(self):
        box = self.page("SMALL STEPS, REAL CONFIDENCE", tr("Осваивайся в своём темпе.", "Find your own pace."),
                        tr("Короткий справочник работает без сети. Команды здесь ничего не выполняют сами.", "This quick guide works offline. Commands here never run automatically."))
        lessons = [
            ("01 / " + tr("Рабочий стол", "Your desktop"), tr("GNOME: Super открывает обзор, Super+L блокирует экран. Alt+Tab переключает приложения.\nCaelestia: Super+Enter — терминал, Super+E — файлы, Super+Space — лаунчер, Super+Q — закрыть окно, Super+1…9 — рабочие пространства.", "GNOME: Super opens overview, Super+L locks, Alt+Tab switches apps.\nCaelestia: Super+Enter terminal, Super+E files, Super+Space launcher, Super+Q closes, Super+1…9 workspaces.")),
            ("02 / " + tr("Приложения и файлы", "Apps and files"), tr("LocalSend: устройства должны быть в одной сети; открой приложение на обоих устройствах. Получение подтверждается в приложении.\nNekoBox: добавь собственный профиль или подписку. Приложение не содержит готовых серверов. Исходный проект архивирован; TUN требует отдельной проверки.\nПриложения ставятся из Nixpkgs. Если нужного пакета нет, команда femboy-app-install предложит Flatpak как запасной вариант.", "LocalSend: open the app on both devices on the same network. Confirm incoming files in the app.\nNekoBox: add your own profiles or subscription. No servers are bundled. Upstream is archived; TUN needs separate validation.\nApps come from Nixpkgs first. If a package is unavailable, femboy-app-install can use Flatpak as a fallback.")),
            ("03 / " + tr("Обновления без спешки", "Update at your pace"), tr("sudo femboy-update check\nПроверяет flake без сборки и активации.\n\nsudo femboy-update build\nСобирает кандидат и показывает изменения, не переключая систему.\n\nsudo femboy-update switch\nПосле твоего подтверждения включает собранное поколение.\n\nsudo femboy-update list\nПоказывает сохранённые поколения.", "sudo femboy-update check\nChecks the flake without building or activating it.\n\nsudo femboy-update build\nBuilds a candidate and shows changes without activation.\n\nsudo femboy-update switch\nActivates the built generation after confirmation.\n\nsudo femboy-update list\nLists saved generations.")),
            ("04 / " + tr("Если что-то пошло не так", "When something goes wrong"), tr("В меню загрузки выбери предыдущее поколение NixOS. Из работающей системы: sudo femboy-update rollback.\nОткат системы не восстанавливает личные файлы — для них нужна отдельная резервная копия. Не удаляй старые поколения, пока не проверишь новое.", "Choose an earlier generation in the boot menu, or run sudo femboy-update rollback.\nSystem rollback does not restore personal files: keep separate backups. Preserve old generations until the new one works.")),
            ("05 / Nixi", tr("Nixi — приложение с чатом, уроками и настройками (Super+N в Caelestia, или команда nixi в терминале). Подключи в настройках OpenAI-совместимый API или прокси, Anthropic, Claude Code либо Codex. Nixi спрашивает перед изменениями, не получает root и ведёт журнал действий: nixi audit. Уроки Linux, Femboy OS, Python и Rust работают без сети и без ключей.", "Nixi is an app with chat, lessons and settings (Super+N in Caelestia, or `nixi` in a terminal). Connect an OpenAI-compatible API or proxy, Anthropic, Claude Code or Codex in Settings. Nixi asks before changing anything, never gets root and keeps an action log: nixi audit. Linux, Femboy OS, Python and Rust lessons work offline and without keys.")),
        ]
        for title, body in lessons:
            group = Adw.PreferencesGroup()
            row = Adw.ExpanderRow(title=title)
            content = label(body)
            content.set_selectable(True)
            content.set_margin_top(16)
            content.set_margin_bottom(16)
            content.set_margin_start(20)
            content.set_margin_end(20)
            row.add_row(content)
            group.add(row)
            box.append(group)
        return box

    def system(self):
        box = self.page("MADE TO BE YOURS", tr("Прозрачно и под контролем.", "Clear and in your control."),
                        tr("Локальные сведения о системе. Никакой телеметрии этого приложения.", "Local system information. This app sends no telemetry."))
        group = Adw.PreferencesGroup()
        for title, value in [
            (tr("Выпуск", "Release"), "Femboy OS 0.3 · Dark Lavender / preview"),
            (tr("Сессия", "Session"), os.environ.get("XDG_CURRENT_DESKTOP", "Unknown")),
            (tr("Режим", "Mode"), "Live USB" if LIVE else tr("Установленная система", "Installed system")),
            ("UEFI", tr("Обнаружен", "Detected") if Path("/sys/firmware/efi").is_dir() else tr("Не обнаружен", "Not detected")),
            (tr("Конфигурация", "Configuration"), "/etc/nixos/flake.nix"),
        ]:
            group.add(self.row(title, value, "dialog-information-symbolic"))
        box.append(group)
        box.append(self.button(tr("Открыть конфигурацию", "Open configuration"), lambda: self.launch(["xdg-open", "/etc/nixos"])))
        box.append(label(tr("Этот выпуск — проверяемая предварительная сборка. Проверки реального Wi-Fi, сна, графики и установки на твоём железе всё ещё необходимы.", "This is a reviewable preview release. Real hardware Wi-Fi, suspend, graphics and installation still need testing."), "dim-label"))
        return box


if __name__ == "__main__":
    if "--first-run" in sys.argv and (STATE / "welcome-dismissed").exists():
        sys.exit(0)
    app = Welcome()
    sys.exit(app.run([sys.argv[0]]))
