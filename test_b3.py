import unittest

from cache import Access, Config, simulate, summarize
from oraculos import MANUAL, accesses, check_events
from politicas import belady, fifo, lru


class ManualTests(unittest.TestCase):
    def test_tasas_y_conteos(self):
        cfg = Config()
        for names, row in MANUAL.items():
            trace = accesses(names)
            for i, policy in enumerate((fifo, lru, belady(cfg, trace))):
                with self.subTest(trace=names, policy=policy.__qualname__):
                    events = list(simulate(cfg, trace, policy))
                    check_events(self, events, names, row[i])
                    totals = summarize(events)
                    self.assertEqual(totals.hits, row[i].split().count("H"))
                    self.assertEqual(totals.hits + totals.misses, len(trace))
                    if names == "ABACA":
                        self.assertEqual(totals.hit_rate, (0.2, 0.4, 0.4)[i])

    def test_control_una_via(self):
        cfg = Config(64, 16, 1)
        trace = accesses("ABACA")
        for policy in (fifo, lru, belady(cfg, trace)):
            events = list(simulate(cfg, trace, policy))
            check_events(self, events, "ABACA", "F F H F(A) F(C)", indices=[0, 2, 0, 0, 0])
            self.assertEqual([e.way for e in events], [0] * 5)

    def test_belady_mira_bloques_no_bytes(self):
        cfg = Config()
        trace = (*accesses("ABC"), Access(15, 4))
        events = list(simulate(cfg, trace, belady(cfg, trace)))
        expected = [(0, 1, 0, False, None), (32, 2, 0, False, None),
                    (64, 3, 0, False, 2), (15, 4, 0, True, None)]
        self.assertEqual([(e.access.address, e.access.pc, e.index, e.hit, e.victim)
                          for e in events], expected)
