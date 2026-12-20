"""Il balcanico in 7/8 dei brani rapidi: tutta la banda sullo stesso passo zoppo, 3+2+2 (gli accenti sul primo, sul quarto e sul
sesto ottavo).

- la tuba suona gli accenti, fondamentale e quinta; la fisarmonica gli ottavi in mezzo (um-pa-pa, um-pa, um-pa);
- il tema gira veloce intorno alle note della scala (frigia di dominante in maggiore, minore armonica in minore), fiorito nelle riprese;
- gli ottoni aprono col tema del ritornello, rispondono al solista in fondo alle frasi della strofa e battono gli accenti nel ritornello;
- l'assolo sta su un accordo quasi fermo e cresce fino al culmine; la chiusa sono tre colpi di tutti, sul 3+2+2.

Prima ogni strumento divideva il sette a modo suo, la tuba ribatteva sette crome e gli accordi erano quelli di una canzone pop.
"""

import random
from fractions import Fraction
from typing import Dict, List, Optional

from .chitarra import _place, _tones, mode_of
from .newwave import _at, _degree
from .rock import _span_at

BAR = 3.5
CELL = 7.0
ACCENTS = (0, 6, 10)                  # in sedicesimi: 3+2+2 ottavi

# il tema: (sedicesimo, durata, grado della scala) su due battute da quattordici sedicesimi
THEMES = (
    ((0, 4, 4), (4, 2, 5), (6, 2, 4), (8, 2, 3), (10, 2, 4), (12, 2, 2), (14, 2, 3), (16, 2, 4), (18, 2, 3), (20, 4, 2), (24, 4, 1)),
    ((0, 2, 0), (2, 2, 1), (4, 2, 2), (6, 4, 4), (10, 2, 3), (12, 2, 2), (14, 2, 3), (16, 2, 2), (18, 2, 1), (20, 4, 2), (24, 4, 3)),
    ((0, 2, 7), (2, 1, 7), (3, 1, 6), (4, 2, 5), (6, 2, 6), (8, 2, 5), (10, 2, 4), (12, 2, 3), (14, 2, 4), (16, 1, 5), (17, 1, 4), (18, 2, 3),
     (20, 4, 4), (24, 4, 2)),
    ((0, 6, 4), (6, 2, 5), (8, 2, 6), (10, 4, 5), (14, 6, 4), (20, 2, 3), (22, 2, 2), (24, 4, 3)),
    ((0, 2, 2), (2, 2, 3), (4, 2, 4), (6, 2, 5), (8, 2, 4), (10, 2, 3), (12, 2, 4), (14, 4, 5), (18, 2, 4), (20, 2, 3), (22, 2, 2), (24, 4, 1)),
)
HOOKS = (
    (((0, 2, 7), (2, 2, 8), (4, 2, 7), (6, 2, 6), (8, 2, 7), (10, 4, 8), (14, 2, 9), (16, 2, 8), (18, 2, 7), (20, 4, 8), (24, 4, 6)),
     ((0, 2, 7), (2, 2, 8), (4, 2, 7), (6, 2, 6), (8, 2, 7), (10, 4, 8), (14, 2, 7), (16, 2, 6), (18, 2, 5), (20, 8, 4))),
    (((0, 6, 9), (6, 4, 8), (10, 4, 7), (14, 2, 8), (16, 2, 7), (18, 2, 6), (20, 4, 7), (24, 4, 5)),
     ((0, 6, 9), (6, 4, 8), (10, 4, 7), (14, 2, 6), (16, 2, 7), (18, 2, 8), (20, 8, 7))),
    (((0, 4, 7), (4, 2, 9), (6, 4, 8), (10, 4, 7), (14, 4, 8), (18, 2, 7), (20, 4, 6), (24, 4, 5)),
     ((0, 4, 7), (4, 2, 9), (6, 4, 8), (10, 4, 7), (14, 2, 6), (16, 2, 5), (18, 2, 6), (20, 8, 7))),
    (((0, 2, 4), (2, 2, 5), (4, 2, 6), (6, 4, 7), (10, 2, 8), (12, 2, 7), (14, 2, 6), (16, 2, 7), (18, 2, 6), (20, 4, 5), (24, 4, 4)),
     ((0, 2, 4), (2, 2, 5), (4, 2, 6), (6, 4, 7), (10, 2, 8), (12, 2, 9), (14, 2, 8), (16, 2, 7), (18, 2, 6), (20, 8, 7))),
)
CLOSE = ((0, 2, 4), (2, 2, 3), (4, 2, 2), (6, 4, 1), (10, 4, 2), (14, 6, 0))          # la strofa si posa e lascia il posto agli ottoni
HIGH_CLOSE = ((0, 2, 9), (2, 2, 8), (4, 2, 7), (6, 4, 8), (10, 4, 6), (14, 14, 7))

# la risposta degli ottoni, sugli ultimi due gruppi della frase: gradi sopra la fondamentale dell'accordo
ANSWERS = (
    ((20, 1, 4), (21, 1, 5), (22, 2, 4), (24, 2, 2), (26, 2, 0)),
    ((20, 2, 0), (22, 1, 1), (23, 1, 2), (24, 4, 4)),
    ((20, 2, 4), (22, 2, 3), (24, 1, 2), (25, 1, 1), (26, 2, 0)),
)
STABS = (((0, 2), (6, 2), (10, 2)), ((0, 2), (4, 1), (6, 2), (10, 3)), ((6, 2), (10, 2)))
# la tuba: (sedicesimo, durata, 0 = fondamentale, 1 = quinta, 2 = la nota che porta alla battuta dopo)
TUBA = (
    ((0, 4, 0), (6, 3, 1), (10, 3, 0)),
    ((0, 4, 0), (6, 3, 0), (10, 3, 1)),
    ((0, 4, 0), (6, 3, 1), (10, 2, 0), (12, 2, 2)),
    ((0, 2, 0), (4, 2, 1), (6, 3, 0), (10, 2, 1), (12, 2, 2)),
)
OFFBEATS = (((2, 1), (4, 1), (8, 1), (12, 1)), ((2, 2), (4, 1), (8, 2), (12, 2)))
STRUMS = (((0, 2), (4, 1), (6, 2), (8, 1), (10, 2), (12, 1)), ((0, 3), (4, 1), (6, 3), (10, 3)))

# l'assolo: le cellule del gruppo da tre ottavi e di quelli da due (sedicesimo, durata, passo)
THREES = (((0, 2, 0), (2, 2, 1), (4, 2, 2)), ((0, 4, 0), (4, 2, 1)), ((0, 2, 0), (2, 1, 1), (3, 1, 2), (4, 2, 1)),
          ((0, 1, 0), (1, 1, 1), (2, 1, 2), (3, 1, 1), (4, 2, 0)))
TWOS = (((0, 2, 0), (2, 2, 1)), ((0, 4, 0),), ((0, 2, 0), (2, 1, 1), (3, 1, 0)), ((0, 1, 0), (1, 1, 1), (2, 1, 2), (3, 1, 1)))


def _home(tonic: int, low: int, reach: int) -> int:
    """La tonica sotto il tema: la piu' alta che lascia al ritornello una decima, dal si3 in giu' se lo strumento sale poco."""
    return max([p for p in range(max(58, low), 73) if p % 12 == tonic % 12 and p + 16 <= reach] or [_at(tonic, low)])


def _line(figure, t0: float, chords, scale, tonic: int, home: int, low: int, high: int, prev=None, shift: int = 0) -> list:
    out, before = [], None
    for slot, dur, degree in figure:
        t = t0 + slot / 4.0
        span = _span_at(chords, t + 1e-6)
        strong = slot % 14 in ACCENTS and dur >= 4 or slot % 14 == 0
        pitch = _place(home + _degree(scale, tonic, degree + shift), _tones(span) if strong else mode_of(span, scale), low, high, prev,
                       degree != before)
        out.append((t, dur / 4.0, pitch))
        prev, before = pitch, degree
    return out


def _flourish(notes: list, chords, scale, rng) -> list:
    """La ripresa fiorita: qualche nota da un quarto diventa la nota, quella sopra e di nuovo lei."""
    out = []
    for t, d, p in notes:
        if abs(d - 1.0) < 1e-6 and rng.random() < 0.6:
            allowed = mode_of(_span_at(chords, t + 1e-6), scale)
            above = next(q for q in range(p + 1, p + 5) if q % 12 in allowed or q == p + 4)
            out += [(t, 0.5, p), (t + 0.5, 0.25, above), (t + 0.75, 0.25, p)]
        else:
            out.append((t, d, p))
    return out


def _solo(chords, bars: int, scale, tonic: int, home: int, low: int, high: int, rng) -> list:
    """L'assolo: cellule di due o tre ottavi che vanno verso un'altezza che sale fino a tre quarti e poi scende sulla tonica."""
    notes, at, way = [], home + 7, 1
    for bar in range(bars):
        grown = bar / max(1, bars - 1)
        target = home + 5 + 12 * (grown / 0.75 if grown < 0.75 else 1.0 - 1.6 * (grown - 0.75))
        for g, start in enumerate(ACCENTS):
            pool = (THREES if g == 0 else TWOS)
            cell = rng.choice(pool[:2] if rng.random() > 0.35 + 0.65 * grown else pool[2:])
            if bar == bars - 1 and g == 1:
                notes.append((BAR * bar + 1.5, 2.0, _place(home + 12 if home + 12 <= high else home, [tonic % 12], low, high)))
                return notes
            way = 1 if at < target else -1
            span = _span_at(chords, BAR * bar + start / 4.0 + 1e-6)
            ladder = [p for p in range(low, high + 1) if p % 12 in mode_of(span, scale)]
            root = _place(at + 2 * way, _tones(span), low, high, at, True)
            i = ladder.index(root)
            for slot, dur, step in cell:
                j, top = i + way * step, len(ladder) - 1
                pitch = ladder[abs(j) if j < 0 else 2 * top - j if j > top else j]      # ai bordi la cellula torna indietro
                notes.append((BAR * bar + (start + slot) / 4.0, dur / 4.0, pitch))
            at = notes[-1][2]
    return notes


def balkan_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = "solo" if role == "solo" else "verse" if role in ("verse", "bridge") else "chorus"
    rng = random.Random(f"{theme}/balcanico/{part}")
    scale = sorted({pc % 12 for pc in scale_pcs})
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = _home(tonic, range_low, reach)
    low, high = max(range_low, home - 3), min(reach, home + 19)
    harmony = harmony_cls(chords, scale, low, reach)
    bars = max(1, int(round(total / BAR)))
    if part == "solo":
        notes = _solo(chords, bars, scale, tonic, home, low, high, random.Random(f"{theme}/balcanico/solo/{turn}"))
    else:
        if part == "verse":
            a, b = rng.sample(THEMES, 2)
            if role == "bridge":
                a, b = b, a
            plan = [(a, 0), (a, -1), (b, 0), (CLOSE, 0)]
        else:
            ask, reply = rng.choice(HOOKS)
            again = HOOKS[(HOOKS.index((ask, reply)) + turn) % len(HOOKS)][0]        # quando torna, la terza frase e' un'altra
            plan = [(ask, 0), (reply, 0), (again, 0), (HIGH_CLOSE, 0)]
        cells = max(1, (bars + 1) // 2)
        notes = []
        for k in range(cells):
            figure, shift = plan[3] if k == cells - 1 and cells > 1 and role != "intro" else plan[k % 4 if k % 4 < 3 else 1]
            if part == "verse" and k % 2:                            # in fondo alla frase la voce tace: rispondono gli ottoni
                figure = tuple((s, min(d, 20 - s), g) for s, d, g in figure if s < 20)
            notes += _line(figure, k * CELL, chords, scale, tonic, home, low, high, notes[-1][2] if notes else None, shift)
        if turn:
            notes = _flourish(notes, chords, scale, random.Random(f"{theme}/balcanico/fiori/{turn}"))
    if role == "end":
        notes = [n for n in notes if n[0] < total - BAR - 1e-6]
    return [(t, min(d, total - t), p, False) for t, d, p in notes if t < total - 1e-6], harmony, [0.0], CELL


# ------------------------------------------------------------ la banda

def _grip(span, scale, floor: int) -> List[int]:
    """L'accordo in posizione stretta, la sua nota piu' bassa appena sopra 'floor'."""
    tones = _tones(span)[:3]
    out = [min(_at(pc, floor) for pc in tones)]
    for pc in sorted(tones, key=lambda pc: (pc - out[0]) % 12)[1:]:
        out.append(_at(pc, out[-1] + 1))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, ring: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione (la batteria resta quella del genere, gia' divisa 3+2+2); "" se la parte tace.
    'ring': il brano finisce qui, coi tre colpi."""
    from .bigband import _melody_notes, _write
    from .fusion import _clear
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    scale, bars = sorted({pc % 12 for pc in scale_pcs}), max(1, int(round(total / BAR)))
    loud = role in ("chorus", "end", "loop", "fade")
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 8, "normal": 3}.get(level, 0) + (0 if loud else 8)
    stop = total - BAR if ring and bars > 1 else total
    hits = [(stop + s / 4.0, d / 4.0) for s, d in ((0, 2), (6, 2), (10, 3))] if stop < total else []
    out: Dict[str, str] = {}

    def finish(events: list, hit) -> str:
        events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6]
        events += [(t, d, hit(t), 104 + 4 * i) for i, (t, d) in enumerate(hits)]
        return _write(events, total, 16) if events else ""

    def each(pattern, notes, velocity: int) -> list:
        return [(BAR * b + s / 4.0, d / 4.0, notes(BAR * b + s / 4.0), velocity + (6 if s in ACCENTS else 0)) for b in range(bars) for s, d in pattern]

    if role == "break":
        return out
    if free("melody") and hits and sung:
        final = _place(sung[-1][2], [tonic % 12], 40, 127)
        events = [(t, d, [p], v) for t, d, p, v in sung]
        out["melody"] = _write(events + [(t, d, [final], 104) for t, d in hits], total, 16)
    if free("bass"):
        rng = random.Random(f"{c['seeds']['bass']}/balcanico")
        pool = rng.sample(TUBA[:3], 2)
        mine = (pool[0], TUBA[3]) if loud or role == "solo" else (pool[0], pool[1])
        events = []
        for b in range(bars):
            for slot, dur, what in mine[b % 4 == 3]:
                t = BAR * b + slot / 4.0
                span = _span_at(chords, t + 1e-6)
                root = _at(span.root_pc, 34)
                pitch = root
                if what == 1:
                    fifth = (span.root_pc + (7 if span.has_fifth else 6)) % 12
                    pitch = _at(fifth, 34)
                elif what == 2:
                    ahead = _at(_span_at(chords, min(total, BAR * (b + 1)) + 1e-6).root_pc, 34) if b < bars - 1 else root
                    steps = [p for p in range(ahead - 2, ahead + 3) if p != ahead and p % 12 in mode_of(span, scale)]
                    pitch = min(steps or [root], key=lambda p: (abs(p - root), p))
                events.append((t, dur / 4.0, [pitch], 104 - down - (8 if what == 2 else 0 if slot == 0 else 4)))
        out["bass"] = finish(events, lambda t: [_at(tonic, 34)])
    grip = lambda t: _grip(_span_at(chords, t + 1e-6), scale, 55)
    if free("comp"):
        mine = random.Random(f"{c['seeds']['comp']}/balcanico").choice(OFFBEATS)
        events, tail = each(mine, grip, 84 - down), each(OFFBEATS[(OFFBEATS.index(mine) + turn) % len(OFFBEATS)], grip, 84 - down)
        last_bars = lambda t: int((t + 1e-6) // BAR) % 4 == 3                # in fondo a ogni frase una figura diversa a ogni ritorno
        events = sorted([e for e in events if not last_bars(e[0])] + [e for e in tail if last_bars(e[0])], key=lambda e: e[0])
        out["comp"] = finish(_clear(events, sung), lambda t: _grip(_span_at(chords, t + 1e-6), scale, 55))
    for part in ("comp2", "pad"):
        if free(part) and bodies.get(part):
            mine = random.Random(f"{c['seeds'][part]}/balcanico").choice(STRUMS)
            out[part] = finish(_clear(each(mine, grip, 80 - down), sung), grip)
    if free("horn"):
        rng = random.Random(f"{c['seeds']['horn']}/balcanico")
        brass = lambda t: _grip(_span_at(chords, t + 1e-6), scale, 58)
        events: list = []
        if role == "intro":                                          # la fanfara: il tema insieme al solista, una quinta o un'ottava sotto
            events = [(t, d, [p - 12 if p - 12 >= 55 else p], 88) for t, d, p, _v in sung]
        elif role in ("verse", "bridge"):
            answer = ANSWERS[(rng.randrange(3) + turn) % 3]
            for cell in range(1, (bars + 1) // 2, 2):
                for slot, dur, degree in answer:
                    t = cell * CELL + slot / 4.0
                    if t < total - 1e-6:
                        span = _span_at(chords, t + 1e-6)
                        ladder = [p for p in range(_at(span.root_pc, 58), 84) if p % 12 in mode_of(span, scale)]
                        events.append((t, dur / 4.0, [ladder[degree], ladder[degree + 2]], 92 - down // 2))
        else:
            stabs = rng.choice(STABS[:2]) if role != "solo" else STABS[2]
            events = each(stabs, brass, 88 - down - (10 if role == "solo" else 0))
            if role == "solo":                                       # nell'assolo entrano a meta', per spingere
                events = [e for e in events if e[0] >= total / 2 - 1e-6]
        out["horn"] = finish(_clear(events, sung) if role != "intro" else events, lambda t: _grip(_span_at(chords, t + 1e-6), scale, 60))
    if hits and bodies.get("drums"):
        out["drums"] = _hit_drums(bodies["drums"], total)
    return out


def _hit_drums(drums: str, total: float) -> str:
    """L'ultima battuta della batteria: tre colpi sul 3+2+2 al posto del piatto da solo."""
    from .arrange import _cut, _emit, _Item, _parse
    at = Fraction(total - BAR)
    grid, unit, items = _parse(drums)
    half = Fraction(1, 2)
    if (at / unit).denominator != 1 or (half / unit).denominator != 1:
        return drums
    items = _cut(items, at)
    for start, body, velocity in ((0, "[kick snare]", 100), (3, "[kick snare]", 106), (5, "[crash kick]", 118)):
        begin = at + start * half
        if items and items[-1].end < begin:
            items.append(_Item(items[-1].end, begin, "r", None))
        items.append(_Item(begin, begin + half, body, velocity))
    items.append(_Item(at + 6 * half, at + 7 * half, "r", None))
    return _emit(grid, unit, items)
