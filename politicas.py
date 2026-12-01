"""Selectores de víctima. La posición y los índices de vía comienzan en cero."""

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Sequence
from math import inf

from cache import Access, Config, Line, Selector


def fifo(position: int, lines: tuple[Line, ...]) -> int:
    return min(range(len(lines)), key=lambda way: lines[way].inserted)


def lru(position: int, lines: tuple[Line, ...]) -> int:
    return min(range(len(lines)), key=lambda way: lines[way].last_used)


def belady(config: Config, trace: Sequence[Access]) -> Selector:
    positions: dict[int, list[int]] = defaultdict(list)
    for pos, access in enumerate(trace):
        positions[access.address // config.block_size].append(pos)

    def select(pos: int, lines: tuple[Line, ...]) -> int:
        def next_use(way: int) -> float | int:
            uses = positions[lines[way].block]
            future = bisect_right(uses, pos)
            return uses[future] if future < len(uses) else inf

        # max conserva la primera vía en caso de empate.
        return max(range(len(lines)), key=next_use)

    return select
