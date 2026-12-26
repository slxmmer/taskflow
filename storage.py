import json
import os
import csv
import shutil
from task import Task

DATA_DIR = os.path.join(
    os.getenv("APPDATA") or os.path.expanduser("~"), "TaskFlow"
)
os.makedirs(DATA_DIR, exist_ok=True)
FILE = os.path.join(DATA_DIR, "tasks.json")
BAK = FILE + ".bak"
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")


def load_tasks():
    for path in (FILE, BAK):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return [Task.from_dict(d) for d in data]
            except Exception:
                continue
    return []


def save_tasks(tasks):
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump([t.to_dict() for t in tasks], f, ensure_ascii=False, indent=2)
    if os.path.exists(FILE):
        try:
            shutil.copy2(FILE, BAK)
        except Exception:
            pass
    os.replace(tmp, FILE)


def export_csv(tasks, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Название", "Приоритет", "Срок", "Выполнена", "Повтор", "Категория"])
        for t in tasks:
            w.writerow([
                t.title, t.priority, t.deadline,
                "да" if t.done else "нет", t.repeat, t.category
            ])


def import_csv(path):
    res = []
    with open(path, "r", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            res.append(Task(
                title=row.get("Название", ""),
                priority=row.get("Приоритет", "средний"),
                deadline=row.get("Срок", ""),
                done=row.get("Выполнена", "нет").lower() in ("да", "true", "1"),
                repeat=row.get("Повтор", "нет"),
                category=row.get("Категория", "Другое"),
            ))
    return res


def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_setting(key, val):
    s = load_settings()
    s[key] = val
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception:
        pass