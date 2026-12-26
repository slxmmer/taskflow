import json
import os
import math
from datetime import date

DATA_DIR = os.path.join(
    os.getenv("APPDATA") or os.path.expanduser("~"), "TaskFlow"
)
os.makedirs(DATA_DIR, exist_ok=True)
WEIGHTS_FILE = os.path.join(DATA_DIR, "ai_weights.json")

WEIGHTS_VERSION = 2
CLASSES = ["низкий", "средний", "высокий"]
N_FEATURES = 5

DEFAULT_W = [
    [-4.5, -3.5, -2.5,  2.5, -0.5],
    [ 0.3,  0.3,  0.0, -0.3,  0.0],
    [ 4.5,  4.5,  3.0, -2.5,  1.0],
]
DEFAULT_B = [0.0, 1.0, -1.0]

URGENT_WORDS = [
    "срочно", "asap", "дедлайн", "сегодня", "завтра", "горит",
    "очень важно", "немедленно", "прямо сейчас"
]
IMPORTANT_WORDS = [
    "экзамен", "зачет", "зачёт", "сессия", "контрольная", "тест",
    "защита", "проект", "сдать", "сдача", "лабораторная", "лаба",
    "курсовая", "диплом", "собеседование", "презентация", "отчет",
    "отчёт", "реферат", "домашка", "дз", "коллоквиум"
]
LOW_WORDS = [
    "купить", "продукты", "посуда", "уборка", "позвонить", "погулять",
    "вынести", "мусор", "постирать", "приготовить", "полить",
    "разобрать", "прибраться", "помыть", "выгулять"
]

CATEGORY_RULES = {
    "Учёба": IMPORTANT_WORDS + ["конспект"],
    "Работа": ["собеседование", "презентация", "отчет", "отчёт", "встреча",
               "созвон", "клиент", "письмо", "совещание"],
    "Быт": LOW_WORDS,
}


def _load_weights():
    if os.path.exists(WEIGHTS_FILE):
        try:
            with open(WEIGHTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("version") != WEIGHTS_VERSION:
                return [row[:] for row in DEFAULT_W], DEFAULT_B[:]
            W = data.get("W")
            b = data.get("b")
            if (isinstance(W, list) and len(W) == 3 and
                    all(isinstance(row, list) and len(row) == N_FEATURES for row in W) and
                    isinstance(b, list) and len(b) == 3):
                return W, b
        except Exception:
            pass
    return [row[:] for row in DEFAULT_W], DEFAULT_B[:]


def _save_weights(W, b):
    try:
        with open(WEIGHTS_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {"version": WEIGHTS_VERSION, "W": W, "b": b},
                f, ensure_ascii=False, indent=2
            )
    except Exception:
        pass


W, B = _load_weights()


def features(title, deadline):
    title_l = (title or "").lower()
    x = []
    u = 0.0
    if deadline:
        try:
            d = date.fromisoformat(deadline)
            days = (d - date.today()).days
            if days < 0:
                u = 3.0
            elif days == 0:
                u = 3.0
            elif days == 1:
                u = 2.6
            elif days <= 3:
                u = 2.0
            elif days <= 7:
                u = 1.2
            elif days <= 14:
                u = 0.3
            else:
                u = 0.1
        except ValueError:
            u = 0.0
    x.append(u)
    x.append(1.0 if any(w in title_l for w in URGENT_WORDS) else 0.0)
    x.append(1.0 if any(w in title_l for w in IMPORTANT_WORDS) else 0.0)
    x.append(1.0 if any(w in title_l for w in LOW_WORDS) else 0.0)
    x.append(min(1.0, (title or "").count("!") / 2.0))
    return x


def _softmax(scores):
    m = max(scores)
    exps = [math.exp(s - m) for s in scores]
    total = sum(exps)
    return [e / total for e in exps]


def _scores(x):
    return [
        sum(W[k][j] * x[j] for j in range(N_FEATURES)) + B[k]
        for k in range(3)
    ]


def predict(title, deadline):
    x = features(title, deadline)
    probs = _softmax(_scores(x))
    idx = max(range(3), key=lambda k: probs[k])
    return CLASSES[idx], probs[idx], probs


def explain(title, deadline):
    x = features(title, deadline)
    probs = _softmax(_scores(x))
    idx = max(range(3), key=lambda k: probs[k])
    cls = CLASSES[idx]
    contribs = []
    tl = (title or "").lower()
    if x[0] > 0.5:
        contribs.append("близкий срок")
    uw = [w for w in URGENT_WORDS if w in tl]
    if uw:
        contribs.append("срочные: " + ", ".join(uw))
    iw = [w for w in IMPORTANT_WORDS if w in tl]
    if iw:
        contribs.append("важные: " + ", ".join(iw))
    lw = [w for w in LOW_WORDS if w in tl]
    if lw:
        contribs.append("бытовые: " + ", ".join(lw))
    if (title or "").count("!"):
        contribs.append("восклицательные знаки")
    return cls, probs[idx], contribs


def category(title):
    tl = (title or "").lower()
    for cat, words in CATEGORY_RULES.items():
        if any(w in tl for w in words):
            return cat
    if any(w in tl for w in URGENT_WORDS):
        return "Срочное"
    return "Другое"


def learn(title, deadline, correct_priority, lr=0.1):
    global W, B
    if correct_priority not in CLASSES:
        return
    x = features(title, deadline)
    probs = _softmax(_scores(x))
    target_idx = CLASSES.index(correct_priority)
    for k in range(3):
        target = 1.0 if k == target_idx else 0.0
        grad = probs[k] - target
        for j in range(N_FEATURES):
            W[k][j] -= lr * grad * x[j]
        B[k] -= lr * grad
    _save_weights(W, B)


def train_on_history(tasks, epochs=5, lr=0.05):
    global W, B
    for _ in range(epochs):
        for t in tasks:
            if t.priority not in CLASSES:
                continue
            x = features(t.title, t.deadline)
            probs = _softmax(_scores(x))
            target_idx = CLASSES.index(t.priority)
            for k in range(3):
                target = 1.0 if k == target_idx else 0.0
                grad = probs[k] - target
                for j in range(N_FEATURES):
                    W[k][j] -= lr * grad * x[j]
                B[k] -= lr * grad
    _save_weights(W, B)


def reset_weights():
    global W, B
    W = [row[:] for row in DEFAULT_W]
    B = DEFAULT_B[:]
    _save_weights(W, B)