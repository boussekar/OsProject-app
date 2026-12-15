"""
chatbot.py
==========
The integrated assistant.  It does two jobs:

1. **Teaching**  - answers questions about operating-system synchronisation
   (critical section, shared resource, semaphores, race condition, deadlock,
   ...) and explains what is currently happening in the simulation
   ("why is C1 blocked?").
2. **Controlling** - turns natural-language sentences such as
   *"Slow down the producer threads and increase the speed of the consumer
   threads"* into structured commands that the GUI executes.

Two interchangeable back-ends share the same interface
``respond(text, state) -> Reply``:

* :class:`LocalAssistant`  - works fully offline (rule-based NLU + a knowledge
  base).  This is the default, no API key and no internet are needed.
* :class:`ClaudeAssistant` - optional LLM back-end.  It is used automatically
  when the environment variable ``ANTHROPIC_API_KEY`` is set (the model can be
  changed with ``ANTHROPIC_MODEL``).  On any network/API error it falls back
  to the local assistant.

Commands (dictionaries) understood by the GUI
---------------------------------------------
    {"action": "play" | "pause" | "reset"}
    {"action": "step", "times": 1}
    {"action": "set_speed",   "target": "producers|consumers|all|P1|C2", "value": 0.1-1.0}
    {"action": "scale_speed", "target": "...", "factor": 0.6}
    {"action": "set_count",    "kind": "producers|consumers", "value": 1-6}
    {"action": "change_count", "kind": "producers|consumers", "delta": +1/-1}
    {"action": "set_buffer",    "value": 1-16}
    {"action": "change_buffer", "delta": +2/-2}
    {"action": "set_rate",   "value": 0.25-4}     # clock speed of the animation
    {"action": "scale_rate", "factor": 1.5}
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, field

from simulation import DEFAULT_SPEED as DEFAULT_, SPEED_MAX as SPEED_MAX_, SPEED_MIN as SPEED_MIN_


@dataclass
class Reply:
    text: str = ""
    commands: list = field(default_factory=list)
    source: str = "local"


# =============================================================================
#  Knowledge base
# =============================================================================
@dataclass
class Topic:
    id: str
    title: str
    keywords: list          # first keyword is the "primary" one
    answer: str


TOPICS = [
    Topic("critical_section", "Critical section",
          ["critical section", "critical region", "entry section", "exit section"],
          """A critical section is a block of code that accesses a shared resource and therefore must never be executed by more than one process at a time.

Structure of a process:
    entry section     <- wait(mutex)
    critical section  <- touch the shared data
    exit section      <- signal(mutex)
    remainder section

A correct solution must guarantee mutual exclusion, progress (no needless blocking) and bounded waiting (no starvation).
In this simulation the critical section is the moment when a producer inserts an item or a consumer removes one. The process inside it gets a RED border and appears as the holder of the semaphore 'mutex'."""),

    Topic("shared_resource", "Shared resource",
          ["shared resource", "shared data", "shared memory", "shared variable", "shared"],
          """A shared resource is anything that several processes/threads use at the same time: a variable, a data structure, a file, a device...
It is dangerous when at least one process modifies it, because the result then depends on the interleaving of the instructions (see 'race condition').
Here the shared resource is the bounded buffer together with its two indices (in / out) and its item counter. All producers and consumers use it, so access to it is protected by the semaphore 'mutex', while 'empty' and 'full' make sure nobody inserts into a full buffer or removes from an empty one."""),

    Topic("race_condition", "Race condition",
          ["race condition", "race", "interleaving", "inconsistent", "unsynchronized"],
          """A race condition happens when the outcome of a computation depends on the exact order in which concurrent processes access shared data.
Example: two producers both read in = 3, both write their item into slot 3, both set in = 4 -> one item is lost and the counter is wrong, because 'read in / write slot / update in' is not atomic.
Protection: execute that sequence inside a critical section guarded by a mutex (binary semaphore). The simulation counts overflows and underflows (top of the canvas): with correct semaphores they always stay at 0."""),

    Topic("mutual_exclusion", "Mutual exclusion",
          ["mutual exclusion", "mutex lock", "exclusive access", "one at a time"],
          """Mutual exclusion means that at most one process can be inside its critical section at any moment.
It is obtained with a binary semaphore (mutex) initialised to 1: wait(mutex) before the critical section, signal(mutex) after it. The first process passes (mutex 1 -> 0); the others block in the semaphore queue until the holder calls signal(mutex).
Watch the 'mutex' box in the animation: it displays its value, the current holder and the queue of waiting processes."""),

    Topic("semaphore", "Semaphore",
          ["semaphore", "dijkstra"],
          """A semaphore (Dijkstra, 1965) is an integer variable plus a queue of blocked processes, which can only be changed through two atomic operations:

    wait(S)   (P / down):  if S > 0 then S := S - 1  else block the caller in S.queue
    signal(S) (V / up):    if S.queue is not empty then wake up one process  else S := S + 1

- Counting semaphore: value 0..N, counts the available units of a resource.
- Binary semaphore (mutex): value 0 or 1, gives mutual exclusion.
Semaphores replace busy waiting by blocking: a waiting process leaves the CPU and sits in the Waiting state (YELLOW in the animation) until another process signals."""),

    Topic("mutex_binary", "Mutex / binary semaphore",
          ["binary semaphore", "mutex", "lock", "difference between mutex and semaphore", "mutex vs semaphore"],
          """A binary semaphore takes the values 0/1 and is used for mutual exclusion. A mutex is the same idea with an ownership rule: only the process that locked it may unlock it (a semaphore can be signalled by anybody, which is what makes 'empty' and 'full' work: producers signal 'full', consumers signal 'empty').
In the simulation 'mutex' is initialised to 1 and protects the buffer; its holder is displayed under the semaphore."""),

    Topic("counting_semaphore", "Counting semaphore",
          ["counting semaphore", "counting", "count resources", "resource counting"],
          """A counting semaphore can take any non-negative value and counts units of a resource: free slots, filled slots, available printers...
Here 'empty' starts at N (number of free slots) and 'full' at 0 (number of items). A producer consumes one 'empty' unit and produces one 'full' unit; a consumer does the opposite. When a counter reaches 0 the next process that waits on it blocks."""),

    Topic("wait_signal", "wait() and signal() (P and V)",
          ["wait signal", "p and v", "down up", "wait operation", "signal operation", "atomic operation"],
          """wait (P, 'proberen' = to test) tries to take a unit: if the value is > 0 it decrements it, otherwise the caller blocks.
signal (V, 'verhogen' = to increment) gives a unit back: it wakes up one blocked process if there is one, otherwise it increments the value.
Both operations must be atomic (indivisible), otherwise two processes could test and decrement the same value together. The OS guarantees that with interrupt masking or hardware instructions (test-and-set, compare-and-swap)."""),

    Topic("producer_consumer", "Producer-Consumer problem",
          ["producer consumer", "producer-consumer", "producers and consumers", "bounded buffer problem", "classical problem"],
          """Producers generate items and put them in a shared buffer; consumers take them out and use them. The buffer is bounded (N slots), so:
- a producer must wait when the buffer is FULL (otherwise buffer overflow),
- a consumer must wait when the buffer is EMPTY (otherwise buffer underflow),
- and the buffer itself is a critical section (race conditions with several producers/consumers).

Solution with three semaphores: mutex=1, empty=N, full=0.
  Producer: wait(empty); wait(mutex); insert; signal(mutex); signal(full)
  Consumer: wait(full);  wait(mutex); remove; signal(mutex); signal(empty)"""),

    Topic("bounded_buffer", "Bounded (circular) buffer",
          ["bounded buffer", "circular buffer", "buffer", "in and out", "slots"],
          """The bounded buffer is an array of N slots used as a circular queue. 'in' is the index where the next item will be inserted, 'out' the index of the next item to remove; both advance with (index + 1) mod N. Items therefore leave in FIFO order.
In the animation the markers 'in' (above) and 'out' (below) move around the slots; the semaphores guarantee that 'in' never overtakes 'out' (no overflow) and 'out' never overtakes 'in' (no underflow)."""),

    Topic("overflow", "Buffer overflow",
          ["overflow", "buffer full", "full buffer", "buffer is full", "producer blocks", "is full"],
          """Buffer overflow = inserting an item when all slots are occupied, which would overwrite data that has not been consumed yet.
It is prevented by the semaphore 'empty' (free slots): a producer must execute wait(empty) first. When empty = 0 the producer is BLOCKED (yellow, 'WAITING on empty') until a consumer frees a slot with signal(empty)."""),

    Topic("underflow", "Buffer underflow",
          ["underflow", "buffer empty", "empty buffer", "buffer is empty", "consumer blocks", "is empty"],
          """Buffer underflow = removing an item from an empty buffer, i.e. reading garbage or an old value.
It is prevented by the semaphore 'full' (filled slots): a consumer must execute wait(full) first. When full = 0 the consumer is BLOCKED (yellow, 'WAITING on full') until a producer inserts an item and calls signal(full)."""),

    Topic("sim_semaphores", "The three semaphores of the simulation",
          ["empty full mutex", "what do the semaphores mean", "semaphores in this simulation", "semaphore values", "three semaphores"],
          """- mutex (initial 1): mutual exclusion on the buffer. 0 = somebody is inside the critical section.
- empty (initial N): number of FREE slots. 0 = buffer full -> producers block.
- full (initial 0): number of FILLED slots. 0 = buffer empty -> consumers block.
Invariant: empty + full = N whenever nobody is between a wait and the matching signal. Each box shows the current value and the queue of blocked processes (FIFO)."""),

    Topic("wait_order", "Order of the wait() calls",
          ["order of wait", "swap wait", "wait(mutex) before wait(empty)", "wrong order", "swap the order"],
          """The order matters! If a producer did wait(mutex) BEFORE wait(empty) and the buffer were full, it would block while holding the mutex. The consumer that could free a slot needs the mutex too, so nobody could ever continue: DEADLOCK.
Rule: first wait on the counting semaphore (empty/full), then take the mutex; release in the opposite way (signal(mutex) first). The order of the signal() calls is not critical."""),

    Topic("deadlock", "Deadlock",
          ["deadlock", "circular wait", "coffman", "dead lock", "hold and wait"],
          """A deadlock is a situation where a set of processes are all blocked, each waiting for an event that only another process of the set can cause.
The four Coffman conditions must hold together: mutual exclusion, hold and wait, no preemption, circular wait. Breaking any one of them prevents deadlock (e.g. always acquire resources in the same global order).
The semaphore order in this simulation (empty/full first, then mutex) is deadlock-free."""),

    Topic("starvation", "Starvation",
          ["starvation", "starve", "indefinite blocking", "fairness", "fifo queue"],
          """Starvation (indefinite blocking) is when a process waits forever although the system keeps running, e.g. because others always get the resource first.
Our semaphores keep their blocked processes in a FIFO queue and wake the oldest one first, so every waiting process is eventually served (bounded waiting)."""),

    Topic("busy_waiting", "Busy waiting / spinlock",
          ["busy waiting", "spinlock", "spin lock", "busy wait", "polling", "spinning"],
          """Busy waiting means looping on a test until a condition becomes true (while (lock) {}), wasting CPU time. It is acceptable only for very short waits (spinlocks on multiprocessors).
Semaphores avoid it: a process that cannot proceed is put in a waiting queue and removed from the ready queue, and wakes up only when another process calls signal()."""),

    Topic("process_states", "Process states and colours",
          ["process state", "colors", "colours", "color", "green", "yellow", "gray", "grey", "legend", "red border"],
          """Colours in the animation:
- GREEN  = Running: the process executed an instruction in this tick.
- YELLOW = Waiting/Blocked on a semaphore (a dashed line links it to that semaphore).
- GREY   = Ready: runnable but not scheduled in this tick (slow processes are grey most of the time).
- RED border = the process is inside the critical section (holds the mutex).
The small bar at the bottom of a process is its speed."""),

    Topic("how_it_works", "How the simulation works",
          ["how does the simulation work", "how it works", "simulation work", "tick", "scheduler", "speed", "interleaving"],
          """Time is divided into ticks. In every tick each non-blocked process may execute ONE atomic instruction (a wait, a signal, or one step of producing/consuming). The processes are served in random order, so every run has a different interleaving.
A process's speed (0.1-1.0) is the fraction of ticks in which it is scheduled; 'Sim speed' only changes how fast ticks follow each other on screen. Step forward advances until at least one instruction has been executed."""),

    Topic("controls", "Controls and chat commands",
          ["how do i control", "controls", "commands", "what can you do", "help", "buttons", "play pause step", "how to use", "how do i", "how can i", "how to"],
          """Buttons: Play, Pause, Step forward (or Space / Right-arrow), Reset; sliders for the producers' speed, the consumers' speed and the global clock; spin boxes for the number of producers/consumers and buffer size.
You can also just tell me what to do, for example:
  - "Slow down the producers and speed up the consumers"
  - "Set the consumers' speed to 0.9" / "make P1 much faster"
  - "Add two producers" / "remove a consumer" / "use 4 consumers"
  - "Make the buffer bigger" / "set the buffer size to 3"
  - "Pause", "play", "step 5 times", "reset"
  - "Why is C1 blocked?" / "What is the status?"
or ask me about: critical sections, semaphores, race conditions, deadlock, ..."""),

    Topic("synchronization", "Process synchronisation",
          ["synchronization", "synchronisation", "synchronize", "synchronise", "coordination", "concurrency", "concurrent"],
          """Process synchronisation is the coordination of concurrent processes that share resources or depend on each other, so that the result is correct whatever the scheduling order.
It addresses two needs: mutual exclusion (don't touch shared data together) and condition synchronisation (wait until something is true, e.g. 'buffer not empty'). Tools: semaphores, mutexes, monitors, condition variables, message passing."""),

    Topic("atomicity", "Atomicity",
          ["atomic", "atomicity", "indivisible", "test and set", "compare and swap"],
          """An operation is atomic if it executes as one indivisible step: no other process can observe or interleave with its intermediate state. Semaphore operations must be atomic; the OS builds them from hardware primitives such as test-and-set or compare-and-swap (or by disabling interrupts on a single CPU)."""),

    Topic("monitor", "Monitors and condition variables",
          ["monitor", "condition variable", "pthread", "synchronized"],
          """A monitor is a higher-level construct: shared data plus the procedures that access it, with the guarantee that only one process is active inside at a time. Condition variables (wait/signal on a condition) let a process sleep inside the monitor until a condition holds. Java's synchronized + wait()/notify() work this way. Monitors are easier to use correctly than raw semaphores."""),

    Topic("multiple", "Several producers and consumers",
          ["multiple producers", "several producers", "many producers", "more than one producer", "multiple consumers", "why do we need mutex"],
          """With one producer and one consumer, 'in' is touched only by the producer and 'out' only by the consumer, so empty/full alone can be enough. With several producers (or consumers) two of them may update the same index/slot together, hence the mutex around the insertion (and the removal). Try adding producers: 'Add two producers'."""),

    Topic("classics", "Other classical problems",
          ["readers writers", "dining philosophers", "classical problems", "sleeping barber"],
          """Besides producer-consumer, the classical synchronisation problems are:
- Readers-writers: many readers may read at once, a writer needs exclusive access.
- Dining philosophers: five philosophers need two forks each; a naive solution deadlocks.
- Sleeping barber: a barber and a waiting room with limited chairs.
All can be solved with semaphores."""),
]

_STOP = {"what", "is", "a", "an", "the", "of", "in", "to", "and", "or", "does", "do", "are", "how",
         "why", "me", "you", "about", "tell", "explain", "can", "please", "mean", "means"}


def _stem(w: str) -> str:
    if len(w) <= 3:
        return w
    if w.endswith("ies"):
        return w[:-3] + "y"
    if w.endswith(("sses", "xes", "zes", "ches", "shes")):
        return w[:-2]
    if w.endswith("ing") and len(w) > 5:
        return w[:-3]
    if w.endswith("ed") and len(w) > 4:
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _tokens(text: str) -> set:
    return {_stem(w) for w in re.findall(r"[a-z_']+", text.lower()) if w not in _STOP}


class KnowledgeBase:
    def __init__(self, topics=TOPICS):
        self.topics = topics

    def search(self, text: str):
        """Return a list of (score, topic) sorted by decreasing relevance."""
        low = text.lower()
        toks = _tokens(low)
        scored = []
        for t in self.topics:
            s = 0
            for i, kw in enumerate(t.keywords):
                hit = (kw in low) if " " in kw or "-" in kw else (_stem(kw) in toks)
                if hit:
                    s += 3 if (" " in kw or "-" in kw) else 1
                    if i == 0:
                        s += 2
            if s:
                scored.append((s, t))
        scored.sort(key=lambda x: -x[0])
        return scored


# =============================================================================
#  Natural-language command parser
# =============================================================================
NUMBER_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "sixteen": 16,
                "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5}
_NUM = r"(\d+|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")"
_STRICT = {k: v for k, v in NUMBER_WORDS.items() if k not in ("a", "an", "un", "une")}
_NUM_STRICT = r"(\d+|" + "|".join(sorted(_STRICT, key=len, reverse=True)) + r")"


def _num(tok: str) -> int:
    return int(tok) if tok.isdigit() else NUMBER_WORDS[tok]


def _first(*matches):
    """Smallest start position among regex matches (None entries ignored)."""
    pos = [m.start() for m in matches if m]
    return min(pos) if pos else None


class CommandParser:
    SPLIT = re.compile(r"\s*(?:,|;|\band then\b|\bthen\b|\band\b|\bbut\b|\bwhile\b|\balso\b|\bet\b|\bpuis\b|\bmais\b)\s*")
    PAIR = re.compile(r"\b(producer|consumer|producteur|consommateur)s?\s+(?:and|et|&)\s+"
                      r"(producer|consumer|producteur|consommateur)s?\b")
    PROC_NAME = re.compile(r"\b(producer|consumer|prod|cons|p|c)\s*#?\s*(\d+)\b")

    SPEED_WORD = re.compile(r"\b(speed\w*|rate|pace|fast\w*|slow\w*|quick\w*|accelerat\w*|decelerat\w*|"
                            r"rapid\w*|ralenti\w*|acc[ée]l[eè]r\w*|vitesse|hasten\w*)\b")
    UP = re.compile(r"\b(fast\w*|speed\w*\s*up|accelerat\w*|increas\w*|rais\w*|boost\w*|quick\w*|hasten\w*|"
                    r"higher|more|rapid\w*|augment\w*|acc[ée]l[eè]r\w*|plus vite)\b")
    DOWN = re.compile(r"\b(slow\w*|decelerat\w*|decreas\w*|reduc\w*|lower\w*|less|fewer|ralenti\w*|"
                      r"diminu\w*|moins vite|calm\w*)\b")
    ADD = re.compile(r"\b(add|spawn|create|insert|more|another|extra|additional|new|ajout\w*|plus de)\b")
    REM = re.compile(r"\b(remove|delete|kill|fewer|less|drop|eliminate|retir\w*|supprim\w*|moins de)\b")
    NUMOF = re.compile(r"\b(number|count|amount|how many)\b")
    SETV = re.compile(r"\b(set|make|use|using|have|having|change|put|configure|want|need|run|assign|fix)\b")
    RESET = re.compile(r"\b(reset|restart|start over|reinitiali[sz]e|r[ée]initialis\w*|clear)\b")
    PAUSE = re.compile(r"\b(pause|stop|halt|freeze|suspend|hold|arr[eê]t\w*)\b")
    PLAY = re.compile(r"\b(play|resume|unpause|continue|start|begin|launch|go|lance\w*|d[ée]marre\w*)\b")
    STEP = re.compile(r"\b(steps?|next|advance|forward)\b")
    BUFFER = re.compile(r"\b(buffer|tampon|slots?|capacity)\b")
    BUF_VERB = re.compile(r"\b(make|set|increas\w*|decreas\w*|reduc\w*|enlarg\w*|expand\w*|shrink\w*|chang\w*|"
                          r"resiz\w*|add|remov\w*|grow|us\w*|put|give|have|extend\w*|lower\w*|rais\w*|want|need|"
                          r"augment\w*|diminu\w*|agrandi\w*)\b")
    BUF_UP = re.compile(r"\b(big\w*|larg\w*|expand\w*|grow\w*|increas\w*|enlarg\w*|more|add|extend\w*|extra|"
                        r"augment\w*|agrandi\w*|raise|higher)\b")
    BUF_DOWN = re.compile(r"\b(small\w*|shrink\w*|decreas\w*|reduc\w*|less|fewer|remov\w*|lower\w*|diminu\w*)\b")
    RATE = re.compile(r"\b(animation|simulation|overall|global|tick|clock|display|playback)\b")
    SMALL = re.compile(r"\b(slightly|a bit|a little|somewhat|marginally|un peu|lightly)\b")
    BIG = re.compile(r"\b(much|a lot|significantly|dramatically|drastically|way|very|really|greatly|heavily|"
                     r"beaucoup|tellement)\b")
    FACTORS = {"small": (1.25, 0.8), "normal": (1.6, 0.6), "big": (2.5, 0.4)}

    # ----------------------------------------------------------------- helpers
    @staticmethod
    def norm(text: str) -> str:
        t = text.lower().replace("’", "'").replace("×", "x")
        t = re.sub(r"\s+", " ", t).strip()
        return t

    def _targets(self, c: str):
        names = [("P" if m.group(1).startswith("p") else "C") + str(int(m.group(2)))
                 for m in self.PROC_NAME.finditer(c)]
        rest = self.PROC_NAME.sub(" ", c)
        groups = []
        if re.search(r"\b(producer|producteur|prod)s?\b", rest):
            groups.append("producers")
        if re.search(r"\b(consumer|consommateur|cons)s?\b", rest):
            groups.append("consumers")
        allw = bool(re.search(r"\b(all|everything|everyone|every (?:process|thread)|each process|tous|tout)\b", rest))
        return names, groups, allw, rest

    def _magnitude(self, c: str) -> str:
        if self.SMALL.search(c):
            return "small"
        if self.BIG.search(c):
            return "big"
        return "normal"

    def _direction(self, c: str) -> int:
        up, down = self.UP.search(c), self.DOWN.search(c)
        if up and down:
            return 1 if up.start() < down.start() else -1
        return 1 if up else (-1 if down else 0)

    def _speed_spec(self, c: str):
        """Explicit speed specification found in the clause, or None."""
        if re.search(r"\b(max|maximum|fastest|full speed|top speed|highest)\b", c):
            return ("set", SPEED_MAX_)
        if re.search(r"\b(min|minimum|slowest|lowest|crawl)\b", c):
            return ("set", SPEED_MIN_)
        if re.search(r"\b(default|normal speed|original|usual)\b", c):
            return ("set", DEFAULT_)
        if re.search(r"\b(half|halve)\b", c):
            return ("scale", 0.5)
        if re.search(r"\b(double|twice)\b", c):
            return ("scale", 2.0)
        d = self._direction(c)
        m = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:x|times)\b", c)
        if m:
            f = max(float(m.group(1)), 0.05)
            return ("scale", f if d >= 0 else 1.0 / f)
        m = re.search(r"\bby\s+(\d+(?:\.\d+)?)\s*%", c)
        if m:
            p = float(m.group(1)) / 100
            return ("scale", 1 + p if d >= 0 else max(1 - p, 0.05))
        m = re.search(r"(?:\bto|\bat|=|:)\s*(\d+(?:\.\d+)?)\s*(%)?", c)
        if m:
            v = float(m.group(1))
            if m.group(2):
                v /= 100
            elif v > 1:
                v = v / 10 if v <= 10 else v / 100
            return ("set", v)
        return None

    def _extract_count(self, rest: str):
        m = re.search(rf"(?:\bto|=|:|\bat|\bof)\s*{_NUM_STRICT}\b", rest)
        if m:
            return _num(m.group(1)), True
        m = re.search(rf"\b{_NUM}\s+(?:more\s+|extra\s+|additional\s+|new\s+|other\s+)*"
                      r"(?:producer|consumer|prod|cons|thread|process)", rest)
        if m:
            return _num(m.group(1)), False
        m = re.search(rf"\b{_NUM_STRICT}\b", rest)
        if m:
            return _num(m.group(1)), False
        return None, False

    def _buffer_cmd(self, rest: str):
        m = re.search(rf"(?:\bto|=|:|\bat|\bof|\bwith|\bde|\ben)\s*{_NUM_STRICT}\b", rest)
        if m:
            return {"action": "set_buffer", "value": _num(m.group(1))}
        m = re.search(rf"\b{_NUM_STRICT}\b", rest)
        n = _num(m.group(1)) if m else None
        up, down = self.BUF_UP.search(rest), self.BUF_DOWN.search(rest)
        if n is not None and (up or down):
            return {"action": "change_buffer", "delta": n if up else -n}
        if n is not None:
            return {"action": "set_buffer", "value": n}
        if up:
            return {"action": "change_buffer", "delta": 2}
        if down:
            return {"action": "change_buffer", "delta": -2}
        return None

    # ----------------------------------------------------------------- clauses
    def _parse_clause(self, c: str, carry: str):
        """Returns (list_of_commands, carry_prefix_for_next_clause)."""
        names, groups, allw, rest = self._targets(c)
        has_buffer = bool(self.BUFFER.search(rest))
        has_target = bool(names or groups or has_buffer)
        speed_word = self.SPEED_WORD.search(rest)
        up, down = self.UP.search(rest), self.DOWN.search(rest)

        # a clause such as "consumers" or "1 consumer" inherits the verb of the previous clause
        has_verb = bool(speed_word or up or down or self.ADD.search(rest) or self.REM.search(rest)
                        or self.SETV.search(rest) or self.PAUSE.search(rest) or self.PLAY.search(rest)
                        or self.STEP.search(rest) or self.RESET.search(rest))
        if carry and not has_verb and has_target:
            return self._parse_clause(carry + c, "")

        # a complaint such as "the buffer is too small" is not an order
        if re.search(r"\btoo\b", rest):
            return [], ""

        # 1. reset
        if self.RESET.search(rest) and not (speed_word or has_target):
            return [{"action": "reset"}], ""

        # 2. buffer size
        if has_buffer and self.BUF_VERB.search(rest) and not (speed_word and (groups or names)):
            cmd = self._buffer_cmd(rest)
            if cmd:
                return [cmd], ""

        # 3. number of producers / consumers
        if groups and not speed_word:
            n, absolute = self._extract_count(rest)
            numof = self.NUMOF.search(rest)
            add, rem = self.ADD.search(rest), self.REM.search(rest)
            if n is not None or add or rem or numof:
                delta = None
                if absolute and n is not None:
                    return [{"action": "set_count", "kind": g, "value": n} for g in groups], ""
                if rem or (down and (numof or n is not None)):
                    delta = -(n or 1)
                elif add or (up and (numof or n is not None)):
                    delta = n or 1
                elif n is not None:
                    return [{"action": "set_count", "kind": g, "value": n} for g in groups], ""
                if delta is not None:
                    return ([{"action": "change_count", "kind": g, "delta": delta} for g in groups],
                            "add " if delta > 0 else "remove ")
        if names and self.REM.search(rest) and not speed_word:
            kinds = {("producers" if n.startswith("P") else "consumers") for n in names}
            return [{"action": "change_count", "kind": k, "delta": -1} for k in sorted(kinds)], ""

        # 4. speed of one / several groups or processes
        targets = list(names) + list(groups)
        if not targets and allw and (speed_word or up or down):
            targets = ["all"]
        if targets and not has_buffer:
            d = self._direction(rest) if (speed_word or up or down) else 0
            spec = self._speed_spec(rest) if (speed_word or up or down or self.SETV.search(rest)) else None
            if spec is None and d != 0 and (speed_word or up or down):
                f = self.FACTORS[self._magnitude(rest)]
                spec = ("scale", f[0] if d > 0 else f[1])
            if spec is None and not (speed_word or up or down):
                if self.PAUSE.search(rest):
                    spec = ("set", SPEED_MIN_)
                elif self.PLAY.search(rest):
                    spec = ("set", DEFAULT_)
            if spec is not None:
                kind, val = spec
                if kind == "set":
                    return ([{"action": "set_speed", "target": t, "value": val} for t in targets],
                            "set speed ")
                return ([{"action": "scale_speed", "target": t, "factor": val} for t in targets],
                        "faster " if val > 1 else "slower ")

        # 5. global clock speed of the animation
        if not has_target and speed_word and not (names or groups):
            d = self._direction(rest)
            m = re.search(r"(?:\bto|\bat|=|:)\s*(\d+(?:\.\d+)?)\s*(x|%)?", rest)
            if m:
                v = float(m.group(1)) / (100 if m.group(2) == "%" else 1)
                return [{"action": "set_rate", "value": v}], ""
            if re.search(r"\b(max|maximum|fastest|full speed)\b", rest):
                return [{"action": "set_rate", "value": 4.0}], ""
            if re.search(r"\b(min|minimum|slowest|crawl)\b", rest):
                return [{"action": "set_rate", "value": 0.25}], ""
            if re.search(r"\b(default|normal)\b", rest):
                return [{"action": "set_rate", "value": 1.0}], ""
            if re.search(r"\b(half|halve)\b", rest):
                return [{"action": "scale_rate", "factor": 0.5}], ""
            if re.search(r"\b(double|twice)\b", rest):
                return [{"action": "scale_rate", "factor": 2.0}], ""
            if d != 0:
                f = self.FACTORS[self._magnitude(rest)]
                return [{"action": "scale_rate", "factor": f[0] if d > 0 else f[1]}], ""

        # 6. playback control
        if not has_target:
            if self.RESET.search(rest):
                return [{"action": "reset"}], ""
            if self.PAUSE.search(rest):
                return [{"action": "pause"}], ""
            if self.STEP.search(rest):
                m = re.search(rf"\b{_NUM_STRICT}\b", rest)
                return [{"action": "step", "times": _num(m.group(1)) if m else 1}], ""
            if self.PLAY.search(rest):
                return [{"action": "play"}], ""
        return [], ""

    def parse(self, text: str) -> list:
        t = self.norm(text).rstrip(" .!?")
        t = self.PAIR.sub(r"\1s \2s", t)
        commands, carry, ctx = [], "", ""
        for clause in self.SPLIT.split(t):
            clause = clause.strip()
            if not clause:
                continue
            # remember the last thing talked about so that "slow them down" / "make it bigger" work
            names, groups, _, rest = self._targets(clause)
            has_buf = bool(self.BUFFER.search(rest))
            if names or groups or has_buf:
                ctx = " ".join([n.lower() for n in names] + groups + (["buffer"] if has_buf else []))
            elif ctx and re.search(r"\b(it|them|they|those|these|that|ils|les|le|la)\b", clause):
                clause = clause + " " + ctx
            cmds, new_carry = self._parse_clause(clause, carry)
            if cmds:
                commands.extend(cmds)
                carry = new_carry
        return commands


# =============================================================================
#  Local assistant
# =============================================================================
QUESTION_START = re.compile(r"^(what|why|how|when|where|who|which|explain|describe|define|tell me|difference|"
                            r"is |are |does |do |did |compare|give me an example|show me how)")
POLITE = re.compile(r"\b(can|could|would|will)\s+you\b|\bplease\b")
GREETING = re.compile(r"^(hi|hello|hey|salut|bonjour|bonsoir|coucou|good (morning|evening|afternoon))\b")
THANKS = re.compile(r"\b(thanks?|thank you|merci)\b")

_WHY_BLOCKED = {
    "empty": "the buffer is FULL (no free slot), so a producer has to wait until a consumer frees a slot with signal(empty)",
    "full": "the buffer is EMPTY (nothing to consume), so a consumer has to wait until a producer inserts an item and calls signal(full)",
    "mutex": "another process is inside the critical section holding the mutex; it will be woken up by that process' signal(mutex)",
}


def describe_process(p: dict, state: dict) -> str:
    n, kind = p["name"], p["kind"]
    if p["state"] == "Blocked":
        sem = p["blocked_on"]
        extra = ""
        if sem == "mutex":
            holder = state["semaphores"]["mutex"].get("holder")
            extra = f" (currently held by {holder})" if holder else ""
        return (f"YELLOW  {n} ({kind}) is WAITING on semaphore '{sem}'{extra}: "
                f"{_WHY_BLOCKED.get(sem, 'the semaphore value is 0')}.")
    if p["state"] == "Running":
        cs = " It is inside the critical section (holds the mutex)." if p["in_critical_section"] else ""
        return f"GREEN  {n} ({kind}) is running: {p['activity']}.{cs}"
    return (f"GREY  {n} ({kind}) is ready but was not scheduled in this tick (speed {p['speed']}). "
            f"Last instruction: {p['activity']}.")


def describe_state(state: dict) -> str:
    b, s, st = state["buffer"], state["semaphores"], state["stats"]
    items = ", ".join(f"#{x}" if x else "-" for x in b["slots"])
    lines = [f"t = {state['time']}  |  buffer {b['count']}/{b['size']}  [{items}]  (in={b['in']}, out={b['out']})",
             "Semaphores: " + ", ".join(
                 f"{k}={v['value']}" + (f" (waiting: {', '.join(v['waiting'])})" if v["waiting"] else "")
                 for k, v in s.items()),
             f"Produced {st['produced']} / consumed {st['consumed']}  |  overflows {st['overflows']}, "
             f"underflows {st['underflows']}"]
    blocked = [p for p in state["processes"] if p["state"] == "Blocked"]
    if blocked:
        lines.append("Blocked: " + ", ".join(f"{p['name']} on {p['blocked_on']}" for p in blocked))
    else:
        lines.append("No process is blocked at the moment.")
    cs = [p["name"] for p in state["processes"] if p["in_critical_section"]]
    lines.append("Inside the critical section: " + (", ".join(cs) if cs else "nobody"))
    for kind in ("producer", "consumer"):
        ps = [p for p in state["processes"] if p["kind"] == kind]
        lines.append(f"{kind.capitalize()}s' speed: " + ", ".join(f"{p['name']}={p['speed']}" for p in ps))
    return "\n".join(lines)


class LocalAssistant:
    label = "Local NLU (offline)"

    def __init__(self):
        self.kb = KnowledgeBase()
        self.parser = CommandParser()

    @staticmethod
    def is_question(low: str) -> bool:
        return bool(QUESTION_START.match(low)) and not POLITE.search(low)

    def respond(self, text: str, state: dict) -> Reply:
        low = CommandParser.norm(text)
        if not low:
            return Reply("Type a question about synchronisation or a command such as 'slow down the producers'.")
        question = self.is_question(low)

        # --- questions about the *current* simulation ---------------------------------
        names = [("P" if m.group(1).startswith("p") else "C") + str(int(m.group(2)))
                 for m in CommandParser.PROC_NAME.finditer(low)]
        procs = {p["name"]: p for p in state["processes"]}
        if question or re.search(r"\b(status|state|summary|overview)\b", low):
            if names and re.search(r"\b(doing|why|what|state|status|blocked|waiting|stuck|happening)\b", low):
                return Reply("\n".join(describe_process(procs[n], state) for n in dict.fromkeys(names) if n in procs)
                             or "I don't see that process in the current configuration.")
            if re.search(r"\bwhy\b.*\b(block\w*|wait\w*|stuck|yellow|idle|not moving|not running|grey|gray)\b", low):
                blocked = [p for p in state["processes"] if p["state"] == "Blocked"]
                if not blocked:
                    return Reply("Right now no process is blocked. A process turns YELLOW when it executes "
                                 "wait(S) on a semaphore whose value is 0: a producer on 'empty' (buffer full), "
                                 "a consumer on 'full' (buffer empty), or anyone on 'mutex'. Let the simulation "
                                 "run, or slow down the consumers to see producers block.")
                return Reply("\n".join(describe_process(p, state) for p in blocked))
            if re.search(r"\b(status|what'?s (going on|happening)|what is happening|summary|overview|current state|"
                         r"where are we|state of the simulation)\b", low):
                return Reply(describe_state(state))
            if re.search(r"\bhow many (items|elements)\b|\b(is|are) the buffer (full|empty)\b", low):
                b = state["buffer"]
                return Reply(f"The buffer holds {b['count']} of {b['size']} items "
                             f"({'FULL' if b['count'] == b['size'] else 'EMPTY' if b['count'] == 0 else 'partially filled'}).")

        # --- commands ----------------------------------------------------------------
        if not question:
            cmds = self.parser.parse(low)
            if cmds:
                return Reply("", cmds)

        # --- small talk ---------------------------------------------------------------
        if GREETING.match(low) and len(low.split()) <= 4:
            return Reply("Hello! I can explain synchronisation concepts (semaphores, critical sections, race "
                         "conditions, deadlock...) and control the simulation. Try: 'Slow down the producers'.")
        if THANKS.search(low) and len(low.split()) <= 5:
            return Reply("You're welcome!")

        # --- knowledge base -----------------------------------------------------------
        hits = self.kb.search(low)
        if hits and hits[0][0] >= 2:
            best = hits[0][1]
            text_out = best.answer
            related = [t.title for s, t in hits[1:4] if s >= 2]
            if related:
                text_out += "\n\nRelated topics: " + ", ".join(related) + "."
            return Reply(text_out)

        topics = ", ".join(t.title.lower() for t in self.kb.topics[:8])
        return Reply("I'm not sure I understood. I can explain concepts such as " + topics +
                     "... or control the simulation (e.g. 'slow down the producers', 'add a consumer', "
                     "'set the buffer size to 4', 'pause'). Say 'help' for more examples.")


# =============================================================================
#  Optional LLM back-end (Anthropic Messages API, standard library only)
# =============================================================================
SYSTEM_PROMPT = """You are the built-in tutor of an interactive Operating-System concurrency visualizer used by 3rd-year \
university students. The simulation shows the Producer-Consumer problem with several producers, several consumers and a \
bounded circular buffer, synchronised with three semaphores: mutex=1, empty=N, full=0. Process colours: green=Running, \
yellow=Blocked on a semaphore, grey=Ready (not scheduled this tick), red border=inside the critical section.
Process names: producers P1..P6, consumers C1..C6. A process speed is in [0.1, 1.0] (fraction of ticks in which it executes \
an instruction, default 0.5). The global clock rate is in [0.25, 4].

Answer questions about synchronisation (critical section, shared resource, race condition, mutual exclusion, semaphores, \
deadlock, starvation, ...) clearly and briefly (max ~150 words), using the live state below when relevant.
When the user asks to change or control the simulation, return the matching commands. Allowed commands:
{"action":"play"} {"action":"pause"} {"action":"reset"} {"action":"step","times":N}
{"action":"set_speed","target":"producers|consumers|all|P1|C2","value":0.1-1.0}
{"action":"scale_speed","target":"...","factor":0.6}
{"action":"set_count","kind":"producers|consumers","value":1-6} {"action":"change_count","kind":"...","delta":1}
{"action":"set_buffer","value":1-16} {"action":"change_buffer","delta":2}
{"action":"set_rate","value":0.25-4} {"action":"scale_rate","factor":1.5}
"slow down" ~ factor 0.6, "speed up" ~ factor 1.6 (use 0.4 / 2.5 for "much").
Reply with ONLY a JSON object, no markdown: {"reply": "<text for the user, may be empty if only commands>", "commands": [ ... ]}
Use "commands": [] when no change is requested. Never invent commands outside the list.

CURRENT SIMULATION STATE (JSON):
"""


def _extract_json(s: str) -> dict:
    s = s.strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.M).strip()
    try:
        return json.loads(s)
    except ValueError:
        m = re.search(r"\{.*\}", s, re.S)
        if not m:
            raise
        return json.loads(m.group(0))


class ClaudeAssistant:
    API_URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key: str, model: str, local: LocalAssistant):
        self.api_key = api_key
        self.model = model
        self.local = local
        self.history: list = []
        self.label = f"Claude API ({model}) + offline fallback"

    def respond(self, text: str, state: dict) -> Reply:
        try:
            body = {
                "model": self.model,
                "max_tokens": 800,
                "system": SYSTEM_PROMPT + json.dumps(state, separators=(",", ":")),
                "messages": self.history[-8:] + [{"role": "user", "content": text}],
            }
            req = urllib.request.Request(
                self.API_URL, data=json.dumps(body).encode("utf-8"), method="POST",
                headers={"content-type": "application/json", "x-api-key": self.api_key,
                         "anthropic-version": "2023-06-01"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
            try:
                obj = _extract_json(raw)
                reply = str(obj.get("reply", "")).strip()
                cmds = [c for c in obj.get("commands", []) if isinstance(c, dict)]
            except ValueError:
                reply, cmds = raw.strip(), []
            self.history += [{"role": "user", "content": text},
                             {"role": "assistant", "content": reply or "(done)"}]
            self.history = self.history[-8:]
            while self.history and self.history[0]["role"] != "user":
                self.history.pop(0)
            return Reply(reply, cmds, source="claude")
        except Exception as exc:                      # network, quota, bad JSON ...
            r = self.local.respond(text, state)
            r.source = f"local (API unavailable: {type(exc).__name__})"
            return r


def make_assistant():
    """Pick the best available back-end. Returns (assistant, label)."""
    local = LocalAssistant()
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if key:
        model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
        a = ClaudeAssistant(key, model, local)
        return a, a.label
    return local, LocalAssistant.label
