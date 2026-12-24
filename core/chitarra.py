"""La chitarra sola dei brani rapidi: il pollice che tiene il basso, le dita che arpeggiano, il tema sopra.

- il basso scende per gradi dove gli accordi lo permettono (fondamentale, terza o quinta), sulle corde gravi, e resta tenuto;
- l'accompagnamento cambia fra strofa, ritornello e ponte, si sfoltisce dove il tema parla e si ferma in fondo alle frasi;
- il tema ha una domanda e una risposta; la ripresa della strofa e l'ultimo ritornello lo portano a terze e a seste;
- il ponte ha un tema suo, qualche volta in tremolo; alla fine l'accordo arpeggiato e l'armonico.

Due modi, secondo l'atmosfera: il canto (quasi tutte) e la danza (allegra, giocosa), col pollice che alterna a ogni tempo.
Prima c'erano otto crome uguali per battuta, sempre a meta' tastiera, e strofe e ritornelli identici.
"""

import random
from typing import Dict, List, Optional, Sequence, Tuple

from .newwave import _at, _degree
from .rock import _span_at

CELL = 8.0

# il tema della strofa: (sedicesimo, durata, grado della scala) su due battute
THEMES = {
    "canto": (
        ((0, 6, 4), (6, 2, 5), (8, 6, 4), (14, 2, 3), (16, 4, 2), (20, 4, 3), (24, 6, 4)),
        ((0, 2, 1), (2, 2, 2), (4, 4, 4), (8, 8, 7), (16, 4, 6), (20, 2, 5), (22, 2, 4), (24, 6, 5)),
        ((0, 12, 7), (12, 2, 6), (14, 2, 5), (16, 8, 6), (24, 6, 4)),
        ((0, 4, 2), (4, 4, 4), (8, 6, 7), (14, 2, 8), (16, 6, 7), (22, 2, 6), (24, 6, 5)),
        ((0, 4, 4), (4, 2, 5), (6, 2, 6), (8, 8, 7), (16, 6, 5), (22, 2, 4), (24, 6, 3)),
        ((0, 8, 4), (8, 4, 3), (12, 4, 2), (16, 6, 3), (22, 2, 2), (24, 6, 1)),
    ),
    "danza": (
        ((0, 2, 4), (2, 2, 5), (4, 4, 7), (8, 2, 8), (10, 2, 7), (12, 4, 5), (16, 2, 4), (18, 2, 5), (20, 4, 4), (24, 6, 2)),
        ((0, 4, 7), (4, 2, 8), (6, 4, 9), (10, 2, 8), (12, 4, 7), (16, 4, 5), (20, 2, 4), (22, 2, 5), (24, 6, 6)),
        ((0, 2, 2), (2, 2, 4), (4, 2, 5), (6, 6, 7), (12, 4, 6), (16, 2, 5), (18, 2, 4), (20, 2, 3), (22, 2, 4), (24, 6, 2)),
        ((0, 4, 4), (4, 2, 4), (6, 4, 5), (10, 2, 4), (12, 4, 2), (16, 2, 3), (18, 2, 4), (20, 4, 5), (24, 6, 4)),
    ),
}
# il ritornello: la frase e la sua risposta, piu' in alto
HOOKS = {
    "canto": (
        (((0, 6, 9), (6, 2, 8), (8, 6, 9), (14, 2, 10), (16, 6, 9), (22, 2, 8), (24, 6, 7)),
         ((0, 6, 8), (6, 2, 7), (8, 6, 8), (14, 2, 9), (16, 4, 7), (20, 4, 6), (24, 6, 7))),
        (((0, 4, 7), (4, 4, 8), (8, 8, 9), (16, 4, 11), (20, 4, 10), (24, 6, 9)),
         ((0, 4, 9), (4, 4, 8), (8, 8, 7), (16, 4, 8), (20, 4, 7), (24, 6, 6))),
        (((0, 8, 11), (8, 4, 10), (12, 4, 9), (16, 6, 8), (22, 2, 9), (24, 6, 8)),
         ((0, 8, 10), (8, 4, 9), (12, 4, 8), (16, 6, 7), (22, 2, 8), (24, 6, 7))),
        (((0, 10, 9), (10, 2, 10), (12, 4, 11), (16, 8, 9), (24, 6, 8)),
         ((0, 10, 8), (10, 2, 9), (12, 4, 10), (16, 6, 8), (22, 2, 6), (24, 6, 7))),
    ),
    "danza": (
        (((0, 4, 9), (4, 2, 8), (6, 6, 9), (12, 4, 11), (16, 4, 9), (20, 4, 8), (24, 6, 7)),
         ((0, 4, 9), (4, 2, 8), (6, 6, 9), (12, 4, 8), (16, 4, 7), (20, 4, 6), (24, 6, 7))),
        (((0, 2, 7), (2, 2, 8), (4, 4, 9), (8, 4, 8), (12, 4, 7), (16, 6, 10), (22, 2, 9), (24, 6, 8)),
         ((0, 2, 7), (2, 2, 8), (4, 4, 9), (8, 4, 8), (12, 4, 7), (16, 4, 6), (20, 4, 5), (24, 6, 7))),
    ),
}
# il ponte: note lunghe, che in tremolo diventano sedicesimi ribattuti
BRIDGES = (
    (((0, 8, 4), (8, 8, 5), (16, 12, 7), (28, 4, 6)), ((0, 8, 5), (8, 8, 4), (16, 12, 3), (28, 4, 4))),
    (((0, 12, 7), (12, 4, 8), (16, 12, 9), (28, 4, 8)), ((0, 12, 8), (12, 4, 7), (16, 12, 6), (28, 4, 5))),
    (((0, 8, 9), (8, 8, 8), (16, 8, 7), (24, 8, 5)), ((0, 8, 6), (8, 8, 7), (16, 8, 8), (24, 8, 7))),
)
# l'assolo: crome che girano intorno al tema
RUNS = (
    ((0, 2, 4), (2, 2, 5), (4, 2, 6), (6, 2, 7), (8, 4, 9), (12, 2, 8), (14, 2, 7), (16, 2, 6), (18, 2, 7), (20, 2, 6), (22, 2, 5), (24, 6, 4)),
    ((0, 4, 9), (4, 2, 8), (6, 2, 7), (8, 2, 6), (10, 2, 7), (12, 2, 8), (14, 2, 6), (16, 2, 5), (18, 2, 4), (20, 2, 5), (22, 2, 6), (24, 6, 7)),
    ((0, 2, 2), (2, 2, 4), (4, 2, 5), (6, 2, 4), (8, 2, 5), (10, 2, 7), (12, 4, 8), (16, 2, 7), (18, 2, 6), (20, 2, 5), (22, 2, 4), (24, 6, 5)),
)
CLOSE = ((0, 4, 4), (4, 2, 3), (6, 2, 2), (8, 4, 1), (12, 4, 2), (16, 12, 0))              # la frase che si posa
HIGH_CLOSE = ((0, 6, 9), (6, 2, 8), (8, 4, 7), (12, 4, 6), (16, 12, 7))

# le dita: (sedicesimo, dito 0-2 dal basso) e il pollice: (sedicesimo, durata, 0 = il basso, 1 = l'altra nota grave)
TEXTURES = {
    "canto": (
        (((0, 16, 0),), ((4, 0), (6, 1), (8, 2), (10, 1), (12, 0), (14, 1))),
        (((0, 8, 0), (8, 8, 1)), ((2, 0), (4, 1), (6, 2), (10, 0), (12, 1), (14, 2))),
        (((0, 16, 0),), ((4, (0, 1, 2)), (8, 0), (12, (0, 1, 2)))),
        (((0, 8, 0), (8, 8, 1)), ((2, 0), (4, (1, 2)), (10, 0), (12, (1, 2)))),
    ),
    "danza": (
        (((0, 4, 0), (4, 4, 1), (8, 4, 0), (12, 4, 1)), ((2, 1), (6, 2), (10, 1), (14, 2))),
        (((0, 4, 0), (4, 4, 1), (8, 4, 0), (12, 4, 1)), ((2, 2), (6, 1), (10, (1, 2)), (14, 1))),
        (((0, 4, 0), (4, 4, 1), (8, 4, 0), (12, 4, 1)), ((4, 2), (6, 1), (10, 2), (14, 1))),
    ),
}
FLOW = (                                                                                   # il ritornello: l'arpeggio che scorre
    (((0, 8, 0), (8, 8, 1)), ((1, 0), (2, 1), (3, 2), (4, 1), (5, 2), (6, 1), (7, 0), (9, 0), (10, 1), (11, 2), (12, 1), (13, 2), (14, 1), (15, 0))),
    (((0, 8, 0), (8, 8, 1)), ((2, 0), (3, 1), (4, 2), (6, 1), (7, 0), (10, 0), (11, 1), (12, 2), (14, 1), (15, 0))),
)
WIDE = ((((0, 8, 0), (8, 8, 1)), ((2, 0), (4, 1), (6, 2), (8, 1), (10, 2), (12, 1), (14, 0))),)            # lo stesso, a crome
THUMB = (((0, 16, 0),), ((4, 0), (8, 1), (12, 0)))                                                # sotto il tremolo: il pollice sui tempi

_DANCE = ("allegra", "giocosa", "energica", "festosa", "solare")
_TREMOLO = ("malinconica", "romantica", "nostalgica", "sognante")


def kind_of(c: dict) -> str:
    return "danza" if c.get("mood") in _DANCE else "canto"


def _tones(span) -> List[int]:
    out = [span.root_pc, (span.root_pc + (span.third or 5)) % 12]
    if span.has_fifth:
        out.append((span.root_pc + 7) % 12)
    elif span.third == 3:
        out.append((span.root_pc + 6) % 12)
    if span.seventh is not None:
        out.append((span.root_pc + span.seventh) % 12)
    return out


def mode_of(span, scale: Sequence[int]) -> List[int]:
    """La scala del brano piegata sull'accordo: sulla dominante del minore la sensibile, non la settima naturale."""
    tones = _tones(span)
    foreign = [pc for pc in tones if pc not in scale]
    return sorted({pc for pc in scale if not any((pc - f) % 12 in (1, 11) for f in foreign)} | set(tones))


def _place(want: int, allowed, low: int, high: int, prev: Optional[int] = None, moves: bool = False) -> int:
    """La nota permessa piu' vicina a quella voluta; a pari distanza, quella piu' vicina alla nota di prima. 'moves': il disegno si
    muove, la nota di prima si ripete solo se le altre sono lontane."""
    near = [p for p in range(low, high + 1) if p % 12 in allowed]
    return min(near, key=lambda p: (abs(p - want) + ((2.2 if moves else 0.4) if p == prev else 0), abs(p - (prev if prev is not None else want)), p))


def _line(figure, t0: float, chords, scale, tonic: int, home: int, low: int, high: int, prev=None, shift: int = 0) -> list:
    out, before = [], None
    for slot, dur, degree in figure:
        t, long = t0 + slot / 4.0, dur / 4.0
        span = _span_at(chords, t + 1e-6)
        after = _span_at(chords, t + long - 1e-3)
        allowed = _tones(span) if dur >= 4 and slot % 8 == 0 else mode_of(span, scale)
        if after is not span:
            shared = [pc for pc in allowed if pc in mode_of(after, scale)]
            allowed = shared or allowed
        pitch = _place(home + _degree(scale, tonic, degree + shift), allowed, low, high, prev, degree != before)
        out.append((t, long, pitch))
        prev, before = pitch, degree
    return out


def home_of(tonic: int) -> int:
    """La tonica sotto il tema: fra il la3 e il sol#4, cosi' la strofa sta a meta' tastiera e il ritornello sulle prime due corde."""
    return _at(tonic, 57)


def guitar_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': il ruolo della sezione e il modo («chorus/canto»); 'seed': il seme del tema per otto,
    piu' quante volte la strofa e' gia' passata."""
    role, _sep, kind = role.partition("/")
    kind = kind or "canto"
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end", "loop", "fade") else role if role in ("solo", "bridge") else "verse"
    rng = random.Random(f"{theme}/chitarra/{part}")
    scale = sorted({pc % 12 for pc in scale_pcs})
    reach = min(range_high, comfort_high or range_high, 84)
    home = home_of(tonic)
    low, high = max(range_low, home - 3), min(reach, home + 21)
    harmony = harmony_cls(chords, scale, low, reach)
    cells = max(1, int(round(total / CELL)))
    if part == "verse":
        a = rng.choice(THEMES[kind])
        b = rng.choice([f for f in THEMES[kind] if f is not a])
        plan = [(a, 0), (a, -1), (b, 1), (CLOSE, 0)]
    elif part == "solo":
        runs = rng.sample(RUNS, len(RUNS))
        plan = [(runs[turn % 3], 0), (runs[(turn + 1) % 3], 0), (runs[(turn + 2) % 3], 1), (HIGH_CLOSE, 0)]
    elif part == "bridge":
        ask, reply = rng.choice(BRIDGES)
        plan = [(ask, 0), (reply, 0), (ask, 1), (reply, 0)]
    else:
        ask, reply = rng.choice(HOOKS[kind])
        plan = [(ask, 0), (reply, 0), (ask, 0), (HIGH_CLOSE, 0)]
    notes: list = []
    for k in range(cells):
        last = k == cells - 1
        figure, shift = plan[3] if last and cells > 1 else plan[k % 4 if k % 4 < 3 else 1]
        notes += _line(figure, k * CELL, chords, scale, tonic, home, low, high, notes[-1][2] if notes else None, shift)
    return [(t, min(d, total - t), p, False) for t, d, p in notes if t < total - 1e-6], harmony, [0.0], CELL


# ------------------------------------------------------------ il pollice e le dita

def bass_line(chords, total: float, closing: bool = False) -> List[Tuple[float, float, int, int]]:
    """Il basso di ogni accordo [(inizio, durata, MIDI, l'altra nota grave)], fra il mi2 e il mi3: la strada che costa meno fra
    fondamentali, terze e quinte, dove scendere di un grado non costa niente. Comincia e finisce sulla fondamentale."""
    bars = int(round(total / 4.0))
    cuts = sorted({4.0 * b for b in range(bars)} | {float(s.start_beat) for s in chords if 0 < s.start_beat < total - 1e-6})
    places = []
    for i, t in enumerate(cuts):
        span = _span_at(chords, t + 1e-6)
        tones = _tones(span)
        wanted = tones[:1] if i == 0 or i == len(cuts) - 1 or i == len(cuts) - 2 and closing else tones[:3]
        places.append([(p, (0.0, 1.3, 2.6)[wanted.index(p % 12)]) for p in range(40, 53) if p % 12 in wanted])

    def move(a: int, b: int) -> float:
        d = b - a
        return 0.0 if d in (-1, -2) else 0.9 if d in (1, 2) else 2.2 if d == 0 else 0.8 + 0.22 * abs(d)
    best = {p: (cost + 0.05 * abs(p - 47), [p]) for p, cost in places[0]}
    for options in places[1:]:
        best = {p: min(((score + move(q, p) + cost, way + [p]) for q, (score, way) in best.items()), key=lambda x: (x[0], x[1]))
                for p, cost in options}
    way = min(best.values(), key=lambda x: (x[0], x[1]))[1]
    out = []
    for i, (t, p) in enumerate(zip(cuts, way)):
        tones = _tones(_span_at(chords, t + 1e-6))
        others = [q for q in range(40, 56) if q % 12 in tones[:3] and q % 12 != p % 12 and abs(q - p) <= 9]
        fifth = [q for q in others if len(tones) > 2 and q % 12 == tones[2]]
        root = [q for q in others if q % 12 == tones[0]]
        other = min(root or fifth or others or [p], key=lambda q: (abs(q - p), -q))
        out.append((t, (cuts[i + 1] if i + 1 < len(cuts) else total) - t, p, other))
    return out


def grip(span, bass: int, ceiling: int) -> List[int]:
    """Le tre note delle dita sopra il basso e sotto 'ceiling': la terza e la settima prima, poi la quinta e la fondamentale."""
    tones = _tones(span)
    order = [tones[1], *tones[3:], *tones[2:3], tones[0]]
    floor = max(50, bass + 3)
    places = [p for p in range(floor, max(floor, ceiling) + 1) if p % 12 in tones]
    chosen: List[int] = []
    for pc in [pc for pc in order if pc != bass % 12] + [bass % 12]:
        spot = next((p for p in places if p % 12 == pc and all(abs(p - q) > 1 for q in chosen)), None)
        if spot is not None and len(chosen) < 3:
            chosen.append(spot)
    return sorted(chosen)


def _name(pitch: int) -> str:
    from .bigband import _note_token
    return _note_token(pitch % 12, pitch // 12 - 1)


def _voice(events, start: float, long: float, unit: float) -> str:
    """Una voce di una battuta: [(inizio, durata, note, velocity, coda)] sulla griglia 'unit', con le pause."""
    out, cursor, shown = [], start, None
    for t, d, notes, velocity, tail in events:
        gap = int(round((t - cursor) / unit))
        if gap > 0:
            out.append(f"{gap if gap > 1 else ''}r")
        n = max(1, int(round(min(d, start + long - t) / unit)))
        names = [_name(p) for p in sorted(set(notes))]
        body = (names[0] if len(names) == 1 else "[" + " ".join(names) + "]") + tail
        out.append((f"{velocity}@ " if velocity != shown else "") + (str(n) if n > 1 else "") + body)
        cursor, shown = t + n * unit, velocity
    gap = int(round((start + long - cursor) / unit))
    if gap > 0:
        out.append(f"{gap if gap > 1 else ''}r")
    return " ".join(out)


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         ending: str = "") -> Dict[str, str]:
    """L'accompagnamento riscritto a due voci (il pollice e le dita) e il tema con le sue note doppie. 'turn': la ripresa della
    strofa, l'ultimo ritornello; 'ending': come finisce il brano, "" se non finisce qui."""
    from .bigband import _melody_notes, _write
    kind, scale, bars = kind_of(c), sorted({pc % 12 for pc in scale_pcs}), int(round(total / 4.0))
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    loud = role in ("chorus", "end", "loop", "fade", "solo")
    sung = _melody_notes(bodies.get("melody") or "") or []
    tremolo = role == "bridge" and bool(sung) and c["mood"] in _TREMOLO and c["bpm"] <= 100 \
        and random.Random(f"{c['seeds']['melody']}/tremolo").random() < 0.6
    out: Dict[str, str] = {}
    close = bool(ending) and bars >= 2

    if sung and free("melody"):
        warmth = 4 if loud else -5                                         # il ritornello canta piu' forte della strofa
        events = [(t, d, [p], v + warmth) for t, d, p, v in sung]
        if tremolo:
            events = [(round(4 * t + s) / 4.0, 0.25, [p], v - 14 + 3 * (s % 4 == 1) + min(8, s)) for t, d, p, v in sung
                      for s in range(int(round(4 * d))) if (round(4 * t) + s) % 4]
        elif turn and role in ("verse", "chorus"):                         # la ripresa: il tema a terze e a seste
            events = [(t, d, [p] + ([_under(p, _span_at(chords, t + 1e-6), scale)] if d >= 1.0 - 1e-6 else []), v + warmth - (7 if d >= 1.0 - 1e-6 else 0)) for t, d, p, v in sung]
        if close:
            events = [(t, min(d, total - 4.0 - t), n, v) for t, d, n, v in events if t < total - 4.0 - 1e-6]
            last = _place(home_of(tonic) + 12, [tonic % 12], 60, 81)
            events.append((total - 4.0, 1.5, [last], 78))
        body = _write(events, total, 16 if tremolo or any(abs(2 * x - round(2 * x)) > 1e-6 for e in events for x in e[:2]) else 8)
        if close:                                                           # l'armonico sopra l'accordo che si spegne
            head, _bar, _rest = body.rpartition(" ")
            one = "" if body.startswith("8:") else "2"
            body = f"{head} {one}r 64@ {8 if one else 4}{_name(last + 12 if last + 12 <= 88 else last)}$harmonic"
        out["melody"] = body
    if not free("comp"):
        return out
    # nella ripresa il tema ha una seconda nota sotto: l'arpeggio resta sotto anche a quella
    second = [(t, d, _under(p, _span_at(chords, t + 1e-6), scale)) for t, d, p, _v in sung if d >= 1.0 - 1e-6] \
        if turn and role in ("verse", "chorus") and not tremolo and free("melody") else []

    rng = random.Random(f"{c['seeds']['comp']}/chitarra")
    pool = rng.sample(TEXTURES[kind], len(TEXTURES[kind]))
    flow = WIDE[0] if c["bpm"] > 96 or level == "light" else rng.choice(FLOW)
    if tremolo:
        texture = THUMB
    elif kind == "danza":
        texture = pool[1 if loud else 0 if role != "bridge" else 2]
    else:
        texture = flow if role in ("chorus", "loop", "fade") else pool[{"verse": 0, "intro": 1, "end": 1, "solo": 2}.get(role, 3)]
    thumb, fingers = texture
    down = {"light": 8, "normal": 3}.get(level, 0) + (0 if loud else 4)
    line = bass_line(chords, total, close)
    texts = []
    for bar in range(bars):
        t0 = 4.0 * bar
        mine = [x for x in line if t0 - 1e-6 <= x[0] < t0 + 4.0 - 1e-6]
        last_bar = close and bar == bars - 1
        breath = not last_bar and not tremolo and role in ("verse", "bridge") and bar % 4 == 3 and kind == "canto"
        if last_bar:
            low, span = mine[0][2], _span_at(chords, t0 + 1e-6)
            chord = grip(span, low, 65)
            texts.append(("8:", f"{{ 70@ 8{_name(low)} ; r 58@ 7[{' '.join(map(_name, chord))}]$arp }}"))
            continue
        bass_events = []
        for at, long, low, other in mine:
            hits = [(s, d, which) for s, d, which in thumb if at - 1e-6 <= t0 + s / 4.0 < at + long - 1e-6]
            if not hits or abs(t0 + hits[0][0] / 4.0 - at) > 1e-6:
                hits.insert(0, (int(round(4 * (at - t0))), 16, 0))
            for i, (s, _d, which) in enumerate(hits):
                t = t0 + s / 4.0
                stop = t0 + hits[i + 1][0] / 4.0 if i + 1 < len(hits) else at + long
                if breath and s >= 8 and len(mine) == 1:
                    continue
                bass_events.append((t, stop - t, [other if which else low], 90 - down - (6 if which else 0) - (3 if s else 0), ""))
        if breath and len(mine) == 1 and bass_events:
            t, _d, n, v, tail = bass_events[-1]
            bass_events[-1] = (t, t0 + 4.0 - t, n, v, tail)
        finger_events = []
        # la ripresa: nella seconda meta' l'arpeggio va anche al contrario
        back = bool(turn) and role in ("verse", "chorus") and bar >= bars // 2 and bar % 2 == 0
        for n, (s, which) in enumerate(fingers):
            t = t0 + s / 4.0
            if breath and s > 8:
                continue                                                    # in fondo alla frase la chitarra respira
            # al contrario la nota alta viene prima, e suona ancora quando il tema scende: resta sotto anche a quelle note
            until = t0 + (fingers[n + 1][0] / 4.0 if n + 1 < len(fingers) else 4.0) if back else t + 2e-6
            above = [p for a, d, p, *_v in (*sung, *second) if a < until - 1e-6 and t < a + d - 1e-6]
            if s % 2 == 0 and not tremolo and kind == "canto" and any(abs(a - t) < 1e-6 for a, *_x in sung) and s % 8 and role == "verse":
                continue                                                    # dove il tema attacca, il dito non raddoppia
            low = next((b for a, d, b, _o in reversed(line) if a <= t + 1e-6), 45)
            notes = grip(_span_at(chords, t + 1e-6), low, min([65] + [p - 3 for p in above]))
            if notes:
                fingered = which if isinstance(which, tuple) else (which,)
                if back:
                    fingered = tuple(2 - i for i in fingered)
                picked = sorted({notes[min(i, len(notes) - 1)] for i in fingered})
                swell = 4 if s % 8 == 4 else 0 if s % 2 == 0 else -4
                finger_events.append([t, 0.0, picked, 70 - down + swell + rng.randrange(-2, 3), ""])
        for i, event in enumerate(finger_events):                       # ogni nota suona fino alla prossima del suo strato
            event[1] = (finger_events[i + 1][0] if i + 1 < len(finger_events) else t0 + 4.0) - event[0]
        fine = any(round(4 * e[0]) % 2 or round(4 * e[1]) % 2 for e in (*bass_events, *finger_events))
        unit, grid = (0.25, "16:") if fine else (0.5, "8:")
        voices = [_voice(v, t0, 4.0, unit) for v in (bass_events, finger_events) if v]
        texts.append((grid, "{ " + " ; ".join(voices) + " }" if len(voices) > 1 else voices[0]))
    if close and ending == "rallentando":
        slow = {bars - 2: 0.9, bars - 1: 0.74, bars - 3: 0.96}
        texts = [(g, (f"tempo={round(c['bpm'] * slow[i], 1):g} " if i in slow else "") + t) for i, (g, t) in enumerate(texts)]
    body, shown = [], None
    for i, (grid, text) in enumerate(texts):
        body.append((grid + " " if grid != shown else "") + text + (" |" if i + 1 < len(texts) else ""))
        shown = grid
    out["comp"] = " ".join(body)
    return out


def _under(pitch: int, span, scale) -> int:
    """La seconda nota sotto il tema: la terza se sta nell'accordo, se no la sesta, se no la nota dell'accordo piu' vicina."""
    tones = _tones(span)
    for steps in ((3, 4), (8, 9), (5,), (7,)):
        for d in steps:
            if (pitch - d) % 12 in tones:
                return pitch - d
    return pitch - 12
