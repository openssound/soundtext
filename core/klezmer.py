"""Il klezmer dei brani rapidi: il clarinetto che canta e ride, il violino, la fisarmonica, il trombone, il tamburo del bulgar.

Le proporzioni dei temi (ritmi, passi, ritorni) sono contate su circa 135 danze tradizionali (core.antichi); i temi nascono qui.

  - il modo e' quello frigio di dominante: la casa e' l'accordo maggiore di dominante della tonalita' minore, col passo di un tono e
    mezzo fra il secondo e il terzo grado; la terza parte si apre alla relativa maggiore;
  - il basso batte i quarti e l'ultimo della battuta sale o scende per gradi verso l'accordo che arriva;
  - il tamburo batte tre, tre e due; la fisarmonica sta in levare; il brano chiude coi tre colpi.
"""

import random
from typing import Dict, List

from .insieme import approach, cell_text, free_part, guests, until_change, writer
from .newwave import _at, _pcs, _settle
from .rock import _span_at
from .soul import _bare, _clear, _seven

HITS = ((0.0, 0.5, 104), (1.0, 0.5, 92), (2.0, 1.0, 110))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: l'introduzione sul bordone, le tre parti (la terza ha il ruolo del ponte), i tre colpi."""
    a, b, t = (names["first"], "verse", 8), (names["second"], "chorus", 8), (names["third"], "bridge", 8)
    head, tail = (names["intro"], "intro", 4), (names["end"], "end", 4)
    body = {8: [a], 16: [a, b], 24: [a, b, a], 32: [a, a, b, b], 40: [a, a, b, t, a], 56: [a, a, b, b, t, a, b], 72: [a, a, b, b, t, t, a, b, b],
            96: [a, a, b, b, t, t, a, a, b, b, t, b]}
    if target > 112:
        return [head, *([a, a, b, b, t, t] * 40)[:max(1, (target - 8 + 4) // 8 - 1)], b, tail]
    if target < 20:
        return [*body[8 if target < 16 else 16], tail]
    return [head, *body[min(body, key=lambda n: abs(n + 8 - target))], tail]


def bulgar(bars: int, role: str, seed: str, velocity: int, full: bool, fill: bool, crash: bool, ring: bool) -> dict:
    """Il tamburo: tre, tre e due sul rullante, la cassa sui quarti, il piatto in levare."""
    rng, cells = random.Random(seed), {}
    answer = rng.choice(((0, 3, 6), (0, 3, 6, 7), (3, 6)))
    for bar in range(bars):
        if ring and bar == bars - 1:
            for beat, _d, v in HITS:
                cells[16 * bar + int(4 * beat)] = (2, "[kick crash]" if beat == 2.0 else "[kick snare]", v)
            break
        last = fill and bar == bars - 1
        for i in range(16):
            half, names, weight = i % 8, [], 0
            if half % 4 == 0:
                names, weight = ["kick"], velocity if half == 0 else velocity - 8
            if half in (0, 3, 6) if not (i >= 8 and bar % 2) else half in answer:
                names, weight = [*names, "snare" if role != "intro" else "rimshot"], max(weight, velocity - (4 if half else 10))
            if full and half % 4 == 2:
                names, weight = [*names, "hihat_pedal"], max(weight, velocity - 22)
            if last and i >= 8:
                names, weight = ["snare"] if i < 14 else ["snare", "kick"], velocity - 24 + 3 * (i - 8)
            if crash and bar == 0 and i == 0:
                names = [*names, "crash"]
            if names:
                cells[16 * bar + i] = (1, cell_text(names), max(24, min(118, weight + rng.randint(-3, 3))))
    return cells


def _hand(span) -> List[int]:
    return sorted(_at(pc, 57) for pc in _pcs(span)[:3])


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """La banda di una sezione. 'ring': il brano finisce qui, coi tre colpi."""
    from .bigband import _gaps, _melody_notes
    from .metal import _write as _write_cells
    scale, sung, bars = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or [], int(round(total / 4.0))
    loud = role in ("chorus", "end", "loop", "solo") or turn > 0
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 5)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, HITS)
    out: Dict[str, str] = {}
    if free_part(c, "comp"):                                 # la fisarmonica: il levare; nell'introduzione il bordone
        if role == "intro":
            events = [(4.0 * b, 4.0, _hand(_span_at(chords, 4.0 * b)), 72 - down) for b in range(bars)]
        else:
            figure = random.Random(f"{c['seeds']['comp']}/klezmer/{role}").choice(((.5, 1.5, 2.5, 3.5), (.5, 1.5, 2.5, 3.0, 3.5), (.5, 1.5, 2.5, 3.5, 3.75)))
            events = [(4.0 * b + s, 0.25 if s in (3.5, 3.75) and 3.75 in figure else 0.5, _hand(_span_at(chords, 4.0 * b + s)), 84 - down) for b in range(bars) for s in figure]
        # il secondo grado abbassato del tema sta una nona minore sopra la fondamentale: quella nota la lascia al basso
        bare = _bare(_clear(events, sung), sung) if role != "intro" else _clear(events, sung)
        out["comp"] = line("comp", bare, _hand)
    if free_part(c, "bass"):
        events = []
        rng = random.Random(f"{c['seeds']['bass']}/klezmer/{role}")
        turns = rng.choice(((0, 0, 1, 0), (0, 1, 0, 1), (0, 0, 0, 1)))       # in quali battute il terzo tempo va alla quinta
        for t in range(0, int(round(total)), 1 if loud else 2):
            span = _span_at(chords, float(t))
            fifth = (span.root_pc + 7) % 12
            low = _at(fifth if t % 4 == 2 and turns[t // 4 % 4] and fifth in _pcs(span) else span.root_pc, 31)
            if t % 4 == 3 and events:                        # l'ultimo tempo porta per gradi all'accordo che arriva
                low = approach(chords, t + 1.0, total, events[-1][2][0], scale, 28, 48) or (_at(fifth, 31) if fifth in _pcs(span) else low)
            if any((p - low) % 12 == 6 for a, b, p, _v in sung if a < t + 1 and t < a + b):
                low = _at(span.root_pc, 31)
            events.append((float(t), 0.75, [low], 94 - down - (8 if t % 2 else 0)))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 31)])
    if free_part(c, "comp2"):                                # il violino: una terza o una sesta sotto il tema quando il ballo si scalda, se no note lunghe
        events = []
        if loud and sung:
            for t, d, p, v in sung:
                span = _span_at(chords, t)
                under = _settle(p - 4, _pcs(span), scale, p - 9, p - 3, d >= 1.0 or t % 2 < 1e-6)
                events.append((t, d, [under], min(86, v) - down))
        elif role != "intro":
            t, want = 0.0, 67
            while t < total - 1e-6:
                stop = min(until_change(chords, t, total), t + 4.0)
                want = _settle(want, _pcs(_span_at(chords, t)), scale, 60, 76, True)
                events.append((t, stop - t, [want], 62 - down))
                t = stop
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: [_at(span.root_pc, 62)]) if events else ""
    if free_part(c, "horn"):                                 # il trombone: risponde nei silenzi scivolando per gradi, tiene il basso cantabile nel ritornello
        events = []
        for a, b in _gaps(sung, total, 4.0) if role != "intro" else []:
            n = min(4, int((b - a) * 2))
            goal = _at(_span_at(chords, min(total - 0.25, a + (n - 1) / 2.0)).root_pc, 50)
            path = [m for m in range(goal - 9, goal + 1) if m % 12 in scale or m == goal][-n:]
            events += [(a + k / 2.0, 0.5, [m], 84 - down) for k, m in enumerate(path)]
        if role in ("chorus", "end", "bridge") and len(events) < 4:
            events = [(4.0 * b, 3.0, [_at(_span_at(chords, 4.0 * b).root_pc, 45)], 72 - down) for b in range(bars)]
        out["horn"] = line("horn", _clear(events, sung), lambda span: [_at(span.root_pc, 50)]) if events else ""
    if free_part(c, "drums"):
        shown = 92 - down - (14 if role == "intro" else 0)
        out["drums"] = _write_cells(bulgar(bars, role, f"{c['seeds']['drums']}/{role}/{turn + c.get('_lap', 0)}/klezmer", shown, loud, fill_last and bars >= 8, crash, ring), bars)
    return guests(c, out, line, chords, sung, total, 60 - down)
