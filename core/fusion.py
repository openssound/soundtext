"""La fusion dei brani rapidi: il tema sincopato, il basso che canta, gli stacchi all'unisono, l'assolo che cresce. Due modi,
secondo l'atmosfera:

- il funk (allegra, energica, tesa, avventurosa): il tema a sedicesimi, il piano elettrico a colpi secchi, il basso a incastro con
  la cassa; si chiude con due colpi netti di tutti;
- il sospeso (misteriosa, sognante, sensuale, ipnotica): il tempo dimezzato, le note lunghe del tema, il basso che risponde in alto,
  gli accordi lasciati suonare.

Le melodie stanno sulla scala di ogni accordo (dorica sui minori, lidia sui maggiori, misolidia sulle dominanti), non su una
scala sola per tutto il brano. Prima il tema andava a crome su quattro note, il basso a quarti, e l'assolo non c'era.
"""

import random
from typing import Dict, List, Optional, Tuple

from .newwave import _at, _degree
from .rock import _span_at

CELL = 8.0

# il tema: (sedicesimo, durata, grado della scala) su due battute. La domanda nella prima, la nota tenuta e la coda nella seconda
THEMES = {
    "funk": (
        ((0, 2, 4), (3, 2, 6), (6, 4, 7), (11, 1, 6), (12, 2, 4), (14, 7, 8), (24, 2, 7), (26, 2, 6), (28, 2, 4)),
        ((0, 3, 7), (3, 3, 5), (6, 1, 6), (7, 3, 7), (12, 1, 8), (13, 2, 9), (16, 6, 7), (23, 1, 6), (24, 2, 4), (26, 3, 2)),
        ((0, 1, 2), (1, 1, 4), (2, 4, 6), (7, 1, 4), (8, 2, 6), (11, 5, 8), (16, 3, 7), (19, 3, 6), (22, 5, 4)),
        ((0, 2, 0), (2, 1, 2), (3, 3, 4), (8, 1, 4), (9, 1, 6), (10, 4, 7), (14, 7, 8), (24, 1, 8), (25, 1, 7), (26, 4, 6)),
        ((0, 4, 8), (6, 2, 7), (8, 1, 6), (9, 1, 4), (10, 5, 6), (18, 2, 4), (20, 1, 6), (21, 1, 7), (22, 6, 8)),
        ((0, 2, 4), (2, 2, 4), (5, 1, 6), (6, 3, 7), (10, 2, 6), (12, 1, 5), (13, 5, 6), (20, 2, 5), (22, 2, 6), (24, 3, 4)),
    ),
    "sospeso": (
        ((0, 6, 4), (6, 2, 5), (8, 8, 6), (18, 2, 7), (20, 2, 6), (22, 7, 5)),
        ((0, 8, 2), (8, 3, 4), (11, 9, 6), (22, 2, 7), (24, 5, 4)),
        ((0, 3, 4), (3, 3, 6), (6, 10, 7), (18, 2, 8), (20, 4, 7), (24, 4, 5)),
        ((0, 10, 6), (12, 2, 7), (14, 8, 8), (24, 2, 6), (26, 4, 5)),
    ),
}
# il ritornello: la frase che sale e resta in testa, e la sua risposta
HOOKS = {
    "funk": (
        (((0, 4, 9), (4, 2, 8), (6, 6, 10), (14, 2, 9), (16, 4, 8), (20, 2, 7), (22, 8, 9)),
         ((0, 4, 9), (4, 2, 8), (6, 6, 10), (14, 2, 9), (16, 3, 8), (19, 3, 7), (22, 8, 6))),
        (((0, 3, 7), (3, 3, 8), (6, 2, 9), (8, 6, 11), (16, 3, 9), (19, 3, 8), (22, 8, 7)),
         ((0, 3, 7), (3, 3, 8), (6, 2, 9), (8, 6, 11), (16, 3, 10), (19, 3, 9), (22, 8, 8))),
        (((0, 6, 11), (6, 1, 9), (7, 1, 8), (8, 6, 9), (14, 2, 7), (16, 2, 8), (19, 3, 6), (22, 8, 7)),
         ((0, 6, 11), (6, 1, 9), (7, 1, 8), (8, 6, 9), (14, 2, 11), (16, 6, 12), (22, 2, 11), (24, 6, 9))),
    ),
    "sospeso": (
        (((0, 10, 9), (10, 2, 8), (12, 4, 7), (16, 6, 8), (22, 8, 9)), ((0, 10, 9), (10, 2, 8), (12, 4, 7), (16, 6, 6), (22, 8, 7))),
        (((0, 6, 7), (6, 10, 9), (16, 4, 8), (20, 2, 7), (22, 8, 6)), ((0, 6, 7), (6, 10, 11), (16, 4, 10), (20, 2, 9), (22, 8, 8))),
    ),
}
# lo stacco: una battuta di sedicesimi che tema, piano e basso suonano insieme
LICKS = (
    ((0, 1, 7), (1, 1, 6), (2, 1, 4), (3, 2, 6), (6, 1, 4), (7, 1, 3), (8, 1, 2), (10, 2, 4), (13, 1, 2), (14, 2, 0)),
    ((0, 2, 0), (3, 1, 2), (4, 1, 3), (5, 1, 4), (6, 2, 6), (9, 1, 7), (10, 1, 6), (11, 1, 4), (12, 2, 6), (14, 2, 7)),
    ((0, 1, 9), (1, 1, 8), (2, 2, 7), (5, 1, 6), (6, 1, 7), (7, 2, 6), (10, 1, 4), (11, 1, 3), (12, 1, 4), (14, 2, 2)),
    ((0, 1, 4), (1, 1, 6), (2, 1, 7), (3, 3, 8), (6, 1, 7), (7, 1, 6), (8, 2, 4), (11, 1, 2), (12, 1, 4), (13, 1, 3), (14, 2, 2)),
)
# i colpi d'insieme in fondo al ritornello (sedicesimo, durata)
KICKS = (((0, 2), (3, 2), (6, 4), (14, 2)), ((0, 3), (6, 2), (10, 2), (12, 4)), ((0, 2), (3, 1), (7, 3), (10, 2), (14, 2)))
# le cellule dell'assolo (sedicesimo, durata): rade, medie, fitte
CELLS = (
    (((0, 6), (6, 2), (8, 4)), ((0, 3), (3, 3), (6, 6)), ((0, 4), (6, 2), (8, 2), (10, 4))),
    (((0, 2), (2, 1), (3, 3), (6, 2), (8, 2), (11, 3)), ((0, 1), (1, 1), (2, 2), (4, 2), (7, 1), (8, 4), (14, 2)),
     ((0, 2), (3, 1), (4, 1), (5, 1), (6, 2), (8, 2), (10, 4))),
    (tuple((i, 1) for i in range(0, 14)), tuple((i, 1) for i in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)) + ((11, 4),),
     ((0, 1), (1, 1), (2, 1), (3, 2), (5, 1), (6, 1), (7, 1), (8, 2), (10, 1), (11, 1), (12, 1), (13, 1), (14, 2))),
)

# il basso: (sedicesimo, durata, passo): "3" e "7" la terza e la settima dell'accordo, "x" la nota smorzata, "a" l'approccio
BASS = {
    "funk": {
        "incastro": ((0, 2, 0), (3, 1, "x"), (4, 1, 12), (6, 2, 7), (9, 1, "7"), (10, 2, 12), (13, 1, "x"), (14, 2, "a")),
        "spinta": ((0, 1, 0), (2, 1, 0), (3, 2, "7"), (6, 2, 12), (8, 1, "x"), (10, 2, 7), (12, 1, "3"), (13, 1, "x"), (14, 2, "a")),
        "cantato": ((0, 3, 0), (3, 1, 7), (4, 1, "7"), (6, 2, 12), (8, 1, "x"), (9, 1, 7), (11, 2, "3"), (14, 1, 7), (15, 1, "a")),
        "salto": ((0, 2, 0), (2, 1, 12), (5, 1, "x"), (6, 1, "7"), (7, 1, 12), (10, 1, 0), (11, 2, "3"), (14, 2, "a")),
    },
    "sospeso": {
        "largo": ((0, 6, 0), (6, 2, 7), (8, 5, 14), (14, 2, "a")),
        "onda": ((0, 5, 0), (6, 2, 7), (8, 2, 12), (10, 4, "3+"), (14, 2, "a")),
        "respiro": ((0, 8, 0), (8, 3, 7), (11, 3, "7"), (14, 2, "a")),
    },
}
# la frase che il basso canta in alto ogni quattro battute
BASS_FILLS = (((8, 1, 12), (9, 1, 14), (10, 1, "3+"), (11, 2, 19), (13, 1, "3+"), (14, 2, "a")),
              ((8, 2, 19), (10, 1, "3+"), (11, 1, 14), (12, 1, 12), (13, 1, "7"), (14, 2, "a")))

# il piano elettrico (sedicesimo, durata): i modi di accompagnare, ognuno con le sue figure di una battuta. Il primo e' il passo del
# modo, gli altri sono le sue varianti; il numero del codice sceglie il modo
COMP = {
    "funk": (
        (((0, 1), (3, 2), (10, 1), (13, 2)), ((3, 1), (6, 2), (11, 1), (14, 2)), ((0, 1), (3, 3), (8, 1), (10, 2)), ((2, 1), (3, 2), (7, 1), (10, 3))),
        (((0, 2), (6, 1), (7, 2), (14, 2)), ((0, 2), (3, 1), (7, 3), (12, 1)), ((6, 1), (7, 3), (11, 1), (14, 2)), ((0, 3), (6, 2), (10, 1), (13, 1))),
        (((2, 1), (6, 3), (14, 2)), ((0, 1), (7, 2), (10, 4)), ((3, 3), (10, 1), (11, 2)), ((2, 2), (6, 1), (10, 2), (15, 1))),       # rado, sul levare
        (((0, 5), (6, 1), (10, 4)), ((0, 3), (3, 1), (6, 6), (14, 2)), ((2, 4), (7, 1), (8, 5)), ((0, 6), (7, 1), (10, 1), (12, 3))),    # tenuto e colpi
    ),
    "sospeso": (
        (((0, 6), (7, 8)), ((0, 9), (10, 5)), ((2, 5), (8, 7))),
        (((0, 10), (11, 4)), ((0, 6), (8, 7)), ((3, 6), (11, 4))),
        (((2, 5), (10, 5)), ((0, 7), (10, 6)), ((2, 11), (14, 2))),
        (((0, 3), (4, 10)), ((0, 13),), ((4, 5), (10, 6))),
    ),
}
# in che ordine tornano le figure in otto battute: il passo si riconosce, la quarta e l'ottava battuta rispondono
ORDER = ((0, 1, 0, 2, 0, 1, 3, 2), (0, 0, 1, 3, 0, 1, 2, 3), (0, 1, 2, 1, 0, 3, 1, 2))
_KICK = {"funk": ((0, 3, 6, 10), (0, 2, 6, 10, 11), (0, 3, 7, 10), (0, 6, 7, 11)), "sospeso": ((0, 6, 10), (0, 11), (0, 3, 10))}


def kind_of(c: dict) -> str:
    return "funk" if c["mood"] in ("allegra", "energica", "tesa", "avventurosa", "festosa", "grintosa", "giocosa", "epica") else "sospeso"


# ------------------------------------------------------------ le scale degli accordi

def mode_of(span, tonic: int, minor: bool) -> List[int]:
    """Le note (classi di altezza) che suonano sopra un accordo."""
    if span.third is None:
        steps = (0, 2, 5, 7, 9, 10) if span.seventh != 11 else (0, 2, 5, 7, 9, 11)
    elif span.third == 3:
        steps = (0, 2, 3, 5, 7, 9, 10) if span.has_fifth else (0, 3, 5, 6, 8, 10)
    elif span.seventh == 10:
        steps = (0, 3, 4, 7, 8, 10) if minor and (span.root_pc - tonic) % 12 == 7 else (0, 2, 4, 5, 7, 9, 10)
    elif span.seventh == 11:
        steps = (0, 2, 4, 6, 7, 9, 11)
    else:
        steps = (0, 2, 4, 7, 9)
    return [(span.root_pc + s) % 12 for s in steps]


def tones_of(span, tonic: int, minor: bool) -> List[int]:
    """Le note su cui ci si ferma: terza, quinta, settima, nona. La fondamentale solo sugli accordi senza settima maggiore."""
    mode = mode_of(span, tonic, minor)
    steps = [span.third or 5, 7 if span.has_fifth else 6, span.seventh if span.seventh is not None else 9, 2]
    if span.seventh != 11:
        steps.append(0)
    return [pc for pc in ((span.root_pc + s) % 12 for s in steps) if pc in mode]


def _place(want: int, allowed, low: int, high: int, prev: Optional[int] = None, way: int = 0) -> int:
    """La nota permessa piu' vicina; se la linea deve muoversi (way: 1 su, -1 giu') non ripete la precedente."""
    pool = [m for m in range(low, high + 1) if m % 12 in allowed]
    if way and prev is not None:
        pool = [m for m in pool if (m - prev) * way > 0] or [m for m in pool if m != prev] or pool
    return min(pool, key=lambda m: (abs(m - want), m)) if pool else want


def _sign(x: int) -> int:
    return (x > 0) - (x < 0)


# ------------------------------------------------------------ il tema e l'assolo

def _home(tonic: int, low: int, reach: int) -> int:
    home = 55 + (tonic - 55) % 12
    while home + 19 > reach and home - 12 >= low:
        home -= 12
    while home < low:
        home += 12
    return home


def _line(figure, t0: float, chords, scale, tonic: int, home: int, low: int, high: int, prev=None, shift: int = 0) -> list:
    """Una figura (sedicesimo, durata, grado) da 't0' sulle scale degli accordi: [(inizio, durata, MIDI)]."""
    minor = (tonic + 4) % 12 not in scale
    out, last = [], None
    for slot, dur, degree in figure:
        t = t0 + slot / 4.0
        span = _span_at(chords, t + 1e-6)
        held = dur >= 4 or slot % 16 == 0
        allowed = tones_of(span, tonic, minor) if held else mode_of(span, tonic, minor)
        way = 0 if last is None else _sign(degree - last)
        pitch = _place(home + _degree(scale, tonic, degree + shift), allowed, low, high, prev, way)
        long = dur / 4.0
        after = _span_at(chords, t + long - 1e-3)                     # la nota che attraversa il cambio deve stare anche sull'altro accordo
        if after is not span and pitch % 12 not in mode_of(after, tonic, minor):
            if after.start_beat - t <= 0.5 + 1e-6:                       # l'anticipo: la nota e' gia' dell'accordo che arriva
                pitch = _place(pitch, tones_of(after, tonic, minor), low, high, prev, way)
            else:
                long = after.start_beat - t
        out.append((t, long, pitch))
        prev, last = pitch, degree
    return out


def _solo(chords, total: float, scale, tonic: int, home: int, low: int, high: int, rng, turn: int, kind: str) -> list:
    """L'assolo: un'idea che si ripete spostata, poi linee sempre piu' fitte, la salita e la nota tenuta in cima. Il secondo giro
    ('turn' 1) parte gia' medio e sta piu' in alto."""
    minor = (tonic + 4) % 12 not in scale
    bars, out = int(round(total / 4.0)), []
    idea, pitch, center = rng.choice(CELLS[min(1, turn) if kind == "funk" else 0]), None, home + 7 + 3 * turn
    steps = [rng.choice((1, 1, 2, -1, -2, 3)) for _ in range(16)]
    for bar in range(bars):
        rise = bar / max(1, bars - 1)
        goal = min(high - 2, center + int(round(9 * rise)))
        if bar == bars - 1:
            rhythm = ((0, 12),)                                         # in cima: la nota tenuta
        elif bar < 2 or bar % 4 == 0 and bar < bars / 2 + 1:
            rhythm = idea                                               # l'idea si dice due volte e torna una volta a meta'
        else:
            dense = min(2, int(rise * 2.4 + 0.5) + min(1, turn)) if kind == "funk" else min(1, int(rise * 2 + 0.3))
            rhythm = rng.choice(CELLS[dense])
            steps = [rng.choice((1, 1, 1, -1, 2, -2)) for _ in range(16)] if bar % 4 == 2 else [-s for s in steps]
        climb = bar >= bars - 2
        for n, (slot, dur) in enumerate(rhythm):
            t = 4.0 * bar + slot / 4.0
            span = _span_at(chords, t + 1e-6)
            mode = mode_of(span, tonic, minor)
            strong = slot % 8 == 0 or dur >= 3
            if bar == bars - 1:
                pitch = _place(min(high, home + 19), tones_of(span, tonic, minor), low, high)
            elif n == 0:
                pitch = _place(goal - (5 if climb else 0), tones_of(span, tonic, minor), low, high, pitch)
            else:
                step = steps[n % 16]
                if climb:
                    step = 1 if n % 4 != 3 else -1                        # la salita a gruppi di quattro
                elif pitch > goal + 7:
                    step = -abs(step)
                elif pitch < goal - 7:
                    step = abs(step)
                ladder = [m for m in range(low, high + 1) if m % 12 in mode]
                near = min(range(len(ladder)), key=lambda i: (abs(ladder[i] - pitch), i))
                if near + step >= len(ladder) or near + step < 0:
                    step = -step
                before, pitch = pitch, ladder[max(0, min(len(ladder) - 1, near + step))]
                if strong:
                    pitch = _place(pitch, tones_of(span, tonic, minor), low, high, before, _sign(pitch - before))
            long = min(dur / 4.0, total - t)
            after = _span_at(chords, t + long - 1e-3)
            if after is not span and pitch % 12 not in mode_of(after, tonic, minor):
                long = after.start_beat - t
            out.append((t, long, pitch))
    return out


def fusion_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': il ruolo della sezione e il modo («chorus/funk»); 'seed': il seme del tema per otto,
    piu' quante volte la strofa (o l'assolo) e' gia' passata."""
    role, _sep, kind = role.partition("/")
    kind = kind or "funk"
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end", "loop", "fade") else "solo" if role == "solo" else "verse"
    rng = random.Random(f"{theme}/fusion/{part}")
    scale = sorted({pc % 12 for pc in scale_pcs})
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = _home(tonic, range_low, reach) + 12 * (lift // 12)
    low, high = max(range_low, home - 3), min(reach, home + 21)
    harmony = harmony_cls(chords, scale, low, reach)
    if part == "solo":
        line = _solo(chords, total, scale, tonic, home, low, high, random.Random(f"{theme}/fusion/solo/{turn}"), turn, kind)
        return [(*n, False) for n in line], harmony, [0.0], CELL
    cells = max(1, int(round(total / CELL)))
    if part == "chorus":
        hook, answer = rng.choice(HOOKS[kind])
        plan = [(hook, answer)[k % 2] for k in range(cells)]
    else:
        pool = THEMES[kind]
        order = rng.sample(range(len(pool)), len(pool))
        first, second = pool[order[0]], pool[order[1 + turn % (len(pool) - 1)]]
        plan = [(first, first, second, first)[k % 4] for k in range(cells)]
    lick = lick_of(theme, turn)
    notes: List[Tuple[float, float, int]] = []
    for k, figure in enumerate(plan):
        last = k == cells - 1
        if part == "verse" and k % 4 == 1 and turn:                       # la ripresa: la coda del tema sale invece di scendere
            figure = tuple((s, d, g + 2 if s >= 16 else g) for s, d, g in figure)
        shift = 1 if part == "verse" and k % 4 == 1 and not turn else 0   # la progressione: la stessa frase un grado sopra
        if last and cells > 1 and (part == "verse" or role == "end"):     # in fondo, lo stacco con la band
            figure = tuple((s, min(d, 16 - s), g) for s, d, g in figure if s < 16 and (role != "end" or s < 1))
            if role == "end":
                figure = tuple((s, d, g + 2) for s, d, g in lick) + ((16, 2, 7), (19, 2, 7)) if kind == "funk" else (*(n for n in hook if n[0] < 16), (16, 12, 7))
                figure = tuple((s, min(d, 16 - s) if s < 16 else d, g) for s, d, g in figure)
            else:
                figure += tuple((16 + s, d, g) for s, d, g in lick) if kind == "funk" else ((16, 10, 4),)
        elif last and part == "chorus" and kind == "funk" and cells > 1:    # i colpi d'insieme: il tema li tiene in cima
            figure = tuple(n for n in figure if n[0] < 16) + ((16, 10, figure[-1][2]),)
        figure = tuple((s, min(d, (figure[i + 1][0] if i + 1 < len(figure) else 32) - s), g) for i, (s, d, g) in enumerate(figure))
        notes += _line(figure, k * CELL, chords, scale, tonic, home, low, high, notes[-1][2] if notes else None, shift)
    return [(t, min(d, total - t), p, False) for t, d, p in notes if t < total - 1e-6], harmony, [0.0], CELL


def lick_of(theme: int, turn: int):
    return random.Random(f"{theme}/fusion/lick").sample(LICKS, len(LICKS))[turn % len(LICKS)]


# ------------------------------------------------------------ la band

def voicing(span, tonic: int, minor: bool, low: int = 52) -> List[int]:
    """L'accordo senza la fondamentale: terza, quinta (o tredicesima), settima e nona, oppure dalla settima in su."""
    mode = mode_of(span, tonic, minor)
    third = (span.root_pc + (span.third or 5)) % 12
    seventh = (span.root_pc + (span.seventh if span.seventh is not None else 9)) % 12
    ninth = (span.root_pc + (3 if (span.root_pc + 2) % 12 not in mode else 2)) % 12
    inner = (span.root_pc + (9 if span.third == 4 and span.seventh == 10 and (span.root_pc + 9) % 12 in mode else 7 if span.has_fifth else 6)) % 12
    order = [third, inner, seventh, ninth] if _at(third, low) <= low + 6 else [seventh, third, inner]
    out = [_at(order[0], low)]
    for pc in order[1:]:
        out.append(_at(pc, out[-1] + 1))
    return out


def pad(span, tonic: int, minor: bool, before: Optional[List[int]] = None, low: int = 64, high: int = 81) -> List[int]:
    """Il tappeto: la terza, la settima e la nona (o la quinta) aperte, senza note attaccate, il piu' vicino possibile alla presa di prima."""
    mode = mode_of(span, tonic, minor)
    third = (span.root_pc + (span.third or 5)) % 12
    seventh = (span.root_pc + (span.seventh if span.seventh is not None else 9)) % 12
    colors = [pc for pc in ((span.root_pc + 2) % 12, (span.root_pc + (7 if span.has_fifth else 6)) % 12) if pc in mode]
    grips = []
    for rank, color in enumerate(colors):
        pcs = {third, seventh, color}
        pool = [m for m in range(low, high + 1) if m % 12 in pcs]
        grips += [(rank, [x, y, z]) for i, x in enumerate(pool) for j, y in enumerate(pool[i + 1:], i + 1) for z in pool[j + 1:]
                  if len({x % 12, y % 12, z % 12}) == 3 and y - x >= 2 and z - y >= 2 and z - x <= 14]
    if not grips:
        return [m + 12 for m in voicing(span, tonic, minor)][-3:]
    still = before or [67, 71, 76]
    return min(grips, key=lambda g: (sum(abs(a - b) for a, b in zip(g[1], still)) + 1.5 * g[0], g[1]))[1]


def _fold(pitch: int, low: int, high: int) -> int:
    while pitch > high:
        pitch -= 12
    while pitch < low:
        pitch += 12
    return pitch


def _bass(chords, total: float, figures, velocity: int, sung, rng, tonic: int, minor: bool, fills: bool) -> list:
    out = []
    bars = int(round(total / 4.0))
    for bar in range(bars):
        figure = figures[bar % len(figures)]
        if fills and bar % 4 == 3:
            figure = tuple(n for n in figure if n[0] < 8) + rng.choice(BASS_FILLS)
        for slot, dur, step in figure:
            t = 4.0 * bar + slot / 4.0
            span, after = _span_at(chords, t + 1e-6), _span_at(chords, min(total - 0.01, 4.0 * (bar + 1) + 1e-6))
            root, loud = _at(span.root_pc, 28), velocity - (0 if slot % 8 == 0 else 5)
            if step == "x":
                note, loud = root, velocity - 42                         # la nota smorzata
            elif step == "a":
                goal = _at(after.root_pc, 28)
                note = root + (span.seventh or 9) if goal == root else goal - 1 if goal > 28 else goal + 1
            elif step in ("3", "3+"):
                note = root + (span.third or 5) + (12 if step == "3+" else 0)
            elif step == "7":
                note = root + (span.seventh if span.seventh is not None else 9)
            else:
                note = root + step
            if not isinstance(step, str) and note % 12 not in mode_of(span, tonic, minor):
                note = _place(note, mode_of(span, tonic, minor), 28, 60)
            if step not in ("x", 0) and any((note - n[2]) % 12 == 6 and n[0] < t + dur / 4.0 - 1e-6 and t < n[0] + n[1] - 1e-6 for n in sung):
                note = root                                              # il passo del basso scansa il tritono col tema
            out.append((t, dur / 4.0, [_fold(note, 28, 57)], loud))
    return out


def _clear(events: list, sung, every_octave: bool = False) -> list:
    """Una nota dell'accompagnamento a un semitono (o una nona minore) dal tema tace; nel tappeto, che resta fermo, in ogni ottava."""
    out = []
    for t, dur, notes, velocity in events:
        voice = {n[2] for n in sung if n[0] < t + dur - 1e-6 and t < n[0] + n[1] - 1e-6}
        kept = [m for m in notes if not any((m - v) % 12 in (1, 11) if every_octave else abs(m - v) in (1, 13) for v in voice)]
        if kept:
            out.append((t, dur, kept, velocity))
    return out


def _drums(bars: int, role: str, kind: str, seed: int, turn: int, down: int, hits: Dict[int, int], fill_last: bool, crash: bool,
           first: int = 0, stop: Optional[int] = None) -> dict:
    """La batteria. 'hits': i sedicesimi degli stacchi {sedicesimo: durata}, che cassa, rullante e piatto suonano con la band;
    'stop': il sedicesimo dove il brano finisce."""
    song, rng = random.Random(f"{seed}/fusion"), random.Random(f"{seed}/{role}/{bars}/{turn}/fusion")
    kicks = song.sample(_KICK[kind], 2)
    loud, cells = role in ("chorus", "end", "loop", "solo", "fade"), {}
    back = (4, 12) if kind == "funk" else (8,)
    ghosts = song.choice(((7, 9, 15), (2, 7, 9), (1, 7, 15))) if kind == "funk" else (7,)
    hit_bars = {at // 16 for at in hits}
    for bar in range(first, bars):
        fill = bar == bars - 1 and fill_last and bar not in hit_bars
        for i in range(16):
            at = 16 * bar + i
            if stop is not None and at > stop:
                return cells
            names, velocity = [], 60
            if bar in hit_bars:
                if at in hits:
                    names, velocity = (["kick", "crash"] if hits[at] >= 2 else ["kick", "snare"]), 108
                elif i % 4 == 0:
                    names, velocity = ["hihat"], 50
                elif at - 1 in hits and at + 1 not in hits:
                    names, velocity = ["snare"], 46
            elif fill and i >= 8:
                names = [("snare", "snare", "tom1", "snare", "tom1", "tom2", "tom2", "floor")[i - 8]]
                velocity = 88 + 3 * (i - 8)
            else:
                if i in kicks[bar % 2] or kind == "funk" and role == "solo" and turn and i == 14:
                    names.append("kick")
                    velocity = 94
                if i in back:
                    names.append("snare" if kind == "funk" or loud else "rimshot")
                    velocity = 106
                elif i in ghosts and not names:
                    names, velocity = ["snare"], 36
                if i == 0 and crash and bar == first:
                    names.append("crash")
                elif i % 2 == 0:
                    names.append("hihat_open" if i == 10 and kind == "funk" and not loud and bar % 2 else "ride" if loud else "hihat")
                elif kind == "funk" and not loud and not names:
                    names, velocity = ["hihat"], 44
            if names:
                cells[at] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]",
                             max(20, min(122, velocity + rng.randint(-4, 4) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. Il break e' lo stacco all'unisono; 'ring': il brano finisce qui."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    kind, scale, bars = kind_of(c), sorted({pc % 12 for pc in scale_pcs}), int(round(total / 4.0))
    minor, funk = (tonic + 4) % 12 not in scale, kind == "funk"
    loud = role in ("chorus", "end", "loop", "fade", "solo")
    sung = _melody_notes(bodies.get("melody") or "") or []
    theme = c["seeds"]["melody"] % 2 ** 27
    down = {"light": 6, "normal": 3}.get(level, 0) if loud else 14
    out: Dict[str, str] = {}
    start = 4.0 * (bars - 1)

    # lo stacco: le note che tutti suonano insieme e da dove comincia
    together: list = []
    if role == "break" or role == "intro" and funk and bars >= 4:
        home, at = _home(tonic, 48, 84), 0.0 if role == "break" else start
        for bar in range(int(at // 4), bars):
            figure = lick_of(theme, bar if role == "break" else 0)
            if role == "break" and bar == bars - 1 and bars > 1:           # la seconda battuta si ferma a meta': il vuoto prima del ritornello
                figure = tuple(n for n in figure if n[0] < 8) + ((8, 2, 7),)
            together += _line(figure, 4.0 * bar, chords, scale, tonic, home, 52, 81, together[-1][2] if together else None)
        if "melody" in c["instruments"] and c.get("melody") != "nessuna":
            out["melody"] = _write([(t, d, [p], 104) for t, d, p in together], total, 16)
    elif role == "verse" and funk and bars >= 4:
        together = [n[:3] for n in sung if n[0] >= start - 1e-6]
    elif role == "end" and funk and bars >= 4:
        together = [n[:3] for n in sung if n[0] >= start - 4.0 - 1e-6]
    kicks: list = []
    if role in ("chorus", "loop") and funk and bars >= 4:
        kicks = [(start + s / 4.0, d / 4.0) for s, d in random.Random(f"{c['seeds']['drums']}/fusion/kicks").choice(KICKS)]
    tail = together[0][0] if together else kicks[0][0] if kicks else total
    end_at = start if ring and not funk else None                        # il sospeso: l'ultimo accordo lasciato suonare

    chord = lambda t: voicing(_span_at(chords, t + 1e-6), tonic, minor)

    def finish(part: str, events: list) -> str:
        """La parte fino allo stacco, poi lo stacco, poi (se il brano finisce) l'accordo tenuto."""
        stop = min(tail, end_at if end_at is not None else total)
        events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6]
        hard = 108 if not loud else 110 - down
        root = lambda t: [_at(_span_at(chords, t + 1e-6).root_pc, 28)]
        if part == "bass":
            events += [(t, d, [_fold(p - 24, 28, 52)], hard) for t, d, p in together] + [(t, d, root(t), hard) for t, d in kicks]
        elif part == "comp":
            events += [(t, d, [p - 12], hard - 8) for t, d, p in together]
        if part in ("comp", "horn"):
            events += _clear([(t, d, chord(t), hard) for t, d in kicks], sung)
        if part == "horn":
            events += [(t, d, [_fold(p, 58, 79)], hard - 12) for t, d, p in together]
        if end_at is not None:
            events.append((end_at, 4.0, root(end_at) if part == "bass" else chord(end_at), 84))
        return _write(events, total, 16) if events else ""

    groove = (c.get("variants") or (0, 0))[1]                            # la variante: un altro passo di piano e basso, non una figura fissa
    if free("bass"):
        rng = random.Random(f"{c['seeds']['bass']}/fusion")
        names = rng.sample(sorted(BASS[kind]), len(BASS[kind]))
        shift = groove + (1 if role in ("chorus", "end", "loop", "fade") else 2 if role == "solo" else 0)
        first, second = (BASS[kind][names[(shift + turn + k) % len(names)]] for k in (0, 1))
        pair = [first, second] if role != "verse" else [first, first, second, first]
        line = [] if role == "break" else _bass(chords, total, pair, 102 - down, sung, rng, tonic, minor, role in ("verse", "solo", "chorus"))
        out["bass"] = finish("bass", line)
    if free("comp"):
        rng = random.Random(f"{c['seeds']['comp']}/fusion")
        pool = rng.sample(COMP[kind], len(COMP[kind]))
        mine = pool[(groove + (role in ("chorus", "end", "loop", "fade")) + 2 * (role == "solo")) % len(pool)]
        order = ORDER[(rng.randrange(len(ORDER)) + turn) % len(ORDER)]
        starts = {round(4 * n[0]) for n in sung}

        def figure_at(b: int) -> tuple:
            """La figura della battuta; sotto l'assolo quella che lascia piu' spazio a chi suona e riempie le sue pause."""
            if role != "solo" or not sung:
                return mine[order[b % 8] % len(mine)]
            return min(mine, key=lambda f: (sum(16 * b + s in starts for s, _d in f) + (1.5 if f is before[0] else 0), mine.index(f)))
        before, events = [None], []
        for b in range(0 if role != "break" else bars, bars):
            before[0] = figure_at(b)
            events += [(4.0 * b + s / 4.0, d / 4.0, chord(4.0 * b + s / 4.0), 92 - down - (0 if s % 4 else 4)) for s, d in before[0]]
        out["comp"] = finish("comp", _clear(events, sung))
    changes = sorted({4.0 * b for b in range(bars)} | {s.start_beat for s in chords if s.start_beat < total})
    held, hand = [], None
    for a, b in zip(changes, changes[1:] + [total]):
        hand = pad(_span_at(chords, a + 1e-6), tonic, minor, hand)
        held.append((a, b - a, hand, 78 - down))
    for part in ("comp2", "pad"):
        if free(part):                                                   # il tappeto: nel funk entra dal ritornello e nella ripresa
            silent = role == "break" or part == "pad" and "comp2" in c["instruments"] and not last_chorus or funk and (role == "intro" or role == "verse" and not turn)
            out[part] = "" if silent else finish(part, _clear(held, sung, True))
    if free("horn"):
        out["horn"] = finish("horn", [(a, d, n, v - 4) for a, d, n, v in _clear(held, sung, True)] if last_chorus else [])
    if free("drums"):
        hits = {int(round(4 * t)): int(round(4 * d)) for t, d, *_p in (together or kicks)}
        if together and not (role == "end" and ring):                    # lo stacco a sedicesimi: il piatto solo sulle note accentate
            hits = {at: (2 if d >= 2 else 1) for at, d in hits.items()}
        stop = max(hits) if hits and (ring or role == "break") else 16 * (bars - 1) if end_at is not None else None
        quiet = not funk and role == "intro"
        cells = _drums(bars, role, kind, c["seeds"]["drums"], turn, down // 2, hits, fill_last, crash, bars // 2 if quiet else 0, stop)
        if end_at is not None:
            cells[16 * (bars - 1)] = (16, "[crash kick]", 92)
        out["drums"] = _write_cells(cells, bars) if cells else ""
    return out
