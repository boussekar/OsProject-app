"""
gui.py
======
Tkinter user interface (standard library only):

* animated canvas  - producers (left), bounded circular buffer + semaphores
                     (centre), consumers (right).  Items fly between the
                     processes and the buffer slots.
* process colours  - green = Running, yellow = Waiting/Blocked on a semaphore,
                     grey = Ready (not scheduled in this tick),
                     red border = inside the critical section.
* controls         - Play / Pause / Step forward / Reset, speed sliders,
                     number of producers / consumers, buffer size.
* chat panel       - the integrated assistant (questions + natural-language
                     control of the simulation).
"""
from __future__ import annotations

import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from chatbot import Reply, make_assistant
from simulation import (MAX_BUFFER, MAX_PROCS, MIN_BUFFER, SPEED_MAX,
                        SPEED_MIN, PState, Simulation, clamp)

# --------------------------------------------------------------------- palette
COL_RUN = "#43a047"
COL_BLOCK = "#fdd835"
COL_READY = "#cfd8dc"
COL_CS = "#d32f2f"
COL_TEXT = "#263238"
ITEM_COLORS = ["#1e88e5", "#8e24aa", "#f4511e", "#00897b", "#6d4c41", "#3949ab", "#d81b60", "#5e35b1"]

BASE_DELAY_MS = 900          # delay between two ticks at clock speed x1
RATE_MIN, RATE_MAX = 0.25, 4.0
FRAME_MS = 40                # canvas refresh (25 fps)

QUICK_QUESTIONS = [
    ("What is a semaphore?", "What is a semaphore?"),
    ("Critical section?", "Explain the critical section"),
    ("Why is a process blocked?", "Why is a process blocked?"),
    ("Status", "What is the status?"),
    ("Slow producers / fast consumers",
     "Slow down the producer threads and increase the speed of the consumer threads"),
    ("Add a producer", "Add a producer"),
]


def trunc(text: str, n: int) -> str:
    return text if len(text) <= n else text[:max(n - 1, 1)] + "…"


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("OS Concurrency Visualizer - Producer/Consumer with Semaphores")
        self.root.geometry("1400x860")
        self.root.minsize(1120, 720)

        self.sim = Simulation(3, 2, 6)
        self.playing = False
        self._after_id = None
        self.rate = 1.0
        self.anims: list = []
        self.pending: dict = {}          # slot -> in-flight insert animations
        self.L: dict = {}                # last computed layout
        self._sync = False

        self.assistant, self.brain_label = make_assistant()
        self.replies: queue.Queue = queue.Queue()
        self.busy = False

        self._build_ui()
        self._sync_controls()
        self._flush_log()
        self._welcome()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.bind("<space>", self._on_space)
        self.root.bind("<Right>", self._on_right)
        self._frame()
        self._poll_replies()

    def run(self) -> None:
        self.root.mainloop()

    def _close(self) -> None:
        self.pause()
        self.root.destroy()

    # ================================================================ UI build
    def _build_ui(self) -> None:
        r = self.root
        r.columnconfigure(0, weight=1)
        r.columnconfigure(1, weight=0)
        r.rowconfigure(0, weight=1)

        left = ttk.Frame(r)
        left.grid(row=0, column=0, sticky="nsew")
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        self._build_toolbar(left)
        self.canvas = tk.Canvas(left, bg="white", highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=6)
        self._build_log(left)
        self._build_chat(r)

    def _build_toolbar(self, parent) -> None:
        tb = ttk.Frame(parent, padding=(6, 6, 6, 2))
        tb.grid(row=0, column=0, sticky="ew")

        box = ttk.LabelFrame(tb, text="Simulation control", padding=6)
        box.grid(row=0, column=0, padx=4, sticky="ns")
        self.btn_play = ttk.Button(box, text="▶ Play", width=9, command=self.play)
        self.btn_pause = ttk.Button(box, text="⏸ Pause", width=9, command=self.pause)
        self.btn_step = ttk.Button(box, text="⏭ Step", width=9, command=self.step)
        self.btn_reset = ttk.Button(box, text="⟲ Reset", width=9, command=self.reset)
        for i, b in enumerate((self.btn_play, self.btn_pause, self.btn_step, self.btn_reset)):
            b.grid(row=0, column=i, padx=2)
        self.lbl_mode = ttk.Label(box, text="", font=("Helvetica", 10, "bold"))
        self.lbl_mode.grid(row=1, column=0, columnspan=4, pady=(4, 0))

        sp = ttk.LabelFrame(tb, text="Speed", padding=4)
        sp.grid(row=0, column=1, padx=4, sticky="ns")
        self.sc_rate = tk.Scale(sp, from_=RATE_MIN, to=RATE_MAX, resolution=0.25, orient="horizontal",
                                length=140, label="Clock speed (x)", command=self._on_rate)
        self.sc_prod = tk.Scale(sp, from_=SPEED_MIN, to=SPEED_MAX, resolution=0.05, orient="horizontal",
                                length=140, label="Producers' speed", command=self._on_prod_speed)
        self.sc_cons = tk.Scale(sp, from_=SPEED_MIN, to=SPEED_MAX, resolution=0.05, orient="horizontal",
                                length=140, label="Consumers' speed", command=self._on_cons_speed)
        for i, s in enumerate((self.sc_rate, self.sc_prod, self.sc_cons)):
            s.grid(row=0, column=i, padx=3)

        cf = ttk.LabelFrame(tb, text="Configuration (restarts the simulation)", padding=6)
        cf.grid(row=0, column=2, padx=4, sticky="ns")
        self.var_p = tk.IntVar(value=self.sim.n_producers)
        self.var_c = tk.IntVar(value=self.sim.n_consumers)
        self.var_b = tk.IntVar(value=self.sim.buffer_size)
        for col, (txt, var, lo, hi) in enumerate((("Producers", self.var_p, 1, MAX_PROCS),
                                                   ("Consumers", self.var_c, 1, MAX_PROCS),
                                                   ("Buffer size", self.var_b, MIN_BUFFER, MAX_BUFFER))):
            ttk.Label(cf, text=txt).grid(row=0, column=col, padx=4)
            ttk.Spinbox(cf, from_=lo, to=hi, width=4, textvariable=var).grid(row=1, column=col, padx=4)
        ttk.Button(cf, text="Apply", command=self._apply_config).grid(row=1, column=3, padx=6)

    def _build_log(self, parent) -> None:
        lf = ttk.LabelFrame(parent, text="Event log (semaphore operations)", padding=4)
        lf.grid(row=2, column=0, sticky="ew", padx=6, pady=6)
        lf.columnconfigure(0, weight=1)
        self.log = tk.Text(lf, height=8, wrap="none", state="disabled", font=("Courier", 9),
                           bg="#fafafa", relief="flat")
        sb = ttk.Scrollbar(lf, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        self.log.grid(row=0, column=0, sticky="ew")
        sb.grid(row=0, column=1, sticky="ns")
        self.log.tag_configure("block", foreground="#e65100")
        self.log.tag_configure("cs", foreground=COL_CS)
        self.log.tag_configure("sys", foreground="#546e7a")

    def _build_chat(self, parent) -> None:
        f = ttk.Frame(parent, padding=(4, 6, 8, 6))
        f.grid(row=0, column=1, sticky="nsew")
        f.rowconfigure(2, weight=1)
        ttk.Label(f, text="🤖 OS Assistant", font=("Helvetica", 13, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(f, text=f"Brain: {self.brain_label}", foreground="#607d8b",
                  font=("Helvetica", 8)).grid(row=1, column=0, sticky="w")

        box = ttk.Frame(f)
        box.grid(row=2, column=0, sticky="nsew", pady=4)
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.chat = tk.Text(box, wrap="word", width=46, state="disabled", font=("Helvetica", 10),
                            bg="#fafafa", relief="flat", padx=6, pady=6)
        sb = ttk.Scrollbar(box, command=self.chat.yview)
        self.chat.configure(yscrollcommand=sb.set)
        self.chat.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        self.chat.tag_configure("user_who", foreground="#0d47a1", font=("Helvetica", 9, "bold"), spacing1=8)
        self.chat.tag_configure("bot_who", foreground="#2e7d32", font=("Helvetica", 9, "bold"), spacing1=8)
        self.chat.tag_configure("user", foreground="#0d47a1", lmargin1=8, lmargin2=8)
        self.chat.tag_configure("bot", foreground="#212121", lmargin1=8, lmargin2=8)
        self.chat.tag_configure("fb", foreground="#2e7d32", lmargin1=8, lmargin2=8, font=("Helvetica", 10, "bold"))
        self.chat.tag_configure("sys", foreground="#78909c", font=("Helvetica", 9, "italic"))

        self.chat_status = ttk.Label(f, text="", foreground="#78909c", font=("Helvetica", 8))
        self.chat_status.grid(row=3, column=0, sticky="w")

        row = ttk.Frame(f)
        row.grid(row=4, column=0, sticky="ew")
        row.columnconfigure(0, weight=1)
        self.entry = ttk.Entry(row)
        self.entry.grid(row=0, column=0, sticky="ew")
        self.entry.bind("<Return>", lambda e: self._send())
        ttk.Button(row, text="Send", command=self._send).grid(row=0, column=1, padx=(4, 0))

        quick = ttk.LabelFrame(f, text="Try", padding=4)
        quick.grid(row=5, column=0, sticky="ew", pady=(6, 0))
        quick.columnconfigure(0, weight=1)
        quick.columnconfigure(1, weight=1)
        for i, (label, msg) in enumerate(QUICK_QUESTIONS):
            ttk.Button(quick, text=label, command=lambda m=msg: self._send(m)).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=2, pady=2)

    # ============================================================ simulation I/O
    def _delay(self) -> int:
        return max(40, int(BASE_DELAY_MS / self.rate))

    def play(self) -> None:
        if self.playing:
            return
        self.playing = True
        self._update_buttons()
        self._loop()

    def pause(self) -> None:
        self.playing = False
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self._update_buttons()

    def step(self) -> None:
        self.pause()
        self._advance(stepping=True)

    def reset(self) -> None:
        self.pause()
        self.sim.reset()
        self._after_restart()

    def _loop(self) -> None:
        if not self.playing:
            return
        self._advance(stepping=False)
        self._after_id = self.root.after(self._delay(), self._loop)

    def _advance(self, stepping: bool) -> None:
        if stepping:
            self.sim.step()
        else:
            self.sim.tick()
        dur = 600 if stepping else max(250, min(800, int(self._delay() * 0.8)))
        for ev in self.sim.events:
            self._spawn(ev, dur)
        self._flush_log()

    def _after_restart(self) -> None:
        self.anims.clear()
        self.pending.clear()
        self._flush_log()
        self._sync_controls()

    def _apply_config(self) -> None:
        try:
            p, c, b = self.var_p.get(), self.var_c.get(), self.var_b.get()
        except tk.TclError:
            return
        self.pause()
        self.sim.reconfigure(producers=int(clamp(p, 1, MAX_PROCS)), consumers=int(clamp(c, 1, MAX_PROCS)),
                             buffer=int(clamp(b, MIN_BUFFER, MAX_BUFFER)))
        self._after_restart()

    # ----------------------------------------------------------- control sync
    def _sync_controls(self) -> None:
        self._sync = True
        try:
            self.sc_rate.set(self.rate)
            self.sc_prod.set(self.sim.avg_speed("producers"))
            self.sc_cons.set(self.sim.avg_speed("consumers"))
            self.var_p.set(self.sim.n_producers)
            self.var_c.set(self.sim.n_consumers)
            self.var_b.set(self.sim.buffer_size)
        finally:
            self._sync = False
        self._update_buttons()

    def _update_buttons(self) -> None:
        self.btn_play.state(["disabled"] if self.playing else ["!disabled"])
        self.btn_pause.state(["!disabled"] if self.playing else ["disabled"])
        self.lbl_mode.configure(text="● PLAYING" if self.playing else "❚❚ PAUSED",
                                foreground=COL_RUN if self.playing else "#ef6c00")

    def _on_rate(self, v) -> None:
        if not self._sync:
            self.rate = clamp(float(v), RATE_MIN, RATE_MAX)

    def _on_prod_speed(self, v) -> None:
        if not self._sync:
            self.sim.set_speed("producers", float(v))

    def _on_cons_speed(self, v) -> None:
        if not self._sync:
            self.sim.set_speed("consumers", float(v))

    def _on_space(self, _e) -> str | None:
        if self._typing():
            return None
        self.pause() if self.playing else self.play()
        return "break"

    def _on_right(self, _e) -> str | None:
        if self._typing():
            return None
        self.step()
        return "break"

    def _typing(self) -> bool:
        try:
            # a focused button already reacts to the space bar by itself
            return isinstance(self.root.focus_get(),
                              (tk.Entry, ttk.Entry, tk.Text, ttk.Spinbox, ttk.Button))
        except KeyError:
            return False

    # ------------------------------------------------------------------- log
    def _flush_log(self) -> None:
        entries = self.sim.drain_log()
        if not entries:
            return
        self.log.configure(state="normal")
        for t, text in entries:
            tag = ()
            if "BLOCKED" in text or "OVERFLOW" in text or "UNDERFLOW" in text:
                tag = ("block",)
            elif "INSERT" in text or "REMOVE" in text:
                tag = ("cs",)
            elif text.startswith("Simulation ready"):
                tag = ("sys",)
            self.log.insert("end", f"[t={t:>4}] {text}\n", tag)
        lines = int(self.log.index("end-1c").split(".")[0])
        if lines > 600:
            self.log.delete("1.0", f"{lines - 500}.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    # ============================================================ chat / agent
    def _welcome(self) -> None:
        self._chat_add("Assistant", "Hi! I explain operating-system synchronisation and I can control the "
                       "simulation. Ask me e.g. \"What is a critical section?\" or tell me: \"Slow down the "
                       "producer threads and increase the speed of the consumer threads\".", "bot")

    def _chat_add(self, who: str, text: str, tag: str) -> None:
        self.chat.configure(state="normal")
        side = "user" if tag == "user" else "bot"
        self.chat.insert("end", who + "\n", (f"{side}_who",))
        self.chat.insert("end", text + "\n", (tag,))
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _chat_feedback(self, text: str) -> None:
        self.chat.configure(state="normal")
        self.chat.insert("end", text + "\n", ("fb",))
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _send(self, text: str | None = None) -> None:
        if self.busy:
            return
        text = (text if text is not None else self.entry.get()).strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._chat_add("You", text, "user")
        state = self.sim.snapshot()
        self.busy = True
        self.chat_status.configure(text="assistant is thinking…")
        threading.Thread(target=self._worker, args=(text, state), daemon=True).start()

    def _worker(self, text: str, state: dict) -> None:
        try:
            reply = self.assistant.respond(text, state)
        except Exception as exc:                          # never kill the UI because of the bot
            reply = Reply(text=f"Sorry, the assistant failed: {exc}")
        self.replies.put(reply)

    def _poll_replies(self) -> None:
        try:
            while True:
                self._handle_reply(self.replies.get_nowait())
        except queue.Empty:
            pass
        self.root.after(80, self._poll_replies)

    def _handle_reply(self, reply: Reply) -> None:
        self.busy = False
        self.chat_status.configure(text="")
        feedback = [self.execute(c) for c in reply.commands]
        if reply.text:
            self._chat_add("Assistant", reply.text, "bot")
        elif not feedback:
            self._chat_add("Assistant", "I didn't find anything to do or answer. Say 'help' for examples.", "bot")
        else:
            self.chat.configure(state="normal")
            self.chat.insert("end", "Assistant\n", ("bot_who",))
            self.chat.configure(state="disabled")
        for line in feedback:
            self._chat_feedback(line)

    # ------------------------------------------------- command execution
    def execute(self, cmd: dict) -> str:
        """Run one command coming from the assistant, return a feedback line."""
        sim = self.sim
        try:
            a = str(cmd.get("action", "")).lower()
            if a == "play":
                self.play()
                return "▶ Simulation running."
            if a == "pause":
                self.pause()
                return "⏸ Simulation paused."
            if a == "step":
                n = int(clamp(int(cmd.get("times", 1)), 1, 50))
                self.pause()
                for _ in range(n):
                    self._advance(stepping=True)
                return f"⏭ Advanced {n} step{'s' if n > 1 else ''}."
            if a == "reset":
                self.reset()
                return "⟲ Simulation reset."

            if a in ("set_speed", "scale_speed"):
                target = str(cmd.get("target", "all"))
                if a == "set_speed":
                    changes = sim.set_speed(target, float(cmd["value"]))
                else:
                    changes = sim.scale_speed(target, float(cmd["factor"]))
                if not changes:
                    return (f"⚠ Unknown target '{target}'. Use producers, consumers, all, "
                            f"or a process name such as P1 / C2.")
                self._sync_controls()
                return self._report_speed(target, changes)

            if a in ("set_count", "change_count"):
                kind = str(cmd.get("kind", "")).lower()
                if not kind.startswith(("producer", "consumer")):
                    return f"⚠ Unknown kind '{kind}' (producers or consumers)."
                is_p = kind.startswith("producer")
                cur = sim.n_producers if is_p else sim.n_consumers
                req = int(cmd["value"]) if a == "set_count" else cur + int(cmd["delta"])
                new = int(clamp(req, 1, MAX_PROCS))
                label = "Producers" if is_p else "Consumers"
                if new == cur:
                    return f"{label} already at {cur} (allowed range 1–{MAX_PROCS})."
                self.pause()
                if is_p:
                    sim.reconfigure(producers=new)
                else:
                    sim.reconfigure(consumers=new)
                self._after_restart()
                note = f" (limit is {MAX_PROCS})" if req > MAX_PROCS else ""
                return f"🔧 {label}: {cur} → {new}{note}. Simulation restarted, press Play."

            if a in ("set_buffer", "change_buffer"):
                cur = sim.buffer_size
                req = int(cmd["value"]) if a == "set_buffer" else cur + int(cmd["delta"])
                new = int(clamp(req, MIN_BUFFER, MAX_BUFFER))
                if new == cur:
                    return f"Buffer already has {cur} slots (allowed range {MIN_BUFFER}–{MAX_BUFFER})."
                self.pause()
                sim.reconfigure(buffer=new)
                self._after_restart()
                note = f" (limit is {MAX_BUFFER})" if req > MAX_BUFFER else ""
                return f"🔧 Buffer size: {cur} → {new} slots{note}. Simulation restarted, press Play."

            if a in ("set_rate", "scale_rate"):
                old = self.rate
                new = float(cmd["value"]) if a == "set_rate" else old * float(cmd["factor"])
                self.rate = round(clamp(new, RATE_MIN, RATE_MAX), 2)
                self._sync_controls()
                return f"⏱ Clock speed ×{old:g} → ×{self.rate:g}."
            return f"⚠ I don't know the command '{a}'."
        except (KeyError, ValueError, TypeError) as exc:
            return f"⚠ Could not apply the command {cmd} ({type(exc).__name__}: {exc})."

    @staticmethod
    def _report_speed(target: str, changes: list) -> str:
        label = target.capitalize() if target.lower() in ("producers", "consumers", "all") else target.upper()
        olds = {round(o, 2) for _, o, _ in changes}
        news = {round(n, 2) for _, _, n in changes}
        if len(olds) == 1 and len(news) == 1:
            o, n = olds.pop(), news.pop()
            if o == n:
                return f"{label}: speed already at {n:.2f} (limits {SPEED_MIN}–{SPEED_MAX})."
            verb = "🐢 Slowed down" if n < o else "🐇 Sped up"
            return f"{verb} {label.lower() if label != target.upper() else label} (speed {o:.2f} → {n:.2f})."
        return f"{label}: speeds updated → " + ", ".join(f"{p.name}={n:.2f}" for p, _, n in changes)

    # ======================================================== animation layer
    def _spawn(self, ev: dict, dur_ms: int) -> None:
        L = self.L
        if not L or ev["slot"] >= len(L["slots"]):
            return
        item = ev["item"]
        color = ITEM_COLORS[item.color % len(ITEM_COLORS)]
        sx, sy = L["slots"][ev["slot"]]
        px, py = L["pos"][ev["proc"]]
        if ev["type"] == "insert":
            start, end, slot = (px + L["bw"] / 2, py), (sx, sy), ev["slot"]
            self.pending[slot] = self.pending.get(slot, 0) + 1
        else:
            start, end, slot = (sx, sy), (px - L["bw"] / 2, py), None
        self.anims.append({"t0": time.monotonic(), "dur": dur_ms / 1000.0, "a": start, "b": end,
                           "color": color, "text": str(item.id), "slot": slot})

    def _frame(self) -> None:
        self._draw()
        self.root.after(FRAME_MS, self._frame)

    # ------------------------------------------------------------- layout
    def _layout(self) -> dict:
        w = max(self.canvas.winfo_width(), 760)
        h = max(self.canvas.winfo_height(), 480)
        sim = self.sim
        bw, bh = min(190, w * 0.2), 64
        lx, rx = 12 + bw / 2, w - 12 - bw / 2
        top, bottom = 64, h - 46

        def ys(n):
            step = (bottom - top) / max(n, 1)
            return [top + step * (i + 0.5) for i in range(n)]

        prods = [p for p in sim.procs if p.kind == "producer"]
        cons = [p for p in sim.procs if p.kind == "consumer"]
        pos = {p.name: (lx, y) for p, y in zip(prods, ys(len(prods)))}
        pos.update({c.name: (rx, y) for c, y in zip(cons, ys(len(cons)))})

        n = sim.buffer_size
        area_w = (rx - bw / 2 - 40) - (lx + bw / 2 + 40)
        slot_w = min(76.0, area_w / n)
        slot_h = 64
        total = slot_w * n
        x0 = (w - total) / 2
        by = h * 0.33
        slots = [(x0 + i * slot_w + slot_w / 2, by) for i in range(n)]
        sem_y = h * 0.70
        sems = {"mutex": (w / 2 - 172, sem_y), "empty": (w / 2, sem_y), "full": (w / 2 + 172, sem_y)}
        return {"w": w, "h": h, "bw": bw, "bh": bh, "pos": pos, "slots": slots, "slot_w": slot_w,
                "slot_h": slot_h, "x0": x0, "total": total, "by": by, "sems": sems}

    # -------------------------------------------------------------- drawing
    def _rrect(self, x0, y0, x1, y1, r=10, **kw):
        pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
               x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        return self.canvas.create_polygon(pts, smooth=True, **kw)

    def _draw(self) -> None:
        c = self.canvas
        c.delete("all")
        L = self.L = self._layout()
        sim = self.sim
        w, h = L["w"], L["h"]

        c.create_text(w / 2, 16, text="Producer–Consumer · bounded buffer · semaphores",
                      font=("Helvetica", 13, "bold"), fill=COL_TEXT)
        st = (f"t = {sim.time}   |   buffer {sim.count}/{sim.buffer_size}   |   produced {sim.produced}   "
              f"consumed {sim.consumed}   |   overflow {sim.overflows}   underflow {sim.underflows}")
        c.create_text(w / 2, 38, text=st, font=("Helvetica", 10), fill="#455a64")

        self._draw_links(L)
        self._draw_buffer(L)
        for name, (sx, sy) in L["sems"].items():
            self._draw_sem(getattr(sim, name), sx, sy)
        for p in sim.procs:
            x, y = L["pos"][p.name]
            self._draw_proc(p, x, y, L["bw"], L["bh"])
        self._draw_anims()
        self._draw_legend(h)

    def _draw_links(self, L) -> None:
        c = self.canvas
        for p in self.sim.procs:
            x, y = L["pos"][p.name]
            if p.kind == "producer":
                a, b = (x + L["bw"] / 2, y), (L["x0"] - 8, L["by"])
            else:
                a, b = (x - L["bw"] / 2, y), (L["x0"] + L["total"] + 8, L["by"])
            if p.state is PState.BLOCKED and p.blocked_on is not None:
                sx, sy = L["sems"][p.blocked_on.name]
                c.create_line(a[0], a[1], sx, sy - 44, fill="#f9a825", width=2, dash=(5, 3))
            elif p.in_cs:
                c.create_line(a[0], a[1], b[0], b[1], fill=COL_CS, width=4)
            else:
                c.create_line(a[0], a[1], b[0], b[1], fill="#cfd8dc", width=1)

    def _draw_buffer(self, L) -> None:
        c, sim = self.canvas, self.sim
        x0, total, by = L["x0"], L["total"], L["by"]
        sw, sh = L["slot_w"], L["slot_h"]
        self._rrect(x0 - 8, by - sh / 2 - 8, x0 + total + 8, by + sh / 2 + 8, 12,
                    fill="#eceff1", outline="#90a4ae", width=2)
        c.create_text(x0 + total / 2, by - sh / 2 - 38,
                      text=f"Shared bounded buffer ({sim.buffer_size} slots, circular)",
                      font=("Helvetica", 11, "bold"), fill=COL_TEXT)
        for i, (sx, sy) in enumerate(L["slots"]):
            c.create_rectangle(sx - sw / 2 + 3, sy - sh / 2 + 3, sx + sw / 2 - 3, sy + sh / 2 - 3,
                               fill="white", outline="#78909c")
            item = sim.buffer[i]
            if item is not None and i not in self.pending:
                col = ITEM_COLORS[item.color % len(ITEM_COLORS)]
                self._rrect(sx - sw / 2 + 8, sy - sh / 2 + 8, sx + sw / 2 - 8, sy + sh / 2 - 8, 6, fill=col, outline="")
                c.create_text(sx, sy - 6, text=str(item.id), fill="white",
                              font=("Helvetica", 11 if sw > 40 else 8, "bold"))
                c.create_text(sx, sy + 12, text=item.producer, fill="white", font=("Helvetica", 7))
            c.create_text(sx, sy + sh / 2 + 22, text=str(i),
                          fill="#90a4ae", font=("Helvetica", 7))
        ix, _ = L["slots"][sim.in_idx]
        ox, _ = L["slots"][sim.out_idx]
        c.create_text(ix, by - sh / 2 - 20, text="▼ in", fill="#1e88e5", font=("Helvetica", 10, "bold"))
        c.create_text(ox, by + sh / 2 + 36, text="▲ out", fill="#e65100", font=("Helvetica", 10, "bold"))

    def _draw_sem(self, sem, x, y) -> None:
        c, sim = self.canvas, self.sim
        w_, h_ = 160, 88
        fill = "#c8e6c9" if sem.value > 0 else "#ffcdd2"
        self._rrect(x - w_ / 2, y - h_ / 2, x + w_ / 2, y + h_ / 2, 10, fill=fill, outline="#455a64", width=1.5)
        roles = {"mutex": "mutual exclusion (binary)", "empty": "free slots (counting)",
                 "full": "filled slots (counting)"}
        c.create_text(x, y - h_ / 2 + 15, text=f"{sem.name} = {sem.value}", font=("Helvetica", 12, "bold"), fill=COL_TEXT)
        c.create_text(x, y - h_ / 2 + 33, text=roles[sem.name], font=("Helvetica", 8), fill="#455a64")
        if sem is sim.mutex:
            holder = sim.mutex_holder.name if sim.mutex_holder else "free"
            c.create_text(x, y - h_ / 2 + 51, text=f"holder: {holder}", font=("Helvetica", 9, "bold"),
                          fill=COL_CS if sim.mutex_holder else "#2e7d32")
        else:
            c.create_text(x, y - h_ / 2 + 51, text=f"initial value: {sem.initial}", font=("Helvetica", 8),
                          fill="#455a64")
        q = ", ".join(p.name for p in sem.queue) or "—"
        c.create_text(x, y - h_ / 2 + 70, text=trunc(f"waiting: {q}", 26), font=("Helvetica", 9), fill=COL_TEXT)

    def _draw_proc(self, p, x, y, bw, bh) -> None:
        c = self.canvas
        fill, fg = {PState.RUNNING: (COL_RUN, "white"), PState.BLOCKED: (COL_BLOCK, "#212121"),
                    PState.READY: (COL_READY, "#212121")}[p.state]
        top = y - bh / 2
        self._rrect(x - bw / 2, top, x + bw / 2, y + bh / 2, 10, fill=fill,
                    outline=COL_CS if p.in_cs else "#37474f", width=4 if p.in_cs else 1.5)
        c.create_text(x, top + 13, text=f"{p.name}  {p.kind.capitalize()}", font=("Helvetica", 10, "bold"), fill=fg)
        if p.state is PState.BLOCKED:
            state_txt = f"WAITING on {p.blocked_on.name}"
        elif p.in_cs:
            state_txt = "RUNNING · in critical section"
        else:
            state_txt = p.state.value.upper()
        c.create_text(x, top + 29, text=trunc(state_txt, int(bw / 6.2)), font=("Helvetica", 9, "bold"), fill=fg)
        c.create_text(x, top + 44, text=trunc(p.activity, int(bw / 5.4)), font=("Helvetica", 8), fill=fg)
        # speed bar
        bx0, bx1, by_ = x - bw / 2 + 10, x + bw / 2 - 10, y + bh / 2 - 7
        c.create_rectangle(bx0, by_, bx1, by_ + 3, fill="#eceff1", outline="")
        c.create_rectangle(bx0, by_, bx0 + (bx1 - bx0) * p.speed / SPEED_MAX, by_ + 3, fill="#37474f", outline="")
        if p.holding is not None:
            col = ITEM_COLORS[p.holding.color % len(ITEM_COLORS)]
            cx, cy = x + bw / 2 - 16, top + 14
            c.create_oval(cx - 11, cy - 11, cx + 11, cy + 11, fill=col, outline="white", width=2)
            c.create_text(cx, cy, text=str(p.holding.id), fill="white", font=("Helvetica", 8, "bold"))

    def _draw_anims(self) -> None:
        c = self.canvas
        now = time.monotonic()
        alive = []
        for a in self.anims:
            u = (now - a["t0"]) / a["dur"]
            if u >= 1.0:
                if a["slot"] is not None:
                    n = self.pending.get(a["slot"], 0) - 1
                    if n <= 0:
                        self.pending.pop(a["slot"], None)
                    else:
                        self.pending[a["slot"]] = n
                continue
            alive.append(a)
            e = u * u * (3 - 2 * u)
            x = a["a"][0] + (a["b"][0] - a["a"][0]) * e
            y = a["a"][1] + (a["b"][1] - a["a"][1]) * e
            c.create_oval(x - 14, y - 14, x + 14, y + 14, fill=a["color"], outline="white", width=2)
            c.create_text(x, y, text=a["text"], fill="white", font=("Helvetica", 9, "bold"))
        self.anims = alive

    def _draw_legend(self, h) -> None:
        c = self.canvas
        x, y = 14, h - 20
        for color, label in ((COL_RUN, "Running"), (COL_BLOCK, "Waiting / blocked on a semaphore"),
                             (COL_READY, "Ready (not scheduled this tick)")):
            c.create_rectangle(x, y - 7, x + 16, y + 7, fill=color, outline="#37474f")
            t = c.create_text(x + 22, y, text=label, anchor="w", font=("Helvetica", 9), fill=COL_TEXT)
            x = c.bbox(t)[2] + 18
        c.create_rectangle(x, y - 7, x + 16, y + 7, fill="white", outline=COL_CS, width=3)
        c.create_text(x + 22, y, text="in critical section (holds mutex)", anchor="w",
                      font=("Helvetica", 9), fill=COL_TEXT)
