"""`nixi` — the terminal front-end for the assistant, tools and lessons."""
import argparse
import getpass
import json
import sys
import textwrap

from . import config, learn
from .broker import Broker


def say(text=""):
    print(text, flush=True)


def terminal_confirm(request):
    say(f"\n⚠  Nixi просит разрешение ({request.risk}):")
    say(f"   {request.summary}")
    say(f"   {request.reason}")
    try:
        return input("   Разрешить? [y/N] ").strip().lower() in ("y", "yes", "д", "да")
    except EOFError:
        return False


def render(event):
    kind = event["type"]
    if kind == "text":
        say("\n🌸 " + textwrap.indent(event["text"], "   ").lstrip())
    elif kind == "tool_start":
        brief = json.dumps(event["args"], ensure_ascii=False)
        say(f"   · {event['name']} {brief[:160]}")
    elif kind == "tool_result":
        mark = "✓" if event["ok"] else "✗"
        first = event["output"].strip().splitlines()[:1]
        say(f"   {mark} {first[0][:140] if first else ''}")
        if event.get("undo_id"):
            say(f"     отмена: nixi undo {event['undo_id']}")
    elif kind == "error":
        say(f"\n✗ {event['message']}")


def run_turn(session, text):
    for event in session.turn(text, terminal_confirm):
        render(event)


def cmd_chat(args):
    from .client import connect
    session = connect()
    if args.text:
        run_turn(session, " ".join(args.text))
        return 0
    say("Nixi · Linux OS Assistant. Выход: Ctrl+D или /exit. Режим: /ask  /auto")
    while True:
        try:
            line = input("\nты › ").strip()
        except (EOFError, KeyboardInterrupt):
            say()
            return 0
        if line in ("/exit", "/quit"):
            return 0
        if line in ("/ask", "/auto"):
            session.set_mode(line[1:])
            say(f"Режим: {line[1:]}")
            continue
        if line:
            run_turn(session, line)


def cmd_setup(args):
    cfg = config.load()
    say("Настройка Nixi. Ключи сохраняются в ~/.config/femboy-os/*.key с правами 600.")
    options = ", ".join(config.PROVIDERS)
    provider = input(f"Провайдер [{options}] ({cfg['assistant']['provider']}): ").strip() or cfg["assistant"]["provider"]
    if provider not in config.PROVIDERS:
        say("Неизвестный провайдер.")
        return 2
    cfg["assistant"]["provider"] = provider
    settings = cfg["providers"][provider]
    if provider in ("openai-compat", "anthropic"):
        base = input(f"Base URL — можно указать свой прокси ({settings['base_url']}): ").strip()
        settings["base_url"] = base or settings["base_url"]
        settings["model"] = input(f"Модель ({settings['model'] or 'обязательно'}): ").strip() or settings["model"]
        key = getpass.getpass("API-ключ (ввод скрыт, Enter — оставить прежний): ").strip()
        if key:
            config.store_secret(provider, key)
    else:
        settings["model"] = input(f"Модель (необязательно, {settings['model'] or 'по умолчанию'}): ").strip() or settings["model"]
        say(f"`{settings['command']}` использует собственную авторизацию — войди в него отдельно.")
    mode = input(f"Режим [ask — спрашивать, auto — самостоятельно] ({cfg['assistant']['mode']}): ").strip()
    if mode in config.MODES:
        cfg["assistant"]["mode"] = mode
    if input("Настроить генерацию картинок? [y/N] ").strip().lower() in ("y", "д"):
        images = cfg["images"]
        images["base_url"] = input(f"Base URL ({images['base_url']}): ").strip() or images["base_url"]
        images["model"] = input(f"Модель картинок ({images['model'] or 'обязательно'}): ").strip() or images["model"]
        key = getpass.getpass("Ключ для картинок (Enter — использовать ключ провайдера): ").strip()
        if key:
            config.store_secret("images", key)
    path = config.write_config(cfg)
    say(f"Готово: {path}")
    return 0


def cmd_image(args):
    from . import images
    cfg = config.load()
    broker = Broker(cfg["assistant"]["mode"], images=images.make_generator(cfg))
    result = broker.call("generate_image", {"prompt": " ".join(args.prompt)}, terminal_confirm)
    say(result.output)
    return 0 if result.ok else 1


def cmd_undo(args):
    broker = Broker()
    if args.id is None or args.list:
        for item in broker.list_undo():
            say(item)
        return 0
    say(broker.undo(args.id))
    return 0


def cmd_audit(args):
    log = config.state_dir() / "audit.jsonl"
    if not log.is_file():
        say("Журнал пока пуст.")
        return 0
    for line in log.read_text().splitlines()[-args.n:]:
        entry = json.loads(line)
        say(f"{entry['time']}  {entry.get('tool', entry.get('event'))}  "
            f"{entry.get('decision', '')}/{entry.get('outcome', '')}  {json.dumps(entry.get('args', ''), ensure_ascii=False)[:100]}")
    return 0


# ----- learning --------------------------------------------------------------
def ask_exercise(ex, number, total):
    say(f"\n[{number}/{total}] {ex.get('q', ex.get('title', ''))}")
    if ex["type"] == "choice":
        for i, option in enumerate(ex["options"], 1):
            say(f"   {i}. {option}")
        raw = input("Номер ответа › ").strip()
        return int(raw) - 1 if raw.isdigit() else -1
    if ex["type"] == "command":
        say("   (команда не выполняется — только проверяется)")
    return input("› ")


def run_lesson(courses, progress, lesson_id):
    course, unit, lesson = learn.find_lesson(courses, lesson_id)
    say(f"\n🌸 {course['title']} · {unit['title']} · {lesson['title']}")
    graded = [ex for ex in lesson["exercises"] if ex["type"] != "read"]
    correct, number = 0, 0
    for index, ex in enumerate(lesson["exercises"]):
        if ex["type"] == "read":
            say(f"\n— {ex['title']}\n{textwrap.fill(ex['text'], 78)}")
            continue
        number += 1
        try:
            answer = ask_exercise(ex, number, len(graded))
        except (EOFError, KeyboardInterrupt):
            say("\nУрок прерван — прогресс не потерян.")
            return 1
        ok = learn.check(ex, answer)
        progress.record_answer(f"{lesson['id']}#{index}", ok)
        correct += ok
        say("   ✓ Верно!" if ok else "   ✗ Не совсем.")
        if not ok and ex.get("hint"):
            say(f"   Подсказка: {ex['hint']}")
        if ex.get("explain"):
            say("   " + textwrap.fill(ex["explain"], 76, subsequent_indent="   "))
    gained, passed = progress.finish_lesson(lesson, correct, len(graded))
    say(f"\nРезультат: {correct}/{len(graded)}. " + (f"Урок пройден! +{gained} XP 🎉" if passed else "Нужно хотя бы 70% — попробуй ещё раз, я рядом."))
    return 0


def cmd_learn(args):
    courses = learn.load_courses()
    progress = learn.Progress()
    action = args.action
    if action == "status":
        say(f"XP: {progress.data['xp']}   серия: {progress.current_streak()} дн.   сегодня: {progress.daily_xp()}/{progress.data['goal_xp']}")
        for course in courses.values():
            say(f"  {course['emoji']} {course['title']}: {progress.course_percent(course)}%")
        due = progress.due_reviews()
        if due:
            say(f"  Повторение: {len(due)} упражн. ждут (nixi learn review)")
        return 0
    if action == "list":
        for course in courses.values():
            say(f"\n{course['emoji']} {course['id']} — {course['title']}")
            for unit in course["units"]:
                lock = "" if progress.unit_unlocked(course, unit) else " 🔒"
                say(f"  {unit['title']}{lock}")
                for lesson in unit["lessons"]:
                    say(f"    [{'x' if progress.done(lesson['id']) else ' '}] {lesson['id']}  {lesson['title']}")
        return 0
    if action == "plan":
        result = learn.plan(courses, progress, args.goal, args.minutes)
        say(f"План на {args.minutes} мин:")
        if result["reviews"]:
            say(f"  повторение: {len(result['reviews'])} упражн. (nixi learn review)")
        for lesson_id in result["lessons"]:
            say(f"  урок: {lesson_id}")
        return 0
    if action == "next":
        result = learn.plan(courses, progress, args.goal, 5)
        if not result["lessons"]:
            say("Все доступные уроки пройдены — ты молодец! ✨")
            return 0
        return run_lesson(courses, progress, result["lessons"][0])
    if action == "lesson":
        if not args.target:
            say("Укажи id урока: nixi learn list")
            return 2
        try:
            course, unit, _ = learn.find_lesson(courses, args.target)
        except KeyError:
            say("Такого урока нет.")
            return 2
        if not progress.unit_unlocked(course, unit):
            say("Этот раздел откроется после предыдущих.")
            return 1
        return run_lesson(courses, progress, args.target)
    if action == "review":
        keys = progress.due_reviews()
        if not keys:
            say("Сегодня повторять нечего ✨")
            return 0
        correct = 0
        for number, key in enumerate(keys, 1):
            _, ex = learn.exercise_by_key(courses, key)
            ok = learn.check(ex, ask_exercise(ex, number, len(keys)))
            progress.record_answer(key, ok)
            correct += ok
            say("   ✓ Верно!" if ok else "   ✗ Ещё потренируемся.")
            if ex.get("explain"):
                say("   " + textwrap.fill(ex["explain"], 76, subsequent_indent="   "))
        progress.save()
        say(f"\nПовторение: {correct}/{len(keys)}")
        return 0
    return 2


def cmd_gui(args):
    import os
    os.execvp("femboy-nixi", ["femboy-nixi"] + (["--learn"] if args.learn else []))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nixi", description="Nixi — ассистент и учитель Femboy OS")
    sub = parser.add_subparsers(dest="command")
    chat = sub.add_parser("chat", help="поговорить с Nixi (по умолчанию)")
    chat.add_argument("text", nargs="*")
    sub.add_parser("setup", help="выбрать провайдера и ключи")
    image = sub.add_parser("image", help="сгенерировать картинку")
    image.add_argument("prompt", nargs="+")
    undo = sub.add_parser("undo", help="откатить запись файла, сделанную Nixi")
    undo.add_argument("id", nargs="?")
    undo.add_argument("--list", action="store_true")
    audit = sub.add_parser("audit", help="журнал действий")
    audit.add_argument("-n", type=int, default=20)
    study = sub.add_parser("learn", help="уроки в стиле Duolingo")
    study.add_argument("action", nargs="?", default="status",
                       choices=["status", "list", "plan", "next", "lesson", "review"])
    study.add_argument("target", nargs="?")
    study.add_argument("--goal", default="any")
    study.add_argument("--minutes", type=int, default=15)
    gui = sub.add_parser("gui", help="открыть окно Nixi")
    gui.add_argument("--learn", action="store_true")
    args = parser.parse_args(argv)
    handlers = {None: cmd_chat, "chat": cmd_chat, "setup": cmd_setup, "image": cmd_image, "undo": cmd_undo,
                "audit": cmd_audit, "learn": cmd_learn, "gui": cmd_gui}
    if args.command is None:
        args.text = []
    try:
        return handlers[args.command](args) or 0
    except (config.SecretError, ValueError) as error:
        say(f"✗ {error}")
        return 1
    except Exception as error:  # surface provider errors without a traceback
        from .providers import ProviderError
        if isinstance(error, ProviderError):
            say(f"✗ {error}")
            return 1
        raise


if __name__ == "__main__":
    sys.exit(main())
