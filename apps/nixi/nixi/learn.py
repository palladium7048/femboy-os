"""Nixi's learning system: courses are data, grading is deterministic.

Typed-command exercises are matched against patterns and never executed. A model
may help *order* lessons, but only from ids that exist and are unlocked here.
"""
import datetime
import json
import os
from pathlib import Path
import re

from . import config

PASS_RATIO = 0.7
COURSE_DIR = Path(__file__).with_name("courses")
KINDS = ("choice", "command", "fill", "read")


class CourseError(Exception):
    pass


def load_courses(directory=None):
    courses = {}
    for path in sorted(Path(directory or COURSE_DIR).glob("*.json")):
        course = json.loads(path.read_text())
        validate_course(course)
        courses[course["id"]] = course
    return courses


def validate_course(course):
    """Fail loudly on malformed content so a bad lesson never ships."""
    seen_units, seen_lessons = set(), set()
    for unit in course["units"]:
        if unit["id"] in seen_units:
            raise CourseError(f"Duplicate unit {unit['id']}")
        for need in unit.get("requires", []):
            if need not in seen_units:
                raise CourseError(f"{unit['id']} requires {need}, which is not defined earlier")
        seen_units.add(unit["id"])
        for lesson in unit["lessons"]:
            if lesson["id"] in seen_lessons:
                raise CourseError(f"Duplicate lesson {lesson['id']}")
            seen_lessons.add(lesson["id"])
            graded = 0
            for number, ex in enumerate(lesson["exercises"]):
                where = f"{lesson['id']}#{number}"
                if ex["type"] not in KINDS:
                    raise CourseError(f"{where}: unknown exercise type")
                if ex["type"] == "choice":
                    if not 0 <= ex["answer"] < len(ex["options"]) or len(ex["options"]) < 2:
                        raise CourseError(f"{where}: bad choice answer")
                if ex["type"] in ("command", "fill"):
                    for pattern in ex["accepts"]:
                        re.compile(pattern)
                    if not any(re.fullmatch(p, normalize(ex["example"])) for p in ex["accepts"]):
                        raise CourseError(f"{where}: the example answer is not accepted by its own patterns")
                if ex["type"] != "read":
                    graded += 1
            if graded == 0:
                raise CourseError(f"{lesson['id']}: lesson has no graded exercise")


def normalize(text):
    return " ".join(text.strip().split())


def check(exercise, answer):
    kind = exercise["type"]
    if kind == "choice":
        return answer == exercise["answer"]
    if kind in ("command", "fill"):
        return any(re.fullmatch(p, normalize(str(answer))) for p in exercise["accepts"])
    return True


def lessons_of(course):
    for unit in course["units"]:
        for lesson in unit["lessons"]:
            yield unit, lesson


def find_lesson(courses, lesson_id):
    for course in courses.values():
        for unit, lesson in lessons_of(course):
            if lesson["id"] == lesson_id:
                return course, unit, lesson
    raise KeyError(lesson_id)


def today():
    return datetime.date.today()


class Progress:
    def __init__(self, path=None):
        self.path = Path(path) if path else config.state_dir() / "learn.json"
        self.data = {"xp": 0, "streak": 0, "best_streak": 0, "last_day": "", "lessons": {},
                     "mistakes": {}, "daily": {"date": "", "xp": 0}, "goal_xp": 30}
        if self.path.is_file():
            try:
                self.data.update(json.loads(self.path.read_text()))
            except (json.JSONDecodeError, OSError):
                # Keep the broken file for inspection instead of silently losing progress.
                self.path.rename(self.path.with_suffix(".broken"))

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1))
        os.chmod(tmp, 0o600)
        tmp.replace(self.path)

    def done(self, lesson_id):
        return self.data["lessons"].get(lesson_id, {}).get("done", False)

    def unit_done(self, unit):
        return all(self.done(lesson["id"]) for lesson in unit["lessons"])

    def unit_unlocked(self, course, unit):
        finished = {u["id"] for u in course["units"] if self.unit_done(u)}
        return all(need in finished for need in unit.get("requires", []))

    def available(self, course):
        for unit in course["units"]:
            if self.unit_unlocked(course, unit):
                for lesson in unit["lessons"]:
                    if not self.done(lesson["id"]):
                        yield unit, lesson

    def course_percent(self, course):
        lessons = [lesson for _, lesson in lessons_of(course)]
        return round(100 * sum(self.done(l["id"]) for l in lessons) / len(lessons))

    # ----- streak, xp ------------------------------------------------------
    def _touch_day(self, day):
        last = self.data["last_day"]
        if last == day.isoformat():
            return
        yesterday = (day - datetime.timedelta(days=1)).isoformat()
        self.data["streak"] = self.data["streak"] + 1 if last == yesterday else 1
        self.data["best_streak"] = max(self.data["best_streak"], self.data["streak"])
        self.data["last_day"] = day.isoformat()

    def current_streak(self, day=None):
        day = day or today()
        last = self.data["last_day"]
        if last in (day.isoformat(), (day - datetime.timedelta(days=1)).isoformat()):
            return self.data["streak"]
        return 0

    def daily_xp(self, day=None):
        day = (day or today()).isoformat()
        return self.data["daily"]["xp"] if self.data["daily"]["date"] == day else 0

    def finish_lesson(self, lesson, correct, total, day=None):
        """Record a finished attempt; returns (xp_gained, passed)."""
        day = day or today()
        ratio = correct / total if total else 1.0
        passed = ratio >= PASS_RATIO
        record = self.data["lessons"].setdefault(lesson["id"], {"done": False, "best": 0.0, "attempts": 0})
        record["attempts"] += 1
        record["best"] = max(record["best"], round(ratio, 2))
        gained = 0
        if passed:
            first = not record["done"]
            gained = lesson["xp"] if first else max(2, lesson["xp"] // 4)
            gained = round(gained * (0.5 + 0.5 * ratio))
            record["done"] = True
        self._touch_day(day)
        if self.data["daily"]["date"] != day.isoformat():
            self.data["daily"] = {"date": day.isoformat(), "xp": 0}
        self.data["daily"]["xp"] += gained
        self.data["xp"] += gained
        self.save()
        return gained, passed

    # ----- spaced review ----------------------------------------------------
    def record_answer(self, key, ok, day=None):
        day = day or today()
        mistakes = self.data["mistakes"]
        if not ok:
            mistakes[key] = {"due": (day + datetime.timedelta(days=1)).toordinal(), "interval": 1}
        elif key in mistakes:
            interval = mistakes[key]["interval"] * 2
            if interval >= 8:
                del mistakes[key]
            else:
                mistakes[key] = {"due": (day + datetime.timedelta(days=interval)).toordinal(), "interval": interval}

    def due_reviews(self, day=None, limit=10):
        day = (day or today()).toordinal()
        due = sorted((v["due"], k) for k, v in self.data["mistakes"].items() if v["due"] <= day)
        return [key for _, key in due[:limit]]


def exercise_by_key(courses, key):
    lesson_id, number = key.rsplit("#", 1)
    _, _, lesson = find_lesson(courses, lesson_id)
    return lesson, lesson["exercises"][int(number)]


def plan(courses, progress, goal="any", minutes=15, day=None):
    """A deterministic study plan: due reviews first, then the next unlocked lessons."""
    slots = max(1, minutes // 5)
    reviews = progress.due_reviews(day, limit=min(5, slots * 3))
    chosen = []
    pools = [courses[goal]] if goal in courses else list(courses.values())
    for course in pools:
        for _, lesson in progress.available(course):
            chosen.append(lesson["id"])
    return {"reviews": reviews, "lessons": chosen[: max(1, slots - (1 if reviews else 0))]}


def validate_ai_order(courses, progress, proposed):
    """Keep only real, unlocked, unfinished lesson ids, in the model's order."""
    allowed = {l["id"] for c in courses.values() for _, l in progress.available(c)}
    seen, result = set(), []
    for lesson_id in proposed:
        if isinstance(lesson_id, str) and lesson_id in allowed and lesson_id not in seen:
            seen.add(lesson_id)
            result.append(lesson_id)
    return result
