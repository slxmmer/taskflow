import tkinter as tk
from tkinter import ttk, font as tkfont, filedialog
import calendar
import sys
import os
from datetime import date
from task import Task
import storage
import filters
import ai
import stats

THEMES = {
    "dark": dict(
        BG="#090b10", CARD="#141822", CARD_ALT="#1e2433", BORDER="#2b3347",
        TEXT="#eef2f9", MUTED="#8a94a8", ACCENT="#5b8cff", ACCENT_HOV="#6f9bff",
        GREEN="#2ecc71", GREEN_SOFT="#153326", YELLOW="#f1c40f", YELLOW_SOFT="#383016",
        RED="#ff5c5c", RED_SOFT="#3b1b20", INPUT="#1e2433"
    ),
    "light": dict(
        BG="#f4f6fb", CARD="#ffffff", CARD_ALT="#e9eef7", BORDER="#cfd8e8",
        TEXT="#1a2130", MUTED="#6b778c", ACCENT="#3b6fe0", ACCENT_HOV="#2f5cc4",
        GREEN="#1e9e55", GREEN_SOFT="#d4f5e3", YELLOW="#b8860b", YELLOW_SOFT="#fff2b8",
        RED="#d93838", RED_SOFT="#ffdada", INPUT="#eef2f9"
    ),
}

current_theme = "dark"
BG = CARD = CARD_ALT = BORDER = TEXT = MUTED = ACCENT = ACCENT_HOV = ""
GREEN = GREEN_SOFT = YELLOW = YELLOW_SOFT = RED = RED_SOFT = INPUT = ""


def set_theme(name):
    global current_theme, BG, CARD, CARD_ALT, BORDER, TEXT, MUTED, ACCENT, ACCENT_HOV
    global GREEN, GREEN_SOFT, YELLOW, YELLOW_SOFT, RED, RED_SOFT, INPUT
    current_theme = name
    t = THEMES[name]
    BG = t["BG"]; CARD = t["CARD"]; CARD_ALT = t["CARD_ALT"]; BORDER = t["BORDER"]
    TEXT = t["TEXT"]; MUTED = t["MUTED"]; ACCENT = t["ACCENT"]; ACCENT_HOV = t["ACCENT_HOV"]
    GREEN = t["GREEN"]; GREEN_SOFT = t["GREEN_SOFT"]; YELLOW = t["YELLOW"]
    YELLOW_SOFT = t["YELLOW_SOFT"]; RED = t["RED"]; RED_SOFT = t["RED_SOFT"]; INPUT = t["INPUT"]


FONT_FAMILY = "Segoe UI"
FONT_TITLE  = (FONT_FAMILY, 16, "bold")
FONT_SUB    = (FONT_FAMILY, 9)
FONT_BOLD   = (FONT_FAMILY, 10, "bold")
FONT_NORM   = (FONT_FAMILY, 10)
FONT_SMALL  = (FONT_FAMILY, 9)
FONT_TINY   = (FONT_FAMILY, 8)
FONT_CARD   = (FONT_FAMILY, 18, "bold")

FILTERS = [
    ("all_tasks", "Все"),
    ("today", "Сегодня / Просрочено"),
    ("this_week", "На неделе"),
    ("high_priority", "Высокий"),
    ("not_done", "В работе"),
    ("done", "Выполненные"),
]

MONTHS_RU = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]
WEEKDAYS_RU = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def _resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c))) for c in rgb)


def lerp_color(c1, c2, t):
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex((r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t))


def apply_dark_titlebar(win):
    if sys.platform != "win32":
        return
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        for attr in (20, 19):
            value = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)
            )
        try:
            caption = ctypes.c_int(0x00100b09 if current_theme == "dark" else 0x00fbf6f4)
            text_col = ctypes.c_int(0x00f9f2ee if current_theme == "dark" else 0x0030211a)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 35, ctypes.byref(caption), ctypes.sizeof(caption)
            )
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 36, ctypes.byref(text_col), ctypes.sizeof(text_col)
            )
        except Exception:
            pass
    except Exception:
        pass


def fade_in(win, duration=160, steps=10):
    try:
        win.attributes("-alpha", 0.0)
    except Exception:
        return

    def step(i):
        if not win.winfo_exists():
            return
        try:
            win.attributes("-alpha", min(1.0, i / steps))
        except Exception:
            return
        if i < steps:
            win.after(max(1, duration // steps), lambda: step(i + 1))

    step(0)


class Tooltip:
    def __init__(self, widget, text_getter):
        self.widget = widget
        self.text_getter = text_getter
        self.tip = None
        self.after_id = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _schedule(self, event=None):
        self._hide()
        self.after_id = self.widget.after(350, self._show)

    def _show(self):
        text = self.text_getter()
        if not text:
            return
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(
            self.tip, text=text, bg=CARD, fg=TEXT,
            font=FONT_SMALL, bd=1, relief="solid", padx=8, pady=6,
            justify="left", wraplength=360
        ).pack()

    def _hide(self, event=None):
        if self.after_id:
            try:
                self.widget.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None
        if self.tip:
            self.tip.destroy()
            self.tip = None


class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None,
                 bg=CARD_ALT, fg=TEXT, hover_bg=None, hover_fg=None,
                 font=FONT_BOLD, pad_x=14, pad_y=6, radius=10,
                 border_color=None, parent_bg=None, **kwargs):
        if parent_bg is None:
            try:
                parent_bg = parent.cget("bg")
            except Exception:
                parent_bg = BG
        if hover_bg is None:
            hover_bg = lerp_color(bg, "#ffffff", 0.12)
        if hover_fg is None:
            hover_fg = fg

        self._font = tkfont.Font(font=font)
        w = self._font.measure(text) + pad_x * 2
        h = self._font.metrics("linespace") + pad_y * 2

        super().__init__(
            parent, width=w, height=h, bg=parent_bg,
            highlightthickness=0, bd=0, cursor="hand2", **kwargs
        )
        self.command = command
        self._bg = bg
        self._fg = fg
        self._hover_bg = hover_bg
        self._hover_fg = hover_fg
        self._radius = radius
        self._border = border_color
        self._bw = w
        self._bh = h
        self._text = text
        self._disabled = False
        self._hover_anim_id = None
        self._hover_t = 0.0

        self._draw(self._bg, self._fg, offset=0)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _points(self, x1, y1, x2, y2, r):
        return [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1
        ]

    def _draw(self, bg, fg, offset=0):
        self.delete("all")
        x1, y1 = 1, 1 + offset
        x2, y2 = self._bw - 1, self._bh - 1 + offset
        r = min(self._radius, (y2 - y1) // 2, (x2 - x1) // 2)
        outline = self._border or bg
        self.create_polygon(
            self._points(x1, y1, x2, y2, r),
            smooth=True, fill=bg, outline=outline, width=1
        )
        self.create_polygon(
            self._points(x1 + 1, y1 + 1, x2 - 1, y1 + (y2 - y1) // 2, r),
            smooth=True, fill=lerp_color(bg, "#ffffff", 0.06), outline=""
        )
        self.create_text(
            self._bw // 2, self._bh // 2 + offset,
            text=self._text, fill=fg, font=self._font
        )

    def _animate_hover(self, target_bg, target_fg, target_t):
        if self._hover_anim_id is not None:
            try:
                self.after_cancel(self._hover_anim_id)
            except Exception:
                pass
            self._hover_anim_id = None
        start_t = self._hover_t
        steps = 7
        delay = 14

        def step(i):
            if not self.winfo_exists():
                return
            t = start_t + (target_t - start_t) * (i / steps)
            self._hover_t = t
            cur_bg = lerp_color(self._bg, self._hover_bg, t)
            cur_fg = lerp_color(self._fg, self._hover_fg, t)
            self._draw(cur_bg, cur_fg)
            if i < steps:
                self._hover_anim_id = self.after(delay, lambda: step(i + 1))
            else:
                self._hover_anim_id = None

        step(0)

    def _on_enter(self, e):
        if self._disabled:
            return
        self._animate_hover(self._hover_bg, self._hover_fg, 1.0)

    def _on_leave(self, e):
        if self._disabled:
            return
        self._animate_hover(self._bg, self._fg, 0.0)

    def _on_press(self, e):
        if self._disabled:
            return
        cur_bg = lerp_color(self._bg, self._hover_bg, self._hover_t)
        cur_fg = lerp_color(self._fg, self._hover_fg, self._hover_t)
        self._draw(lerp_color(cur_bg, "#000000", 0.18), cur_fg, offset=1)

    def _on_release(self, e):
        if self._disabled:
            return
        inside = (0 <= e.x <= self._bw and 0 <= e.y <= self._bh)
        cur_bg = lerp_color(self._bg, self._hover_bg, self._hover_t)
        cur_fg = lerp_color(self._fg, self._hover_fg, self._hover_t)
        self._draw(cur_bg, cur_fg, offset=0)
        if inside and self.command:
            self.command()

    def configure_colors(self, bg=None, fg=None, hover_bg=None, hover_fg=None):
        if bg is not None:
            self._bg = bg
        if fg is not None:
            self._fg = fg
        if hover_bg is not None:
            self._hover_bg = hover_bg
        if hover_fg is not None:
            self._hover_fg = hover_fg
        self._hover_t = 0.0
        self._draw(self._bg, self._fg)


class SoftEntry(tk.Frame):
    def __init__(self, parent, width=30, bg=None, parent_bg=None, **kwargs):
        if bg is None:
            bg = INPUT
        if parent_bg is None:
            try:
                parent_bg = parent.cget("bg")
            except Exception:
                parent_bg = CARD
        super().__init__(parent, bg=BORDER, highlightthickness=0, bd=0)
        self._border_color = BORDER
        self._target_color = BORDER
        self._focus_anim = None

        self.entry = tk.Entry(
            self, width=width, bg=bg, fg=TEXT,
            insertbackground=TEXT, relief="flat", bd=0,
            font=FONT_NORM, **kwargs
        )
        self.entry.pack(fill="both", expand=True, padx=1, pady=1, ipady=5, ipadx=4)
        self.entry.bind("<FocusIn>", self._on_focus_in, add="+")
        self.entry.bind("<FocusOut>", self._on_focus_out, add="+")

    def _animate_border(self, target):
        self._target_color = target
        if self._focus_anim is not None:
            try:
                self.after_cancel(self._focus_anim)
            except Exception:
                pass
            self._focus_anim = None
        start = self._border_color
        steps = 6
        delay = 14

        def step(i):
            if not self.winfo_exists():
                return
            t = i / steps
            col = lerp_color(start, target, t)
            self._border_color = col
            self.configure(bg=col)
            if i < steps:
                self._focus_anim = self.after(delay, lambda: step(i + 1))
            else:
                self._focus_anim = None

        step(0)

    def _on_focus_in(self, e):
        self._animate_border(ACCENT)

    def _on_focus_out(self, e):
        self._animate_border(BORDER)

    def get(self):
        return self.entry.get()

    def set(self, val):
        self.entry.delete(0, "end")
        self.entry.insert(0, val or "")

    def clear(self):
        self.entry.delete(0, "end")

    def bind(self, sequence=None, func=None, add=None):
        return self.entry.bind(sequence, func, add)

    def focus_set(self):
        self.entry.focus_set()


def attach_date_mask(entry):
    def reformat(*args):
        current = entry.get()
        digits = "".join(c for c in current if c.isdigit())[:8]
        parts = []
        if len(digits) > 0:
            parts.append(digits[:4])
        if len(digits) > 4:
            parts.append(digits[4:6])
        if len(digits) > 6:
            parts.append(digits[6:8])
        formatted = "-".join(parts)
        if current != formatted:
            entry.delete(0, "end")
            entry.insert(0, formatted)
            entry.icursor("end")

    entry.bind("<KeyRelease>", reformat)
    entry.bind("<<Paste>>", lambda e: entry.after_idle(reformat))
    entry.bind("<<Cut>>", lambda e: entry.after_idle(reformat))


def parse_deadline(raw):
    raw = raw.strip()
    if not raw:
        return True, ""
    if len(raw) != 10:
        return False, "Введите дату полностью: ГГГГ-ММ-ДД (10 цифр) или оставьте поле пустым"
    try:
        date.fromisoformat(raw)
    except ValueError:
        return False, "Такой даты не существует. Проверьте месяц и день"
    return True, raw


def _center_over(parent, win, w, h):
    parent.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
    win.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")


def dark_dialog(parent, title, message, buttons):
    result = {"value": None}
    win = tk.Toplevel(parent)
    win.title(title)
    win.configure(bg=CARD)
    win.resizable(False, False)
    win.transient(parent)
    _center_over(parent, win, 400, 200)
    apply_dark_titlebar(win)
    fade_in(win, 120, 8)

    tk.Frame(win, bg=ACCENT, width=4).pack(side="left", fill="y")

    body = tk.Frame(win, bg=CARD)
    body.pack(side="left", fill="both", expand=True, padx=18, pady=14)

    tk.Label(body, text=title, bg=CARD, fg=TEXT, font=FONT_BOLD).pack(anchor="w")
    tk.Label(
        body, text=message, bg=CARD, fg=MUTED, font=FONT_SMALL,
        justify="left", wraplength=320
    ).pack(anchor="w", pady=(8, 16), fill="x")

    btn_row = tk.Frame(body, bg=CARD)
    btn_row.pack(fill="x", side="bottom")

    def choose(val):
        result["value"] = val
        win.destroy()

    for text, val, bg, hover, fg in reversed(buttons):
        b = RoundedButton(
            btn_row, text, command=lambda v=val: choose(v),
            bg=bg, fg=fg, hover_bg=hover, font=FONT_SMALL,
            pad_x=14, pad_y=6, radius=8, parent_bg=CARD
        )
        b.pack(side="right", padx=(6, 0))

    win.bind("<Escape>", lambda e: choose(buttons[-1][1]))
    win.bind("<Return>", lambda e: choose(buttons[0][1]))
    win.grab_set()
    win.wait_window()
    return result["value"]


def show_info(parent, title, message):
    dark_dialog(parent, title, message, [
        ("OK", True, ACCENT, ACCENT_HOV, "#ffffff")
    ])


def show_warning(parent, title, message):
    dark_dialog(parent, title, message, [
        ("OK", True, ACCENT, ACCENT_HOV, "#ffffff")
    ])


def show_error(parent, title, message):
    dark_dialog(parent, title, message, [
        ("OK", True, ACCENT, ACCENT_HOV, "#ffffff")
    ])


def ask_yesno(parent, title, message):
    res = dark_dialog(parent, title, message, [
        ("Да", True, ACCENT, ACCENT_HOV, "#ffffff"),
        ("Нет", False, CARD_ALT, BORDER, TEXT),
    ])
    return bool(res)


def confirm_past_date(iso_str, parent=None):
    if not iso_str:
        return True
    d = date.fromisoformat(iso_str)
    if d < date.today():
        return ask_yesno(
            parent,
            "Дата в прошлом",
            f"Срок {iso_str} уже прошёл.\nЗадача сразу будет помечена как просроченная.\n\nВсё равно добавить?"
        )
    return True


class PomodoroWindow(tk.Toplevel):
    def __init__(self, parent, task, on_finish):
        super().__init__(parent)
        self.task = task
        self.on_finish = on_finish
        self.remaining = 25 * 60
        self.running = False
        self.after_id = None

        self.title("Режим фокуса")
        self.configure(bg=CARD)
        self.resizable(False, False)
        self.transient(parent)
        _center_over(parent, self, 320, 230)
        apply_dark_titlebar(self)
        fade_in(self, 120, 8)

        tk.Label(self, text=task.title, bg=CARD, fg=MUTED, font=FONT_SMALL, wraplength=280).pack(pady=(14, 4))
        self.lbl_time = tk.Label(self, text="25:00", bg=CARD, fg=TEXT, font=(FONT_FAMILY, 38, "bold"))
        self.lbl_time.pack(pady=6)

        btns = tk.Frame(self, bg=CARD)
        btns.pack(pady=8)

        self.btn_start = RoundedButton(
            btns, "▶ Старт", self.toggle, bg=ACCENT, fg="#ffffff", hover_bg=ACCENT_HOV,
            font=FONT_SMALL, pad_x=14, pad_y=6, radius=9, parent_bg=CARD
        )
        self.btn_start.pack(side="left", padx=4)

        RoundedButton(
            btns, "↺ Сброс", self.reset, bg=CARD_ALT, fg=TEXT, hover_bg=BORDER,
            font=FONT_SMALL, pad_x=14, pad_y=6, radius=9, parent_bg=CARD
        ).pack(side="left", padx=4)

        self.protocol("WM_DELETE_WINDOW", self._close)

    def _update_label(self):
        m, s = divmod(self.remaining, 60)
        self.lbl_time.config(text=f"{m:02d}:{s:02d}")

    def toggle(self):
        if self.running:
            self.running = False
            if self.after_id:
                try:
                    self.after_cancel(self.after_id)
                except Exception:
                    pass
                self.after_id = None
        else:
            self.running = True
            self._tick()

    def _tick(self):
        if not self.running:
            return
        self.remaining -= 1
        self._update_label()
        if self.remaining <= 0:
            self.running = False
            self.on_finish(self.task)
            self.destroy()
            return
        self.after_id = self.after(1000, self._tick)

    def reset(self):
        self.running = False
        if self.after_id:
            try:
                self.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None
        self.remaining = 25 * 60
        self._update_label()

    def _close(self):
        self.running = False
        if self.after_id:
            try:
                self.after_cancel(self.after_id)
            except Exception:
                pass
        self.destroy()


class CalendarPopup(tk.Toplevel):
    def __init__(self, parent_widget, initial_date, on_select):
        super().__init__(parent_widget)
        self.on_select = on_select
        self.selected = initial_date
        self.current = initial_date or date.today()
        self.view_year = self.current.year
        self.view_month = self.current.month

        self.overrideredirect(True)
        self.configure(bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        self.attributes("-topmost", True)

        x = parent_widget.winfo_rootx()
        y = parent_widget.winfo_rooty() + parent_widget.winfo_height() + 4
        self.geometry(f"+{x}+{y}")

        self._build()
        self._render_days()

        self.lift()
        self.focus_force()
        self.bind("<Escape>", lambda e: self.close())
        self.bind_all("<ButtonPress-1>", self._on_global_click, add="+")

    def _build(self):
        header = tk.Frame(self, bg=CARD)
        header.pack(fill="x", padx=8, pady=(8, 4))

        RoundedButton(header, "◀", self.prev_month, bg=CARD, fg=MUTED,
                      hover_bg=CARD_ALT, hover_fg=TEXT, font=FONT_BOLD,
                      pad_x=8, pad_y=3, radius=6, parent_bg=CARD).pack(side="left")

        self.lbl_month = tk.Label(header, bg=CARD, fg=TEXT, font=FONT_BOLD)
        self.lbl_month.pack(side="left", expand=True)

        RoundedButton(header, "▶", self.next_month, bg=CARD, fg=MUTED,
                      hover_bg=CARD_ALT, hover_fg=TEXT, font=FONT_BOLD,
                      pad_x=8, pad_y=3, radius=6, parent_bg=CARD).pack(side="right")

        wk = tk.Frame(self, bg=CARD)
        wk.pack(fill="x", padx=8)
        for i, name in enumerate(WEEKDAYS_RU):
            fg = RED if i >= 5 else MUTED
            tk.Label(wk, text=name, width=4, bg=CARD, fg=fg, font=FONT_SMALL).grid(
                row=0, column=i, padx=1, pady=4
            )

        self.days_frame = tk.Frame(self, bg=CARD)
        self.days_frame.pack(padx=8, pady=(0, 8))

        bottom = tk.Frame(self, bg=CARD_ALT)
        bottom.pack(fill="x")
        RoundedButton(bottom, "Сегодня", self.pick_today, bg=CARD_ALT, fg=TEXT,
                      hover_bg=BORDER, font=FONT_SMALL, pad_x=10, pad_y=4,
                      radius=6, parent_bg=CARD_ALT).pack(side="left", padx=6, pady=5)
        RoundedButton(bottom, "Очистить", self.clear_date, bg=CARD_ALT, fg=RED,
                      hover_bg=RED_SOFT, hover_fg="#ff9b9b", font=FONT_SMALL,
                      pad_x=10, pad_y=4, radius=6, parent_bg=CARD_ALT).pack(side="right", padx=6, pady=5)

    def _render_days(self):
        for w in self.days_frame.winfo_children():
            w.destroy()
        self.lbl_month.config(text=f"{MONTHS_RU[self.view_month - 1]} {self.view_year}")
        cal = calendar.Calendar(firstweekday=0)
        weeks = cal.monthdayscalendar(self.view_year, self.view_month)
        today = date.today()

        for r, week in enumerate(weeks):
            for c, day in enumerate(week):
                if day == 0:
                    tk.Label(self.days_frame, text="", width=4, bg=CARD).grid(row=r, column=c, padx=1, pady=1)
                    continue
                d = date(self.view_year, self.view_month, day)
                is_today = (d == today)
                is_selected = (self.selected is not None and d == self.selected)
                bg = CARD
                fg = RED if c >= 5 else TEXT
                if is_today:
                    bg = CARD_ALT
                    fg = ACCENT
                if is_selected:
                    bg = ACCENT
                    fg = "#ffffff"
                tk.Button(
                    self.days_frame, text=str(day), width=3,
                    bg=bg, fg=fg, activebackground=ACCENT_HOV, activeforeground="#ffffff",
                    relief="flat", bd=0, cursor="hand2",
                    font=(FONT_FAMILY, 9, "bold" if (is_selected or is_today) else "normal"),
                    command=lambda dd=d: self.pick_day(dd)
                ).grid(row=r, column=c, padx=1, pady=1)

    def prev_month(self):
        if self.view_month == 1:
            self.view_month, self.view_year = 12, self.view_year - 1
        else:
            self.view_month -= 1
        self._render_days()

    def next_month(self):
        if self.view_month == 12:
            self.view_month, self.view_year = 1, self.view_year + 1
        else:
            self.view_month += 1
        self._render_days()

    def pick_today(self):
        self.pick_day(date.today())

    def pick_day(self, d):
        self.on_select(d.isoformat())
        self.close()

    def clear_date(self):
        self.on_select("")
        self.close()

    def _on_global_click(self, event):
        widget = self.winfo_containing(event.x_root, event.y_root)
        w = widget
        while w is not None:
            if w == self:
                return
            w = w.master
        self.close()

    def close(self):
        try:
            self.unbind_all("<ButtonPress-1>")
        except Exception:
            pass
        self.destroy()


class DateEntry(tk.Frame):
    def __init__(self, parent, width=12, bg=CARD):
        super().__init__(parent, bg=bg)
        self.input = SoftEntry(self, width=width, parent_bg=bg)
        self.input.pack(side="left")

        self.btn = RoundedButton(
            self, "📅", self.open_calendar,
            bg=CARD_ALT, fg=TEXT, hover_bg=BORDER,
            font=FONT_SMALL, pad_x=9, pad_y=4, radius=8, parent_bg=bg
        )
        self.btn.pack(side="left", padx=(4, 0))

        attach_date_mask(self.input.entry)
        self._popup = None
        self.on_change = None

        self.input.entry.bind("<KeyRelease>", lambda e: self._notify_change(), add="+")
        self.input.entry.bind("<<Paste>>", lambda e: self.after_idle(self._notify_change), add="+")
        self.input.entry.bind("<<Cut>>", lambda e: self.after_idle(self._notify_change), add="+")

    def _notify_change(self):
        if self.on_change:
            self.on_change()

    def get(self):
        return self.input.get()

    def set(self, value):
        self.input.set(value)

    def clear(self):
        self.input.clear()

    def bind(self, sequence=None, func=None, add=None):
        return self.input.bind(sequence, func, add)

    def open_calendar(self):
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.close()
            return
        raw = self.input.get().strip()
        initial = None
        try:
            if len(raw) == 10:
                initial = date.fromisoformat(raw)
        except ValueError:
            initial = None
        self._popup = CalendarPopup(self, initial, self._on_pick)

    def _on_pick(self, iso_str):
        self.input.set(iso_str)
        self._popup = None
        self._notify_change()


class StatCard(tk.Frame):
    def __init__(self, parent, title, color, pulse_when_positive=False):
        super().__init__(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        self.color = color
        self.pulse_when_positive = pulse_when_positive
        self._pulse_val = 0
        self._pulsing = False
        self._pulse_dir = 1

        self.bar = tk.Frame(self, bg=color, width=4)
        self.bar.pack(side="left", fill="y")
        self.bar.pack_propagate(False)

        body = tk.Frame(self, bg=CARD)
        body.pack(side="left", fill="both", expand=True, padx=12, pady=8)

        tk.Label(body, text=title.upper(), bg=CARD, fg=MUTED, font=(FONT_FAMILY, 8, "bold")).pack(anchor="w")
        self.value_lbl = tk.Label(body, text="0", bg=CARD, fg=TEXT, font=FONT_CARD)
        self.value_lbl.pack(anchor="w")

    def set(self, value):
        self.value_lbl.config(text=str(value))
        if self.pulse_when_positive:
            if value > 0 and not self._pulsing:
                self._pulsing = True
                self._pulse_step()
            elif value == 0 and self._pulsing:
                self._pulsing = False
                self.bar.configure(bg=self.color)

    def _pulse_step(self):
        if not self._pulsing or not self.winfo_exists():
            return
        self._pulse_val += self._pulse_dir * 0.08
        if self._pulse_val >= 1.0:
            self._pulse_val = 1.0
            self._pulse_dir = -1
        elif self._pulse_val <= 0.0:
            self._pulse_val = 0.0
            self._pulse_dir = 1
        t = (1 - abs(self._pulse_val - 0.5) * 2) * 0.5
        self.bar.configure(bg=lerp_color(self.color, "#ff9b9b", t))
        self.value_lbl.configure(fg=lerp_color(TEXT, "#ffb3b3", t))
        self.after(45, self._pulse_step)


class ModernProgress(tk.Canvas):
    def __init__(self, parent, width=170, height=12):
        super().__init__(parent, width=width, height=height, bg=CARD, highlightthickness=0)
        self.w = width
        self.h = height
        self.pct = 0.0
        self.target_pct = 0.0
        self._anim_id = None
        self._draw()

    def set(self, pct):
        self.target_pct = max(0.0, min(100.0, float(pct)))
        if self._anim_id is None:
            self._animate()

    def _animate(self):
        if not self.winfo_exists():
            return
        diff = self.target_pct - self.pct
        if abs(diff) < 0.4:
            self.pct = self.target_pct
            self._draw()
            self._anim_id = None
            return
        self.pct += diff * 0.18
        self._draw()
        self._anim_id = self.after(16, self._animate)

    def _draw(self):
        self.delete("all")
        r = self.h // 2
        self.create_rounded_rect(0, 0, self.w, self.h, r, fill=CARD_ALT, outline="")
        fill_w = int(self.w * self.pct / 100)
        if fill_w > 4:
            color = GREEN if self.pct >= 70 else (YELLOW if self.pct >= 35 else ACCENT)
            self.create_rounded_rect(0, 0, fill_w, self.h, min(r, fill_w // 2), fill=color, outline="")

    def create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)


class TaskFlowApp:
    def __init__(self, root):
        self.root = root
        try:
            root.iconbitmap(_resource_path("icon.ico"))
        except Exception:
            pass

        settings = storage.load_settings()
        set_theme(settings.get("theme", "dark"))

        self.root.title("TaskFlow — умный список дел")
        self.root.geometry("1040x760")
        self.root.minsize(920, 660)
        self.root.configure(bg=BG)

        self.tasks = storage.load_tasks()
        self.current_filter = "all_tasks"
        self.search_query = ""
        self.sort_mode = "smart"
        self.sort_col = None
        self.sort_reverse = False

        self.selected_priority = "средний"
        self.priority_overridden = False
        self._ai_after_id = None
        self.undo_stack = []

        self.priority_buttons = {}
        self.filter_buttons = {}

        apply_dark_titlebar(self.root)
        self._setup_styles()
        self._build_ui()
        self.refresh()
        fade_in(self.root, 180, 10)

        self.root.bind("<Control-n>", self._hotkey_new)
        self.root.bind("<Control-f>", self._hotkey_find)
        self.root.bind("<Control-z>", lambda e: self.undo())

        self.root.after(400, self._startup_reminder)

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        # Notebook без белой рамки
        style.configure(
            "TNotebook",
            background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0),
            bordercolor=BG, lightcolor=BG, darkcolor=BG
        )
        style.layout("TNotebook", [("TNotebook.client", {"sticky": "nswe"})])

        style.configure(
            "TNotebook.Tab",
            background=CARD, foreground=MUTED,
            padding=(14, 8), font=FONT_BOLD, borderwidth=0,
            bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
            focuscolor=ACCENT
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", ACCENT)],
            foreground=[("selected", "#ffffff")],
            bordercolor=[("selected", ACCENT)],
            lightcolor=[("selected", ACCENT)],
            darkcolor=[("selected", ACCENT)],
            expand=[("selected", (0, 0, 0, 0))]
        )

        # Treeview без светлых рамок
        style.configure(
            "Modern.Treeview",
            background=CARD, fieldbackground=CARD, foreground=TEXT,
            rowheight=36, borderwidth=0, font=FONT_NORM,
            bordercolor=CARD, lightcolor=CARD, darkcolor=CARD
        )
        style.configure(
            "Modern.Treeview.Heading",
            background=CARD_ALT, foreground=MUTED,
            relief="flat", borderwidth=0, font=(FONT_FAMILY, 9, "bold"),
            padding=(8, 8),
            bordercolor=CARD_ALT, lightcolor=CARD_ALT, darkcolor=CARD_ALT
        )
        style.map(
            "Modern.Treeview",
            background=[("selected", ACCENT)],
            foreground=[("selected", "#ffffff")],
            bordercolor=[("focus", CARD), ("!focus", CARD)],
            lightcolor=[("focus", CARD), ("!focus", CARD)],
            darkcolor=[("focus", CARD), ("!focus", CARD)]
        )
        style.map("Modern.Treeview.Heading", background=[("active", BORDER)])

        # Тёмный Combobox без белой обводки
        style.configure(
            "Dark.TCombobox",
            fieldbackground=INPUT, background=CARD_ALT,
            foreground=TEXT, arrowcolor=TEXT,
            bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
            borderwidth=1, relief="flat", padding=4
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", INPUT), ("disabled", CARD)],
            background=[("active", BORDER), ("readonly", CARD_ALT)],
            foreground=[("readonly", TEXT)],
            bordercolor=[("focus", ACCENT), ("active", BORDER)],
            lightcolor=[("focus", ACCENT), ("active", BORDER)],
            darkcolor=[("focus", ACCENT), ("active", BORDER)],
            arrowcolor=[("active", ACCENT), ("readonly", TEXT)]
        )

        # Тёмный скроллбар
        style.configure(
            "Dark.Vertical.TScrollbar",
            background=CARD_ALT, troughcolor=CARD,
            bordercolor=CARD, darkcolor=CARD, lightcolor=CARD,
            arrowcolor=MUTED, relief="flat", borderwidth=0, arrowsize=14
        )
        style.map(
            "Dark.Vertical.TScrollbar",
            background=[("active", BORDER), ("pressed", ACCENT)],
            arrowcolor=[("active", TEXT)]
        )

    def _build_ui(self):
        self.root.option_add("*TCombobox*Listbox.background", INPUT)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        self.root.option_add("*TCombobox*Listbox.borderWidth", 0)

        self.priority_buttons = {}
        self.filter_buttons = {}

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self.tab_tasks = tk.Frame(self.notebook, bg=BG)
        self.tab_stats = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(self.tab_tasks, text="Задачи")
        self.notebook.add(self.tab_stats, text="Статистика")

        self._build_header(self.tab_tasks)
        self._build_stats_cards(self.tab_tasks)
        self._build_form(self.tab_tasks)
        self._build_toolbar(self.tab_tasks)
        self._build_table(self.tab_tasks)
        self._build_statusbar(self.tab_tasks)
        self._build_stats_tab(self.tab_stats)

    def _build_header(self, parent):
        header = tk.Frame(parent, bg=BG)
        header.pack(fill="x", padx=18, pady=(14, 6))

        tk.Label(header, text="⚡ TaskFlow", bg=BG, fg=TEXT, font=FONT_TITLE).pack(side="left")
        tk.Label(header, text="  умный список дел с приоритетами",
                 bg=BG, fg=MUTED, font=FONT_SUB).pack(side="left", pady=(6, 0))

        tk.Label(header, text=date.today().strftime("%d.%m.%Y"),
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(side="right", padx=(8, 0), pady=(6, 0))

        RoundedButton(
            header, "📥 CSV", self.import_csv,
            bg=CARD, fg=TEXT, hover_bg=CARD_ALT, font=FONT_SMALL,
            pad_x=10, pad_y=5, radius=9, parent_bg=BG
        ).pack(side="right", padx=2, pady=(2, 0))

        RoundedButton(
            header, "📤 CSV", self.export_csv,
            bg=CARD, fg=TEXT, hover_bg=CARD_ALT, font=FONT_SMALL,
            pad_x=10, pad_y=5, radius=9, parent_bg=BG
        ).pack(side="right", padx=2, pady=(2, 0))

        icon = "☀" if current_theme == "dark" else "🌙"
        RoundedButton(
            header, icon, self.toggle_theme,
            bg=CARD, fg=YELLOW, hover_bg=CARD_ALT, font=FONT_SMALL,
            pad_x=10, pad_y=5, radius=9, parent_bg=BG
        ).pack(side="right", padx=2, pady=(2, 0))

    def _build_stats_cards(self, parent):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", padx=18, pady=6)

        self.card_total = StatCard(row, "Всего", ACCENT)
        self.card_done = StatCard(row, "Выполнено", GREEN)
        self.card_left = StatCard(row, "Осталось", YELLOW)
        self.card_over = StatCard(row, "Просрочено", RED, pulse_when_positive=True)

        for c in (self.card_total, self.card_done, self.card_left, self.card_over):
            c.pack(side="left", fill="x", expand=True, padx=(0, 8))

        prog_box = tk.Frame(row, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        prog_box.pack(side="left", fill="y")
        inner = tk.Frame(prog_box, bg=CARD)
        inner.pack(padx=12, pady=8)

        tk.Label(inner, text="ПРОГРЕСС", bg=CARD, fg=MUTED,
                 font=(FONT_FAMILY, 8, "bold")).pack(anchor="w")
        self.progress_bar = ModernProgress(inner, width=160, height=12)
        self.progress_bar.pack(pady=(4, 2))
        self.progress_label = tk.Label(inner, text="0 / 0", bg=CARD, fg=TEXT, font=FONT_SMALL)
        self.progress_label.pack(anchor="w")

    def _build_form(self, parent):
        self.form_card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        self.form_card.pack(fill="x", padx=18, pady=6)

        head = tk.Frame(self.form_card, bg=CARD)
        head.pack(fill="x", padx=14, pady=(8, 0))

        tk.Label(head, text="Новая задача", bg=CARD, fg=MUTED, font=FONT_BOLD).pack(side="left")

        self.btn_collapse = RoundedButton(
            head, "▾ Свернуть", self._toggle_form,
            bg=CARD, fg=MUTED, hover_bg=CARD_ALT, hover_fg=TEXT,
            font=FONT_TINY, pad_x=8, pad_y=2, radius=6, parent_bg=CARD
        )
        self.btn_collapse.pack(side="right")

        self.btn_expand = RoundedButton(
            head, "＋ Новая задача", self._toggle_form,
            bg=ACCENT, fg="#ffffff", hover_bg=ACCENT_HOV,
            font=FONT_SMALL, pad_x=10, pad_y=3, radius=8, parent_bg=CARD
        )

        self.form_body = tk.Frame(self.form_card, bg=CARD)
        self.form_body.pack(fill="x", padx=14, pady=(4, 12))
        self.form_expanded = True

        top = tk.Frame(self.form_body, bg=CARD)
        top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text="Задача", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(0, 8))
        self.entry_title = SoftEntry(top, width=42, parent_bg=CARD)
        self.entry_title.pack(side="left", fill="x", expand=True)
        self.entry_title.bind("<Return>", lambda e: self.add_task())
        self.entry_title.bind("<KeyRelease>", self._schedule_ai_predict, add="+")

        RoundedButton(
            top, "＋ Добавить", self.add_task,
            bg=ACCENT, fg="#ffffff", hover_bg=ACCENT_HOV,
            font=FONT_BOLD, pad_x=14, pad_y=7, radius=10, parent_bg=CARD
        ).pack(side="left", padx=(10, 0))

        row2 = tk.Frame(self.form_body, bg=CARD)
        row2.pack(fill="x", pady=4)

        tk.Label(row2, text="Приоритет:", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(0, 6))
        for p, label, color in [
            ("низкий", "Низкий", GREEN),
            ("средний", "Средний", YELLOW),
            ("высокий", "Высокий", RED),
        ]:
            btn = RoundedButton(
                row2, label, lambda pp=p: self._set_priority(pp, manual=True),
                bg=CARD_ALT, fg=color, hover_bg=BORDER,
                font=FONT_SMALL, pad_x=12, pad_y=5, radius=9, parent_bg=CARD
            )
            btn.pack(side="left", padx=(0, 6))
            self.priority_buttons[p] = btn

        self.lbl_ai = tk.Label(row2, text="🤖 ИИ: ...", bg=CARD, fg=MUTED, font=FONT_TINY)
        self.lbl_ai.pack(side="left", padx=(8, 0))

        RoundedButton(
            row2, "Авто", self._reset_to_ai,
            bg=CARD, fg=ACCENT, hover_bg=CARD_ALT, hover_fg=TEXT,
            font=FONT_TINY, pad_x=8, pad_y=3, radius=7, parent_bg=CARD
        ).pack(side="left", padx=(4, 0))

        RoundedButton(
            row2, "↻ Обучить ИИ", self.retrain_ai,
            bg=CARD, fg=GREEN, hover_bg=GREEN_SOFT, hover_fg="#8fe3b0",
            font=FONT_TINY, pad_x=8, pad_y=3, radius=7, parent_bg=CARD
        ).pack(side="left", padx=(4, 0))

        RoundedButton(
            row2, "Сброс ИИ", self.reset_ai,
            bg=CARD, fg=RED, hover_bg=RED_SOFT, hover_fg="#ff9b9b",
            font=FONT_TINY, pad_x=8, pad_y=3, radius=7, parent_bg=CARD
        ).pack(side="left", padx=(4, 0))

        self._ai_tooltip = Tooltip(self.lbl_ai, lambda: getattr(self, "_ai_explain_text", ""))

        row3 = tk.Frame(self.form_body, bg=CARD)
        row3.pack(fill="x", pady=4)

        tk.Label(row3, text="Срок:", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(0, 6))
        self.date_deadline = DateEntry(row3, width=12, bg=CARD)
        self.date_deadline.pack(side="left")
        self.date_deadline.bind("<Return>", lambda e: self.add_task())
        self.date_deadline.on_change = self._schedule_ai_predict

        tk.Label(row3, text="  Повтор:", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(12, 6))
        self.combo_repeat = ttk.Combobox(
            row3, values=["нет", "ежедневно", "еженедельно"],
            state="readonly", width=13, font=FONT_SMALL, style="Dark.TCombobox"
        )
        self.combo_repeat.set("нет")
        self.combo_repeat.pack(side="left")

        tk.Label(row3, text="  Категория:", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(12, 6))
        self.combo_category = ttk.Combobox(
            row3, values=["Авто", "Учёба", "Работа", "Быт", "Срочное", "Другое"],
            state="readonly", width=11, font=FONT_SMALL, style="Dark.TCombobox"
        )
        self.combo_category.set("Авто")
        self.combo_category.pack(side="left")

        self._set_priority("средний", manual=False)
        self._ai_predict()

    def _toggle_form(self):
        if self.form_expanded:
            self.form_body.pack_forget()
            self.btn_collapse.pack_forget()
            self.btn_expand.pack(side="right")
            self.form_expanded = False
        else:
            self.btn_expand.pack_forget()
            self.btn_collapse.pack(side="right")
            self.form_body.pack(fill="x", padx=14, pady=(4, 12))
            self.form_expanded = True
            self.entry_title.focus_set()

    def _reset_to_ai(self):
        self.priority_overridden = False
        self._ai_predict()

    def _set_priority(self, p, manual=False):
        self.selected_priority = p
        if manual:
            self.priority_overridden = True
            self.lbl_ai.config(text="🤖 ИИ запомнит ваш выбор")
        colors = {"низкий": GREEN, "средний": YELLOW, "высокий": RED}
        for key, btn in self.priority_buttons.items():
            if key == p:
                btn.configure_colors(bg=colors[key], fg="#10131a",
                                     hover_bg=lerp_color(colors[key], "#ffffff", 0.15))
            else:
                btn.configure_colors(bg=CARD_ALT, fg=colors[key], hover_bg=BORDER)

    def _schedule_ai_predict(self, event=None):
        if self._ai_after_id is not None:
            try:
                self.root.after_cancel(self._ai_after_id)
            except Exception:
                pass
        self._ai_after_id = self.root.after(180, self._ai_predict)

    def _ai_predict(self):
        self._ai_after_id = None
        if not hasattr(self, "lbl_ai"):
            return
        title = self.entry_title.get().strip()
        deadline = self.date_deadline.get().strip()
        pr, conf, contribs = ai.explain(title, deadline)
        conf_pct = int(conf * 100)
        if contribs:
            self._ai_explain_text = f"Приоритет: {pr} ({conf_pct}%)\nФакторы: " + ", ".join(contribs)
        else:
            self._ai_explain_text = f"Приоритет: {pr} ({conf_pct}%)\nФакторы: явных признаков нет"
        if not self.priority_overridden:
            self._set_priority(pr, manual=False)
            self.lbl_ai.config(text=f"🤖 ИИ: {pr} ({conf_pct}%) ▸")
        else:
            self.lbl_ai.config(text=f"🤖 ИИ: {pr} ({conf_pct}%) ▸ (вы вручную)")

    def retrain_ai(self):
        ai.train_on_history(self.tasks)
        self.save_and_refresh()
        show_info(self.root, "ИИ обучен", "Веса модели обновлены на основе ваших задач.")

    def reset_ai(self):
        ai.reset_weights()
        self._ai_predict()
        show_info(self.root, "ИИ сброшен", "Веса возвращены к заводским значениям.")

    def _build_toolbar(self, parent):
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", padx=18, pady=(10, 4))

        tk.Label(bar, text="Фильтр:", bg=BG, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(0, 4))
        for key, label in FILTERS:
            btn = RoundedButton(
                bar, label, lambda k=key: self._set_filter(k),
                bg=CARD, fg=MUTED, hover_bg=CARD_ALT, hover_fg=TEXT,
                font=FONT_SMALL, pad_x=10, pad_y=5, radius=9, parent_bg=BG
            )
            btn.pack(side="left", padx=2)
            self.filter_buttons[key] = btn

        self._apply_filter_style("all_tasks")

        tk.Label(bar, text="Поиск:", bg=BG, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(12, 4))
        self.search_entry = SoftEntry(bar, width=18, parent_bg=BG)
        self.search_entry.pack(side="left", ipady=1)
        self.search_entry.bind("<KeyRelease>", self._on_search, add="+")
        self.search_entry.set(self.search_query)

        RoundedButton(
            bar, "↕ Умная", self._reset_smart_sort,
            bg=CARD, fg=ACCENT, hover_bg=CARD_ALT, hover_fg=TEXT,
            font=FONT_SMALL, pad_x=9, pad_y=5, radius=9, parent_bg=BG
        ).pack(side="left", padx=(8, 0))

        RoundedButton(
            bar, "▶ Фокус", self.start_pomodoro,
            bg=CARD, fg=YELLOW, hover_bg=YELLOW_SOFT, hover_fg="#ffe08a",
            font=FONT_SMALL, pad_x=9, pad_y=5, radius=9, parent_bg=BG
        ).pack(side="right", padx=2)

        RoundedButton(
            bar, "🗑 Удалить", self.delete_task,
            bg=CARD, fg=RED, hover_bg=RED_SOFT, hover_fg="#ff9b9b",
            font=FONT_SMALL, pad_x=10, pad_y=5, radius=9, parent_bg=BG
        ).pack(side="right", padx=2)

        RoundedButton(
            bar, "✎ Изменить", self.edit_task,
            bg=CARD, fg=TEXT, hover_bg=CARD_ALT,
            font=FONT_SMALL, pad_x=10, pad_y=5, radius=9, parent_bg=BG
        ).pack(side="right", padx=2)

        RoundedButton(
            bar, "✓ Выполнено", self.mark_done,
            bg=CARD, fg=GREEN, hover_bg=GREEN_SOFT, hover_fg="#8fe3b0",
            font=FONT_SMALL, pad_x=10, pad_y=5, radius=9, parent_bg=BG
        ).pack(side="right", padx=2)

    def _on_search(self, event=None):
        self.search_query = self.search_entry.get().strip()
        self.refresh()

    def _reset_smart_sort(self):
        self.sort_mode = "smart"
        self.sort_col = None
        self.sort_reverse = False
        self.refresh()

    def _apply_filter_style(self, key):
        for k, btn in self.filter_buttons.items():
            if k == key:
                btn.configure_colors(bg=ACCENT, fg="#ffffff", hover_bg=ACCENT_HOV, hover_fg="#ffffff")
            else:
                btn.configure_colors(bg=CARD, fg=MUTED, hover_bg=CARD_ALT, hover_fg=TEXT)

    def _set_filter(self, key):
        self.current_filter = key
        self._apply_filter_style(key)
        self.refresh()

    def _build_table(self, parent):
        wrapper = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        wrapper.pack(fill="both", expand=True, padx=18, pady=6)

        columns = ("title", "priority", "deadline", "category", "status")
        self.tree = ttk.Treeview(
            wrapper, columns=columns, show="headings",
            style="Modern.Treeview", height=14, selectmode="extended"
        )
        for col, txt, w, anc in [
            ("title", "ЗАДАЧА", 300, "w"),
            ("priority", "ПРИОРИТЕТ", 100, "center"),
            ("deadline", "СРОК", 100, "center"),
            ("category", "КАТЕГОРИЯ", 110, "center"),
            ("status", "СТАТУС", 150, "center"),
        ]:
            self.tree.heading(col, text=txt, command=lambda c=col: self.sort_by(c))
            self.tree.column(col, width=w, anchor=anc)

        self.tree.tag_configure("normal", background=CARD, foreground=TEXT)
        self.tree.tag_configure("overdue", background=RED_SOFT, foreground="#ff9b9b")
        self.tree.tag_configure("soon", background=YELLOW_SOFT, foreground="#ffe08a")
        self.tree.tag_configure("done", background=GREEN_SOFT, foreground="#8fe3b0")

        self.tree.pack(side="left", fill="both", expand=True, padx=(1, 0), pady=1)

        scroll = ttk.Scrollbar(
            wrapper, orient="vertical", command=self.tree.yview,
            style="Dark.Vertical.TScrollbar"
        )
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y", padx=(0, 1), pady=1)

        self.tree.bind("<Double-1>", lambda e: self.edit_task())
        self.tree.bind("<Button-3>", self._on_right_click)
        self.tree.bind("<Control-a>", self._select_all)
        self.tree.bind("<Delete>", lambda e: self.delete_task())
        self.tree.bind("<space>", lambda e: self.mark_done())

    def _update_headings(self):
        base = {"title": "ЗАДАЧА", "priority": "ПРИОРИТЕТ", "deadline": "СРОК",
                "category": "КАТЕГОРИЯ", "status": "СТАТУС"}
        for col, txt in base.items():
            t = txt
            if self.sort_mode != "smart" and col == self.sort_col:
                t += " ▼" if self.sort_reverse else " ▲"
            self.tree.heading(col, text=t, command=lambda c=col: self.sort_by(c))

    def sort_by(self, col):
        if self.sort_mode == col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_mode = col
            self.sort_col = col
            self.sort_reverse = False
        self.refresh()

    def _on_right_click(self, event):
        row_id = self.tree.identify_row(event.y)
        if row_id:
            if row_id not in self.tree.selection():
                self.tree.selection_set(row_id)
            self.tree.focus(row_id)

        menu = tk.Menu(
            self.root, tearoff=0, bg=CARD, fg=TEXT,
            activebackground=ACCENT, activeforeground="#ffffff",
            disabledforeground=MUTED, bd=1, relief="solid", font=FONT_SMALL
        )
        sel_tasks = self._selected_tasks()
        if sel_tasks:
            all_done = all(t.done for t in sel_tasks)
            menu.add_command(label="↺ Вернуть в работу" if all_done else "✓ Отметить выполненным",
                             command=self.mark_done)
            menu.add_command(label="✎ Изменить", command=self.edit_task,
                             state="normal" if len(sel_tasks) == 1 else "disabled")
            menu.add_command(label="▶ Фокус (25 мин)", command=self.start_pomodoro,
                             state="normal" if len(sel_tasks) == 1 else "disabled")
            menu.add_command(label="🗑 Удалить", command=self.delete_task)
            menu.add_separator()
        menu.add_command(label="☑ Выделить все", command=self._select_all)
        menu.add_command(label="📤 Экспорт CSV", command=self.export_csv)
        menu.add_command(label="📥 Импорт CSV", command=self.import_csv)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _select_all(self, event=None):
        children = self.tree.get_children()
        if children:
            self.tree.selection_set(children)
        return "break"

    def _build_statusbar(self, parent):
        self.status = tk.Label(parent, text="", bg=BG, fg=MUTED, font=FONT_SMALL, anchor="w")
        self.status.pack(fill="x", padx=18, pady=(0, 10))

    def _build_stats_tab(self, parent):
        self.stats_canvas = tk.Canvas(parent, bg=CARD, highlightthickness=0)
        self.stats_canvas.pack(fill="both", expand=True, padx=18, pady=14)
        self.stats_canvas.bind("<Configure>", lambda e: self._draw_stats())

    def _draw_stats(self):
        if not hasattr(self, "stats_canvas"):
            return
        c = self.stats_canvas
        if not c.winfo_exists():
            return
        c.delete("all")
        w = max(700, c.winfo_width())
        h = max(480, c.winfo_height())

        s = stats.summary(self.tasks)
        c.create_text(20, 20, anchor="nw",
                      text=f"Всего: {s['total']}   •   Выполнено: {s['done']}   •   Осталось: {s['left']}   •   Просрочено: {s['overdue']}   •   Скоро: {s['soon']}",
                      fill=TEXT, font=FONT_BOLD)

        bp = stats.by_priority(self.tasks)
        max_val = max((v for _, v, _ in bp), default=1) or 1
        x0, y0, bar_w, gap, max_h = 70, 110, 60, 40, 160
        c.create_text(20, y0 - 34, anchor="w", text="Активные задачи по приоритету",
                      fill=MUTED, font=FONT_BOLD)
        for i, (name, val, color) in enumerate(bp):
            x = x0 + i * (bar_w + gap)
            bar_h = int(val / max_val * max_h)
            c.create_rectangle(x, y0 + max_h - bar_h, x + bar_w, y0 + max_h, fill=color, outline="")
            c.create_text(x + bar_w / 2, y0 + max_h + 14, text=name, fill=TEXT, font=FONT_SMALL)
            c.create_text(x + bar_w / 2, y0 + max_h - bar_h - 10, text=str(val),
                          fill=TEXT, font=FONT_SMALL)

        dl = stats.done_last_days(self.tasks, 7)
        max_d = max((v for _, v in dl), default=1) or 1
        x0, y0, bar_w, gap, max_h = 70, 370, 44, 22, 110
        c.create_text(20, y0 - 34, anchor="w", text="Выполнено за последние 7 дней",
                      fill=MUTED, font=FONT_BOLD)
        for i, (day, val) in enumerate(dl):
            x = x0 + i * (bar_w + gap)
            bar_h = int(val / max_d * max_h)
            c.create_rectangle(x, y0 + max_h - bar_h, x + bar_w, y0 + max_h, fill=GREEN, outline="")
            c.create_text(x + bar_w / 2, y0 + max_h + 14, text=day, fill=TEXT, font=FONT_SMALL)
            c.create_text(x + bar_w / 2, y0 + max_h - bar_h - 10, text=str(val),
                          fill=TEXT, font=FONT_SMALL)

    def _on_tab_changed(self, event=None):
        try:
            idx = self.notebook.index(self.notebook.select())
            if idx == 1:
                self._draw_stats()
        except Exception:
            pass

    def _visible_tasks(self):
        fn = getattr(filters, self.current_filter)
        res = fn(self.tasks)
        if self.search_query:
            res = filters.search(res, self.search_query)
        return res

    def _selected_tasks(self):
        sel = self.tree.selection()
        if not sel:
            return []
        visible = self._visible_tasks()
        res = []
        for iid in sel:
            try:
                idx = int(iid)
            except ValueError:
                continue
            if 0 <= idx < len(visible):
                res.append(visible[idx])
        return res

    def _selected_task(self):
        tasks = self._selected_tasks()
        return tasks[0] if len(tasks) == 1 else None

    def push_undo(self):
        self.undo_stack.append([t.to_dict() for t in self.tasks])
        if len(self.undo_stack) > 10:
            self.undo_stack.pop(0)

    def undo(self, event=None):
        if not self.undo_stack:
            return
        snap = self.undo_stack.pop()
        self.tasks = [Task.from_dict(d) for d in snap]
        self.save_and_refresh()

    def _hotkey_new(self, event=None):
        if not self.form_expanded:
            self._toggle_form()
        self.entry_title.focus_set()
        return "break"

    def _hotkey_find(self, event=None):
        self.search_entry.focus_set()
        return "break"

    def add_task(self):
        title = self.entry_title.get().strip()
        if not title:
            show_warning(self.root, "Ошибка", "Введите название задачи")
            return
        ok, deadline_or_msg = parse_deadline(self.date_deadline.get())
        if not ok:
            show_error(self.root, "Ошибка", deadline_or_msg)
            return
        if not confirm_past_date(deadline_or_msg, parent=self.root):
            return

        if self.priority_overridden:
            ai.learn(title, deadline_or_msg, self.selected_priority)
            priority = self.selected_priority
        else:
            priority, _, _ = ai.predict(title, deadline_or_msg)

        cat_choice = self.combo_category.get()
        category = ai.category(title) if cat_choice == "Авто" else cat_choice

        self.push_undo()
        task = Task(title=title, priority=priority, deadline=deadline_or_msg,
                    repeat=self.combo_repeat.get(), category=category)
        self.tasks.append(task)

        self.entry_title.clear()
        self.date_deadline.clear()
        self.combo_repeat.set("нет")
        self.combo_category.set("Авто")
        self.priority_overridden = False
        self.save_and_refresh()
        self._ai_predict()

    def mark_done(self):
        sel = self._selected_tasks()
        if not sel:
            return
        self.push_undo()
        all_done = all(t.done for t in sel)
        new_tasks = []
        for t in sel:
            was_done = t.done
            t.mark_done(not all_done)
            if not was_done and t.done and t.repeat != "нет":
                nt = t.next_occurrence()
                if nt:
                    new_tasks.append(nt)
        if new_tasks:
            self.tasks.extend(new_tasks)
        self.save_and_refresh()

    def start_pomodoro(self):
        task = self._selected_task()
        if task is None:
            show_warning(self.root, "Фокус", "Выберите одну задачу для режима фокуса")
            return

        def finish(t):
            if ask_yesno(self.root, "Помидор завершён", f"Отметить «{t.title}» выполненной?"):
                self.push_undo()
                was_done = t.done
                t.mark_done(True)
                if not was_done and t.repeat != "нет":
                    nt = t.next_occurrence()
                    if nt:
                        self.tasks.append(nt)
                self.save_and_refresh()

        PomodoroWindow(self.root, task, finish)

    def edit_task(self):
        task = self._selected_task()
        if task is None:
            return

        win = tk.Toplevel(self.root)
        win.title("Изменить задачу")
        win.configure(bg=CARD)
        win.resizable(False, False)
        win.transient(self.root)
        _center_over(self.root, win, 440, 390)
        apply_dark_titlebar(win)
        fade_in(win, 120, 8)

        tk.Label(win, text="Название", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(14, 4))
        e_title = SoftEntry(win, width=42, parent_bg=CARD)
        e_title.set(task.title)
        e_title.pack(padx=16, fill="x")

        tk.Label(win, text="Приоритет", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(10, 4))
        prio_row = tk.Frame(win, bg=CARD)
        prio_row.pack(anchor="w", padx=16)
        edit_prio = {"value": task.priority, "buttons": {}}
        colors = {"низкий": GREEN, "средний": YELLOW, "высокий": RED}

        def set_edit_prio(p):
            edit_prio["value"] = p
            for k, b in edit_prio["buttons"].items():
                if k == p:
                    b.configure_colors(bg=colors[k], fg="#10131a",
                                       hover_bg=lerp_color(colors[k], "#ffffff", 0.15))
                else:
                    b.configure_colors(bg=CARD_ALT, fg=colors[k], hover_bg=BORDER)

        for p in ("низкий", "средний", "высокий"):
            b = RoundedButton(
                prio_row, p.capitalize(), lambda pp=p: set_edit_prio(pp),
                bg=CARD_ALT, fg=colors[p], hover_bg=BORDER,
                font=FONT_SMALL, pad_x=12, pad_y=5, radius=9, parent_bg=CARD
            )
            b.pack(side="left", padx=(0, 6))
            edit_prio["buttons"][p] = b
        set_edit_prio(task.priority)

        tk.Label(win, text="Срок", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(10, 4))
        e_dl = DateEntry(win, width=12, bg=CARD)
        e_dl.set(task.deadline)
        e_dl.pack(padx=16, anchor="w")

        row2 = tk.Frame(win, bg=CARD)
        row2.pack(anchor="w", padx=16, pady=(10, 0))
        tk.Label(row2, text="Повтор", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(0, 6))
        cb_repeat = ttk.Combobox(row2, values=["нет", "ежедневно", "еженедельно"],
                                 state="readonly", width=13, font=FONT_SMALL, style="Dark.TCombobox")
        cb_repeat.set(task.repeat)
        cb_repeat.pack(side="left")

        tk.Label(row2, text="  Категория", bg=CARD, fg=MUTED, font=FONT_SMALL).pack(side="left", padx=(10, 6))
        cb_cat = ttk.Combobox(row2, values=["Учёба", "Работа", "Быт", "Срочное", "Другое"],
                              state="readonly", width=11, font=FONT_SMALL, style="Dark.TCombobox")
        cb_cat.set(task.category)
        cb_cat.pack(side="left")

        def apply():
            new_title = e_title.get().strip()
            if not new_title:
                show_warning(win, "Ошибка", "Название не может быть пустым")
                return
            ok, dl_or_msg = parse_deadline(e_dl.get())
            if not ok:
                show_error(win, "Ошибка", dl_or_msg)
                return
            if not confirm_past_date(dl_or_msg, parent=win):
                return
            self.push_undo()
            task.title = new_title
            task.priority = edit_prio["value"]
            task.deadline = dl_or_msg
            task.repeat = cb_repeat.get()
            task.category = cb_cat.get()
            task.updated_at = date.today().isoformat()
            win.destroy()
            self.save_and_refresh()

        RoundedButton(
            win, "Сохранить", apply,
            bg=ACCENT, fg="#ffffff", hover_bg=ACCENT_HOV,
            font=FONT_BOLD, pad_x=16, pad_y=8, radius=10, parent_bg=CARD
        ).pack(pady=18, padx=16, fill="x")

    def delete_task(self):
        sel = self._selected_tasks()
        if not sel:
            return
        msg = f"Удалить «{sel[0].title}»?" if len(sel) == 1 else f"Удалить выбранные задачи ({len(sel)} шт.)?"
        if ask_yesno(self.root, "Удаление", msg):
            self.push_undo()
            for t in sel:
                if t in self.tasks:
                    self.tasks.remove(t)
            self.save_and_refresh()

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV", "*.csv")],
            title="Экспорт задач в CSV"
        )
        if path:
            try:
                storage.export_csv(self.tasks, path)
                show_info(self.root, "Экспорт", f"Сохранено: {path}")
            except Exception as e:
                show_error(self.root, "Ошибка", str(e))

    def import_csv(self):
        path = filedialog.askopenfilename(
            filetypes=[("CSV", "*.csv")], title="Импорт задач из CSV"
        )
        if not path:
            return
        try:
            imported = storage.import_csv(path)
        except Exception as e:
            show_error(self.root, "Ошибка импорта", str(e))
            return
        if not imported:
            show_warning(self.root, "Импорт", "В файле нет задач")
            return
        if ask_yesno(self.root, "Импорт", f"Добавить задач из файла: {len(imported)}?"):
            self.push_undo()
            self.tasks.extend(imported)
            self.save_and_refresh()

    def toggle_theme(self):
        new = "light" if current_theme == "dark" else "dark"
        set_theme(new)
        storage.save_setting("theme", new)
        self.restart_ui()

    def restart_ui(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.root.configure(bg=BG)
        apply_dark_titlebar(self.root)
        self._setup_styles()
        self._build_ui()
        self.refresh()

    def save_and_refresh(self):
        storage.save_tasks(self.tasks)
        self.refresh()

    def sort_tasks(self):
        if self.sort_mode == "smart":
            self.tasks.sort(key=lambda t: t.sort_key())
        else:
            keymap = {
                "title": lambda t: t.title.lower(),
                "priority": lambda t: {"высокий": 3, "средний": 2, "низкий": 1}.get(t.priority, 0),
                "deadline": lambda t: t.deadline or "9999-99-99",
                "category": lambda t: (t.category or "").lower(),
                "status": lambda t: (t.done, not t.is_overdue(), t.days_left() if t.days_left() is not None else 99999),
            }
            self.tasks.sort(key=keymap.get(self.sort_mode, lambda t: t.sort_key()),
                            reverse=self.sort_reverse)

    def refresh(self):
        self.sort_tasks()
        visible = self._visible_tasks()

        self.tree.delete(*self.tree.get_children())
        for i, t in enumerate(visible):
            if t.done:
                tag, status = "done", "✓ выполнено"
            elif t.is_overdue():
                tag, status = "overdue", f"⚠ просрочено ({-t.days_left()} дн.)"
            elif t.is_deadline_soon():
                tag, status = "soon", f"⏳ осталось {t.days_left()} дн."
            else:
                tag, status = "normal", "в работе"
            self.tree.insert(
                "", "end", iid=i,
                values=(t.title, t.priority, t.deadline or "—", t.category, status),
                tags=(tag,)
            )

        self._update_headings()

        total = len(self.tasks)
        done_count = sum(1 for t in self.tasks if t.done)
        remaining = total - done_count
        overdue_count = sum(1 for t in self.tasks if not t.done and t.is_overdue())

        self.card_total.set(total)
        self.card_done.set(done_count)
        self.card_left.set(remaining)
        self.card_over.set(overdue_count)

        pct = int(done_count / total * 100) if total else 0
        self.progress_bar.set(pct)
        self.progress_label.config(text=f"{done_count} / {total}  ({pct}%)")

        filter_label = dict(FILTERS).get(self.current_filter, "")
        extra = f"  •  Поиск: «{self.search_query}»" if self.search_query else ""
        self.status.config(
            text=f"Фильтр: {filter_label}{extra}  •  Показано: {len(visible)} из {total}  •  "
                 f"Ctrl+N новая, Ctrl+F поиск, Ctrl+Z отмена, ПКМ меню"
        )
        if hasattr(self, "stats_canvas"):
            self._draw_stats()

    def _startup_reminder(self):
        overdue = [t for t in self.tasks if not t.done and t.is_overdue()]
        today_tasks = [t for t in self.tasks if not t.done and t.days_left() == 0]
        if overdue or today_tasks:
            msg = (f"Просрочено: {len(overdue)}  •  На сегодня: {len(today_tasks)}\n\n"
                   f"Показать фильтр «Сегодня / Просрочено»?")
            if ask_yesno(self.root, "Напоминание", msg):
                self._set_filter("today")