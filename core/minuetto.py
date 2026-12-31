"""Il minuetto dei brani rapidi: due parti con le loro riprese, il Trio e il ritorno da capo.

- la melodia: quattro figure di due battute (proposta, risposta, proposta, cadenza); la ripresa e' fiorita per gradi;
- il basso conversa col canto: fondamentale e passi verso l'accordo dopo, e la cadenza in fondo a ogni parte;
- il clavicembalo posa gli accordi sul due e sul tre, nelle riprese li spezza a crome; nel Trio le voci si diradano e il canto scende.

Prima A e B tornavano identiche quattro volte, su un canto che non usciva da una quinta.
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, kindred, led, soften
from .marcia import flow, within
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

BAR, CELL = 3.0, 6.0
TUNES = {
    "verse": (
        (((0, 1, 4), (1, .5, 0), (1.5, .5, 1), (2, .5, 2), (2.5, .5, 3), (3, 1, 4), (4, 1, 4), (5, 1, 5)), ((0, 1, 5), (1, .5, 3), (1.5, .5, 4), (2, .5, 5), (2.5, .5, 6), (3, 1, 7), (4, 1, 6), (5, 1, 5)),
         ((0, 1, 4), (1, .5, 5), (1.5, .5, 4), (2, .5, 3), (2.5, .5, 2), (3, 1, 3), (4, .5, 4), (4.5, .5, 3), (5, 1, 2)), ((0, 1, 3), (1, .5, 2), (1.5, .5, 1), (2, 1, 2), (3, 3, 1))),
        (((0, 1, 7), (1, 1, 6), (2, 1, 5), (3, 1, 4), (4, .5, 3), (4.5, .5, 4), (5, 1, 5)), ((0, 1, 5), (1, 1, 4), (2, 1, 3), (3, 1, 2), (4, .5, 1), (4.5, .5, 2), (5, 1, 3)),
         ((0, 1, 4), (1, 1, 5), (2, 1, 6), (3, 1, 7), (4, .5, 8), (4.5, .5, 7), (5, 1, 6)), ((0, .5, 5), (.5, .5, 4), (1, 1, 3), (2, 1, 2), (3, 3, 4))),
        (((0, .5, 2), (.5, .5, 3), (1, 1, 4), (2, 1, 4), (3, .5, 5), (3.5, .5, 4), (4, 1, 3), (5, 1, 2)), ((0, .5, 1), (.5, .5, 2), (1, 1, 3), (2, 1, 3), (3, .5, 4), (3.5, .5, 3), (4, 1, 2), (5, 1, 1)),
         ((0, .5, 2), (.5, .5, 3), (1, 1, 4), (2, 1, 5), (3, .5, 6), (3.5, .5, 7), (4, 1, 8), (5, 1, 7)), ((0, 1, 6), (1, .5, 5), (1.5, .5, 4), (2, 1, 3), (3, 3, 4))),
    ),
    "chorus": (
        (((0, 1, 9), (1, .5, 7), (1.5, .5, 8), (2, .5, 9), (2.5, .5, 7), (3, 1, 8), (4, .5, 6), (4.5, .5, 7), (5, 1, 8)), ((0, 1, 7), (1, .5, 5), (1.5, .5, 6), (2, .5, 7), (2.5, .5, 5), (3, 1, 6), (4, .5, 5), (4.5, .5, 6), (5, 1, 7)),
         ((0, 1, 8), (1, .5, 9), (1.5, .5, 10), (2, 1, 11), (3, 1, 10), (4, .5, 9), (4.5, .5, 8), (5, 1, 9)), ((0, 1, 8), (1, .5, 7), (1.5, .5, 6), (2, 1, 8), (3, 3, 7))),
        (((0, 1, 8), (1, 1, 8), (2, .5, 9), (2.5, .5, 8), (3, 1, 7), (4, 1, 6), (5, 1, 5)), ((0, 1, 7), (1, 1, 7), (2, .5, 8), (2.5, .5, 7), (3, 1, 6), (4, 1, 5), (5, 1, 4)),
         ((0, 1, 9), (1, 1, 9), (2, .5, 10), (2.5, .5, 9), (3, 1, 8), (4, 1, 9), (5, 1, 10)), ((0, .5, 9), (.5, .5, 8), (1, 1, 7), (2, 1, 6), (3, 3, 7))),
        (((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, .5, 8), (2, 1, 9), (3, 1, 10), (4, 2, 9)), ((0, .5, 6), (.5, .5, 7), (1, .5, 8), (1.5, .5, 7), (2, 1, 8), (3, 1, 9), (4, 2, 8)),
         ((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, .5, 10), (2, 1, 11), (3, 1, 10), (4, 1, 9), (5, 1, 8)), ((0, .5, 9), (.5, .5, 8), (1, .5, 7), (1.5, .5, 6), (2, 1, 8), (3, 3, 7))),
    ),
    "bridge": (
        (((0, 2, 4), (2, 1, 3), (3, 2, 2), (5, 1, 3)), ((0, 2, 3), (2, 1, 2), (3, 2, 1), (5, 1, 2)), ((0, 2, 4), (2, 1, 5), (3, 2, 6), (5, 1, 5)), ((0, 1, 4), (1, 1, 3), (2, 1, 2), (3, 3, 4))),
        (((0, 1, 2), (1, 1, 3), (2, 1, 4), (3, 2, 4), (5, 1, 5)), ((0, 1, 4), (1, 1, 3), (2, 1, 2), (3, 3, 3)), ((0, 1, 2), (1, 1, 3), (2, 1, 4), (3, 2, 5), (5, 1, 6)), ((0, 1, 5), (1, 1, 4), (2, 1, 3), (3, 3, 4))),
    ),
}


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: le due parti con le riprese, il Trio, il da capo senza riprese; l'ultima B chiude."""
    a, b, trio = (names["a"], "verse", 8), (names["b"], "chorus", 8), (names["trio"], "bridge", 8)
    body = min(([a, b], [a, a, b, b], [a, a, b, trio, a, b], [a, a, b, b, trio, trio, a, b], [a, a, b, b, trio, trio, a, a, b, b],
                [a, a, b, b, trio, trio, a, b, trio, a, a, b, b], [a, a, b, b, trio, trio, a, a, b, b, trio, trio, a, a, b, b]), key=lambda s: abs(8 * len(s) - target))
    return [*body[:-1], (names["b"], "end", 8)]


def minuet_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' la ripresa (dispari: fiorita)."""
    theme, turn = divmod(int(seed), 8)
    part = role if role in ("verse", "bridge") else "chorus"
    tune = kindred(random.Random(f"{theme}/minuetto/{part}").choice(TUNES[part]), f"{theme}/minuetto/{part}", bar=BAR)
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    plan = [tune[-1] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - BAR if role == "end" else total, lift, 0, role == "end", cell=CELL, bar=BAR)
    made = led(made, harmony, scale, bar=BAR, pull=0.7, pure=0.5, flowing=True, hold=1.0)
    if turn % 2 or role == "end":
        made = flow(made, scale, min(range_high, comfort_high or range_high), True)
    return (soften(made, harmony), harmony, *rest)


def _hand(span, low: int) -> List[int]:
    return sorted(_at(pc, low) for pc in _pcs(span)[:4])


def bass_line(chords, total: float, scale, role: str, velocity: int, turn: int = 0) -> list:
    """Il violoncello: la fondamentale e il passo verso l'accordo dopo; nella B una nota per tempo, nel Trio note tenute."""
    out, bars = [], int(round(total / BAR))
    for bar in range(bars):
        t0 = BAR * bar
        span, after = _span_at(chords, t0), _span_at(chords, min(total - 0.01, t0 + BAR))
        root, goal = _at(span.root_pc, 38), _at(after.root_pc, 38)
        late = _span_at(chords, t0 + 2.0)
        if late is not span:                                 # l'accordo cambia dentro la battuta
            turns = [x for x in chords if t0 + 1e-6 < x.start_beat < t0 + BAR - 1e-6]
            cut = turns[0].start_beat - t0
            out += [(t0, cut, [root], velocity), (t0 + cut, BAR - cut, [_at(turns[0].root_pc, 38)], velocity - 6)]
            continue
        if bar == bars - 1 or role == "bridge":
            out.append((t0, 3.0 if role == "bridge" else 2.0, [root], velocity))
            continue
        side = 1 if goal < root else -1
        way = [p for p in range(goal + side, goal + side * 6, side) if p % 12 in scale][:2][::-1]
        third = next((p for p in _hand(span, root) if p > root), root)
        if goal == root:
            out += [(t0, 2.0, [root], velocity), (t0 + 2, 1.0, [third if bar % 2 else root], velocity - 8)]
        elif role in ("chorus", "end") or turn % 2:
            out += [(t0, 1.0, [root], velocity), (t0 + 1, 1.0, [third], velocity - 8), (t0 + 2, 1.0, [way[-1]], velocity - 6)]
        else:
            out += [(t0, 2.0, [root], velocity), (t0 + 2, 1.0, [way[-1]], velocity - 8)]
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    scale, sung, bars = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or [], int(round(total / BAR))
    soft = role == "bridge"
    # la forza a gradini: la A in mezzo, la sua ripresa in eco, la B a piena mano, il Trio piano
    down, stop = {"light": 4, "normal": 2}.get(level, 0) + (8 if soft else 6 if role == "verse" and turn % 2 else 2 if role == "verse" else -4), total - BAR if ring else total
    out: Dict[str, str] = {}

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6] + [(stop, BAR, final(_span_at(chords, stop)), 82)]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, 8) if events else ""

    if free_part(c, "bass"):
        out["bass"] = line("bass", bass_line(chords, total, scale, role, 88 - down, turn), lambda span: [_at(span.root_pc, 38)])
    for part in ("comp", "comp2"):
        if not free_part(c, part):
            continue
        events = []
        for bar in range(bars):
            t0 = BAR * bar
            if soft or turn % 2 or role == "end":            # spezzato a crome
                for k, rung in enumerate((0, 2, 1, 2, 1, 2) if not soft else (0, 1, 2, 1, 2, 1)):
                    if k == 0 or not soft or bar % 4 != 3:
                        events.append((t0 + k / 2.0, 0.5, [_hand(_span_at(chords, t0 + k / 2.0), 53)[rung]], 78 - down - (0 if k == 0 else 6)))
            else:
                events += [(t0 + s, 1.0, _hand(_span_at(chords, t0 + s), 53), 74 - down - (0 if s == 1 else 4)) for s in (1.0, 2.0) if bar < bars - 1 or s == 1.0]
        out[part] = line(part, _clear(events, sung), lambda span: _hand(span, 53))
    return out
