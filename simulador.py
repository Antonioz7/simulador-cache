"""Ejecuta las cuatro políticas sobre el mismo tramo de evaluación."""

import argparse
from collections.abc import Sequence

from cache import Access, Config, natural, simulate, summarize
from politicas import belady, fifo, lru
from predictor import train
from trazas import generar


def comparar(config: Config, trace: Sequence[Access], corte: int):
    natural(corte, "entrenamiento")
    if corte > len(trace):
        raise ValueError("El entrenamiento supera la longitud de la traza")
    training = train(config, trace[:corte])
    evaluation = trace[corte:]
    policies = {"FIFO": fifo, "LRU": lru, "Belady/MIN": belady(config, evaluation),
                "Inspirado en Hawkeye": training.model.select}
    runs = {name: tuple(simulate(config, evaluation, policy)) for name, policy in policies.items()}
    return training, runs


def parse_access(item: str) -> Access:
    try:
        address, pc = item.split("@")
        return Access(int(address, 0), int(pc, 0))
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use dirección@PC, en decimal o hexadecimal") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--traza", choices=("secuencial", "reutilizacion", "conflictos"),
                        default="conflictos")
    source.add_argument("--accesos", nargs="+", type=parse_access, metavar="DIR@PC")
    parser.add_argument("--longitud", type=int, default=24, help="número de accesos generados")
    parser.add_argument("--entrenamiento", type=int, help="accesos iniciales (por defecto, la mitad)")
    parser.add_argument("--capacidad", type=int, default=64, help="bytes")
    parser.add_argument("--bloque", type=int, default=16, help="bytes")
    parser.add_argument("--vias", type=int, default=2)
    args = parser.parse_args()
    try:
        cfg = Config(args.capacidad, args.bloque, args.vias)
        trace = args.accesos or generar(args.traza, args.longitud, cfg)
        corte = len(trace) // 2 if args.entrenamiento is None else args.entrenamiento
        training, runs = comparar(cfg, trace, corte)
    except ValueError as error:
        parser.error(str(error))

    print(f"{cfg.capacity} B, bloque {cfg.block_size} B, {cfg.ways} vías, {cfg.sets} conjuntos")
    print(f"Entrenamiento {corte} accesos, evaluación {len(trace) - corte} accesos")
    print("Etiquetas de entrenamiento (acceso, bloque, PC de inserción, conservado)")
    for label in training.labels:
        print(label.position + 1, label.block, hex(label.pc), label.kept)
    print("Puntuaciones", dict(training.model.scores))
    for name, events in runs.items():
        print(f"\n{name}\nAcceso Dirección PC Bloque Conjunto Vía Resultado Víctima(bloque)")
        for e in events:
            print(e.position + 1, hex(e.access.address), hex(e.access.pc), e.block, e.index,
                  e.way, "H" if e.hit else "F", "-" if e.victim is None else e.victim)
        totals = summarize(events)
        print(f"{totals.hits} aciertos, {totals.misses} fallos, tasa {totals.hit_rate:.1%}")


if __name__ == "__main__":
    main()
