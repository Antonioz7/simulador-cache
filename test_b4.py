import unittest

from cache import Config, Line, simulate
from oraculos import accesses, check_events
from politicas import belady
from predictor import Label, Model, train
from simulador import comparar


class PredictorTests(unittest.TestCase):
    def test_etiquetas_y_pc_de_insercion(self):
        for names, pcs, expected, pos in [
            ("ABCA", [1, 2, 3, 4], "F F F(B) H", 2),
            ("AABCA", [1, 4, 2, 3, 5], "F H F F(B) H", 3),
        ]:
            with self.subTest(trace=names):
                result = train(Config(), accesses(names, pcs))
                check_events(self, result.events, names, expected, pcs)
                self.assertEqual(result.labels, (Label(pos, 0, 1, 1), Label(pos, 2, 2, 0)))
                self.assertEqual(result.model.scores, {1: 1, 2: 0})

    def test_frecuencias(self):
        result = train(Config(), accesses("ABCAB"))
        check_events(self, result.events, "ABCAB", "F F F(B) H F(A)")
        self.assertEqual(result.labels, (Label(2, 0, 1, 1), Label(2, 2, 2, 0),
                                         Label(4, 0, 1, 0), Label(4, 4, 3, 1)))
        self.assertEqual(result.model.scores, {1: 0.5, 2: 0, 3: 1})

    def test_puntuacion_antes_de_lru(self):
        model = train(Config(), accesses("ABCA")).model
        check_events(self, simulate(Config(), accesses("BABC"), model.select),
                     "BABC", "F F H F(B)")

    def test_desconocidos_y_desempates(self):
        model = Model({})
        self.assertEqual(model.score(1), 0.5)
        check_events(self, simulate(Config(), accesses("ABAC"), model.select),
                     "ABAC", "F F H F(B)")
        # Igual recencia solo puede construirse fuera de una traza serial.
        lines = (Line(2, 1, 2, 1, 8), Line(0, 0, 1, 0, 8))
        self.assertEqual(model.select(9, lines), 0)

    def test_entrenamiento_aislado_del_sufijo(self):
        cfg = Config()
        expected = (Label(2, 0, 1, 0), Label(2, 2, 2, 1))
        for tail, leaked_victim in [("A", 2), ("B", 0)]:
            trace = accesses("ABC" + tail)
            result, runs = comparar(cfg, trace, 3)
            check_events(self, result.events, "ABC", "F F F(A)")
            self.assertEqual(result.labels, expected)
            self.assertEqual(result.model.scores, {1: 0, 2: 1})
            for events in runs.values():
                check_events(self, events, tail, "F")
            # Control sensible: MIN que alcanza a ver el sufijo sí cambia de víctima.
            unrestricted = list(simulate(cfg, trace, belady(cfg, trace)))
            self.assertEqual(unrestricted[2].victim, leaked_victim)

    def test_modelo_congelado_futuros_distintos(self):
        cfg = Config()
        model = train(cfg, accesses("ABCA")).model
        common = []
        for tail, decisions, oracle_victim in [("A", "F F H F(B) H", 2),
                                               ("B", "F F H F(B) F(C)", 0)]:
            names = "BABC" + tail
            trace = accesses(names)
            events = list(simulate(cfg, iter(trace), model.select))
            check_events(self, events, names, decisions)
            common.append(events[:4])
            reference = list(simulate(cfg, trace, belady(cfg, trace)))
            self.assertEqual(reference[3].victim, oracle_victim)
            self.assertEqual(model.scores, {1: 1, 2: 0})
        self.assertEqual(common[0], common[1])
        with self.assertRaises(TypeError):
            model.scores[1] = 0

    def test_control_una_via_cuatro_politicas(self):
        cfg = Config(64, 16, 1)
        _, runs = comparar(cfg, accesses("ABCA" + "ABACA"), 4)
        self.assertEqual(len(runs), 4)
        for events in runs.values():
            check_events(self, events, "ABACA", "F F H F(A) F(C)", indices=[0, 2, 0, 0, 0])
            self.assertEqual(events, runs["FIFO"])

    def test_extremos_del_corte(self):
        trace = accesses("ABC")
        result, runs = comparar(Config(), trace, 0)
        self.assertEqual(result.labels, ())
        for events in runs.values():
            check_events(self, events, "ABC", "F F F(A)")
        _, runs = comparar(Config(), trace, 3)
        self.assertTrue(all(not events for events in runs.values()))
        for invalid in (-1, 4):
            with self.assertRaises(ValueError):
                comparar(Config(), trace, invalid)
