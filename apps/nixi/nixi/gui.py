"""Nixi's window: chat, lessons and settings around one shared mascot."""
import json
import os
from pathlib import Path
import sys
import threading

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk  # noqa: E402

from . import config, learn, theme  # noqa: E402

RU = os.environ.get("LANG", "ru").startswith("ru")
HERE = Path(__file__).resolve().parent


def tr(ru, en):
    return ru if RU else en


def asset_root():
    candidates = []
    if os.environ.get("FBO_ARTWORK"):
        candidates.append(Path(os.environ["FBO_ARTWORK"]) / "femboy-os/nixi")
    candidates += [HERE.parents[2] / "assets/nixi", Path("/run/current-system/sw/share/femboy-os/nixi")]
    for path in candidates:
        if (path / "manifest.json").is_file():
            return path
    return None


class Mascot(Gtk.Box):
    """Nixi's face. Falls back gracefully when artwork is unavailable."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add_css_class("mascot-card")
        self.root = asset_root()
        self.faces = json.loads((self.root / "manifest.json").read_text())["faces"] if self.root else {}
        self.picture = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, can_shrink=True)
        self.picture.set_size_request(240, 240)
        self.append(self.picture)
        name = Gtk.Label(label="Nixi", xalign=0.5)
        name.add_css_class("mascot-name")
        self.state = Gtk.Label(label="", xalign=0.5, wrap=True)
        self.state.add_css_class("mascot-state")
        self.append(name)
        identity = Gtk.Label(label=tr("фембой · Linux-помощница", "femboy · Linux assistant"), xalign=0.5)
        identity.add_css_class("mascot-identity")
        self.append(identity)
        self.append(self.state)
        self.set_face("idle", tr("Linux-помощница", "Linux assistant"))

    def set_face(self, face, text=None):
        rel = self.faces.get(face) or self.faces.get("idle")
        if face == "idle" and self.root and (self.root / "icon.png").is_file():
            rel = "icon.png"
        if rel and self.root:
            self.picture.set_filename(str(self.root / rel))
        if text is not None:
            self.state.set_label(text)


def label(text, css=None, selectable=False, xalign=0):
    widget = Gtk.Label(label=text, xalign=xalign, wrap=True, selectable=selectable)
    widget.set_wrap_mode(2)  # word-char
    if css:
        widget.add_css_class(css)
    return widget


class ChatPage(Gtk.Box):
    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.window = window
        self.session = None
        self.busy = False
        self.log = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=12, margin_bottom=12,
                           margin_start=16, margin_end=16)
        self.scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.scroll.set_child(self.log)
        self.append(self.scroll)
        bar = Gtk.Box(spacing=8, margin_start=16, margin_end=16, margin_bottom=14)
        self.entry = Gtk.Entry(hexpand=True, placeholder_text=tr("Спроси Nixi или попроси что-нибудь сделать…",
                                                               "Ask Nixi or request something…"))
        self.entry.connect("activate", lambda *_: self.send())
        self.button = Gtk.Button(label=tr("Отправить", "Send"))
        self.button.add_css_class("suggested-action")
        self.button.add_css_class("pill")
        self.button.connect("clicked", lambda *_: self.send())
        bar.append(self.entry)
        bar.append(self.button)
        self.append(bar)
        self.say(tr("Привет, я Nixi — твоя встроенная помощница. Я взрослый фембой с женской подачей, поэтому говорю о себе в женском роде. "
                    "Проведу по системе без занудства: сначала объясню, потом предложу действие и всегда спрошу перед опасным изменением. "
                    "Можешь начать с одной из подсказок ниже.",
                    "Hi, I'm Nixi — your built-in assistant. I'm a feminine-presenting adult femboy, so I use she/her language. "
                    "I'll guide you without lectures: explain first, suggest an action, and always ask before anything risky. "
                    "Start with one of the prompts below."), "nixi", selectable=False)
        quick = Gtk.Box(spacing=8, margin_start=16, margin_end=16, margin_bottom=8)
        for text, prompt in [
            (tr("Познакомься со мной", "Meet Nixi"), tr("Расскажи, кто ты и с чего мне начать в Femboy OS.", "Tell me who you are and where I should start in Femboy OS.")),
            (tr("Первые 5 минут", "First 5 minutes"), tr("Дай мне короткий безопасный план первых пяти минут.", "Give me a short, safe five-minute starter plan.")),
            (tr("Настроить тему", "Tune the theme"), tr("Помоги настроить тёмную тему и акцент.", "Help me tune the dark theme and accent.")),
        ]:
            button = Gtk.Button(label=text)
            button.add_css_class("pill")
            button.connect("clicked", lambda _, value=prompt: self.quick_prompt(value))
            quick.append(button)
        self.log.append(quick)

    def quick_prompt(self, prompt):
        self.entry.set_text(prompt)
        self.entry.grab_focus()
        self.send()

    def say(self, text, who="nixi", selectable=True):
        bubble = label(text, selectable=selectable)
        wrapper = Gtk.Box()
        wrapper.add_css_class("bubble")
        wrapper.add_css_class({"user": "bubble-user", "error": "bubble-error"}.get(who, "bubble-nixi"))
        wrapper.set_halign(Gtk.Align.END if who == "user" else Gtk.Align.START)
        wrapper.append(bubble)
        self.log.append(wrapper)
        GLib.idle_add(self.scroll_down)

    def tool_line(self, text):
        line = label(text, "tool-line")
        line.set_ellipsize(3)
        line.set_single_line_mode(True)
        line.set_wrap(False)
        self.log.append(line)
        GLib.idle_add(self.scroll_down)

    def scroll_down(self):
        adj = self.scroll.get_vadjustment()
        adj.set_value(adj.get_upper())
        return False

    def send(self):
        text = self.entry.get_text().strip()
        if not text or self.busy:
            return
        self.entry.set_text("")
        self.say(text, "user")
        self.busy = True
        self.button.set_sensitive(False)
        self.window.mascot.set_face("thinking", tr("Думаю…", "Thinking…"))
        threading.Thread(target=self.worker, args=(text,), daemon=True).start()

    def worker(self, text):
        from . import client
        try:
            if self.session is None:
                self.session = client.connect()
            for event in self.session.turn(text, self.confirm):
                GLib.idle_add(self.on_event, event)
        except Exception as error:  # keep the UI alive whatever the provider does
            GLib.idle_add(self.on_event, {"type": "error", "message": str(error)})
            GLib.idle_add(self.on_event, {"type": "done"})

    def confirm(self, request):
        gate, answer = threading.Event(), [False]

        def show():
            dialog = Adw.AlertDialog(heading=tr("Nixi просит разрешение", "Nixi needs your permission"),
                                     body=f"{request.summary}\n\n{request.reason}")
            dialog.add_response("no", tr("Отказать", "Decline"))
            dialog.add_response("yes", tr("Разрешить", "Allow"))
            risky = request.risk in ("privileged", "command")
            dialog.set_response_appearance("yes", Adw.ResponseAppearance.DESTRUCTIVE if risky
                                           else Adw.ResponseAppearance.SUGGESTED)
            dialog.set_default_response("no")
            dialog.set_close_response("no")

            def done(_dialog, response):
                answer[0] = response == "yes"
                gate.set()
            dialog.connect("response", done)
            dialog.present(self.window)
            self.window.mascot.set_face("shy", tr("Жду твоего решения", "Waiting for you"))
            return False
        GLib.idle_add(show)
        gate.wait(300)
        return answer[0]

    def on_event(self, event):
        mascot = self.window.mascot
        kind = event["type"]
        if kind == "text":
            self.say(event["text"])
        elif kind == "status":
            if event.get("state") == "working":
                mascot.set_face("working", tr("Работаю…", "Working…"))
            elif event.get("state") == "thinking":
                mascot.set_face("thinking", tr("Думаю…", "Thinking…"))
        elif kind == "tool_start":
            self.tool_line("· " + event["name"] + " " + json.dumps(event["args"], ensure_ascii=False)[:120])
        elif kind == "tool_result":
            self.tool_line(("✓ " if event["ok"] else "✗ ") + (event["output"].strip().splitlines() or [""])[0][:120])
        elif kind == "error":
            self.say(event["message"], "error")
            mascot.set_face("confused", tr("Что-то пошло не так", "Something went wrong"))
        elif kind == "done":
            self.busy = False
            self.button.set_sensitive(True)
            if mascot.state.get_label() != tr("Что-то пошло не так", "Something went wrong"):
                mascot.set_face("happy", tr("Готово", "Done"))
            self.entry.grab_focus()
        return False


class LearnPage(Gtk.Stack):
    def __init__(self, window):
        super().__init__(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self.window = window
        self.courses = learn.load_courses()
        self.progress = learn.Progress()
        self.home_box = None
        self.lesson_box = None
        self.refresh()

    # ---- home ---------------------------------------------------------------
    def refresh(self):
        for name in ("home", "lesson"):
            child = self.get_child_by_name(name)
            if child:
                self.remove(child)
        self.progress = learn.Progress()
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        clamp = Adw.Clamp(maximum_size=760)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=20, margin_bottom=28,
                      margin_start=20, margin_end=20)
        box.append(label("START SMALL, GET CONFIDENT", "eyebrow"))
        box.append(label(tr("Не курс. Нормальное знакомство с системой.", "Not a course. A real introduction to your system."), "page-title"))
        box.append(label(tr("Nixi объясняет ровно то, что нужно сейчас: короткими шагами, с безопасными примерами и без выполнения команд за тебя.",
                            "Nixi explains exactly what you need now: short steps, safe examples, and never running commands for you."), "subtitle"))
        box.append(self.stats())
        todo = learn.plan(self.courses, self.progress, "any", 10)
        actions = Gtk.Box(spacing=10)
        if todo["lessons"]:
            _, _, lesson = learn.find_lesson(self.courses, todo["lessons"][0])
            actions.append(self.pill(tr("Начать: ", "Start: ") + lesson["title"], True,
                                     lambda: self.start_lesson(lesson["id"])))
        if todo["reviews"]:
            actions.append(self.pill(tr(f"Повторить ({len(todo['reviews'])})", f"Review ({len(todo['reviews'])})"), False,
                                     lambda: self.start_review(todo["reviews"])))
        box.append(actions)
        for course in self.courses.values():
            group = Adw.PreferencesGroup(title=f"{course['emoji']} {course['title']}",
                                         description=f"{course['summary']}  ·  {self.progress.course_percent(course)}%")
            for unit in course["units"]:
                unlocked = self.progress.unit_unlocked(course, unit)
                for lesson in unit["lessons"]:
                    row = Adw.ActionRow(title=lesson["title"], subtitle=unit["title"])
                    done = self.progress.done(lesson["id"])
                    row.add_prefix(Gtk.Image(icon_name="object-select-symbolic" if done
                                             else ("starred-symbolic" if unlocked else "system-lock-screen-symbolic")))
                    row.add_suffix(Gtk.Label(label=f"{lesson['xp']} XP", css_classes=["dim-label"]))
                    row.set_sensitive(unlocked)
                    row.set_activatable(unlocked)
                    row.connect("activated", lambda _r, lid=lesson["id"]: self.start_lesson(lid))
                    group.add(row)
            box.append(group)
        clamp.set_child(box)
        scroll.set_child(clamp)
        self.add_named(scroll, "home")
        self.set_visible_child_name("home")

    def pill(self, text, primary, callback):
        button = Gtk.Button(label=text)
        button.add_css_class("pill")
        if primary:
            button.add_css_class("suggested-action")
        button.connect("clicked", lambda *_: callback())
        return button

    def stats(self):
        row = Gtk.Box(spacing=12, homogeneous=True)
        for number, caption in [(str(self.progress.data["xp"]), "XP"),
                                (str(self.progress.current_streak()), tr("дней подряд", "day streak")),
                                (f"{self.progress.daily_xp()}/{self.progress.data['goal_xp']}", tr("цель дня", "daily goal"))]:
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            card.add_css_class("stat-card")
            card.append(label(number, "stat-number"))
            card.append(label(caption, "dim-label"))
            row.append(card)
        return row

    # ---- lesson runner --------------------------------------------------------
    def start_review(self, keys):
        pairs = [learn.exercise_by_key(self.courses, k) for k in keys]
        exercises = [(k, ex) for k, (_, ex) in zip(keys, pairs)]
        self.run(tr("Повторение", "Review"), exercises, None)

    def start_lesson(self, lesson_id):
        _, _, lesson = learn.find_lesson(self.courses, lesson_id)
        exercises = [(f"{lesson_id}#{i}", ex) for i, ex in enumerate(lesson["exercises"])]
        self.run(lesson["title"], exercises, lesson)

    def run(self, title, exercises, lesson):
        old = self.get_child_by_name("lesson")
        if old:
            self.remove(old)
        self.state = {"title": title, "items": exercises, "i": 0, "correct": 0, "lesson": lesson, "checked": False}
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=20, margin_bottom=24,
                           margin_start=24, margin_end=24)
        clamp = Adw.Clamp(maximum_size=700)
        clamp.set_child(self.box)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll.set_child(clamp)
        self.add_named(scroll, "lesson")
        self.set_visible_child_name("lesson")
        self.show_step()

    def graded_total(self):
        return sum(1 for _, ex in self.state["items"] if ex["type"] != "read")

    def show_step(self):
        s = self.state
        while self.box.get_first_child():
            self.box.remove(self.box.get_first_child())
        top = Gtk.Box(spacing=10)
        back = Gtk.Button(icon_name="go-previous-symbolic")
        back.add_css_class("flat")
        back.connect("clicked", lambda *_: self.leave())
        top.append(back)
        bar = Gtk.ProgressBar(hexpand=True, valign=Gtk.Align.CENTER, fraction=s["i"] / max(1, len(s["items"])))
        top.append(bar)
        self.box.append(top)
        if s["i"] >= len(s["items"]):
            return self.finish()
        key, ex = s["items"][s["i"]]
        s["checked"] = False
        self.answer = None
        self.feedback = label("")
        self.explain = label("", "explain")
        if ex["type"] == "read":
            self.box.append(label(ex["title"], "page-title"))
            self.box.append(label(ex["text"], selectable=True))
            self.window.mascot.set_face("happy", tr("Читаем вместе", "Reading together"))
            action = tr("Понятно", "Got it")
        else:
            self.box.append(label(ex["q"], "lesson-question", selectable=True))
            self.window.mascot.set_face("curious" if "curious" in self.window.mascot.faces else "thinking",
                                        tr("Твой ход", "Your turn"))
            self.build_input(ex)
            action = tr("Проверить", "Check")
        self.box.append(self.feedback)
        self.box.append(self.explain)
        self.action = Gtk.Button(label=action)
        self.action.add_css_class("suggested-action")
        self.action.add_css_class("pill")
        self.action.set_halign(Gtk.Align.END)
        self.action.connect("clicked", lambda *_: self.on_action())
        self.box.append(self.action)

    def build_input(self, ex):
        if ex["type"] == "choice":
            first = None
            self.choice = -1
            for index, option in enumerate(ex["options"]):
                button = Gtk.CheckButton(label=option)
                if first is None:
                    first = button
                else:
                    button.set_group(first)
                button.connect("toggled", lambda b, i=index: b.get_active() and setattr(self, "choice", i))
                self.box.append(button)
        else:
            self.entry = Gtk.Entry(placeholder_text=tr("Введи ответ", "Type your answer"))
            self.entry.add_css_class("command-entry")
            self.entry.connect("activate", lambda *_: self.on_action())
            self.box.append(self.entry)
            if ex["type"] == "command":
                self.box.append(label(tr("Команда только проверяется — она не выполняется.",
                                         "The command is only checked — it never runs."), "dim-label"))
            GLib.idle_add(self.entry.grab_focus)

    def on_action(self):
        s = self.state
        key, ex = s["items"][s["i"]]
        if ex["type"] == "read" or s["checked"]:
            s["i"] += 1
            return self.show_step()
        answer = self.choice if ex["type"] == "choice" else self.entry.get_text()
        if ex["type"] == "choice" and answer < 0:
            return
        ok = learn.check(ex, answer)
        s["checked"] = True
        s["correct"] += ok
        self.progress.record_answer(key, ok)
        self.progress.save()
        self.feedback.set_label(tr("Верно! ✨", "Correct! ✨") if ok else tr("Не совсем.", "Not quite."))
        self.feedback.add_css_class("answer-ok" if ok else "answer-bad")
        text = ex.get("explain", "")
        if not ok and ex.get("hint"):
            text = tr("Подсказка: ", "Hint: ") + ex["hint"] + "\n" + text
        self.explain.set_label(text)
        self.window.mascot.set_face("success" if ok else "confused", tr("Отлично!", "Great!") if ok else tr("Разберёмся", "We'll figure it out"))
        self.action.set_label(tr("Дальше", "Continue"))

    def finish(self):
        s = self.state
        total = self.graded_total()
        gained, passed = 0, True
        if s["lesson"]:
            gained, passed = self.progress.finish_lesson(s["lesson"], s["correct"], total)
        else:
            self.progress.save()
        self.box.append(label(tr("Урок завершён!", "Lesson complete!") if passed else tr("Почти получилось", "Almost there"), "page-title"))
        self.box.append(label(tr(f"Верно: {s['correct']} из {total}", f"Correct: {s['correct']} of {total}")))
        if passed:
            self.box.append(label(f"+{gained} XP", "stat-number"))
        else:
            self.box.append(label(tr("Нужно набрать хотя бы 70%. Попробуй ещё раз — я рядом.", "You need at least 70%. Try again — I'm here.")))
        self.window.mascot.set_face("success" if passed else "shy", tr("Мы молодцы!", "We did it!") if passed else tr("Ничего страшного", "No worries"))
        done = self.pill(tr("К урокам", "Back to lessons"), True, self.leave)
        done.set_halign(Gtk.Align.END)
        self.box.append(done)

    def leave(self):
        self.refresh()
        self.window.mascot.set_face("idle", tr("Linux-помощница", "Linux assistant"))


class SettingsPage(Gtk.ScrolledWindow):
    def __init__(self, window):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.window = window
        self.cfg = config.load()
        clamp = Adw.Clamp(maximum_size=700)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=20, margin_bottom=28,
                      margin_start=20, margin_end=20)
        box.append(label("CONNECTIONS", "eyebrow"))
        box.append(label(tr("Подключение Nixi", "Connect Nixi"), "page-title"))
        assistant = Adw.PreferencesGroup(title=tr("Ассистент", "Assistant"),
                                         description=tr("OpenAI-совместимый API (в том числе прокси), Anthropic, Claude Code или Codex.",
                                                        "OpenAI-compatible API (including proxies), Anthropic, Claude Code or Codex."))
        self.provider = Adw.ComboRow(title=tr("Провайдер", "Provider"), model=Gtk.StringList.new(list(config.PROVIDERS)))
        self.provider.set_selected(config.PROVIDERS.index(self.cfg["assistant"]["provider"]))
        self.provider.connect("notify::selected", lambda *_: self.sync())
        self.base = Adw.EntryRow(title="Base URL")
        self.model = Adw.EntryRow(title=tr("Модель", "Model"))
        self.key = Adw.PasswordEntryRow(title=tr("API-ключ (хранится в ~/.config, права 600)", "API key (stored in ~/.config, mode 600)"))
        self.note = label("", "dim-label")
        self.mode = Adw.SwitchRow(title=tr("Автоматический режим", "Auto mode"),
                                  subtitle=tr("Nixi выполняет обычные действия без вопросов. Опасное — всегда с подтверждением, форматирование дисков запрещено.",
                                              "Nixi runs ordinary actions without asking. Dangerous ones always ask; disk formatting is blocked."))
        self.mode.set_active(self.cfg["assistant"]["mode"] == "auto")
        for row in (self.provider, self.base, self.model, self.key, self.mode):
            assistant.add(row)
        box.append(assistant)
        box.append(self.note)
        images = Adw.PreferencesGroup(title=tr("Картинки", "Images"),
                                      description=tr("Любой совместимый /images/generations эндпоинт.", "Any compatible /images/generations endpoint."))
        self.img_base = Adw.EntryRow(title="Base URL")
        self.img_model = Adw.EntryRow(title=tr("Модель картинок", "Image model"))
        self.img_key = Adw.PasswordEntryRow(title=tr("Ключ для картинок", "Image API key"))
        for row in (self.img_base, self.img_model, self.img_key):
            images.add(row)
        box.append(images)
        save = Gtk.Button(label=tr("Сохранить", "Save"))
        save.add_css_class("suggested-action")
        save.add_css_class("pill")
        save.set_halign(Gtk.Align.END)
        save.connect("clicked", lambda *_: self.save())
        box.append(save)
        self.status = label("", "dim-label")
        box.append(self.status)
        clamp.set_child(box)
        self.set_child(clamp)
        self.sync()

    def current(self):
        return config.PROVIDERS[self.provider.get_selected()]

    def sync(self):
        name = self.current()
        settings = self.cfg["providers"][name]
        api = name in ("openai-compat", "anthropic")
        self.base.set_visible(api)
        self.key.set_visible(api)
        self.base.set_text(settings.get("base_url", ""))
        self.model.set_text(settings.get("model", ""))
        self.key.set_text("")
        has_key = config.key_file(name).exists()
        self.note.set_label("" if api else tr(f"`{settings['command']}` использует собственную авторизацию — войди в него отдельно. "
                                              "В режиме «спрашивать» он работает только на чтение.",
                                              f"`{settings['command']}` uses its own login. In ask mode it is read-only."))
        if api and has_key:
            self.key.set_title(tr("API-ключ сохранён — введи новый, чтобы заменить", "API key saved — type a new one to replace"))
        images = self.cfg["images"]
        self.img_base.set_text(images["base_url"])
        self.img_model.set_text(images["model"])

    def save(self):
        name = self.current()
        settings = self.cfg["providers"][name]
        if name in ("openai-compat", "anthropic"):
            settings["base_url"] = self.base.get_text().strip() or settings["base_url"]
        settings["model"] = self.model.get_text().strip()
        self.cfg["assistant"]["provider"] = name
        self.cfg["assistant"]["mode"] = "auto" if self.mode.get_active() else "ask"
        images = self.cfg["images"]
        images["base_url"] = self.img_base.get_text().strip() or images["base_url"]
        images["model"] = self.img_model.get_text().strip()
        if self.key.get_text().strip() and name in ("openai-compat", "anthropic"):
            config.store_secret(name, self.key.get_text())
            self.key.set_text("")
        if self.img_key.get_text().strip():
            config.store_secret("images", self.img_key.get_text())
            self.img_key.set_text("")
        config.write_config(self.cfg)
        self.window.chat.session = None  # next message uses the new settings
        self.status.set_label(tr("Сохранено. Новые настройки применятся к следующему сообщению.",
                                 "Saved. New settings apply to the next message."))


class NixiWindow(Adw.ApplicationWindow):
    def __init__(self, app, start_on="chat"):
        super().__init__(application=app, title="Nixi", default_width=1100, default_height=760)
        self.mascot = Mascot()
        self.chat = ChatPage(self)
        self.learn = LearnPage(self)
        self.settings = SettingsPage(self)
        stack = Adw.ViewStack()
        stack.add_titled_with_icon(self.chat, "chat", tr("Чат", "Chat"), "user-available-symbolic")
        stack.add_titled_with_icon(self.learn, "learn", tr("Учёба", "Learn"), "starred-symbolic")
        stack.add_titled_with_icon(self.settings, "settings", tr("Настройки", "Settings"), "preferences-system-symbolic")
        stack.set_visible_child_name(start_on)
        self.stack = stack
        stack.connect("notify::visible-child-name", lambda *_: self.on_tab())
        switcher = Adw.ViewSwitcher(stack=stack, policy=Adw.ViewSwitcherPolicy.WIDE)
        header = Adw.HeaderBar()
        header.set_title_widget(switcher)
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_top=12, margin_bottom=12, margin_start=12, margin_end=4)
        side.set_size_request(290, -1)
        side.append(self.mascot)
        body = Gtk.Box(spacing=0)
        body.append(side)
        stack.set_hexpand(True)
        body.append(stack)
        view = Adw.ToolbarView()
        view.add_top_bar(header)
        view.set_content(body)
        self.set_content(view)


def _on_tab(self):
    if not self.chat.busy:
        self.mascot.set_face("idle", tr("Linux-помощница", "Linux assistant"))


NixiWindow.on_tab = _on_tab


class NixiApp(Adw.Application):
    def __init__(self, start_on="chat"):
        super().__init__(application_id="org.femboyos.Nixi")
        self.start_on = start_on
        self.connect("activate", self.on_activate)

    def on_activate(self, *_):
        if self.get_active_window():
            self.get_active_window().present()
            return
        css = Gtk.CssProvider()
        css.load_from_path(str(HERE / "style.css"))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        chosen = theme.load()  # the user's colour profile wins over the built-in lavender
        accent = Gtk.CssProvider()
        accent.load_from_string(theme.css(chosen))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), accent, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        if chosen["dark"]:
            Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK)
        NixiWindow(self, self.start_on).present()


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    start = "learn" if "--learn" in argv else ("settings" if "--settings" in argv else "chat")
    return NixiApp(start).run([argv[0]])


if __name__ == "__main__":
    sys.exit(main())
