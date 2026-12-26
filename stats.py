from datetime import date, timedelta
from collections import Counter


def summary(tasks):
    total = len(tasks)
    done_c = sum(1 for t in tasks if t.done)
    overdue = sum(1 for t in tasks if not t.done and t.is_overdue())
    soon = sum(1 for t in tasks if not t.done and t.is_deadline_soon())
    return {"total": total, "done": done_c, "overdue": overdue,
            "soon": soon, "left": total - done_c}


def by_priority(tasks):
    c = Counter(t.priority for t in tasks if not t.done)
    return [
        ("высокий", c.get("высокий", 0), "#ff5c5c"),
        ("средний", c.get("средний", 0), "#f1c40f"),
        ("низкий", c.get("низкий", 0), "#2ecc71"),
    ]


def done_last_days(tasks, days=7):
    res = []
    today = date.today()
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        cnt = 0
        for t in tasks:
            if t.done:
                try:
                    if t.updated_at[:10] == d.isoformat():
                        cnt += 1
                except Exception:
                    pass
        res.append((d.strftime("%d.%m"), cnt))
    return res