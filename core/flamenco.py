"""Il flamenco e la rumba dei brani rapidi: la chitarra che rasguea, quella che canta, le mani, la cassa di legno.

I passi dei temi del flamenco sono contati su una ventina di fandanghi e malaguene liberi (core.antichi); i ritmi del compas e della
rumba sono quelli della tradizione; due ventagli della rumba vengono dai tangos flamencos trascritti. I temi nascono qui.

  - il modo e' quello frigio: la casa e' l'accordo maggiore di dominante della tonalita' minore, dove scende la cadenza andalusa;
  - il flamenco gira su dodici tempi, quattro battute di tre quarti, con gli accenti sul primo, quarto, settimo, nono e undicesimo;
  - la rumba e' in quattro, a sedicesimi, con l'accento ogni tre: il ventaglio della mano destra, le mani in contrattempo.
"""

import random
from typing import Dict, List, Tuple

from .insieme import approach, cell_text, free_part, guests, writer
from .newwave import _at, _pcs
from .rock import _span_at
from .soul import _clear, _seven

ACCENTS = (0, 3, 6, 8, 10)                                   # dentro i dodici tempi
# il ventaglio della rumba: (sedicesimo, forza) su una battuta
FANS = (((0, 0), (2, 16), (3, 2), (5, 18), (6, 4), (8, 14), (10, 2), (11, 18), (12, 4), (14, 14)),
        ((0, 0), (3, 4), (4, 16), (6, 2), (8, 14), (10, 4), (12, 2), (13, 18), (14, 12)),
        ((0, 0), (2, 14), (4, 6), (6, 2), (7, 18), (8, 14), (10, 4), (12, 6), (14, 2), (15, 18)),
        # il passo dei tangos flamencos: il basso da solo sull'uno, due colpi vicini, l'accento sul quattro
        ((0, 20), (2, 4), (3, 14), (4, 2), (6, 4), (7, 14), (8, 2), (12, 0)),
        ((0, 20), (2, 6), (3, 14), (4, 20), (6, 6), (7, 14), (8, 20), (10, 6), (11, 14), (12, 0), (14, 14)))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)] del flamenco: ogni otto battute due giri di dodici tempi; le falsete della chitarra fra le strofe."""
    a, r, s = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["falseta"], "solo", 8)
    head, tail = (names["intro"], "intro", 8), (names["end"], "end", 4)
    body = {8: [a], 16: [a, r], 24: [a, s, r], 32: [a, r, s, r], 40: [a, a, r, s, r], 48: [a, a, r, s, a, r], 64: [a, a, r, s, a, a, r, r],
            80: [a, a, r, s, a, a, r, s, r, r]}
    if target > 98:
        return [head, *([a, a, r, s] * 60)[:max(1, (target - 12 + 4) // 8 - 1)], r, tail]
    if target < 20:
        return [*body[8 if target < 16 else 16], tail]
    return [head, *body[min(body, key=lambda n: abs(n + 12 - target))], tail]


def rumba_layout(target: int, names: dict) -> list:
    """Le sezioni della rumba: le strofe, il ritornello di tutti, la chitarra sola, la chiusa."""
    a, r, s = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["guitar"], "solo", 8)
    head, tail = (names["intro"], "intro", 4), (names["end"], "end", 4)
    body = {8: [r], 16: [a, r], 24: [a, a, r], 32: [a, r, a, r], 40: [a, a, r, s, r], 48: [a, a, r, a, r, r], 56: [a, a, r, s, a, r, r],
            72: [a, a, r, a, r, s, a, r, r]}
    if target > 88:
        return [head, *([a, a, r, s, r] * 50)[:max(1, (target - 8 + 4) // 8 - 1)], r, tail]
    if target < 14:
        return [r, tail]
    return [head, *body[min(body, key=lambda n: abs(n + 8 - target))], tail]


def _grip(span, full: bool = True) -> List[int]:
    """L'accordo della chitarra: la fondamentale al basso e le corde sopra."""
    pcs = _pcs(span)
    root = _at(span.root_pc, 40)
    notes = [root] + [m for m in range(max(root + 5, 50), 68) if m % 12 in pcs]
    return notes[:6] if full else notes[1:5]


def compas(bars: int, role: str, seed: str, velocity: int, full: bool, ring: bool) -> dict:
    """Le mani e la cassa di legno sui dodici tempi: chi batte i tempi, chi in mezzo."""
    rng, cells = random.Random(seed), {}
    between = rng.choice(((1, 4, 7, 9, 11), (2, 5, 7, 9), (1, 2, 4, 5, 7, 9, 11)))
    for beat in range(3 * bars):
        here, slot = beat % 12, 4 * beat
        strong = here in ACCENTS
        if ring and beat >= 3 * bars - 3:                    # l'ultimo colpo e' sull'undicesimo tempo
            if beat == 3 * bars - 2:
                cells[slot] = (2, "[kick clap]", velocity + 10)
            continue
        names = ["clap"]
        if role != "intro" or beat >= 12:
            if here in (0, 6):
                names.append("kick")
            elif here in (3, 8, 10):
                names.append("rimshot" if not full else "snare")
        cells[slot] = (1, cell_text(names), max(24, min(116, velocity + (4 if strong else -22) + rng.randint(-3, 3))))
        if here in between and (full or role != "verse"):    # i colpi in mezzo ai tempi
            cells[slot + 2] = (1, "clap", max(24, velocity - 28 + rng.randint(-3, 3)))
        if full and here in (7, 11):
            cells[slot + 3] = (1, "rimshot", max(24, velocity - 30))
    return cells


def palms(bars: int, role: str, seed: str, velocity: int, full: bool, fill: bool, ring: bool) -> dict:
    """La rumba: la cassa di legno sul tre-tre-due, le mani in contrattempo, le conga nel ritornello."""
    rng, cells = random.Random(seed), {}
    hands = rng.choice(((4, 7, 12, 15), (2, 4, 10, 12), (4, 6, 12, 14), (4, 8, 12, 14)))
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (2, "[kick clap]", velocity + 8)
            break
        last = fill and bar == bars - 1
        for i in range(16):
            names, weight = [], 0
            if i in (0, 6, 8) and (role != "intro" or bar >= 2):
                names, weight = ["kick"], velocity - (0 if i == 0 else 8)
            if i in (4, 12) and role != "intro":
                names, weight = [*names, "rimshot"], max(weight, velocity - 4)
            if i in hands:
                names, weight = [*names, "clap"], max(weight, velocity - (6 if i % 4 == 0 else 16))
            if full and i in (3, 10, 14):
                names, weight = [*names, "conga_open" if i != 3 else "conga_mute"], max(weight, velocity - 16)
            if last and i >= 10:
                names, weight = ["conga_open" if i % 2 else "conga_low"], velocity - 20 + 3 * (i - 10)
            if names:
                cells[16 * bar + i] = (1, cell_text(names), max(24, min(116, weight + rng.randint(-3, 3))))
    return cells


def _bass(chords, total: float, sung, figure: Tuple, bar: float, velocity: int) -> list:
    out = []
    for b in range(int(round(total / bar))):
        for s, d, fifth in figure:
            t = bar * b + s
            span = _span_at(chords, t)
            high = (span.root_pc + 7) % 12
            low = _at(high, 28) if fifth and high in _pcs(span) else _at(span.root_pc, 31)
            if any((p - low) % 12 == 6 for a, e, p, _v in sung if a < t + d and t < a + e):
                low = _at(span.root_pc, 31)
            out.append((t, d, [low], velocity - (0 if s == 0 else 7)))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Chi accompagna il flamenco. 'ring': il brano finisce qui, sul colpo secco all'undicesimo tempo."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    sung, bars, scale = _melody_notes(bodies.get("melody") or "") or [], int(round(total / 3.0)), _seven(scale_pcs, tonic)
    loud = role in ("chorus", "end", "loop")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 5)
    line = writer(c, sung, chords, total, total - 3.0 if ring else total, 16, ((1.0, 0.5, 112),))
    out: Dict[str, str] = {}
    if free_part(c, "comp"):                                 # la chitarra: l'arpeggio sotto la strofa, il ventaglio nel ritornello, i soli accenti sotto la falseta
        rng, events = random.Random(f"{c['seeds']['comp']}/flamenco"), []
        roll = rng.choice(((0, 1, 2, 3, 2, 1), (0, 2, 1, 3, 1, 2), (0, 1, 3, 2, 1, 2)))
        for bar in range(bars):
            t0, first = 3.0 * bar, 3 * (bar % 4)
            if role == "verse" and bar % 4 != 3:
                grip = _grip(_span_at(chords, t0))
                events += [(t0 + k / 2.0, 0.5, [_grip(_span_at(chords, t0 + k / 2.0))[min(i, len(grip) - 1)]], 78 - down - (0 if k == 0 else 8)) for k, i in enumerate(roll)]
                step = approach(chords, t0 + 3.0, total, grip[0], scale, 40, 57)      # il pollice canta: un passo basso verso l'accordo che arriva
                if step is not None and not any((p - step) % 12 in (1, 6, 11) for a, b, p, _v in sung if a < t0 + 3.0 - 1e-6 and t0 + 2.5 < a + b - 1e-6):
                    events[-1] = (t0 + 2.5, 0.5, [step], 78 - down)
                continue
            for beat in range(3):
                t, strong = t0 + beat, first + beat in ACCENTS
                span = _span_at(chords, t)
                if strong and loud and beat != 0 and (not events or events[-1][0] + events[-1][1] <= t - 0.5 + 1e-6):
                    events += [(t - 0.5, 0.25, _grip(_span_at(chords, t - 0.5), False), 70 - down), (t - 0.25, 0.25, _grip(_span_at(chords, t - 0.25), False), 78 - down)]
                if strong:
                    events.append((t, 0.5 if loud else 1.0, _grip(span), 96 - down))
                elif loud:
                    events.append((t, 0.5, _grip(span, False), 74 - down))
        events.sort(key=lambda e: e[0])
        out["comp"] = line("comp", _clear(events, sung), _grip)
    if free_part(c, "bass"):
        out["bass"] = line("bass", _bass(chords, total, sung, ((0.0, 2.0, False), (2.0, 1.0, True)) if loud else ((0.0, 2.5, False),), 3.0, 86 - down),
                           lambda span: [_at(span.root_pc, 31)]) if role != "intro" else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(compas(bars, role, f"{c['seeds']['drums']}/{role}/{turn + c.get('_lap', 0)}/flamenco", 86 - down, loud, ring), total / 4.0)
    return guests(c, out, line, chords, sung, total, 58 - down)


def rumba_band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
               last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Chi accompagna la rumba. 'ring': il brano finisce qui, sul colpo secco."""
    from .bigband import _gaps, _melody_notes
    from .metal import _write as _write_cells
    sung, bars, scale = _melody_notes(bodies.get("melody") or "") or [], int(round(total / 4.0)), _seven(scale_pcs, tonic)
    loud = role in ("chorus", "end", "loop", "solo")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 5)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((0.0, 0.5, 110),))
    out: Dict[str, str] = {}
    if free_part(c, "comp"):                                 # il ventaglio: i colpi pieni e quelli leggeri della mano che torna
        fan, events = FANS[(random.Random(f"{c['seeds']['comp']}/rumba").randrange(len(FANS)) + (turn if loud else 0)) % len(FANS)], []
        for bar in range(bars):
            for k, (slot, less) in enumerate(fan):
                t = 4.0 * bar + slot / 4.0
                after = fan[k + 1][0] if k + 1 < len(fan) else 16
                if less == 20:                               # il pollice sulla corda bassa
                    events.append((t, (after - slot) / 4.0, _grip(_span_at(chords, t))[:1], 86 - down))
                    continue
                events.append((t, (after - slot) / 4.0 if less < 10 else 0.25, _grip(_span_at(chords, t), less < 10), 92 - down - less))
        out["comp"] = line("comp", _clear(events, sung), _grip)
    if free_part(c, "comp2"):                                # la seconda voce della chitarra: risponde nei silenzi con una scaletta
        events = []
        for a, b in _gaps(sung, total, 4.0) if role not in ("intro",) and (turn or loud) else []:
            n = min(6, int((b - a) * 2))
            goal = _at(_span_at(chords, min(total - 0.25, a + (n - 1) / 2.0)).root_pc, 64)
            path = [m for m in range(goal, goal + 14) if m % 12 in scale or m == goal][:n][::-1]
            events += [(a + k / 2.0, 0.5, [m], 80 - down) for k, m in enumerate(path)]
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: [_at(span.root_pc, 64)]) if events else ""
    if free_part(c, "bass"):
        figure = random.Random(f"{c['seeds']['bass']}/rumba").choice((((0.0, 1.5, False), (1.5, 1.5, True), (3.0, 1.0, False)), ((0.0, 1.5, False), (1.5, 0.5, True), (2.0, 1.0, False), (3.0, 1.0, True))))
        out["bass"] = line("bass", _bass(chords, total, sung, figure, 4.0, 92 - down), lambda span: [_at(span.root_pc, 31)]) if role != "intro" else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(palms(bars, role, f"{c['seeds']['drums']}/{role}/{turn + c.get('_lap', 0)}/rumba", 90 - down, loud, fill_last and bars >= 8, ring), bars)
    return guests(c, out, line, chords, sung, total, 60 - down)
