"""I due balli in tre dei brani rapidi: la mazurka del liscio (3/4) e la tarantella (6/8).

- la mazurka: il ritmo puntato sul primo tempo e l'accento sul secondo, la prima parte, la seconda piu' spigliata e il Trio una
  quarta sopra; nelle riprese il clarinetto fa il controcanto alla fisarmonica;
- la tarantella: il tema corre a crome, la seconda parte salta, la terza passa in maggiore; una volta restano il tamburello e la
  chitarra col richiamo del violino, poi tutti tornano dentro fino ai due colpi finali.

Prima le sezioni si ripetevano identiche, la melodia era quella di un valzer qualsiasi e stava sotto il basso.
"""

import random
from typing import Dict, List, Optional, Tuple

from .balcanico import _grip
from .marcia import flow, within
from .newwave import _at, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

BAR, CELL = 3.0, 6.0
HITS = {"mazurka": ((0.0, 0.5), (1.0, 1.0)), "tarantella": ((0.0, 0.5), (1.5, 1.0))}

# i temi: quattro figure di due battute (proposta, risposta, proposta, chiusa), in quarti e gradi della scala
TUNES: Dict[str, Dict[str, tuple]] = {
    "mazurka": {
        "verse": (
            (((0, .75, 4), (.75, .25, 5), (1, 1, 7), (2, 1, 5), (3, .75, 4), (3.75, .25, 4), (4, 2, 5)),
             ((0, .75, 3), (.75, .25, 4), (1, 1, 6), (2, 1, 4), (3, .75, 3), (3.75, .25, 3), (4, 2, 4)),
             ((0, .75, 4), (.75, .25, 5), (1, 1, 7), (2, 1, 9), (3, .75, 8), (3.75, .25, 7), (4, 2, 5)),
             ((0, .75, 4), (.75, .25, 5), (1, 1, 4), (2, 1, 3), (3, 1, 1), (4, 2, 0))),
            (((0, .5, 7), (.5, .5, 6), (1, 1.5, 7), (2.5, .5, 5), (3, .5, 4), (3.5, .5, 3), (4, 2, 4)),
             ((0, .5, 6), (.5, .5, 5), (1, 1.5, 6), (2.5, .5, 4), (3, .5, 3), (3.5, .5, 2), (4, 2, 3)),
             ((0, .5, 7), (.5, .5, 6), (1, 1.5, 7), (2.5, .5, 8), (3, .5, 9), (3.5, .5, 8), (4, 2, 7)),
             ((0, .5, 8), (.5, .5, 7), (1, 1, 6), (2, 1, 4), (3, .75, 5), (3.75, .25, 6), (4, 2, 7))),
            (((0, .75, 2), (.75, .25, 3), (1, 2, 4), (3, .75, 4), (3.75, .25, 5), (4, 1, 4), (5, 1, 2)),
             ((0, .75, 3), (.75, .25, 4), (1, 2, 5), (3, .75, 5), (3.75, .25, 6), (4, 1, 5), (5, 1, 3)),
             ((0, .75, 4), (.75, .25, 5), (1, 2, 7), (3, .75, 7), (3.75, .25, 8), (4, 1, 9), (5, 1, 8)),
             ((0, .75, 6), (.75, .25, 5), (1, 1, 4), (2, 1, 3), (3, .75, 1), (3.75, .25, 2), (4, 2, 0))),
        ),
        "chorus": (
            (((0, 1 / 2, 7), (.5, .25, 7), (.75, .25, 8), (1, 1, 9), (2, 1, 7), (3, .5, 8), (3.5, .25, 8), (3.75, .25, 9), (4, 1, 10), (5, 1, 8)),
             ((0, .5, 9), (.5, .25, 9), (.75, .25, 10), (1, 1, 11), (2, 1, 9), (3, .75, 8), (3.75, .25, 7), (4, 2, 6)),
             ((0, .5, 7), (.5, .25, 7), (.75, .25, 8), (1, 1, 9), (2, 1, 7), (3, .5, 8), (3.5, .25, 8), (3.75, .25, 9), (4, 1, 10), (5, 1, 8)),
             ((0, .5, 9), (.5, .5, 8), (1, 1, 7), (2, 1, 6), (3, 1, 8), (4, 2, 7))),
            (((0, .75, 9), (.75, .25, 8), (1, 1, 7), (2, .5, 5), (2.5, .5, 6), (3, .75, 8), (3.75, .25, 7), (4, 1, 6), (5, 1, 5)),
             ((0, .75, 8), (.75, .25, 7), (1, 1, 6), (2, .5, 4), (2.5, .5, 5), (3, .75, 7), (3.75, .25, 6), (4, 2, 4)),
             ((0, .75, 9), (.75, .25, 8), (1, 1, 7), (2, .5, 9), (2.5, .5, 10), (3, .75, 11), (3.75, .25, 10), (4, 1, 9), (5, 1, 8)),
             ((0, .5, 7), (.5, .5, 8), (1, 1, 9), (2, .5, 8), (2.5, .5, 7), (3, 1, 6), (4, 2, 7))),
            (((0, .5, 7), (.5, .5, 9), (1, 1, 11), (2, 1, 9), (3, .5, 8), (3.5, .5, 7), (4, 2, 8)),
             ((0, .5, 6), (.5, .5, 8), (1, 1, 10), (2, 1, 8), (3, .5, 7), (3.5, .5, 6), (4, 2, 7)),
             ((0, .5, 7), (.5, .5, 9), (1, 1, 11), (2, 1, 9), (3, .5, 10), (3.5, .5, 9), (4, 2, 8)),
             ((0, .75, 10), (.75, .25, 9), (1, 1, 8), (2, 1, 7), (3, 1, 6), (4, 2, 7))),
        ),
        "bridge": (
            (((0, 2, 4), (2, 1, 5), (3, 2, 4), (5, 1, 2)), ((0, 2, 3), (2, 1, 4), (3, 3, 3)), ((0, 2, 4), (2, 1, 7), (3, 2, 9), (5, 1, 7)),
             ((0, 1, 8), (1, 1, 6), (2, 1, 5), (3, 2.5, 7))),
            (((0, .75, 4), (.75, .25, 3), (1, 2, 4), (3, .75, 7), (3.75, .25, 5), (4, 2, 4)), ((0, .75, 3), (.75, .25, 2), (1, 2, 3), (3, .75, 6), (3.75, .25, 4), (4, 2, 3)),
             ((0, .75, 4), (.75, .25, 3), (1, 2, 4), (3, .75, 9), (3.75, .25, 8), (4, 2, 7)), ((0, 1, 6), (1, 1, 5), (2, 1, 6), (3, 2.5, 7))),
        ),
        "solo": ((((0, .5, 4), (.5, .5, 7), (1, 1, 9), (2, 1, 7), (3, 2, 4)), (), ((0, .5, 4), (.5, .5, 6), (1, 1, 8), (2, 1, 6), (3, 2, 4)), ()),),
    },
    "tarantella": {
        "verse": (
            (((0, .5, 4), (.5, .5, 3), (1, .5, 4), (1.5, .5, 7), (2, .5, 4), (2.5, .5, 3), (3, .5, 2), (3.5, .5, 1), (4, .5, 2), (4.5, 1, 4)),
             ((0, .5, 3), (.5, .5, 2), (1, .5, 3), (1.5, .5, 6), (2, .5, 3), (2.5, .5, 2), (3, .5, 1), (3.5, .5, 0), (4, .5, 1), (4.5, 1, 4)),
             ((0, .5, 4), (.5, .5, 3), (1, .5, 4), (1.5, .5, 7), (2, .5, 8), (2.5, .5, 9), (3, .5, 8), (3.5, .5, 7), (4, .5, 6), (4.5, 1, 4)),
             ((0, .5, 6), (.5, .5, 5), (1, .5, 4), (1.5, .5, 3), (2, .5, 2), (2.5, .5, 1), (3, 1, 0), (4, .5, 1), (4.5, 1, 0))),
            (((0, 1, 0), (1, .5, 2), (1.5, 1, 4), (2.5, .5, 4), (3, .5, 5), (3.5, .5, 4), (4, .5, 3), (4.5, 1, 4)),
             ((0, 1, 1), (1, .5, 3), (1.5, 1, 5), (2.5, .5, 5), (3, .5, 4), (3.5, .5, 3), (4, .5, 1), (4.5, 1, 2)),
             ((0, 1, 2), (1, .5, 4), (1.5, 1, 7), (2.5, .5, 7), (3, .5, 8), (3.5, .5, 7), (4, .5, 6), (4.5, 1, 7)),
             ((0, .5, 8), (.5, .5, 7), (1, .5, 6), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 3), (3, .5, 4), (3.5, .5, 1), (4, .5, 2), (4.5, 1, 0))),
            (((0, .5, 7), (.5, .5, 7), (1, .5, 7), (1.5, .5, 6), (2, .5, 7), (2.5, .5, 8), (3, 1, 7), (4, .5, 5), (4.5, 1, 4)),
             ((0, .5, 5), (.5, .5, 5), (1, .5, 5), (1.5, .5, 4), (2, .5, 5), (2.5, .5, 6), (3, 1, 5), (4, .5, 3), (4.5, 1, 2)),
             ((0, .5, 7), (.5, .5, 7), (1, .5, 7), (1.5, .5, 6), (2, .5, 7), (2.5, .5, 8), (3, 1, 9), (4, .5, 8), (4.5, 1, 7)),
             ((0, .5, 6), (.5, .5, 7), (1, .5, 6), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 3), (3, .5, 2), (3.5, .5, 3), (4, .5, 1), (4.5, 1, 0))),
        ),
        "chorus": (
            (((0, 1, 9), (1, .5, 7), (1.5, 1, 9), (2.5, .5, 7), (3, .5, 8), (3.5, .5, 9), (4, .5, 8), (4.5, 1, 7)),
             ((0, 1, 8), (1, .5, 6), (1.5, 1, 8), (2.5, .5, 6), (3, .5, 7), (3.5, .5, 8), (4, .5, 7), (4.5, 1, 4)),
             ((0, 1, 9), (1, .5, 7), (1.5, 1, 11), (2.5, .5, 9), (3, .5, 10), (3.5, .5, 9), (4, .5, 8), (4.5, 1, 7)),
             ((0, .5, 8), (.5, .5, 9), (1, .5, 8), (1.5, .5, 7), (2, .5, 6), (2.5, .5, 5), (3, .5, 4), (3.5, .5, 6), (4, .5, 8), (4.5, 1, 7))),
            (((0, .5, 7), (.5, .5, 9), (1, .5, 11), (1.5, 1, 11), (2.5, .5, 10), (3, .5, 9), (3.5, .5, 10), (4, .5, 9), (4.5, 1, 8)),
             ((0, .5, 6), (.5, .5, 8), (1, .5, 10), (1.5, 1, 10), (2.5, .5, 9), (3, .5, 8), (3.5, .5, 9), (4, .5, 8), (4.5, 1, 7)),
             ((0, .5, 7), (.5, .5, 9), (1, .5, 11), (1.5, 1, 11), (2.5, .5, 10), (3, .5, 9), (3.5, .5, 8), (4, .5, 7), (4.5, 1, 9)),
             ((0, .5, 8), (.5, .5, 7), (1, .5, 6), (1.5, .5, 8), (2, .5, 7), (2.5, .5, 6), (3, 1, 7), (4, .5, 4), (4.5, 1, 7))),
            (((0, 1, 11), (1, .5, 10), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 7), (3, 1, 8), (4, .5, 7), (4.5, 1, 6)),
             ((0, 1, 10), (1, .5, 9), (1.5, .5, 8), (2, .5, 7), (2.5, .5, 6), (3, 1, 7), (4, .5, 6), (4.5, 1, 4)),
             ((0, 1, 11), (1, .5, 10), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 7), (3, 1, 8), (4, .5, 9), (4.5, 1, 10)),
             ((0, .5, 9), (.5, .5, 8), (1, .5, 7), (1.5, .5, 8), (2, .5, 7), (2.5, .5, 6), (3, 1.5, 7), (4.5, 1, 7))),
        ),
        "bridge": (
            (((0, 1, 4), (1, .5, 5), (1.5, 1.5, 7), (3, 1, 9), (4, .5, 8), (4.5, 1.5, 7)), ((0, 1, 5), (1, .5, 6), (1.5, 1.5, 8), (3, 1, 7), (4, .5, 6), (4.5, 1.5, 4)),
             ((0, 1, 4), (1, .5, 5), (1.5, 1.5, 7), (3, 1, 11), (4, .5, 10), (4.5, 1.5, 9)), ((0, 1, 8), (1, .5, 7), (1.5, 1, 6), (2.5, .5, 5), (3, 2.5, 7))),
            (((0, 1, 7), (1, .5, 7), (1.5, 1, 6), (2.5, .5, 5), (3, 2.5, 4)), ((0, 1, 5), (1, .5, 5), (1.5, 1, 4), (2.5, .5, 3), (3, 2.5, 2)),
             ((0, 1, 4), (1, .5, 5), (1.5, 1, 6), (2.5, .5, 7), (3, 1.5, 9), (4.5, 1, 8)), ((0, 1, 7), (1, .5, 6), (1.5, 1, 5), (2.5, .5, 6), (3, 2.5, 7))),
        ),
        "solo": ((((0, 1, 7), (1, .5, 7), (1.5, .5, 8), (2, .5, 7), (2.5, .5, 6), (3, 2, 7)), (), ((0, .5, 7), (.5, .5, 6), (1, .5, 5), (1.5, .5, 4), (2, .5, 5), (2.5, .5, 6), (3, 2, 4)), ()),),
    },
}
# la chitarra della tarantella e quella della mazurka: (ottavo, peso) nella battuta
STRUMS = {"tarantella": (((1, 0), (2, 4), (4, 0), (5, 4)), ((2, 2), (4, 0), (5, 4)), ((1, 0), (2, 2), (5, 4))), "mazurka": (((2, 8), (4, 0)), ((2, 8), (4, 0), (5, 0)))}


def kind_of(c: dict) -> str:
    return "tarantella" if c["genre"] == "tarantella" else "mazurka"


def layout(genre: str, target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: prima e seconda parte con le loro riprese, il Trio, e nella tarantella il giro di solo tamburello."""
    first, second, trio, tambourine = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["trio"], "bridge", 8), (names["drum"], "solo", 8)
    if genre == "tarantella":
        body = ([first, second], [first, second, trio, second], [first, first, second, trio, tambourine, second],
                [first, first, second, second, trio, trio, tambourine, first, second],
                [first, first, second, second, trio, trio, first, tambourine, first, second, second, trio, second])
    else:
        body = ([first, second], [first, second, trio, second], [first, first, second, trio, first, second],
                [first, first, second, second, trio, trio, first, second], [first, first, second, second, first, trio, trio, trio, first, second, second])
    return [(names["intro"], "intro", 4), *min(body, key=lambda b: abs(sum(n for *_names, n in b) + 8 - target)), (names["end"], "end", 4)]


def dance_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': il ruolo e il ballo ("verse/mazurka"). 'seed': il seme del tema per otto, piu' la ripresa."""
    role, _sep, kind = role.partition("/")
    theme, turn = divmod(int(seed), 8)
    part = role if role in ("verse", "bridge", "solo") else "chorus"
    tunes = TUNES[kind or "mazurka"][part]
    tune = random.Random(f"{theme}/{kind}/{part}").choice(tunes)
    other = tunes[(tunes.index(tune) + turn // 2) % len(tunes)]   # dalla terza volta la terza figura viene da un altro tema
    tune = (*tune[:2], other[2], *tune[3:]) if kind == "tarantella" else tune
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    plan = [tune[-1] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    made, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                       total - BAR if role == "end" else total, lift, 0, role == "end", cell=CELL, bar=BAR)
    if kind == "mazurka":                                    # per gradi; la ripresa e' fiorita
        top = min(range_high, comfort_high or range_high)
        plain = flow(made, scale, top)
        made = flow(plain, scale, top, True) if turn % 2 else plain
        made = _skip(made, scale, top) if turn % 2 and made == plain else made
    elif turn % 2:
        plain, top = made, min(range_high, comfort_high or range_high)
        made = _skip(made, scale, top)
        made = _skip(plain, scale, top, True) if made == plain else made
    return (made, *rest)


def _skip(notes: list, scale, top: int, anywhere: bool = False) -> list:
    """La ripresa della tarantella: la nota lunga in fondo alla figura diventa un giro di crome sulle vicine."""
    out = []
    for t, d, p, mark in notes:
        above = next(q for q in range(p + 1, p + 4) if q % 12 in scale)
        long = abs(d - 1.5) < 1e-6 and t % 1.5 < 1e-6 if anywhere else abs(d - 1.0) < 1e-6 and abs(t % CELL - 4.5) < 1e-6
        if long and above <= top:
            out += [(t, 0.5, p, mark), (t + 0.5, 0.5, above, mark), (t + 1.0, 0.5, p, mark)]
        else:
            out.append((t, d, p, mark))
    return out


# ------------------------------------------------------------ la banda

def bass_line(chords, total: float, kind: str, scale, role: str, velocity: int, turn: int = 0) -> list:
    """La mazurka: la fondamentale sull'uno (e la quinta una battuta su due), una salita per gradi prima dell'accordo nuovo;
    la tarantella: fondamentale e quinta sulle due pulsazioni."""
    out, bars = [], int(round(total / BAR))
    for bar in range(bars):
        t0 = BAR * bar
        span, after = _span_at(chords, t0), _span_at(chords, min(total - 0.01, t0 + BAR))
        root = _at(span.root_pc, 31)
        fifth = _at((span.root_pc + 7) % 12 if (span.root_pc + 7) % 12 in _pcs(span) else span.root_pc, 31)
        if kind == "tarantella":
            late = _span_at(chords, t0 + 1.5)
            out += [(t0, 1.0, [root], velocity), (t0 + 1.5, 1.0, [fifth if late is span else _at(late.root_pc, 31)], velocity - 8)]
            if role in ("chorus", "end") and bar % 4 == 3:
                out.append((t0 + 2.5, 0.5, [min((p for p in range(root - 5, root + 8) if p % 12 in scale and p % 12 != after.root_pc),
                                                key=lambda p: abs(p - _at(after.root_pc, 31) + 2))], velocity - 12))
            continue
        same = bar % 2 and _span_at(chords, t0 - BAR).root_pc == span.root_pc
        out.append((t0, 1.0, [fifth if same else root], velocity))
        if turn >= 2 and bar % 4 == 1:                       # dalla terza volta la quinta anche sul tre
            out.append((t0 + 2, 1.0, [root if same else fifth], velocity - 12))
        if bar % 4 == 3 and after.root_pc != span.root_pc and bar < bars - 1:
            goal = _at(after.root_pc, 31)
            way = [p for p in range(goal - 6, goal) if p % 12 in scale and p >= 31][-2:]
            out += [(t0 + 1 + k, 1.0, [p], velocity - 10) for k, p in enumerate(way)] if len(way) == 2 else []
    return out


def strum(chords, total: float, kind: str, scale, seed, velocity: int, turn: int = 0) -> list:
    """La chitarra: a ogni ripresa la figura dopo."""
    figure = STRUMS[kind][(random.Random(f"{seed}/{kind}").randrange(len(STRUMS[kind])) + turn) % len(STRUMS[kind])]
    return [(BAR * bar + slot / 2.0, 0.5, _grip(_span_at(chords, BAR * bar + slot / 2.0), scale, 52), velocity - 6 + weight)
            for bar in range(int(round(total / BAR))) for slot, weight in figure]


def counter(chords, sung, total: float, scale, velocity: int, low: int = 55, high: int = 72) -> list:
    """Il controcanto: una nota guida per battuta sotto il tema, e due passi quando il tema tiene la nota."""
    out, prev = [], low + 9
    for bar in range(int(round(total / BAR))):
        t0 = BAR * bar
        span = _span_at(chords, t0)
        roof = min([p for s, d, p, _v in sung if s < t0 + BAR and s + d > t0] or [high + 3]) - 2
        prev = _settle(min(prev, roof), _pcs(span), scale, low, max(low + 5, min(high, roof)), True)
        if any(d >= 1.5 and s < t0 + 2 <= s + d + 1e-6 for s, d, _p, _v in sung):
            steps = [p for p in range(prev - 5, prev + 6) if p % 12 in scale or p == prev]
            i = steps.index(prev)
            way = 1 if bar % 2 else -1
            out += [(t0, 1.0, [prev], velocity), (t0 + 1, 1.0, [steps[i + way]], velocity - 4),
                    (t0 + 2, 1.0, [_settle(steps[i + 2 * way] if 0 <= i + 2 * way < len(steps) else prev, _pcs(span), scale, low, high, True)], velocity - 4)]
        else:
            out.append((t0, 3.0, [prev], velocity - 4))
    return out


def drums(bars: int, kind: str, role: str, seed: int, down: int, turn: int, crash: bool, fill: bool, ring: bool) -> dict:
    """La mazurka: cassa sull'uno, il colpo sul due, il tre leggero; la tarantella: il tamburello su ogni croma, che rulla in fondo alle frasi."""
    rng, song = random.Random(f"{seed}/{role}/{bars}/{turn}/{kind}"), random.Random(f"{seed}/{kind}/batteria")
    cells: Dict[int, Tuple[int, str, int]] = {}
    loud, extra = role in ("chorus", "end", "loop", "fade"), song.choice((6, 10, None))

    def put(at: int, names: List[str], velocity: int):
        cells[at] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", max(24, min(122, velocity + rng.randint(-3, 3) - down)))

    for bar in range(bars):
        t0 = 12 * bar
        if ring and bar == bars - 1:
            (a, _d), (b, _e) = HITS[kind]
            put(t0 + int(4 * a), ["kick", "snare"], 108)
            put(t0 + int(4 * b), ["kick", "crash"], 112)
            break
        last = fill and bar == bars - 1
        if kind == "tarantella":
            shake = bar % 4 == 3
            for i in range(0, 12, 2):
                names, velocity = ["tambourine"], {0: 104, 6: 96}.get(i, 80 if i in (4, 10) else 66)
                if i in (0, 6) and role not in ("intro",) and not (role == "solo" and bar % 2):
                    names.append("kick")
                if loud and i in (4, 10) and (turn or bar % 2):
                    names.append("clap")
                if last and i >= 6:
                    names, velocity = ["tambourine", "snare"], 84 + 4 * i
                if bar == 0 and i == 0 and crash:
                    names.append("crash")
                put(t0 + i, names, velocity)
            if shake or role == "solo" and bar % 2:
                for i in (7, 9, 11):
                    put(t0 + i, ["tambourine"], 58 + 2 * i)
            continue
        put(t0, ["kick", "crash"] if bar == 0 and crash else ["kick", "hihat"], 98)
        put(t0 + 4, ["snare", "hihat"], 94 if loud else 84)
        put(t0 + 8, ["hihat"] if not loud else ["snare", "hihat"], 62)
        if extra and bar % 2:
            put(t0 + extra, ["snare"], 50)
        if loud and bar % 4 == 1:
            put(t0 + 3, ["snare"], 58)
        if last:
            for i, name in ((6, "snare"), (7, "snare"), (8, "snare"), (9, "snare"), (10, "tom1"), (11, "tom2")):
                put(t0 + i, [name], 76 + 4 * (i - 6))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    kind, scale = kind_of(c), _seven(scale_pcs, tonic)
    bars = int(round(total / BAR))
    sung = _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "end", "loop", "fade")
    down = {"light": 6, "normal": 3}.get(level, 0) + (0 if loud else 6)
    stop = total - BAR if ring else total
    out: Dict[str, str] = {}

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6]
            events += [(stop + t, d, final(_span_at(chords, stop + t)), 98 + 6 * i) for i, (t, d) in enumerate(HITS[kind])]
        events = events if part == "melody" else within(events, c["instruments"][part], sung)
        return _write(events, total, 16) if events else ""

    if free("melody") and ring and sung:
        home = _span_at(chords, stop)
        note = _settle(sung[-1][2], [tonic % 12] if tonic % 12 in _pcs(home) else _pcs(home), scale, 40, 110, True)
        out["melody"] = line("melody", [(t, d, [p], v) for t, d, p, v in sung], lambda span: [note])
    if free("bass"):
        events = bass_line(chords, total, kind, scale, role, 100 - down, turn)
        if role == "solo" or role == "intro" and kind == "tarantella":
            events = [e for e in events if e[0] >= total / 2 - 1e-6] if role == "intro" else []
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 31)])
    if free("comp"):
        out["comp"] = line("comp", _clear(strum(chords, total, kind, scale, c["seeds"]["comp"], 88 - down, turn), sung), lambda span: _grip(span, scale, 52))
    if free("comp2"):                                        # la fisarmonica della tarantella: il mantice nella seconda parte, la risposta nel giro di tamburello
        events = []
        if loud or role == "bridge":
            events = [(1.5 * k, 1.0 if loud else 1.5, _grip(_span_at(chords, 1.5 * k), scale, 57), 80 - down - (0 if k % 2 == 0 else 6)) for k in range(int(total / 1.5))]
        elif role == "solo":
            events = [(t + CELL, d, [p], 88) for t, d, p, _v in sung if t + CELL + d <= total + 1e-6]
        elif turn:
            events = counter(chords, sung, total, scale, 80 - down)
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _grip(span, scale, 57)) if events else ""
    if "harm" in c["instruments"] and role == "verse" and turn and sung:
        out["harm"] = line("harm", _clear(counter(chords, sung, total, scale, 82 - down, 60, 76), sung), lambda span: [_at(span.root_pc, 60)])
    if free("drums"):
        out["drums"] = _write_cells(drums(bars, kind, role, c["seeds"]["drums"], down // 2, turn, crash, fill_last and bars >= 8, ring), total / 4)
    return out
