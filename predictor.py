"""Predictor inspirado en Hawkeye con etiquetas MIN y frecuencias por PC de inserción."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from cache import Access, Config, Event, Line, simulate
from politicas import belady


@dataclass(frozen=True)
class Label:
    position: int
    block: int
    pc: int
    kept: int


@dataclass(frozen=True)
class Model:
    scores: Mapping[int, float]

    def __post_init__(self):
        object.__setattr__(self, "scores", MappingProxyType(dict(self.scores)))

    def score(self, pc: int) -> float:
        return self.scores.get(pc, 0.5)

    def select(self, position: int, lines: tuple[Line, ...]) -> int:
        def priority(way: int):
            line = lines[way]
            return self.score(line.insertion_pc), line.last_used, way

        return min(range(len(lines)), key=priority)


@dataclass(frozen=True)
class Training:
    model: Model
    labels: tuple[Label, ...]
    events: tuple[Event, ...]


def train(config: Config, prefix: Sequence[Access]) -> Training:
    oracle = belady(config, prefix)
    labels = []

    def label_residents(pos: int, lines: tuple[Line, ...]) -> int:
        victim = oracle(pos, lines)
        for way, line in enumerate(lines):
            labels.append(Label(pos, line.block, line.insertion_pc, int(way != victim)))
        return victim

    events = tuple(simulate(config, prefix, label_residents))
    totals = Counter(label.pc for label in labels)
    kept = Counter(label.pc for label in labels if label.kept)
    scores = {pc: kept[pc] / count for pc, count in totals.items()}
    return Training(Model(scores), tuple(labels), events)
