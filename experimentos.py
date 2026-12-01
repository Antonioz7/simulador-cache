"""Reproduce la matriz de experimentos del bloque 5 desde la raíz del proyecto."""

import argparse
import csv
from pathlib import Path

from cache import Config, summarize
from simulador import comparar
from trazas import generar


CONFIGURACIONES = (Config(64, 16, 1), Config(64, 16, 2), Config(128, 16, 2))
PATRONES = ("secuencial", "reutilizacion", "conflictos")
POLITICAS = ("FIFO", "LRU", "Belady/MIN", "Inspirado en Hawkeye")
CORTE = 768
LONGITUD = 1536


def verificar(cfg, traza, entrenamiento, corridas):
    evaluacion = traza[CORTE:]
    if set(corridas) != set(POLITICAS):
        raise ValueError("Faltan políticas en la comparación")
    referencia = corridas["Belady/MIN"]
    max_aciertos = summarize(referencia).hits
    for politica, eventos in corridas.items():
        if tuple(e.access for e in eventos) != evaluacion:
            raise ValueError(f"{politica} evaluó una secuencia distinta")
        if eventos[0].hit or eventos[0].victim is not None:
            raise ValueError(f"{politica} inició con un evento incompatible con caché vacía")
        if summarize(eventos).hits > max_aciertos:
            raise ValueError(f"{politica} supera el óptimo MIN")
        if cfg.ways == 1 and eventos != referencia:
            raise ValueError(f"{politica} difiere en el control de una vía")

    # Perturbación posterior al corte: mantener media evaluación y repetir un acceso.
    comun = len(evaluacion) // 2
    alternativa = traza[:CORTE + comun] + (evaluacion[comun - 1],) * (len(evaluacion) - comun)
    otro_entrenamiento, otras = comparar(cfg, alternativa, CORTE)
    if otro_entrenamiento != entrenamiento:
        raise ValueError("El sufijo cambió el entrenamiento con el mismo prefijo")
    predictor = "Inspirado en Hawkeye"
    if otras[predictor][:comun] != corridas[predictor][:comun]:
        raise ValueError("El sufijo cambió una decisión anterior del predictor")


def escribir_csv(archivo, filas):
    with archivo.open("w", encoding="utf-8", newline="") as salida:
        escritor = csv.DictWriter(salida, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)


def graficar(resultados, archivo):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    tasas = {(r["patron"], r["politica"], r["capacidad_B"], r["vias"]):
             100 * r["aciertos"] / r["evaluacion"] for r in resultados}
    figura = Figure(figsize=(12.8, 4.7), layout="constrained")
    FigureCanvasAgg(figura)
    ejes = figura.subplots(1, 3, sharey=True)
    figura.suptitle("Tasa de aciertos por patrón de acceso", fontsize=19, fontweight="bold")
    for eje, patron, titulo in zip(ejes, PATRONES, ("Secuencial", "Reutilización", "Conflictos")):
        matriz = [[tasas[patron, politica, cfg.capacity, cfg.ways] for cfg in CONFIGURACIONES]
                  for politica in POLITICAS]
        imagen = eje.imshow(matriz, cmap="Blues", vmin=0, vmax=100, aspect="auto")
        eje.set_title(titulo, fontsize=14, pad=9)
        eje.set_xticks(range(3), ["64 B\n1 vía", "64 B\n2 vías", "128 B\n2 vías"])
        eje.set_yticks(range(4), POLITICAS)
        eje.tick_params(length=0, pad=6)
        for i, fila in enumerate(matriz):
            for j, tasa in enumerate(fila):
                etiqueta = f"{tasa:.2f} %".replace(".", ",")
                eje.text(j, i, etiqueta, ha="center", va="center",
                         color="white" if tasa > 60 else "#102949", fontsize=10)
        for borde in eje.spines.values():
            borde.set_visible(False)
    barra = figura.colorbar(imagen, ax=list(ejes), shrink=0.82, ticks=[0, 25, 50, 75, 100])
    barra.set_label("Aciertos (%)")
    figura.supxlabel("Bloques de 16 B   ·   768 accesos de evaluación por celda", fontsize=10)
    figura.savefig(archivo, dpi=160)


def ejecutar(destino):
    resultados, trazas, modelos = [], [], []
    for cfg in CONFIGURACIONES:
        for patron in PATRONES:
            traza = generar(patron, LONGITUD, cfg)
            entrenamiento, corridas = comparar(cfg, traza, CORTE)
            verificar(cfg, traza, entrenamiento, corridas)
            caso = dict(patron=patron, capacidad_B=cfg.capacity, bloque_B=cfg.block_size,
                        vias=cfg.ways, conjuntos=cfg.sets)
            for i, acceso in enumerate(traza):
                trazas.append(dict(**caso, acceso=i + 1,
                                   tramo="entrenamiento" if i < CORTE else "evaluacion",
                                   direccion_B=acceso.address, pc=acceso.pc))
            for pc in sorted({a.pc for a in traza[:CORTE]}):
                etiquetas = [e.kept for e in entrenamiento.labels if e.pc == pc]
                modelos.append(dict(**caso, pc=pc, ejemplos=len(etiquetas),
                                    conservadas=sum(etiquetas), puntuacion=entrenamiento.model.score(pc)))
            for politica, eventos in corridas.items():
                total = summarize(eventos)
                resultados.append(dict(**caso, politica=politica, entrenamiento=CORTE,
                                       evaluacion=len(eventos), aciertos=total.hits, fallos=total.misses,
                                       tasa_aciertos_pct=round(100 * total.hit_rate, 6)))
    destino.mkdir(parents=True, exist_ok=True)
    graficar(resultados, destino / "tasas.png")
    escribir_csv(destino / "tasas.csv", resultados)
    escribir_csv(destino / "trazas.csv", trazas)
    escribir_csv(destino / "modelos.csv", modelos)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=Path(__file__).parent / "bloque5")
    ejecutar(parser.parse_args().salida)
