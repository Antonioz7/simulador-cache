"""Resultados manuales de las pruebas. F(A) indica fallo con desalojo de A."""

from cache import Access

ADDRESS = {"A": 0x00, "B": 0x20, "C": 0x40, "D": 0x10}
PC = {"A": 1, "B": 2, "C": 3, "D": 4}
BLOCK = {"A": 0, "B": 2, "C": 4, "D": 1}
SET = {"A": 0, "B": 0, "C": 0, "D": 1}

# Cada fila enumera en orden FIFO, LRU y MIN.
MANUAL = {
    "ABACA": ("F F H F(A) F(B)", "F F H F(B) H", "F F H F(B) H"),
    "ABCAB": ("F F F(A) F(B) F(C)", "F F F(A) F(B) F(C)", "F F F(B) H F(A)"),
    "ABC": ("F F F(A)", "F F F(A)", "F F F(A)"),
    "DABCD": ("F F F F(A) H", "F F F F(A) H", "F F F F(A) H"),
}


def accesses(names, pcs=None):
    if pcs is None:
        pcs = [PC[name] for name in names]
    return tuple(Access(ADDRESS[name], pc) for name, pc in zip(names, pcs, strict=True))


def check_events(test, events, names, decisions, pcs=None, indices=None):
    """Falla en el primer acceso distinto e indica todos sus campos auditados."""
    trace = accesses(names, pcs)
    if indices is None:
        indices = [SET[name] for name in names]
    rows = zip(events, names, trace, indices, decisions.split(), strict=True)
    for pos, (event, name, access, index, token) in enumerate(rows):
        victim = BLOCK[token[2]] if token.startswith("F(") else None
        expected = (pos, access, BLOCK[name], index, token == "H", victim)
        observed = (event.position, event.access, event.block, event.index, event.hit, event.victim)
        test.assertEqual(observed, expected, f"Primer acceso distinto: {pos + 1} ({name})")
