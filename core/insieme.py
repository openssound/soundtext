"""Quello che serve a ogni gruppo scritto a mano: le parti libere, i colpi del finale, il testo dentro l'estensione."""

from typing import List, Sequence, Tuple

from .marcia import within


def free_part(c: dict, part: str) -> bool:
    """La parte c'e' e non ha uno stile scelto a mano."""
    return part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")


def writer(c: dict, sung, chords, total: float, stop: float, grid: int, hits: Sequence[Tuple[float, float, int]]):
    """La funzione che scrive una parte: se il brano finisce qui ('stop' prima di 'total') le note si fermano e arrivano i colpi
    [(inizio, durata, peso)] sulle note di 'final'."""
    from .bigband import _write
    from .rock import _span_at

    def line(part: str, events: list, final) -> str:
        if stop < total - 1e-6:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6]
            events += [(stop + t, d, final(_span_at(chords, stop)), v) for t, d, v in hits]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, grid) if events else ""
    return line


def until_change(chords, t: float, total: float) -> float:
    """Dove cambia l'accordo dopo 't'."""
    return min([s.start_beat for s in chords if s.start_beat > t + 1e-6] or [total])


def cell_text(names: List[str]) -> str:
    return names[0] if len(names) == 1 else "[" + " ".join(names) + "]"
