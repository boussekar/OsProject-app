"""
simulation.py
=============
Model of the classical *Producer-Consumer* problem (bounded buffer, several
producers, several consumers) synchronised with **semaphores**.

The model has no GUI dependency, so it can be unit-tested on its own.

How time works
--------------
Time is discrete.  One call to :meth:`Simulation.tick` is one clock tick.  In a
tick every process that is not blocked may execute exactly **one atomic
instruction** (a ``wait``, a ``signal``, one step of "work", ...).  A process
whose *speed* is below 1.0 only executes an instruction in some of the ticks
(a credit accumulator decides which ones), and the order in which the
processes are served inside a tick is random, which produces a different
interleaving on every run.

Synchronisation scheme (the textbook solution)
----------------------------------------------
    semaphore mutex = 1      # mutual exclusion on the buffer
    semaphore empty = N      # number of free slots
    semaphore full  = 0      # number of filled slots

    producer:                         consumer:
        produce item                      wait(full)
        wait(empty)                       wait(mutex)
        wait(mutex)                       remove item from buffer   # critical
        insert item into buffer  # crit.  signal(mutex)
        signal(mutex)                     signal(empty)
        signal(full)                      consume item
"""
from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

SPEED_MIN = 0.1       # a process executes an instruction in 10 % of the ticks
SPEED_MAX = 1.0       # ... in 100 % of the ticks
DEFAULT_SPEED = 0.5
MAX_PROCS = 6         # max producers / max consumers
MIN_BUFFER = 1
MAX_BUFFER = 16


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


class PState(Enum):
    READY = "Ready"        # runnable, but not scheduled during this tick
    RUNNING = "Running"    # executed an instruction during this tick
    BLOCKED = "Blocked"    # waiting on a semaphore


@dataclass(frozen=True)
class Item:
    id: int
    producer: str
    color: int             # index used by the GUI to colour the item


@dataclass
class Op:
    """One atomic instruction yielded by a process program."""
    kind: str                                  # "work" | "wait" | "signal"
    label: str                                 # text shown in the GUI / log
    sem: Optional["Semaphore"] = None
    fn: Optional[Callable[[], None]] = None    # side effect run once the op completes


class Semaphore:
    """Counting semaphore with a FIFO queue of blocked processes.

    wait (P):   if value > 0 -> value -= 1 and continue, otherwise block.
    signal (V): if somebody is blocked -> wake the oldest one (the unit is
                handed over directly), otherwise value += 1.
    """

    def __init__(self, name: str, value: int):
        self.name = name
        self.initial = value
        self.value = value
        self.queue: deque = deque()

    def wait(self, proc: "Process") -> bool:
        if self.value > 0:
            self.value -= 1
            return True
        self.queue.append(proc)
        return False

    def signal(self) -> Optional["Process"]:
        if self.queue:
            return self.queue.popleft()
        self.value += 1
        return None


class Process:
    def __init__(self, name: str, kind: str, speed: float):
        self.name = name
        self.kind = kind                    # "producer" | "consumer"
        self.speed = speed
        self.credit = 0.0
        self.state = PState.READY
        self.blocked_on: Optional[Semaphore] = None
        self.in_cs = False                  # inside the critical section?
        self.holding: Optional[Item] = None
        self.activity = "starting"
        self.gen = None
        self.completed = 0                  # items produced / consumed


class Simulation:
    def __init__(self, n_producers: int = 3, n_consumers: int = 2,
                 buffer_size: int = 6, seed: Optional[int] = None):
        self.seed = seed
        self._build(n_producers, n_consumers, buffer_size, {},
                    DEFAULT_SPEED, DEFAULT_SPEED)

    # ------------------------------------------------------------------ setup
    def _build(self, n_prod, n_cons, size, speeds, def_p, def_c) -> None:
        self.rng = random.Random(self.seed)
        self.n_producers = int(clamp(n_prod, 1, MAX_PROCS))
        self.n_consumers = int(clamp(n_cons, 1, MAX_PROCS))
        self.buffer_size = int(clamp(size, MIN_BUFFER, MAX_BUFFER))

        self.buffer: list = [None] * self.buffer_size
        self.in_idx = 0
        self.out_idx = 0
        self.mutex = Semaphore("mutex", 1)
        self.empty = Semaphore("empty", self.buffer_size)
        self.full = Semaphore("full", 0)
        self.mutex_holder: Optional[Process] = None

        self.time = 0
        self.next_item_id = 0
        self.produced = 0
        self.consumed = 0
        self.overflows = 0       # must stay 0 if the synchronisation is correct
        self.underflows = 0      # must stay 0 if the synchronisation is correct
        self.events: list = []   # animation events of the last tick
        self._logbuf: list = []

        self.procs: list = []
        for i in range(1, self.n_producers + 1):
            p = Process(f"P{i}", "producer", speeds.get(f"P{i}", def_p))
            p.gen = self._producer_program(p)
            self.procs.append(p)
        for i in range(1, self.n_consumers + 1):
            c = Process(f"C{i}", "consumer", speeds.get(f"C{i}", def_c))
            c.gen = self._consumer_program(c)
            self.procs.append(c)
        self._log(f"Simulation ready: {self.n_producers} producer(s), "
                  f"{self.n_consumers} consumer(s), buffer of {self.buffer_size} slot(s).")

    def reset(self) -> None:
        """Restart with the same configuration (speeds are kept)."""
        self._rebuild(self.n_producers, self.n_consumers, self.buffer_size)

    def reconfigure(self, producers=None, consumers=None, buffer=None) -> None:
        self._rebuild(producers or self.n_producers,
                      consumers or self.n_consumers,
                      buffer or self.buffer_size)

    def _rebuild(self, n_prod, n_cons, size) -> None:
        speeds = {p.name: p.speed for p in self.procs}
        def_p = self.avg_speed("producers")
        def_c = self.avg_speed("consumers")
        self._build(n_prod, n_cons, size, speeds, def_p, def_c)

    # --------------------------------------------------------- process programs
    def _producer_program(self, p: Process):
        while True:
            n = self.rng.randint(1, 3)
            for k in range(1, n):
                yield Op("work", f"producing item ({k}/{n})")
            yield Op("work", f"item produced ({n}/{n})", fn=lambda: self._make_item(p))
            yield Op("wait", "wait(empty)", self.empty)
            yield Op("wait", "wait(mutex)", self.mutex)
            yield Op("work", "INSERT item #{item} into buffer", fn=lambda: self._insert(p))
            yield Op("signal", "signal(mutex)", self.mutex)
            yield Op("signal", "signal(full)", self.full)

    def _consumer_program(self, c: Process):
        while True:
            yield Op("wait", "wait(full)", self.full)
            yield Op("wait", "wait(mutex)", self.mutex)
            yield Op("work", "REMOVE item from buffer", fn=lambda: self._remove(c))
            yield Op("signal", "signal(mutex)", self.mutex)
            yield Op("signal", "signal(empty)", self.empty)
            n = self.rng.randint(1, 3)
            for k in range(1, n):
                yield Op("work", f"consuming item #{{item}} ({k}/{n})")
            yield Op("work", f"item #{{item}} consumed ({n}/{n})",
                     fn=lambda: self._finish_consume(c))

    # -------------------------------------------------- operations on the buffer
    def _make_item(self, p: Process) -> None:
        self.next_item_id += 1
        p.holding = Item(self.next_item_id, p.name, int(p.name[1:]) - 1)

    def _insert(self, p: Process) -> None:
        item = p.holding
        slot = self.in_idx
        if self.buffer[slot] is not None:          # would be a buffer overflow
            self.overflows += 1
            self._log(f"!! OVERFLOW detected: {p.name} overwrote slot {slot}")
            return
        self.buffer[slot] = item
        self.in_idx = (slot + 1) % self.buffer_size
        p.holding = None
        p.completed += 1
        self.produced += 1
        self.events.append({"type": "insert", "proc": p.name, "slot": slot, "item": item})

    def _remove(self, c: Process) -> None:
        slot = self.out_idx
        item = self.buffer[slot]
        if item is None:                           # would be a buffer underflow
            self.underflows += 1
            self._log(f"!! UNDERFLOW detected: {c.name} read empty slot {slot}")
            return
        self.buffer[slot] = None
        self.out_idx = (slot + 1) % self.buffer_size
        c.holding = item
        self.events.append({"type": "remove", "proc": c.name, "slot": slot, "item": item})

    def _finish_consume(self, c: Process) -> None:
        c.holding = None
        c.completed += 1
        self.consumed += 1

    @property
    def count(self) -> int:
        return sum(1 for s in self.buffer if s is not None)

    # ------------------------------------------------------------- the engine
    def tick(self) -> int:
        """Advance one clock tick. Returns how many instructions were executed."""
        self.time += 1
        self.events = []
        order = list(self.procs)
        self.rng.shuffle(order)
        executed = 0
        for p in order:
            if p.state is PState.BLOCKED:
                continue
            p.credit += p.speed
            if p.credit + 1e-9 < 1.0:           # not scheduled in this tick
                p.state = PState.READY
                continue
            p.credit -= 1.0
            self._execute(p)
            executed += 1
        return executed

    def step(self, max_ticks: int = 200) -> int:
        """Advance until at least one instruction has been executed
        (so that "Step forward" always shows something happening)."""
        for _ in range(max_ticks):
            n = self.tick()
            if n:
                return n
        return 0

    def _execute(self, p: Process) -> None:
        op: Op = next(p.gen)
        label = op.label.replace("{item}", str(p.holding.id if p.holding else "?"))
        p.state = PState.RUNNING
        p.activity = label
        blocked = False

        if op.kind == "wait":
            sem = op.sem
            if sem.wait(p):
                self._acquired(p, sem)
                self._log(f"{p.name}: wait({sem.name}) -> passes ({sem.name}={sem.value})")
            else:
                blocked = True
                p.state = PState.BLOCKED
                p.blocked_on = sem
                p.activity = f"BLOCKED on {sem.name}"
                self._log(f"{p.name}: wait({sem.name}) -> BLOCKED "
                          f"({sem.name}=0, queue: {', '.join(q.name for q in sem.queue)})")
        elif op.kind == "signal":
            sem = op.sem
            if sem is self.mutex:
                p.in_cs = False
                self.mutex_holder = None
            woken = sem.signal()
            if woken is not None:
                woken.state = PState.READY
                woken.blocked_on = None
                woken.activity = f"woken by {p.name}"
                self._acquired(woken, sem)
                self._log(f"{p.name}: signal({sem.name}) -> wakes up {woken.name}")
            else:
                self._log(f"{p.name}: signal({sem.name}) -> {sem.name}={sem.value}")
        else:
            self._log(f"{p.name}: {label}")

        if op.fn is not None and not blocked:
            op.fn()

    def _acquired(self, p: Process, sem: Semaphore) -> None:
        if sem is self.mutex:
            p.in_cs = True
            self.mutex_holder = p

    # ----------------------------------------------------------- speed control
    def resolve(self, target: str) -> list:
        """'producers' | 'consumers' | 'all' | a process name such as 'P1'."""
        t = str(target).strip().lower()
        if t in ("producers", "producer", "p", "prod"):
            return [p for p in self.procs if p.kind == "producer"]
        if t in ("consumers", "consumer", "c", "cons"):
            return [p for p in self.procs if p.kind == "consumer"]
        if t in ("all", "both", "everything", "*"):
            return list(self.procs)
        return [p for p in self.procs if p.name.lower() == t]

    def set_speed(self, target: str, value: float) -> list:
        changes = []
        for p in self.resolve(target):
            old = p.speed
            p.speed = round(clamp(value, SPEED_MIN, SPEED_MAX), 2)
            changes.append((p, old, p.speed))
        return changes

    def scale_speed(self, target: str, factor: float) -> list:
        changes = []
        for p in self.resolve(target):
            old = p.speed
            p.speed = round(clamp(old * factor, SPEED_MIN, SPEED_MAX), 2)
            changes.append((p, old, p.speed))
        return changes

    def avg_speed(self, group: str) -> float:
        procs = self.resolve(group) if getattr(self, "procs", None) else []
        if not procs:
            return DEFAULT_SPEED
        return sum(p.speed for p in procs) / len(procs)

    # -------------------------------------------------------------------- misc
    def _log(self, text: str) -> None:
        self._logbuf.append((self.time, text))

    def drain_log(self) -> list:
        out, self._logbuf = self._logbuf, []
        return out

    def snapshot(self) -> dict:
        """Plain-data view of the state (used by the chatbot)."""
        sems = {}
        for s in (self.mutex, self.empty, self.full):
            sems[s.name] = {"value": s.value, "initial": s.initial,
                            "waiting": [q.name for q in s.queue]}
        sems["mutex"]["holder"] = self.mutex_holder.name if self.mutex_holder else None
        return {
            "time": self.time,
            "config": {"producers": self.n_producers, "consumers": self.n_consumers,
                       "buffer_size": self.buffer_size},
            "buffer": {"count": self.count, "size": self.buffer_size,
                       "slots": [it.id if it else None for it in self.buffer],
                       "in": self.in_idx, "out": self.out_idx},
            "semaphores": sems,
            "processes": [{
                "name": p.name, "kind": p.kind, "state": p.state.value,
                "activity": p.activity, "speed": round(p.speed, 2),
                "blocked_on": p.blocked_on.name if p.blocked_on else None,
                "in_critical_section": p.in_cs,
                "holding": p.holding.id if p.holding else None,
                "completed": p.completed,
            } for p in self.procs],
            "stats": {"produced": self.produced, "consumed": self.consumed,
                      "overflows": self.overflows, "underflows": self.underflows},
        }
