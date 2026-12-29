"""Il blues dei brani rapidi: il dialogo fra la voce e la chitarra nel giro di dodici battute.

  - la voce canta la frase (due battute), la ripete sul IV e alla nona battuta risponde (A A B); fra una frase e l'altra ci sono
    due battute libere, e li' la chitarra (o il pianoforte) risponde con una frase sua; nell'ultimo giro anche l'organo;
  - sotto la voce la chitarra fa un riff basso e rado (fondamentale e quinta, la terza con la settima), non lo shuffle continuo
    del rock'n'roll, e resta sotto il registro di chi canta;
  - il turnaround: alla fine del giro la discesa cromatica dalla settima alla quinta, e il V che riporta all'inizio;
  - l'assolo parte basso con delle pause, corre, tocca il culmine alla nona battuta e scende; il secondo assolo parte piu' su;
  - la chiusa: la band si ferma sul primo tempo dell'undicesima battuta, la voce dice l'ultima frase da sola, poi tutti insieme
    l'accordo un semitono sopra e la tonica con la settima.

Le figure sono in semitoni sopra la tonica (quelle della chitarra sopra la fondamentale dell'accordo); le note che pesano vanno
sull'accordo, le crome di passaggio restano le note blu della scala.
"""

import random
from fractions import Fraction
from typing import Dict, List, Optional, Tuple

from .rocknroll import _Singer

CELL = 8.0                    # beat: due battute
CYCLE = 48.0                  # beat: il giro
BARS = 12

# la frase della strofa in minore: sale di slancio, scende per la scala blues e chiude su una nota tenuta
CALLS = (
    ((0.5, 0.5, 0), (1.0, 1.0, 7), (2.0, 0.5, 5), (2.5, 0.5, 3), (3.0, 0.5, 5), (3.5, 0.5, 3), (4.0, 0.5, 0), (4.5, 0.5, -2), (5.0, 2.5, 0)),
    ((0.0, 1.5, 7), (1.5, 0.5, 5), (2.0, 0.5, 3), (2.5, 1.0, 5), (3.5, 0.5, 3), (4.0, 3.0, 0)),
    ((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 0.5, 10), (1.5, 1.0, 7), (2.5, 0.5, 5), (3.0, 0.5, 3), (3.5, 1.0, 7), (4.5, 0.5, 3), (5.0, 2.5, 0)),
    ((1.0, 0.5, 3), (1.5, 1.5, 10), (3.0, 0.5, 7), (3.5, 0.5, 5), (4.0, 1.0, 7), (5.0, 0.5, 3), (5.5, 2.0, 0)),
)
# in maggiore: la terza minore che scivola sulla maggiore, la sesta, i salti di quinta e di sesta (misurati sui blues d'epoca:
# terza maggiore 15 % delle note, sesta 13 %, salti 16 %)
MAJOR_CALLS = (
    ((0.5, 0.5, 0), (1.0, 0.5, 4), (1.5, 1.5, 7), (3.0, 0.5, 9), (3.5, 0.5, 7), (4.0, 0.5, 4), (4.5, 0.5, 7), (5.0, 0.5, 4), (5.5, 2.0, 0)),
    ((0.0, 1.5, 9), (1.5, 0.5, 7), (2.0, 1.0, 0), (3.0, 0.5, 3), (3.5, 0.5, 4), (4.0, 1.0, 7), (5.0, 2.5, 0)),
    ((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 0.5, 7), (1.5, 1.0, 9), (2.5, 0.5, 7), (3.0, 0.5, 9), (3.5, 0.5, 4), (4.0, 0.5, 0), (4.5, 0.5, -3),
     (5.0, 2.5, 0)),
    ((1.0, 0.5, 0), (1.5, 1.0, 9), (2.5, 0.5, 7), (3.0, 0.5, 9), (3.5, 0.5, 7), (4.0, 1.0, 4), (5.0, 0.5, 3), (5.5, 2.0, 0)),
)
# l'ultimo giro: la voce grida, all'ottava alta
HIGH_CALLS = (
    ((0.0, 0.5, 12), (0.5, 0.5, 12), (1.0, 0.5, 10), (1.5, 1.5, 12), (3.0, 0.5, 10), (3.5, 0.5, 7), (4.0, 0.5, 6), (4.5, 0.5, 5), (5.0, 2.0, 7)),
    ((0.5, 0.5, 5), (1.0, 1.0, 12), (2.0, 0.5, 10), (2.5, 0.5, 7), (3.0, 0.5, 6), (3.5, 0.5, 5), (4.0, 0.5, 6), (4.5, 2.5, 7)),
    ((0.0, 1.0, 12), (1.0, 0.5, 10), (1.5, 1.0, 12), (2.5, 0.5, 10), (3.0, 0.5, 7), (3.5, 0.5, 5), (4.0, 3.0, 7)),
)
MAJOR_HIGH_CALLS = (
    ((0.0, 0.5, 12), (0.5, 0.5, 12), (1.0, 0.5, 9), (1.5, 1.5, 12), (3.0, 0.5, 9), (3.5, 0.5, 7), (4.0, 0.5, 4), (4.5, 0.5, 3), (5.0, 2.0, 4)),
    ((0.5, 0.5, 7), (1.0, 1.0, 12), (2.0, 0.5, 9), (2.5, 0.5, 7), (3.0, 0.5, 9), (3.5, 0.5, 7), (4.0, 1.0, 4), (5.0, 2.0, 9)),
    ((0.0, 1.0, 12), (1.0, 0.5, 10), (1.5, 1.0, 12), (2.5, 0.5, 9), (3.0, 0.5, 7), (3.5, 0.5, 9), (4.0, 0.5, 7), (4.5, 0.5, 3), (5.0, 2.5, 4)),
)
# la levata verso la ripetizione della frase, nell'ultimo quarto della risposta
PICKUPS = (((-1.0, 0.5, -5), (-0.5, 0.5, -2)), ((-0.5, 0.5, -5),), ((-1.0, 0.5, 0), (-0.5, 0.5, 3)))
MAJOR_PICKUPS = (((-1.0, 0.5, -5), (-0.5, 0.5, -3)), ((-0.5, 0.5, -5),), ((-1.0, 0.5, 0), (-0.5, 0.5, 4)))
# la risposta del V e del IV (o del VI e del V): sopra la fondamentale dell'accordo, col giro sulla settima sotto
ANSWERS = (
    ((0.0, 0.5, 0), (0.5, 0.5, 0), (1.0, 0.5, -2), (1.5, 1.0, 0), (2.5, 0.5, -2), (3.0, 0.5, 0)),
    ((0.0, 0.5, 4), (0.5, 0.5, 0), (1.0, 0.5, -2), (1.5, 1.5, 0), (3.0, 0.5, -2)),
    ((0.5, 0.5, 0), (1.0, 0.5, -2), (1.5, 0.5, 0), (2.0, 1.0, 4), (3.0, 0.5, 0), (3.5, 0.5, -2)),
)
# in maggiore il giro passa dalla sesta: sul V e' la terza maggiore della tonalita'
MAJOR_ANSWERS = tuple(tuple((s, d, -3 if k == -2 else k) for s, d, k in figure) for figure in ANSWERS) + ANSWERS[:1]
LANDINGS = (
    ((0.0, 0.5, 5), (0.5, 0.5, 3), (1.0, 0.5, 0), (1.5, 0.5, -2), (2.0, 1.5, 0)),
    ((0.0, 0.5, 7), (0.5, 0.5, 5), (1.0, 0.5, 3), (1.5, 1.5, 0)),
)
MAJOR_LANDINGS = (
    ((0.0, 0.5, 7), (0.5, 0.5, 4), (1.0, 0.5, 3), (1.5, 0.5, 0), (2.0, 0.5, -3), (2.5, 2.0, 0)),
    ((0.0, 0.5, 4), (0.5, 0.5, 7), (1.0, 0.5, 9), (1.5, 1.0, 7), (2.5, 0.5, 3), (3.0, 2.0, 0)),
)
# l'ultima frase, da sola nello stop, e la tonica che tiene
LAST_WORDS = (
    ((0.5, 0.5, 7), (1.0, 0.5, 5), (1.5, 0.5, 3), (2.0, 0.5, 5), (2.5, 0.5, 3), (4.0, 4.0, 0)),
    ((0.5, 0.5, 10), (1.0, 0.5, 7), (1.5, 0.5, 5), (2.0, 0.5, 3), (2.5, 0.5, 5), (4.0, 4.0, 0)),
)
SOLO_LOW = (
    ((0.5, 0.5, -2), (1.0, 0.5, 0), (1.5, 1.0, 3), (2.5, 0.5, 5), (3.0, 1.5, 3), (5.5, 0.5, -2), (6.0, 1.0, 0)),
    ((0.0, 1.0, 5), (1.0, 0.5, 3), (1.5, 1.5, 0), (3.5, 0.5, -2), (4.0, 0.5, 0), (4.5, 0.5, -2), (5.0, 1.5, 0)),
)
SOLO_MID = (
    ((0.0, 0.5, 5), (0.5, 0.5, 6), (1.0, 0.5, 7), (1.5, 1.5, 10), (3.5, 0.5, 7), (4.0, 0.5, 6), (4.5, 0.5, 5), (5.0, 0.5, 6),
     (5.5, 1.5, 7)),
    ((0.5, 0.5, 5), (1.0, 0.5, 7), (1.5, 0.5, 5), (2.0, 0.5, 7), (2.5, 1.5, 10), (4.5, 0.5, 7), (5.0, 0.5, 5), (5.5, 1.5, 7)),
)
SOLO_RUN = (
    ((0.0, 0.5, 3), (0.5, 0.5, 5), (1.0, 0.5, 6), (1.5, 0.5, 7), (2.0, 0.5, 6), (2.5, 0.5, 7), (3.0, 0.5, 10), (3.5, 0.5, 12),
     (4.0, 0.5, 10), (4.5, 0.5, 7), (5.0, 0.5, 10), (5.5, 1.5, 12)),
    ((0.0, 0.5, 7), (0.5, 0.5, 5), (1.0, 0.5, 3), (1.5, 0.5, 5), (2.0, 0.5, 6), (2.5, 0.5, 7), (3.0, 0.5, 7), (3.5, 0.5, 10),
     (4.0, 1.0, 12), (5.0, 0.5, 10), (5.5, 1.5, 12)),
)
SOLO_TOP = (
    ((0.0, 1.5, 15), (1.5, 0.5, 12), (2.0, 1.0, 15), (3.0, 0.5, 12), (3.5, 0.5, 10), (4.0, 0.5, 12), (4.5, 0.5, 10), (5.0, 0.5, 12),
     (5.5, 1.5, 10)),
    ((0.0, 0.5, 12), (0.5, 1.5, 15), (2.0, 0.5, 12), (2.5, 0.5, 15), (3.0, 0.5, 12), (3.5, 0.5, 10), (4.0, 1.5, 12), (5.5, 0.5, 10),
     (6.0, 1.0, 7)),
)
SOLO_DOWN = (
    ((0.0, 0.5, 12), (0.5, 0.5, 10), (1.0, 0.5, 7), (1.5, 0.5, 6), (2.0, 0.5, 5), (2.5, 0.5, 3), (3.0, 0.5, 0), (3.5, 0.5, -2), (4.0, 2.0, 0)),
    ((0.0, 0.5, 10), (0.5, 0.5, 7), (1.0, 0.5, 5), (1.5, 1.0, 7), (2.5, 0.5, 5), (3.0, 0.5, 3), (3.5, 2.0, 0)),
)
# in maggiore l'assolo tocca anche la terza maggiore e la sesta
MAJOR_SOLO_LOW = SOLO_LOW[:1] + (
    ((0.0, 1.0, 7), (1.0, 0.5, 3), (1.5, 0.5, 4), (2.0, 1.0, 0), (3.5, 0.5, -3), (4.0, 0.5, 0), (4.5, 0.5, 3), (5.0, 0.5, 4), (5.5, 1.5, 0)),
)
MAJOR_SOLO_DOWN = SOLO_DOWN[:1] + (
    ((0.0, 0.5, 12), (0.5, 0.5, 9), (1.0, 0.5, 7), (1.5, 1.0, 9), (2.5, 0.5, 7), (3.0, 0.5, 3), (3.5, 0.5, 4), (4.0, 2.0, 0)),
)

# le risposte della chitarra, dalla terza battuta della frase
LICKS = (
    ((0.0, 0.5, 12), (0.5, 0.5, 10), (1.0, 0.5, 7), (1.5, 1.0, 10), (2.5, 0.5, 7), (3.0, 0.5, 5), (3.5, 0.5, 3), (4.0, 1.5, 0)),
    ((0.5, 0.5, 0), (1.0, 0.5, 3), (1.5, 0.5, 5), (2.0, 0.5, 7), (2.5, 1.0, 10), (3.5, 0.5, 7), (4.0, 0.5, 5), (4.5, 1.5, 7)),
    ((0.0, 0.5, 7), (0.5, 0.5, 10), (1.0, 1.0, 12), (2.0, 0.5, 10), (2.5, 0.5, 12), (3.0, 0.5, 10), (3.5, 0.5, 7), (4.0, 0.5, 5),
     (4.5, 1.5, 3)),
)
# i riff di una battuta: "p" fondamentale e quinta, "c" terza e settima, un numero la nota sola (sopra la fondamentale)
RIFFS = (
    ((0.0, 1.0, "p"), (1.5, 0.5, "c"), (3.5, 0.5, "c")),
    ((0.0, 0.5, 0), (1.0, 0.5, "c"), (3.0, 0.5, "c")),
    ((0.0, 1.0, "p"), (2.5, 0.5, 3), (3.0, 0.5, 5), (3.5, 0.5, 0)),
)
FULL_RIFFS = (
    ((0.0, 0.5, 0), (1.0, 0.5, 3), (1.5, 0.5, 5), (2.0, 1.0, "c"), (3.5, 0.5, "c")),
    ((0.0, 1.0, "p"), (1.5, 0.5, "c"), (2.5, 0.5, 3), (3.0, 0.5, 5), (3.5, 0.5, 0)),
)
ORGAN_ANSWER = ((0.5, 0.5), (1.0, 1.0), (2.5, 0.5), (3.0, 1.0), (4.5, 1.5))
GUITAR_LOW = 40                # la corda piu' bassa


class _Blues(_Singer):
    """Sull'accordo vanno le note tenute e quelle a inizio battuta; le crome restano come sono scritte (la terza minore e la
    quinta bemolle di passaggio sono il colore del genere)."""

    def write(self, figure, t0: float, base: int, limit: float) -> List[Tuple[float, float, int, bool]]:
        out = []
        for n, (start, dur, k) in enumerate(figure):
            s = t0 + start
            if s >= limit - 1e-6:
                break
            dur = min(dur, limit - s)
            if self.minor:
                down = n + 1 < len(figure) and figure[n + 1][2] < k
                k = {2: 0 if down else 3, 4: 3, 9: 10}.get(k, k)
            heavy = dur >= 1.0 or s % 4 < 1e-6
            out.append((s, dur, self.fit(base + k, s, heavy), False))
        return out


def blues_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "end" (l'ultimo giro, con lo stop), "chorus", "solo", "solo2" o la strofa."""
    part = "high" if role in ("chorus", "end") else "solo" if role.startswith("solo") else "verse"
    rng = random.Random(f"{seed}/blues/{role}")
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 60 + tonic
    while home + 12 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, list(scale_pcs), max(range_low, home - 7), reach)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    singer = _Blues(harmony, tonic, minor, harmony.low, harmony.high)
    notes: List[Tuple[float, float, int, bool]] = []
    starts: List[float] = []
    t0 = 0.0
    while t0 < total - 1e-6:
        end = min(total, t0 + CYCLE)
        starts.append(t0)
        cells = max(1, int(round((end - t0) / CELL)))
        if part == "solo":
            pick = lambda table: rng.choice(table)
            low, mid = pick(SOLO_LOW if minor else MAJOR_SOLO_LOW), pick(SOLO_MID)
            other = SOLO_MID[1 - SOLO_MID.index(mid)]
            plan = ([mid, pick(SOLO_RUN), other, pick(SOLO_RUN), pick(SOLO_TOP)] if role == "solo2"
                    else [low, low, mid, pick(SOLO_RUN), pick(SOLO_TOP)])
            plan = plan[-(cells - 1):] if cells - 1 < len(plan) else plan
            for k, figure in enumerate(plan[:cells - 1] + [pick(SOLO_DOWN if minor else MAJOR_SOLO_DOWN)]):
                notes += singer.write(figure, t0 + k * CELL, home, min(end, t0 + (k + 1) * CELL))
            t0 = end
            continue
        call = rng.choice((HIGH_CALLS if minor else MAJOR_HIGH_CALLS) if part == "high" else CALLS if minor else MAJOR_CALLS)
        pickups = PICKUPS if minor else MAJOR_PICKUPS
        pickup = rng.choice(pickups[:2] if part == "high" else pickups)
        answer_at = end - 2 * CELL if cells > 2 else end
        t = t0
        while t < answer_at - 1e-6:                        # la frase, poi due battute per chi risponde
            if t > t0:
                notes += singer.write(pickup, t, home + (12 if part == "high" else 0), t)
            notes += singer.write(call, t, home, answer_at)
            t += 2 * CELL
        if cells > 2:
            answer = rng.choice(ANSWERS if minor else MAJOR_ANSWERS)
            floor = home if part == "high" else max(range_low, home - 5)
            for bar in (answer_at, answer_at + bar_beats):
                root = harmony.chord_at(bar).root_pc
                base = next(m for m in range(floor, floor + 12) if m % 12 == root)
                if base + 4 > reach:
                    base -= 12
                notes += singer.write(answer, bar, base, bar + bar_beats)
            closing = role == "end" and end >= total - 1e-6
            notes += singer.write(rng.choice(LAST_WORDS if closing else LANDINGS if minor else MAJOR_LANDINGS), end - CELL, home, end)
        t0 = end
    return notes, harmony, starts, CELL


# lo stacco prima dell'assolo: la band batte il primo tempo e il solista, da solo, sale fino all'assolo
SOLO_PICKUPS = (
    ((1.0, 0.5, 0), (1.5, 0.5, 3), (2.0, 0.5, 5), (2.5, 0.5, 6), (3.0, 0.5, 7), (3.5, 0.5, 10)),
    ((1.5, 0.5, 7), (2.0, 0.5, 5), (2.5, 0.5, 3), (3.0, 0.5, 5), (3.5, 0.5, 7)),
    ((1.0, 1.0, 10), (2.0, 0.5, 7), (2.5, 0.5, 5), (3.0, 0.5, 6), (3.5, 0.5, 7)),
    ((1.0, 0.5, 7), (1.5, 0.5, 10), (2.0, 1.0, 12), (3.0, 0.5, 10), (3.5, 0.5, 7)),
)


def solo_pickup(tonic: int, bars: int, bar_beats: float, low: int, high: int, seed) -> str:
    """La frase che lancia l'assolo sull'ultima battuta dello stacco."""
    from .bigband import _write
    home = 60 + tonic % 12
    while home + 12 > high and home - 12 >= low:
        home -= 12
    while home - 2 < low:
        home += 12
    at = (bars - 1) * bar_beats
    figure = random.Random(f"{seed}/blues/stacco").choice(SOLO_PICKUPS)
    return _write([(at + s, d, [home + k], 100 if s % 1 == 0 else 92) for s, d, k in figure], bars * bar_beats, 8)


def on_the_one(body: str, chords, bars: int, last: int, low: int = 28) -> str:
    """Il basso con la fondamentale sul primo tempo delle battute che cominciavano in silenzio; dalla battuta 'last' resta com'e'."""
    from .bigband import _chord_at, _melody_notes, _on_grid, _write
    notes = _melody_notes(body)
    if not notes or not _on_grid(notes, 0.5):
        return body
    added = []
    for bar in range(last):
        t = 4.0 * bar
        if any(n[0] < t + 1e-6 < n[0] + n[1] for n in notes):
            continue
        after = min((n[0] for n in notes if n[0] > t), default=t + 4.0)
        near = min(notes, key=lambda n: abs(n[0] - t))
        root = min((m for m in range(low, 56) if m % 12 == _chord_at(chords, t).root_pc), key=lambda m: (abs(m - near[2]), m))
        added.append((t, min(1.0, after - t), [root], max(n[3] for n in notes)))
    return _write(sorted([(t, d, [p], v) for t, d, p, v in notes] + added, key=lambda n: n[0]), bars * 4.0, 8) if added else body


def _root(span, low: int) -> int:
    return next(m for m in range(low, low + 12) if m % 12 == span.root_pc)


def _voicing(root: int, span, what) -> List[int]:
    third = span.third or 4
    if what == "p":
        return [root, root + 7]
    if what == "c":
        return [root + third, root + 10]
    return [root + (4 if what == 3 and third == 4 else what)]


def _seventh(root: int, third: int) -> List[int]:
    return [root, root + 7, root + 10, root + 12 + third]


def _keep(body: str, out: list, spans) -> Optional[str]:
    """Il testo di 'body' con gli intervalli [(inizio, fine)] di 'spans' sostituiti dagli eventi di 'out' (beat, durata, note,
    velocity); None se non si legge o se una nota scavalca un bordo."""
    from .arrange import _Item, _emit, _parse
    from .rhythm_generate import _note_token
    try:
        grid, unit, items = _parse(body)
        total = items[-1].end
        kept = []
        for a, b in spans:
            a, b = Fraction(a), Fraction(b)
            for i in items:
                if i.start < a < i.end or i.start < b < i.end:
                    raise ValueError("nota a cavallo")
        inside = lambda t: any(a <= t < b for a, b in spans)
        kept = [i for i in items if not inside(i.start)]
        new = []
        for a, b in spans:
            cursor = Fraction(a)
            for s, d, notes, v in sorted(e for e in out if a <= e[0] < b):
                s = Fraction(s).limit_denominator(8)
                if s > cursor:
                    new.append(_Item(cursor, s, "r", None))
                stop = min(Fraction(b), s + Fraction(d).limit_denominator(8))
                names = [_note_token(p % 12, p // 12 - 1) for p in sorted(set(notes))]
                new.append(_Item(s, stop, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", v))
                cursor = stop
            if cursor < b:
                new.append(_Item(cursor, Fraction(b), "r", None))
        if any((i.start / unit).denominator != 1 for i in new):
            grid, unit = "8:", Fraction(1, 2)              # la parte a quarti passa agli ottavi
            if any((i.start / unit).denominator != 1 or (i.end / unit).denominator != 1 for i in kept):
                return None
        done = sorted(kept + new, key=lambda i: i.start)
        return _emit(grid, unit, done) if done[-1].end == total else None
    except Exception:
        return None


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, closing: bool, seed: int,
         bars: int = BARS) -> Dict[str, str]:
    """Le parti riscritte di una sezione: {"comp": ..., "comp2": ..., e nella chiusa "bass" e "drums"}. Le sezioni che non sono
    un giro di dodici battute (la coda, le forme a canzone) hanno il riff e la risposta, non il turnaround e lo stop."""
    whole = bars == BARS
    from .bigband import _chord_at, _melody_notes, _write
    from .melody_generate import _Harmony
    from .soul import _clear
    rng = random.Random(f"{seed}/blues/band")
    song = random.Random(f"{c['seeds']['comp']}/blues/riff")  # il riff e' del brano, non del giro
    riff, full = song.choice(RIFFS), song.choice(FULL_RIFFS)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    sung = _melody_notes(bodies.get("melody") or "") or []
    sings = role in ("verse", "chorus", "end", "loop") and bool(bodies.get("melody"))
    made: Dict[str, str] = {}
    last = chords[-1]
    home = next(m for m in range(52, 64) if m % 12 == tonic)
    harmony = _Harmony(chords, list(scale_pcs), home - 5, home + 15)
    singer = _Blues(harmony, tonic, minor, harmony.low, harmony.high)

    licks: List[Tuple[float, float, List[int], int]] = []
    spans: List[Tuple[int, int]] = []
    if sings:
        for n, (at, figure) in enumerate(zip((8, 24) if whole else (8,) if bars == 8 else (), rng.sample(LICKS, 2))):
            if n == 1 and role != "verse" and bodies.get("comp2"):
                continue                                   # la seconda risposta dell'ultimo giro e' dell'organo
            licks += [(s, d, [p], 96 if k % 2 else 90) for k, (s, d, p, _b) in enumerate(singer.write(figure, at, home, at + CELL))]
            spans.append((at, at + 8))
    low_home = _root(_chord_at(chords, 40.0), GUITAR_LOW)
    tail = []
    if not whole:
        if closing:                                        # l'ultima battuta: l'accordo, insieme al piatto
            tail = [(bars * 4.0 - 4.0, 4.0, _seventh(_root(last, GUITAR_LOW), last.third or 4), 104)]
            spans.append((bars * 4 - 4, bars * 4))
    elif closing:
        third = last.third or (3 if minor else 4)
        tail = [(40.0, 0.5, _voicing(low_home, last, "p"), 108), (43.5, 0.5, _seventh(low_home + 1, 4), 100),
                (44.0, 4.0, _seventh(low_home, third), 112)]
    else:                                                  # la discesa cromatica con la tonica ferma sopra, e il V
        top = low_home + 12
        tail = [(40.0, 1.0, _voicing(low_home, _chord_at(chords, 40.0), "p"), 90)]
        tail += [(41.0 + k, 0.5, [top - 2 - k], 92) for k in range(3)] + [(41.5 + k, 0.5, [top], 84) for k in range(3)]
        turn = _chord_at(chords, 44.0)
        base = _root(turn, GUITAR_LOW)
        tail += [(44.0, 1.0, _voicing(base, turn, "p"), 96), (45.5, 0.5, _voicing(base, turn, "c"), 88), (46.0, 1.0, _voicing(base, turn, "c"), 94)]
    if whole:
        spans.append((40, 48))

    if bodies.get("comp"):
        if not (c["parts"].get("comp") or {}).get("style"):     # la chitarra, o il pianoforte con la mano destra sopra il riff
            piano = "Guitar" not in str(c["instruments"].get("comp", ""))
            events = licks + tail
            figure = riff if role == "verse" else full
            for bar in range(bars):
                t = bar * 4.0
                if any(a <= t < b for a, b in spans):
                    continue
                span = _chord_at(chords, t)
                root = _root(span, GUITAR_LOW)
                for k, (start, dur, what) in enumerate(figure):
                    if bar % 2 and k == len(figure) - 1 and role == "verse":
                        continue                           # una battuta su due respira
                    notes = _voicing(root, span, what)
                    if piano and what == "c":
                        notes = [p + 12 if p < 52 else p for p in notes] + [root + 19]
                    events.append((t + start, dur, notes, 86 if start == 0 else 76 + rng.randrange(5)))
            made["comp"] = _write(_clear(events, sung), bars * 4.0, 8)
        else:
            text = _keep(bodies["comp"], licks + tail, spans) if spans else None
            if text:
                made["comp"] = text
    if bodies.get("comp2") and not (c["parts"].get("comp2") or {}).get("style"):
        shells = []                                        # l'organo (o il piano elettrico): terza e settima, senza urtare la voce
        for bar in range(bars):
            t = bar * 4.0
            for start, dur in ((0.0, 4.0),) if role == "verse" else ((0.0, 1.5), (1.5, 2.0)) if role != "solo" else ((0.5, 1.0), (2.5, 1.0)):
                span = _chord_at(chords, t + start)
                root = _root(span, 48)
                shells.append((t + start, dur, _voicing(root, span, "c"), 74 if start == 0 else 70))
        made["comp2"] = bodies["comp2"] = _write(_clear(shells, sung), bars * 4.0, 8)
    if bodies.get("comp2") and whole:
        organ, places = [], []
        if sings and role != "verse":
            for start, dur in ORGAN_ANSWER:
                span = _chord_at(chords, 24.0 + start)
                root = _root(span, 52)
                organ.append((24.0 + start, dur, _voicing(root, span, "c") + [root + 12], 88))
            places.append((24, 32))
        if closing:
            root = _root(last, 52)
            organ += [(40.0, 0.5, _seventh(root, third)[1:], 96), (43.5, 0.5, _seventh(root + 1, 4)[1:], 92), (44.0, 4.0, _seventh(root, third)[1:], 100)]
            places.append((40, 48))
        text = _keep(bodies["comp2"], organ, places) if places else None
        if text:
            made["comp2"] = text
    if closing and whole:
        low = _root(last, 28)
        text = _keep(bodies["bass"], [(40.0, 0.5, [low], 108), (43.5, 0.5, [low + 1], 100), (44.0, 4.0, [low], 110)], [(40, 48)]) if bodies.get("bass") else None
        if text:
            made["bass"] = text
        if bodies.get("drums"):
            text = _stop_drums(bodies["drums"])
            if text:
                made["drums"] = text
    return made


def _stop_drums(drums: str) -> Optional[str]:
    """Lo stop dell'undicesima battuta: il colpo, il silenzio, il rullante in levare e l'ultimo colpo col piatto."""
    from .arrange import _Item, _emit, _parse
    try:
        grid, unit, items = _parse(drums)
        stop, final, end = Fraction(40), Fraction(44), items[-1].end
        if not any(i.start == stop for i in items):
            return None
        pick_up = final - unit
        tail = [_Item(stop, stop + unit, "[kick snare]", 112), _Item(stop + unit, pick_up, "r", None), _Item(pick_up, final, "snare", 104),
                _Item(final, final + unit, "[crash kick]", 116), _Item(final + unit, end, "r", None)]
        return _emit(grid, unit, [i for i in items if i.start < stop] + tail)
    except Exception:
        return None
