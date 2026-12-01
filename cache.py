"""Caché de un nivel para lecturas. Las direcciones están en bytes."""

from dataclasses import dataclass, replace
from typing import Callable, Iterable


def natural(value: int, name: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} debe ser un entero no negativo")


@dataclass(frozen=True)
class Config:
    capacity: int = 64
    block_size: int = 16
    ways: int = 2

    def __post_init__(self):
        for value in (self.capacity, self.block_size, self.ways):
            if type(value) is not int or value <= 0:
                raise ValueError("Capacidad, bloque y vías deben ser enteros positivos")
        if self.capacity % (self.block_size * self.ways):
            raise ValueError("La capacidad debe contener un número exacto de conjuntos")

    @property
    def sets(self) -> int:
        return self.capacity // (self.block_size * self.ways)

    def decode(self, address: int) -> tuple[int, int, int, int]:
        natural(address, "dirección")
        block, offset = divmod(address, self.block_size)
        tag, index = divmod(block, self.sets)
        return block, offset, index, tag


@dataclass(frozen=True)
class Access:
    address: int
    pc: int

    def __post_init__(self):
        natural(self.address, "dirección")
        natural(self.pc, "PC")


@dataclass(frozen=True)
class Line:
    block: int
    tag: int
    insertion_pc: int
    inserted: int
    last_used: int


@dataclass(frozen=True)
class Event:
    position: int
    access: Access
    block: int
    index: int
    way: int
    hit: bool
    victim: int | None  # número de bloque desalojado


Selector = Callable[[int, tuple[Line, ...]], int]


@dataclass(frozen=True)
class Totals:
    hits: int
    misses: int

    @property
    def hit_rate(self) -> float:
        count = self.hits + self.misses
        return self.hits / count if count else 0.0


def summarize(events: Iterable[Event]) -> Totals:
    hits = misses = 0
    for event in events:
        if event.hit:
            hits += 1
        else:
            misses += 1
    return Totals(hits, misses)


def simulate(config: Config, trace: Iterable[Access], select: Selector):
    """Cada ejecución comienza vacía. El selector recibe solo residentes del conjunto."""
    sets: list[list[Line]] = [[] for _ in range(config.sets)]
    for pos, access in enumerate(trace):
        block, _, index, tag = config.decode(access.address)
        lines = sets[index]
        victim = None
        for way, line in enumerate(lines):
            if line.tag == tag:
                lines[way] = replace(line, last_used=pos)
                hit = True
                break
        else:
            hit = False
            incoming = Line(block, tag, access.pc, pos, pos)
            if len(lines) < config.ways:
                way = len(lines)
                lines.append(incoming)
            else:
                way = select(pos, tuple(lines))
                if type(way) is not int or not 0 <= way < len(lines):
                    raise ValueError("La política eligió una vía inválida")
                victim = lines[way].block
                lines[way] = incoming
        yield Event(pos, access, block, index, way, hit, victim)
