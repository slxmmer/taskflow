from dataclasses import dataclass, field, asdict
from datetime import datetime, date, timedelta

PRIORITY_WEIGHT = {"высокий": 3, "средний": 2, "низкий": 1}


@dataclass
class Task:
    title: str
    priority: str = "средний"
    deadline: str = ""
    done: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    repeat: str = "нет"
    category: str = "Другое"
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def deadline_date(self):
        if not self.deadline:
            return None
        try:
            return datetime.strptime(self.deadline, "%Y-%m-%d").date()
        except ValueError:
            return None

    def days_left(self):
        d = self.deadline_date()
        if d is None:
            return None
        return (d - date.today()).days

    def is_deadline_soon(self, threshold=3):
        dl = self.days_left()
        return dl is not None and 0 <= dl <= threshold

    def is_overdue(self):
        dl = self.days_left()
        return dl is not None and dl < 0

    def sort_key(self):
        dl = self.days_left()
        deadline_rank = dl if dl is not None else 10**6
        return (
            self.done,
            -PRIORITY_WEIGHT.get(self.priority, 0),
            deadline_rank,
            self.created_at,
        )

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d):
        return Task(
            title=d.get("title", ""),
            priority=d.get("priority", "средний"),
            deadline=d.get("deadline", ""),
            done=bool(d.get("done", False)),
            created_at=d.get("created_at", datetime.now().isoformat()),
            repeat=d.get("repeat", "нет"),
            category=d.get("category", "Другое"),
            updated_at=d.get("updated_at", d.get("created_at", datetime.now().isoformat())),
        )

    def mark_done(self, val=True):
        self.done = val
        self.updated_at = datetime.now().isoformat()

    def next_occurrence(self):
        if self.repeat == "ежедневно":
            delta = timedelta(days=1)
        elif self.repeat == "еженедельно":
            delta = timedelta(weeks=1)
        else:
            return None
        base = self.deadline_date() or date.today()
        new_dl = (base + delta).isoformat()
        return Task(
            title=self.title, priority=self.priority, deadline=new_dl,
            done=False, repeat=self.repeat, category=self.category
        )