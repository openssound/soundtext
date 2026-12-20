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


def soften(notes: list, harmony) -> list:
    """Il canto senza la quarta aumentata sopra il basso (il settimo grado sull'accordo di quarta): va alla quinta o alla terza, dove
    la frase sta andando. Le note dell'accordo e i sedicesimi di passaggio restano."""
    from .newwave import _pcs
    out = []
    for k, (t, d, p, mark) in enumerate(notes):
        span = harmony.chord_at(t)
        if (p - span.root_pc) % 12 == 6 and p % 12 not in _pcs(span) and (d >= 0.5 or t % 1 < 1e-6):
            goal = notes[k + 1][2] if k + 1 < len(notes) else p - 1
            third = next((p - s for s in (2, 3) if (p - s) % 12 in _pcs(span)), p + 1)
            p = third if goal < p or p + 1 > harmony.high else p + 1
        out.append((t, d, p, mark))
    return out
