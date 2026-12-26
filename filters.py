def all_tasks(tasks):
    return list(tasks)


def today(tasks):
    return [t for t in tasks if t.days_left() is not None and t.days_left() <= 0]


def this_week(tasks):
    return [t for t in tasks if t.days_left() is not None and 0 <= t.days_left() <= 7]


def high_priority(tasks):
    return [t for t in tasks if t.priority == "высокий"]


def done(tasks):
    return [t for t in tasks if t.done]


def not_done(tasks):
    return [t for t in tasks if not t.done]


def progress(tasks):
    total = len(tasks)
    done_count = sum(1 for t in tasks if t.done)
    return done_count, total


def search(tasks, query):
    q = (query or "").strip().lower()
    if not q:
        return tasks
    return [t for t in tasks if q in t.title.lower()]