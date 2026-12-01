"""Trazas deterministas. longitud cuenta accesos y todos los PC son enteros."""

from itertools import cycle, islice

from cache import Access, Config, natural


def generar(tipo: str, longitud: int, config: Config) -> tuple[Access, ...]:
    natural(longitud, "longitud")
    if tipo == "secuencial":
        # Un mismo PC lee bytes consecutivos, incluidos los del mismo bloque.
        return tuple(Access(i, 1) for i in range(longitud))
    if tipo == "reutilizacion":
        # Un bucle visita dos veces el bloque caliente 0 por cada visita al 1.
        patron = ((0, 1), (1, 2), (0, 1))
    elif tipo == "conflictos":
        # vías + 1 bloques compiten por el conjunto 0. Un PC lee varios bloques.
        patron = tuple((i * config.sets, 1 + i % 2) for i in range(config.ways + 1))
    else:
        raise ValueError(f"Traza desconocida: {tipo}")
    return tuple(Access(block * config.block_size, pc)
                 for block, pc in islice(cycle(patron), longitud))
