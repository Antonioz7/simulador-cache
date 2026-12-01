import unittest

from cache import Access, Config, simulate
from trazas import generar


class CacheTests(unittest.TestCase):
    def test_direccionamiento(self):
        cfg = Config()
        for address, expected in [(0, (0, 0, 0, 0)), (15, (0, 15, 0, 0)),
                                  (16, (1, 0, 1, 0)), (32, (2, 0, 0, 1)),
                                  (64, (4, 0, 0, 2))]:
            self.assertEqual(cfg.decode(address), expected)
        self.assertEqual([Config(c, 16, w).sets for c, w in [(64, 1), (64, 2), (128, 2)]],
                         [4, 2, 4])
        for args in [(0, 16, 2), (64, -1, 1), (64, 16, 0), (65, 16, 2), (64.0, 16, 2)]:
            with self.assertRaises(ValueError):
                Config(*args)
        for bad in [-1, 1.5, True]:
            with self.assertRaises(ValueError):
                cfg.decode(bad)

    def test_traza_manual(self):
        trace = [Access(0, 1), Access(15, 2), Access(16, 1)]
        events = list(simulate(Config(), trace, lambda *_: self.fail("Desalojo inesperado")))
        self.assertEqual([(e.access.address, e.access.pc, e.block, e.index, e.way, e.hit, e.victim)
                          for e in events],
                         [(0, 1, 0, 0, 0, False, None), (15, 2, 0, 0, 0, True, None),
                          (16, 1, 1, 1, 0, False, None)])

    def test_generadores(self):
        for cfg in [Config(64, 16, 1), Config(), Config(128, 16, 2)]:
            seq = generar("secuencial", 18, cfg)
            self.assertEqual([a.address for a in seq], list(range(18)))
            hot = generar("reutilizacion", 6, cfg)
            self.assertEqual([a.address for a in hot], [0, 16, 0, 0, 16, 0])
            conflict = generar("conflictos", 2 * (cfg.ways + 1), cfg)
            self.assertEqual([a.address for a in conflict],
                             [i * cfg.sets * 16 for i in range(cfg.ways + 1)] * 2)
            self.assertEqual(conflict, generar("conflictos", len(conflict), cfg))
            self.assertEqual(generar("conflictos", 0, cfg), ())
