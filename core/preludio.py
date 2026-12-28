"""Il preludio dei brani rapidi: una figura sola dall'inizio alla fine, e l'armonia che fa il viaggio.

- la figura di sedicesimi (il basso, poi le voci sopra) si sceglie una volta per tutto il brano;
- la voce piu' alta disegna una linea per gradi: ferma nell'esposizione, sale nello sviluppo fino al culmine, poi ridiscende;
- in fondo il basso resta sulla dominante (il pedale), poi sulla tonica; l'ultima battuta e' un accordo aperto e tenuto.

Prima erano quattro accordi arpeggiati sempre allo stesso modo, senza un punto d'arrivo.
"""

import random
from typing import Dict, List

from .insieme import free_part
from .newwave import _at, _pcs, _settle
from .rock import _span_at
from .soul import _seven
from .varianti_dati import GROOVES, PRELUDE

NONE = (0, 0, 0, 0)

# i gradini per mezza battuta: 0 il basso, 1-4 le voci dalla piu' bassa alla piu' alta
FIGURES = ((0, 1, 2, 3, 4, 2, 3, 4), (0, 2, 1, 3, 2, 4, 3, 2), (0, 2, 3, 4, 3, 2, 3, 1), (0, 1, 3, 2, 4, 3, 2, 3))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: l'esposizione, lo sviluppo, il ritorno, il finale col pedale."""
    show, growth, back, end = (names["a"], "verse", 8), (names["growth"], "bridge", 8), (names["a"], "verse", 8), (names["end"], "end", 8)
    short = (names["end"], "end", 4)
    body = ([show, short], [show, growth, short], [show, growth, end], [show, growth, back, end], [show, growth, back, growth, end], [show, back, growth, growth, back, end],
            [show, back, growth, growth, back, growth, back, end])
    return list(min(body, key=lambda s: abs(sum(b for *_x, b in s) - target)))


def voices(span, top: int) -> List[int]:
    """Le quattro voci strette sotto (e con) la nota in alto."""
    pcs = _pcs(span)
    return sorted([p for p in range(top, top - 22, -1) if p % 12 in pcs][:4])


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """La parte del pianoforte di una sezione. 'ring': il brano finisce qui."""
    from .bigband import _write
    if not free_part(c, "comp"):
        return {}
    scale, song = _seven(scale_pcs, tonic), random.Random(f"{c['seeds']['comp']}/preludio")
    figure, start = song.choice(FIGURES), song.choice((71, 72, 74))
    steps = tuple((k / 4.0, 0.25, (rung,)) for k, rung in enumerate(figure))
    if c.get("variants", NONE)[1]:                           # il numero dell'accompagnamento: un altro ritmo (core.varianti)
        steps = PRELUDE[GROOVES["preludio"][c["variants"][1] - 1]["comp"]]
    bars, down = int(round(total / 4.0)), {"light": 5, "normal": 2}.get(level, 0)
    climb = role in ("bridge", "chorus")
    top, events = start + (2 if turn and role == "verse" else 0), []
    for half in range(2 * bars):
        t0 = 2.0 * half
        place = half / max(1, 2 * bars - 1)
        if ring and half >= 2 * bars - 2:                    # l'accordo finale, aperto
            if half == 2 * bars - 2:
                span = _span_at(chords, t0)
                low = _at(span.root_pc, 36)
                events.append((t0, 4.0, [low, low + 7, *voices(span, _at(span.root_pc, 68))[-3:]], 70 - down))
            continue
        goal = start + (round(10 * min(1.0, place / 0.75)) - (0 if place <= 0.75 else 3) if climb else round(-5 * place) if role == "end" else (0, 1, 3, 1)[half // 2 % 4])
        span = _span_at(chords, t0)
        top = _settle(top + max(-3, min(3, goal - top)), _pcs(span), scale, 67, 86, True)
        stack = voices(span, top)
        pedal = role == "end" and (tonic + 7 if place < 0.5 else tonic) % 12
        bass = _at(pedal if role == "end" and pedal is not False else span.root_pc, 36 if climb or role == "end" else 40)
        swell = round(14 * place) if climb else round(-8 * place) if role == "end" else 0
        for t, long, rungs in steps:
            at = _span_at(chords, t0 + t)
            if at is not span:                               # un accordo che cambia dentro la mezza battuta
                span, stack = at, voices(at, _settle(top, _pcs(at), scale, 67, 86, True))
            events.append((t0 + t, long, [bass if rung == 0 else stack[rung - 1] for rung in rungs], 74 - down + swell - (0 if t == 0 else 4 if 4 in rungs else 9)))
    return {"comp": _write(events, total, 16)}
