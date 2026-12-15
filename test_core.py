"""Unit tests for the simulation engine and the chatbot (python -m unittest)."""
import random
import unittest

from chatbot import LocalAssistant
from simulation import SPEED_MAX, SPEED_MIN, Semaphore, Simulation


class SemaphoreTests(unittest.TestCase):
    def test_wait_signal_fifo(self):
        s = Semaphore("s", 1)
        self.assertTrue(s.wait("A"))
        self.assertFalse(s.wait("B"))
        self.assertFalse(s.wait("C"))
        self.assertEqual(s.signal(), "B")      # FIFO wake-up
        self.assertEqual(s.signal(), "C")
        self.assertIsNone(s.signal())
        self.assertEqual(s.value, 1)


class SimulationTests(unittest.TestCase):
    def test_invariants_random_runs(self):
        for seed in range(15):
            rnd = random.Random(seed)
            sim = Simulation(rnd.randint(1, 6), rnd.randint(1, 6), rnd.randint(1, 16), seed=seed)
            for p in sim.procs:
                p.speed = rnd.choice([0.1, 0.3, 0.5, 1.0])
            for _ in range(2000):
                sim.tick()
                self.assertLessEqual(sum(p.in_cs for p in sim.procs), 1)        # mutual exclusion
                self.assertTrue(0 <= sim.count <= sim.buffer_size)             # no over/underflow
            self.assertEqual((sim.overflows, sim.underflows), (0, 0))

    def test_producers_block_when_full_and_consumers_when_empty(self):
        sim = Simulation(3, 1, 2, seed=1)
        sim.set_speed("consumers", SPEED_MIN)
        for _ in range(400):
            sim.tick()
        self.assertTrue(any(p.blocked_on is sim.empty for p in sim.procs if p.kind == "producer"))
        sim = Simulation(1, 3, 4, seed=1)
        sim.set_speed("producers", SPEED_MIN)
        for _ in range(400):
            sim.tick()
        self.assertTrue(any(p.blocked_on is sim.full for p in sim.procs if p.kind == "consumer"))

    def test_step_always_progresses(self):
        sim = Simulation(1, 1, 3, seed=2)
        sim.set_speed("all", SPEED_MIN)
        self.assertGreaterEqual(sim.step(), 1)

    def test_speed_clamping_and_reconfigure_keeps_speeds(self):
        sim = Simulation(2, 2, 4)
        sim.set_speed("producers", 5)
        self.assertTrue(all(p.speed == SPEED_MAX for p in sim.resolve("producers")))
        sim.scale_speed("consumers", 0.001)
        self.assertTrue(all(p.speed == SPEED_MIN for p in sim.resolve("consumers")))
        sim.reconfigure(producers=4)
        self.assertEqual(sim.n_producers, 4)
        self.assertEqual(sim.resolve("P1")[0].speed, SPEED_MAX)
        self.assertEqual(sim.resolve("C1")[0].speed, SPEED_MIN)


class ChatbotTests(unittest.TestCase):
    def setUp(self):
        self.bot = LocalAssistant()
        self.state = Simulation().snapshot()

    def cmds(self, text):
        return self.bot.respond(text, self.state).commands

    def test_assignment_example(self):
        self.assertEqual(
            self.cmds("Slow down the producer threads and increase the speed of the consumer threads"),
            [{"action": "scale_speed", "target": "producers", "factor": 0.6},
             {"action": "scale_speed", "target": "consumers", "factor": 1.6}])

    def test_other_commands(self):
        self.assertEqual(self.cmds("pause"), [{"action": "pause"}])
        self.assertEqual(self.cmds("set the buffer size to 8"), [{"action": "set_buffer", "value": 8}])
        self.assertEqual(self.cmds("add two producers"),
                         [{"action": "change_count", "kind": "producers", "delta": 2}])
        self.assertEqual(self.cmds("set consumer 2 speed to 0.9"),
                         [{"action": "set_speed", "target": "C2", "value": 0.9}])

    def test_questions_are_not_commands(self):
        r = self.bot.respond("What is a semaphore?", self.state)
        self.assertEqual(r.commands, [])
        self.assertIn("semaphore", r.text.lower())
        self.assertEqual(self.cmds("How do I slow down the producers?"), [])


if __name__ == "__main__":
    unittest.main()
