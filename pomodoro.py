import tkinter as tk
from tkinter import ttk, messagebox
import winsound
import math

# ── constants ──────────────────────────────────────────────
WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
LONG_BREAK_INTERVAL = 4  # every 4 work sessions, take a long break

FONT_TIMER = ("Segoe UI", 52, "bold")
FONT_LABEL = ("Segoe UI", 14, "bold")
FONT_BUTTON = ("Segoe UI", 11)
FONT_SMALL = ("Segoe UI", 10)

COLOR_BG = "#1e1e2e"
COLOR_CARD = "#2a2a3c"
COLOR_TEXT = "#e0e0e0"
COLOR_WORK = "#ff6b6b"
COLOR_SHORT = "#51cf66"
COLOR_LONG = "#339af0"
COLOR_RING_BG = "#3a3a4c"
COLOR_BTN = "#3a3a50"
COLOR_BTN_HOVER = "#4a4a60"


class PomodoroApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Pomodoro Timer")
        self.root.geometry("380x520")
        self.root.resizable(False, False)
        self.root.configure(bg=COLOR_BG)

        # ── state ──────────────────────────────────────
        self.work_sec = WORK_MIN * 60
        self.short_sec = SHORT_BREAK_MIN * 60
        self.long_sec = LONG_BREAK_MIN * 60
        self.remaining = self.work_sec
        self.total_duration = self.work_sec
        self.running = False
        self._job_id = None
        self.sessions = 0
        self.mode = "work"  # work | short_break | long_break

        # ── build UI ───────────────────────────────────
        self._build_ui()
        self._draw_ring(1.0)

        self.root.mainloop()

    # ═══════════════════════════════════════════════════════
    #  UI construction
    # ═══════════════════════════════════════════════════════

    def _build_ui(self):
        # title
        ttk.Label(
            self.root, text="🍅 Pomodoro", font=("Segoe UI", 18, "bold"),
            foreground=COLOR_WORK, background=COLOR_BG,
        ).pack(pady=(20, 8))

        # canvas
        self.canvas = tk.Canvas(
            self.root, width=240, height=240,
            bg=COLOR_BG, highlightthickness=0,
        )
        self.canvas.pack()

        # session label
        self.lbl_session = ttk.Label(
            self.root, text="Focus Time", font=FONT_LABEL,
            foreground=COLOR_WORK, background=COLOR_BG,
        )
        self.lbl_session.pack(pady=(4, 12))

        # buttons
        btn_frame = tk.Frame(self.root, bg=COLOR_BG)
        btn_frame.pack()

        self.btn_start = self._make_btn(btn_frame, "▶  Start", self._on_start)
        self.btn_start.pack(side="left", padx=4)

        self.btn_reset = self._make_btn(btn_frame, "↺  Reset", self._on_reset)
        self.btn_reset.pack(side="left", padx=4)

        # session counter
        self.lbl_count = ttk.Label(
            self.root, text="Sessions: 0", font=FONT_SMALL,
            foreground=COLOR_TEXT, background=COLOR_BG,
        )
        self.lbl_count.pack(pady=(16, 12))

        # config frame
        cfg = tk.LabelFrame(
            self.root, text=" Settings ", bg=COLOR_BG, fg=COLOR_TEXT,
            font=FONT_SMALL,
        )
        cfg.pack(pady=(0, 8), padx=30, fill="x")

        self.spin_work = self._spin_row(cfg, "Work (min)", WORK_MIN, 1, 120, 0)
        self.spin_short = self._spin_row(cfg, "Short break", SHORT_BREAK_MIN, 1, 30, 1)
        self.spin_long = self._spin_row(cfg, "Long break", LONG_BREAK_MIN, 1, 60, 2)

        # always on top
        self.var_top = tk.BooleanVar()
        cb = ttk.Checkbutton(
            self.root, text="Always on top", variable=self.var_top,
            command=self._toggle_top,
        )
        cb.pack(pady=(0, 8))

    def _spin_row(self, parent, label, val, lo, hi, row):
        ttk.Label(
            parent, text=label, font=FONT_SMALL,
            background=COLOR_BG, foreground=COLOR_TEXT,
        ).grid(row=row, column=0, sticky="w", padx=(8, 4), pady=2)
        sv = tk.StringVar(value=str(val))
        sp = ttk.Spinbox(
            parent, from_=lo, to=hi, textvariable=sv, width=5,
            font=FONT_SMALL,
        )
        sp.grid(row=row, column=1, sticky="e", padx=(4, 8), pady=2)
        return sv

    def _make_btn(self, parent, text, cmd):
        btn = tk.Button(
            parent, text=text, font=FONT_BUTTON, command=cmd,
            bg=COLOR_BTN, fg=COLOR_TEXT,
            activebackground=COLOR_BTN_HOVER, activeforeground=COLOR_TEXT,
            relief="flat", padx=18, pady=6, cursor="hand2",
        )
        btn.bind("<Enter>", lambda e: e.widget.configure(bg=COLOR_BTN_HOVER))
        btn.bind("<Leave>", lambda e: e.widget.configure(bg=COLOR_BTN))
        return btn

    # ═══════════════════════════════════════════════════════
    #  Drawing
    # ═══════════════════════════════════════════════════════

    def _draw_ring(self, fraction):
        self.canvas.delete("all")
        cx, cy, r = 120, 120, 100
        extent = fraction * 360

        color = {"work": COLOR_WORK, "short_break": COLOR_SHORT, "long_break": COLOR_LONG}[self.mode]

        # background ring
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            outline=COLOR_RING_BG, width=10,
        )
        # progress arc  (tk draws arc counter-clockwise from 3-o'clock)
        if extent > 0:
            self.canvas.create_arc(
                cx - r, cy - r, cx + r, cy + r,
                start=90, extent=-extent,
                outline=color, width=10, style="arc",
            )
        # time text
        mins, secs = divmod(self.remaining, 60)
        self.canvas.create_text(
            cx, cy, text=f"{mins:02d}:{secs:02d}",
            font=FONT_TIMER, fill=COLOR_TEXT,
        )

    # ═══════════════════════════════════════════════════════
    #  Timer logic
    # ═══════════════════════════════════════════════════════

    def _on_start(self):
        if not self.running:
            self._apply_config()
            self.running = True
            self.btn_start.configure(text="⏸  Pause")
            self._tick()
        else:
            self.running = False
            self.btn_start.configure(text="▶  Resume")
            if self._job_id:
                self.root.after_cancel(self._job_id)
                self._job_id = None

    def _on_reset(self):
        self.running = False
        if self._job_id:
            self.root.after_cancel(self._job_id)
            self._job_id = None
        self.btn_start.configure(text="▶  Start")
        self._apply_config()
        self._set_mode("work")
        self.remaining = self.work_sec
        self.total_duration = self.work_sec
        self._draw_ring(1.0)

    def _tick(self):
        if not self.running:
            return
        if self.remaining <= 0:
            self._on_finish()
            return

        self.remaining -= 1
        fraction = self.remaining / self.total_duration
        self._draw_ring(fraction)
        self._job_id = self.root.after(1000, self._tick)

    def _on_finish(self):
        self.running = False
        self.btn_start.configure(text="▶  Start")
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", self.var_top.get()))

        if self.mode == "work":
            self.sessions += 1
            self.lbl_count.configure(text=f"Sessions: {self.sessions}")
            next_mode = "long_break" if self.sessions % LONG_BREAK_INTERVAL == 0 else "short_break"
            messagebox.showinfo("Time's up!", "Work session complete!\nTake a break.")
        elif self.mode == "short_break":
            next_mode = "work"
            messagebox.showinfo("Break over!", "Short break finished.\nTime to focus!")
        else:
            next_mode = "work"
            messagebox.showinfo("Break over!", "Long break finished.\nTime to focus!")

        self._set_mode(next_mode)
        self.remaining = self.total_duration = {
            "work": self.work_sec,
            "short_break": self.short_sec,
            "long_break": self.long_sec,
        }[self.mode]
        self._draw_ring(1.0)

    def _set_mode(self, mode):
        self.mode = mode
        labels = {"work": "Focus Time", "short_break": "Short Break", "long_break": "Long Break"}
        colors = {"work": COLOR_WORK, "short_break": COLOR_SHORT, "long_break": COLOR_LONG}
        self.lbl_session.configure(text=labels[mode], foreground=colors[mode])

    def _apply_config(self):
        try:
            self.work_sec = int(self.spin_work.get()) * 60
            self.short_sec = int(self.spin_short.get()) * 60
            self.long_sec = int(self.spin_long.get()) * 60
        except ValueError:
            pass

    def _toggle_top(self):
        self.root.attributes("-topmost", self.var_top.get())


if __name__ == "__main__":
    PomodoroApp()
