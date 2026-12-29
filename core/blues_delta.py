"""Il blues acustico dei brani rapidi: un'armonica (o una chitarra col collo di bottiglia), una chitarra che tiene il tempo e risponde,
il piede sulle assi.

  - il canto: due battute dette, le stesse ripetute sul IV, poi la risposta (A A B). Ogni seme scrive le sue parole: un ritmo e un
    profilo che parte in alto e scende per la scala blues. La terza minore scivola sulla maggiore, la quinta bemolle sta in mezzo
    alle altre due; la sensibile non c'e' mai, nemmeno sul V;
  - la chitarra ha una mano sola per tutto il brano (il pollice che batte la corda, lo shuffle a due corde, il pollice alternato, il
    riff sui bassi), con la settima sempre dentro l'accordo; nelle battute libere risponde con una frase sua sopra il pollice, e in
    fondo alla frase cammina verso l'accordo che viene;
  - la discesa di fine giro sulla tonica ferma, col V che riporta all'inizio; alla fine il mezzo tono sopra e la tonica;
  - in una strofa la band si ferma e batte solo il primo tempo, mentre la voce non lascia vuoti;
  - il piede cambia: solo il tacco, poi le mani, poi i colpi in mezzo, e un gesto in fondo a ogni frase.

Le note del canto sono in semitoni sopra la tonica, quelle della chitarra sopra la fondamentale dell'accordo. Il blues acustico di
prima, piu' cantabile, e' il folk rurale (core.blues_acustico).
"""

import random
from typing import Dict, List, Optional, Sequence, Tuple

from .blues import SOLO_DOWN, SOLO_LOW, SOLO_MID, SOLO_RUN, SOLO_TOP
from .insieme import free_part, slowing, turned, two_voices
from .rock import _span_at
from .soul import _clear

CELL = 8.0
LADDER = (-5, -2, 0, 3, 5, 7, 10, 12, 15)
# il ritmo delle parole, due battute: si entra dopo il primo tempo e si chiude su una nota tenuta
WORDS = (
    ((.5, .5), (1, .5), (1.5, 1), (2.5, .5), (3, .5), (3.5, 1), (4.5, .5), (5, 2.5)),
    ((0, 1), (1, .5), (1.5, 1.5), (3, .5), (3.5, .5), (4, .5), (4.5, 2.5)),
    ((1, .5), (1.5, .5), (2, .5), (2.5, 1), (3.5, .5), (4, 1), (5, .5), (5.5, 2.5)),
    ((.5, .5), (1, .5), (1.5, .5), (2, .5), (2.5, 1.5), (4, .5), (4.5, .5), (5, 2.5)),
    ((0, 1.5), (1.5, .5), (2, 1), (3, .5), (3.5, 1.5), (5, .5), (5.5, 2)),
    ((1.5, .5), (2, .5), (2.5, .5), (3, 1), (4, .5), (4.5, .5), (5, .5), (5.5, 2.5)),
    ((0, .5), (.5, .5), (1, 1.5), (2.5, .5), (3, .5), (3.5, .5), (4, 1), (5, 2.5)),
    ((.5, 1), (1.5, .5), (2, .5), (2.5, .5), (3, .5), (3.5, .5), (4, 1.5), (5.5, 2)),
)
ECHOES = (((-1, .5, -5), (-.5, .5, -2)), ((-1.5, .5, 3), (-1, .5, 0), (-.5, .5, -2)), ((-2.5, .5, 5), (-2, .5, 3), (-1.5, 1, 0)), ((-2, .5, 7), (-1.5, .5, 5), (-1, 1, 3)),
          ((-1, .5, 3), (-.5, .5, 5)), ((-1.5, .5, 5), (-1, .5, 6), (-.5, .5, 7)), ((-2, .5, 3), (-1.5, .5, 5), (-1, 1, 7)), ((-2, .5, 7), (-1.5, .5, 7), (-1, .5, 10)))
# le frasi della chitarra, due battute sopra il pollice
LICKS = (
    ((0, .5, 12), (.5, .5, 10), (1, .5, 7), (1.5, .5, 6), (2, .5, 5), (2.5, .5, 3), (3, .5, 4), (3.5, 1.5, 0)),
    ((.5, .5, 0), (1, .5, 3), (1.5, .5, 4), (2, .5, 7), (2.5, 1, 10), (3.5, .5, 7), (4, .5, 5), (4.5, .5, 3), (5, 1.5, 0)),
    ((0, .5, 10), (.5, .5, 12), (1, .5, 10), (1.5, .5, 7), (2, .5, 10), (2.5, .5, 7), (3, .5, 6), (3.5, .5, 5), (4, .5, 3), (4.5, 1.5, 0)),
    ((0, .5, 7), (.5, .5, 7), (1, .5, 10), (1.5, 1, 12), (2.5, .5, 10), (3, .5, 7), (3.5, .5, 5), (4, .5, 3), (4.5, .5, 4), (5, 1.5, 0)),
    ((.5, .5, 5), (1, .5, 6), (1.5, .5, 7), (2, 1, 10), (3, .5, 7), (3.5, .5, 5), (4, .5, 3), (4.5, 1.5, 0)),
    ((0, .5, 3), (.5, 1, 4), (1.5, .5, 0), (2, .5, 3), (2.5, 1, 4), (3.5, .5, 7), (4, .5, 5), (4.5, .5, 3), (5, 1.5, 0)),
)
# sopra il pollice fermo: (inizio, durata, semitoni sopra la fondamentale all'ottava, o "c" per l'accordo)
TOPS = (
    ((.5, .5, 3), (1, .5, 4), (1.5, .5, "c"), (2.5, .5, 7), (3, .5, 10), (3.5, .5, 7)),
    ((1, .5, "c"), (1.5, .5, 7), (2, .5, 10), (3, .5, "c"), (3.5, .5, 3)),
    ((.5, .5, 10), (1, 1, "c"), (2.5, .5, 5), (3, .5, 3), (3.5, .5, 0)),
    ((1.5, .5, "c"), (2, .5, 7), (2.5, .5, 5), (3, .5, 3), (3.5, .5, 4)),
)
# il riff sui bassi, con l'accordo che risponde sopra
BASSES = (
    (((0, 1, 0), (1, .5, 0), (1.5, .5, 3), (2, 1, 5), (3, .5, 3), (3.5, .5, 0)), ((2.5, 1, "c"),)),
    (((0, .5, 0), (.5, .5, 0), (1, .5, 3), (1.5, .5, 5), (2, 1.5, 7), (3.5, .5, 5)), ((2, .5, "c"), (3, .5, "c"))),
    (((0, 1, 0), (1.5, .5, 7), (2, .5, 10), (2.5, .5, 7), (3, .5, 5), (3.5, .5, 3)), ((1, .5, "c"), (3, .5, "c"))),
    (((0, 1.5, 0), (1.5, .5, 3), (2, .5, 4), (2.5, .5, 0), (3, 1, 7)), ((1, .5, "c"), (3.5, .5, "c"))),
)
# le dita del pollice alternato: le corde dell'accordo, dal basso (settima, terza, quinta)
FINGERS = (((.5, .5, (1,)), (1.5, .5, (2,)), (2.5, .5, (0, 1)), (3.5, .5, (2,))), ((0, 1, (1, 2)), (1.5, .5, (0,)), (2, 1, (1,)), (3.5, .5, (0, 1))),
           ((.5, 1, (2,)), (1.5, 1, (1,)), (2.5, .5, (2,)), (3, .5, (0, 1))))
HANDS = ("pollice", "shuffle", "alternato", "riff")
STOMPS = ("tacco", "mani", "tavola", "quattro")


# ------------------------------------------------------------ il canto

def line(name: str, start: Sequence[int], end: Sequence[int], words=None) -> tuple:
    """Una riga di canto [(inizio, durata, semitoni)]: il ritmo, e fra tanti profili il piu' cantabile dei suoi."""
    rng = random.Random(name)
    rhythm = words or rng.choice(WORDS)
    best = None
    for _try in range(60):
        at, last = LADDER.index(rng.choice(start)), LADDER.index(rng.choice(end))
        rungs = [at]
        for k in range(len(rhythm) - 2):
            left = len(rhythm) - 1 - k
            pull = (last - rungs[-1]) / left
            step = rng.choice((-2, -1, -1, -1, 0, 0, 1, 1, 2)) + (1 if pull > 1.2 else -1 if pull < -1.2 else 0)
            rungs.append(max(0, min(len(LADDER) - 1, rungs[-1] + step)))
        rungs.append(last)
        steps = [b - a for a, b in zip(rungs, rungs[1:])]
        cost = sum(1.5 * max(0, abs(s) - 1) + 1.5 * (abs(LADDER[a] - LADDER[b]) > 4) for s, a, b in zip(steps, rungs, rungs[1:])) + 2.0 * max(0, sum(s == 0 for s in steps) - 2) + 3.0 * (abs(steps[-1]) > 1)
        cost += 2.0 * (max(rungs) - min(rungs) < 3) + 1.5 * (LADDER.index(3) not in rungs) + 1.5 * (LADDER.index(10) not in rungs) + 2.0 * (rungs[-2] == rungs[-1])
        cost += 1.5 * sum(a == c and b == d and a != b for a, b, c, d in zip(rungs, rungs[1:], rungs[2:], rungs[3:])) + rng.random() * 2.5
        if best is None or cost < best[0]:
            best = (cost, rungs)
    tune = [[s, d, LADDER[r]] for (s, d), r in zip(rhythm, best[1])]
    for k in range(1, len(tune) - 1):                        # la quinta bemolle, di passaggio fra la quarta e la quinta
        (_s, _d, before), (_s1, d, here), (_s2, _d2, after) = tune[k - 1], tune[k], tune[k + 1]
        if d <= .5 and {before, after} <= {3, 5, 7, 10} and (here in (5, 7) and before != after) and rng.random() < .8:
            tune[k][2] = 6
    return tuple(tuple(n) for n in tune)


def fit(g: int, d: float, on_bar: bool, span, tonic: int, major: bool) -> int:
    """Una nota del canto sull'accordo: le crome restano come sono, quelle che pesano vanno dove il blues si ferma."""
    root = (span.root_pc - tonic) % 12
    at_home, heavy = root == 0, d >= 1.0 - 1e-6 or on_bar
    if at_home and major and g % 12 == 3 and d >= 1.0 - 1e-6:
        return g + 1                                         # la terza che sale: il segno della nota tirata lo mette chi scrive
    if not at_home and g % 12 == 4:
        return g - 1
    if not heavy:                                            # la quinta bemolle solo di passaggio, mai sul primo tempo
        return g
    if root == 7:
        good = {5: 0, 7: 0, 2: .5, 10: 3.5}
    elif root == 5:
        good = {0: 0, 3: 0, 5: .5}
    elif at_home:
        good = {0: 0, 3: 2 if major else 0, 7: 0, 10: 0, **({4: .5} if major else {})}
    else:
        good = {(pc - tonic) % 12: 0 for pc in _pitches(span) if (pc - tonic) % 12 != 11}
    return min((m for m in range(g - 6, g + 7) if m % 12 in good), key=lambda m: (abs(m - g) + good[m % 12], m), default=g)


def _pitches(span) -> List[int]:
    from .newwave import _pcs
    return _pcs(span)


def _plan(cells: int, stop: bool) -> List[str]:
    """Che cosa si canta in ogni casella di due battute: "a" la riga, "e" la riga ripetuta, "b" la risposta, "" la chitarra."""
    whole = ["a", "x" if stop else "", "e", "", "b", ""]
    out: List[str] = []
    while cells - len(out) >= 6:
        out += whole
    return out + {0: [], 1: ["b"], 2: ["b", ""], 3: ["a", "", "b"], 4: ["a", "x" if stop else "e", "b", ""], 5: ["a", "", "e", "", "b"]}[cells - len(out)]


def delta_notes(name: str, harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la lunghezza
    della frase in beat. 'name': il tema del brano; 'seed' per otto da' il seme, il resto quante volte la sezione e' gia' passata."""
    turn = int(seed or 0) % 8
    name, rng = f"{name}/delta", random.Random(f"{name}/delta/{role}/{turn}")
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 60 + tonic
    while home + 12 > reach and home - 12 >= range_low:
        home -= 12
    while home - 2 < range_low:
        home += 12
    harmony = harmony_cls(chords, list(scale_pcs), max(range_low, home - 5), max(reach, home + 12))
    major = (tonic + 4) % 12 in {pc % 12 for pc in scale_pcs}
    cells, notes = max(1, int(round(total / CELL))), []

    def say(figure, t0: float, limit: float):
        for s, d, g in figure:
            t = t0 + s
            if not 0 <= t < limit - 1e-6:
                continue
            m = home + fit(g, d, t % 4 < 1e-6, harmony.chord_at(t), tonic % 12, major)
            if m > harmony.high:                             # troppo in alto: la tonica o la settima, non l'ottava sotto
                m = next((home + k for k in (12, 10, 7) if home + k <= harmony.high and fit(k, d, t % 4 < 1e-6, harmony.chord_at(t), tonic % 12, major) == k), harmony.high)
            while m < harmony.low:
                m += 12
            notes.append((t, min(d, limit - t), m, False))
    if role == "solo":
        if rng.random() < .45 and cells >= 4:                # un riff che torna uguale mentre sotto cambia l'accordo
            riff = rng.choice(SOLO_MID + SOLO_LOW[1:])
            plan = [riff, riff, rng.choice(SOLO_RUN), riff, rng.choice(SOLO_TOP)][-(cells - 1):] if cells - 1 < 5 else [riff, riff, rng.choice(SOLO_RUN), riff, rng.choice(SOLO_TOP)]
        else:
            plan = [rng.choice(SOLO_LOW), rng.choice(SOLO_MID), rng.choice(SOLO_RUN), rng.choice(SOLO_MID), rng.choice(SOLO_TOP)][-max(1, cells - 1):]
        plan = [plan[k % len(plan)] for k in range(cells - 1)] + [rng.choice(SOLO_DOWN)]
        for k, figure in enumerate(plan):
            say(figure, k * CELL, min(total, (k + 1) * CELL - (1.0 if k == cells - 1 else 0)))
        return notes, harmony, [0.0], CELL
    # le parole del brano: la riga e' una, le strofe dispari ne cambiano la testa; la risposta e' nuova ogni volta
    high = role in ("end", "chorus") and turn == 0 and cells >= 4
    first = line(f"{name}/a", (7, 10, 12), (0, 0, 7, 5))
    if turn % 2 or high:
        other = line(f"{name}/a/{turn}/{role if high else ''}", (12, 15) if high else (3, 5, 7), (first[-1][2],), [n[:2] for n in first])
        half = len(first) // 2 + 1
        head, tail = list(other[:half]), first[half:]
        s, d, g = head[-1]
        if g == 6 or abs(g - tail[0][2]) > 5:                # le due meta' si legano per gradi
            head[-1] = (s, d, min(LADDER, key=lambda m: (abs(m - g) + 1.5 * abs(m - tail[0][2]), m)))
        first = (*head, *tail)
    stop = role == "verse" and turn == 1 + random.Random(f"{name}/stop").randrange(2)
    lines = {"a": first, "e": first, "b": line(f"{name}/b/{turn}/{role}", (5, 7, 10), (0,)), "x": line(f"{name}/x", (10, 12), (7, 5))}
    plan = _plan(cells, stop)
    for k, what in enumerate(plan):
        t0 = k * CELL
        if what:                                             # la nota tenuta della riga si spegne nella battuta libera
            following = plan[k + 1] if k + 1 < cells else None
            limit = min(total, t0 + CELL) if following or following is None else min(total, t0 + CELL + 1.0)
            if notes:
                t_first = t0 + lines[what][0][0]
                notes = [(t, min(d, t_first - t), p, b) for t, d, p, b in notes if t < t_first - 1e-6]
            say(lines[what], t0, limit)
        elif k + 1 < cells and rng.random() < .75:           # l'armonica si risponde piano prima di ripartire
            goal = lines[plan[k + 1]][0][2]
            say(rng.choice([e for e in ECHOES if 0 < abs(e[-1][2] - goal) <= 5] or [ECHOES[-1]]), t0 + CELL, t0 + CELL)
    if role == "end" and cells >= 4 and not plan[-1]:        # l'ultima parola e' la tonica, sull'accordo che resta
        say(((-1.0, 1.0, 3), (0.0, 3.0, 0)), total - 3.0, total)
    return sorted(notes), harmony, [0.0], CELL


# ------------------------------------------------------------ la chitarra

def _low(root_pc: int) -> int:
    return next(m for m in range(40, 52) if m % 12 == root_pc % 12)


def grip(root: int, span) -> List[int]:
    """L'accordo della mano destra: la settima, la terza, la quinta. La settima c'e' sempre, se l'accordo ce l'ha."""
    third = span.third if span.third is not None else 4
    seventh = root + 10 if span.seventh is not None else root + 12
    return [seventh, root + 12 + third, root + 19]


def bar_of(hand: str, figures: dict, span, t: float, velocity: int, bar: int) -> Tuple[list, list]:
    """Una battuta della mano del brano: ([il pollice], [le dita])."""
    root = _low(span.root_pc)
    chord, minor = grip(root, span), span.third == 3
    tone = lambda g: 3 if g == 4 and minor else g
    top = lambda figure, soft: [(t + s, d, chord[:2] if g == "c" else [root + 12 + tone(g)], velocity - soft) for s, d, g in figure]
    if hand == "shuffle":
        walk = (7, 7, 9, 9, 10, 10, 9, 9) if bar % 2 else (7, 7, 9, 9, 7, 7, 9, 9)
        if minor:
            walk = (7, 7, 10, 10, 7, 7, 10, 7)
        low = [(t + k / 2, .5, [root, root + g], velocity - (4 if k % 2 == 0 else 18)) for k, g in enumerate(walk)]
        return low, [(t + s, .5, chord[1:], velocity - 16) for s in ((1.5, 3.5) if bar % 2 else (1.5,))]
    if hand == "riff":
        low, high = figures["bass"]
        return [(t + s, d, [root + tone(g)], velocity - (0 if s % 1 == 0 else 8)) for s, d, g in low], top(high, 12)
    if hand == "alternato":
        fifth = root + 7 if root < 45 else root - 5
        low = [(t + k, 1.0, [p], velocity - (0 if k % 2 == 0 else 7)) for k, p in enumerate((root, chord[0], fifth, chord[0]))]
        return low, [(t + s, d, [chord[i] for i in which], velocity - 12) for s, d, which in figures["fingers"][bar % 2]]
    low = [(t + k, .5, [root], velocity - (0, 9, 4, 9)[k]) for k in range(4)]            # il pollice smorza la corda
    return low, top(figures["top"][bar % 2], 8)


def descent(tonic: int, t: float, velocity: int) -> Tuple[list, list]:
    """La discesa a due corde dalla settima alla quinta, sopra la tonica che batte."""
    root = _low(tonic)
    low = [(t + k, 1.0, [root], velocity - 6) for k in range(4)]
    high = [(t, .5, [root + 12], velocity - 10)]
    for k, g in enumerate((10, 9, 8)):
        high += [(t + .5 + k, .5, [root + g + 12, root + g + 6], velocity), (t + 1 + k, .5, [root + 12], velocity - 12)]
    return low, high


def back(tonic: int, t: float, velocity: int, minor: bool) -> Tuple[list, list]:
    """L'ultima battuta del giro: la tonica, poi il V di settima che riporta all'inizio."""
    root, five = _low(tonic), _low(tonic + 7)
    low = [(t, 1.0, [root], velocity), (t + 1.5, .5, [five - 1 if five > 40 else five + 1], velocity - 8), (t + 2, 2.0, [five], velocity)]
    high = [(t, 1.0, [root + 7, root + 12], velocity - 8), (t + 2, .5, [five + 10, five + 16], velocity - 4), (t + 3, 1.0, [five + 10, five + 16], velocity - 10)]
    return low, high


def _toward(low: list, t: float, span, after, velocity: int) -> list:
    """Il basso che cammina verso l'accordo che viene, negli ultimi due tempi."""
    goal, root = _low(after.root_pc), _low(span.root_pc)
    if after.root_pc == span.root_pc:
        return low
    step = -1 if goal > root else 1
    return [e for e in low if e[0] < t + 2 - 1e-6] + [(t + 2, 1.0, [max(40, goal + 2 * step)], velocity - 4), (t + 3, 1.0, [max(40, goal + step)], velocity - 2)]


def guitar(c: dict, chords, sung, role: str, scale, tonic: int, total: float, down: int, turn: int, ring: bool, singing: bool) -> str:
    bars, seed = int(round(total / 4.0)), f"{c['seeds']['comp']}/delta"
    song = random.Random(f"{seed}/figure")                   # la mano e' del brano; le risposte cambiano a ogni giro
    hand = turned(seed, c["variants"][1], HANDS)
    figures = {"bass": song.choice(BASSES), "top": song.sample(TOPS, 2), "fingers": song.sample(FINGERS, 2)}
    rng = random.Random(f"{seed}/{role}/{turn}")
    licks = rng.sample(LICKS, 3)
    major = (tonic + 4) % 12 in {pc % 12 for pc in scale}
    home = next(m for m in range(52, 64) if m % 12 == tonic % 12)
    voiced = {int(n[0] // 4) for n in sung} | {int((n[0] + n[1] - .51) // 4) for n in sung if n[1] >= 1.5}
    whole = bars in (8, 12) or role == "intro" and bars == 4
    stop = role == "verse" and turn > 0 and bars >= 8 and all(b in voiced for b in (1, 2, 3)) and singing and bars == 12
    tempos = slowing(c, bars, ring)
    low: list = []
    high: list = []
    for bar in range(bars):
        t, span = 4.0 * bar, _span_at(chords, 4.0 * bar)
        late = _span_at(chords, t + 2.0)
        home_bar = span.root_pc == tonic % 12 and late is span
        if ring and bar == bars - 1:                         # il mezzo tono sopra, e la tonica che resta
            root = _low(tonic)
            low += [(t, .5, [root + 1], 90 - down), (t + 1, 3.0, [root], 96 - down)]
            high += [(t, .5, [root + 11, root + 17], 84 - down), (t + 1, 3.0, [root + 7, root + 10, root + 12 + (span.third or 4), root + 19], 88 - down)]
            continue
        if whole and bar == bars - 2 and home_bar:
            a, b = descent(tonic, t, 92 - down)
        elif whole and bar == bars - 1 and home_bar or role == "intro" and bar == bars - 1:
            a, b = back(tonic, t, 90 - down, not major)
        elif stop and bar < 4:                               # la band si ferma: un colpo, e la voce sola
            root = _low(span.root_pc)
            a, b = [(t, .5, [root], 104 - down)], [(t, .5, grip(root, span)[:2], 98 - down)]
            if bar == 3:
                a = _toward(a, t, span, _span_at(chords, t + 4.0), 92 - down)
        else:
            answers = singing and role != "solo" and bar % 2 == 0 and bar not in voiced and bar + 1 < bars - (2 if whole and bars == 12 else 0)
            calm = singing and role != "solo" and bar % 2 == 1 and bar - 1 not in voiced and low and high and bar > 1
            under = "pollice" if (answers or calm) and hand in ("shuffle", "riff") else hand
            a, b = bar_of(under, figures, span, t, 92 - down, bar)
            if late is not span:
                a2, b2 = bar_of(under, figures, late, t, 92 - down, bar)
                a, b = [e for e in a if e[0] < t + 2] + [e for e in a2 if e[0] >= t + 2], [e for e in b if e[0] < t + 2] + [e for e in b2 if e[0] >= t + 2]
            if answers or role == "intro" and bar == 0:
                for s, d, g in licks[bar // 4 % 3]:
                    spot = _span_at(chords, t + s)
                    note = home + fit(g, d, (t + s) % 4 < 1e-6, spot, tonic % 12, major)
                    high.append((t + s, d, [note], 100 - down - (6 if s % 1 else 0)))
                b = []
            elif calm or role == "intro" and bar == 1:
                b = [e for e in b if e[0] >= max([x[0] + x[1] for x in high] or [0]) - 1e-6 and e[0] >= t + 2.5]
            if bar % 4 == 3 and bar + 1 < bars and rng.random() < .8:
                a = _toward(a, t, span, _span_at(chords, t + 4.0), 92 - down)
        low += a
        high += b
    return two_voices(_clear(low, sung), _clear(high, sung), bars, tempos)


# ------------------------------------------------------------ il piede

def stomp(kind: str, bars: int, role: str, seed: str, layer: int, down: int, stop: bool, ring: bool) -> dict:
    """Il piede e le mani in sedicesimi. 'layer': 0 solo il tacco, 1 anche le mani, 2 anche i colpi in mezzo."""
    from .insieme import cell_text
    rng, cells = random.Random(seed), {}
    for bar in range(bars):
        at = 16 * bar
        if ring and bar == bars - 1:
            cells[at], cells[at + 4] = (2, "kick", 74 - down), (4, "[kick tambourine]", 80 - down)
            continue
        if stop and bar < 3:
            cells[at] = (2, "[kick clap]", 84 - down)
            continue
        hits: Dict[int, List[str]] = {}
        for k in (0, 2):
            hits.setdefault(4 * k, []).append("kick")
        if kind == "quattro":
            hits.setdefault(4, []).append("kick")
            hits.setdefault(12, []).append("kick")
        if layer:
            hand = {"tacco": "tambourine", "mani": "clap", "tavola": "rimshot", "quattro": "clap"}[kind]
            for k in (4, 12):
                hits.setdefault(k, []).append(hand)
        if kind == "tavola" and layer:
            for k in (2, 6, 10, 14) if layer > 1 else (6, 14):
                hits.setdefault(k, []).append("cabasa")
        if layer > 1 or bar % 4 == 1:                        # il tacco che anticipa
            spot = rng.choice((6, 10, 14))
            if rng.random() < .6:
                hits.setdefault(spot, []).append("kick")
        if bar % 4 == 3 and bar + 1 < bars:                  # il gesto in fondo alla frase
            for k in rng.choice(((14,), (10, 14), (13, 14), (8, 10, 14))):
                hits.setdefault(k, []).append("tambourine" if layer else "kick")
        for k, names in hits.items():
            force = 70 if k in (0, 8) else 64 if k in (4, 12) else 46
            cells[at + k] = (1 if k % 2 or k + 1 in hits else 2, cell_text(sorted(set(names))), max(20, force - down + rng.randint(-4, 4)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    bars = int(round(total / 4.0))
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 8, "normal": 3}.get(level, 0)
    out: Dict[str, str] = {}
    voiced = {int(n[0] // 4) for n in sung}
    stop = role == "verse" and turn > 0 and bars == 12 and {1, 2, 3} <= voiced
    if free_part(c, "comp"):
        out["comp"] = guitar(c, chords, sung, role, scale_pcs, tonic, total, down, turn, ring, bool(sung))
    if free_part(c, "comp2"):                                # chi si aggiunge tiene l'accordo in levare, piano
        events = [] if role == "intro" else [(4.0 * bar + s, .5, grip(_low(_span_at(chords, 4.0 * bar + s).root_pc) + 12, _span_at(chords, 4.0 * bar + s))[:2], 66 - down)
                                             for bar in range(bars - (1 if ring else 0)) for s in (1.0, 3.0)]
        out["comp2"] = _write(_clear(events, sung), total, 8) if events else ""
    if free_part(c, "drums"):
        layer = 0 if role == "intro" or role == "verse" and turn == 0 else 2 if role in ("solo", "end") else 1
        kind = turned(f"{c['seeds']['drums']}/delta", c["variants"][2], STOMPS)
        out["drums"] = "" if role == "intro" and turn == 0 else _write_cells(
            stomp(kind, bars, role, f"{c['seeds']['drums']}/delta/{role}/{turn}/{c.get('_lap', 0)}", layer, down, stop, ring), bars)
    return out
