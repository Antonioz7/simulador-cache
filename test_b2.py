import unittest

from cache import Config, simulate
from oraculos import MANUAL, accesses, check_events
from politicas import belady, fifo, lru


class PolicyTests(unittest.TestCase):
    def test_cuatro_trazas_manuales(self):
        cfg = Config()
        for names, expected in MANUAL.items():
            trace = accesses(names)
            for policy, decisions in zip((fifo, lru, belady(cfg, trace)), expected, strict=True):
                with self.subTest(trace=names, policy=policy.__qualname__):
                    check_events(self, simulate(cfg, trace, policy), names, decisions)
