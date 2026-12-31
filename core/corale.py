"""Il corale dei brani rapidi: quattro voci che camminano insieme, un accordo per ogni tempo.

- il soprano canta frasi di due battute, quasi sempre per gradi, che si fermano su una nota tenuta (il respiro);
- sotto, ogni tempo ha il suo accordo: il contralto, il tenore e il basso si scelgono insieme, frase per frase, con le regole della
  scuola (niente quinte ne' ottave parallele, le parti interne si muovono poco, il basso va contro il canto, la cadenza in fondo);
- al ritorno della frase l'armonia cambia e le voci si riempiono di crome di passaggio; l'ultima volta il pedale raddoppia sotto.

Prima le voci interne ribattevano la stessa terza per quattro tempi e le due meta' tornavano identiche.
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, led
from .marcia import flow
from .newwave import _pcs, _settle
from .rock import _span_at
from .soul import _seven

BAR, CELL = 4.0, 8.0


def _phrase(*degrees):
    """Sei semiminime e la nota del respiro."""
    return tuple((float(k), 1.0 if k < 6 else 2.0, degree) for k, degree in enumerate(degrees))


TUNES = {
    "verse": (
        (_phrase(4, 4, 5, 6, 5, 4, 4), _phrase(4, 5, 4, 3, 2, 3, 1), _phrase(2, 3, 4, 5, 6, 5, 4), _phrase(5, 4, 3, 2, 2, 1, 0)),
        (_phrase(7, 6, 5, 4, 5, 6, 7), _phrase(7, 6, 5, 4, 3, 3, 4), _phrase(4, 5, 6, 7, 6, 5, 4), _phrase(5, 4, 3, 2, 3, 1, 0)),
        (_phrase(2, 3, 4, 4, 5, 5, 4), _phrase(4, 3, 2, 2, 3, 2, 1), _phrase(2, 3, 4, 4, 5, 6, 7), _phrase(6, 5, 4, 3, 2, 1, 0)),
    ),
    "chorus": (
        (_phrase(7, 8, 9, 9, 8, 7, 8), _phrase(8, 7, 6, 5, 6, 5, 4), _phrase(7, 8, 9, 10, 9, 8, 7), _phrase(8, 7, 6, 5, 5, 6, 7)),
        (_phrase(9, 9, 8, 7, 8, 9, 8), _phrase(7, 8, 7, 6, 5, 6, 4), _phrase(5, 6, 7, 8, 9, 8, 7), _phrase(9, 8, 7, 6, 7, 6, 7)),
        (_phrase(4, 5, 6, 7, 8, 8, 9), _phrase(9, 8, 7, 6, 5, 4, 5), _phrase(5, 6, 7, 8, 9, 10, 9), _phrase(8, 7, 8, 9, 8, 6, 7)),
    ),
}


def composed(rng: random.Random, upper: bool) -> tuple:
    """Quattro frasi scritte dal seme come quelle sopra: per gradi, con al piu' un salto o una nota ribattuta per frase, dal grado di
    partenza al suo respiro. La terza frase sale piu' di tutte, l'ultima scende a casa."""
    low, high = (4, 10) if upper else (0, 7)
    starts, rests = (rng.choice(((7, 8, 5, 8), (9, 7, 5, 9), (4, 9, 7, 8))), rng.choice(((8, 4, 9, 7), (9, 5, 7, 7), (8, 6, 8, 7)))) if upper else \
        (rng.choice(((4, 4, 2, 5), (0, 4, 4, 7), (2, 4, 5, 6), (7, 6, 4, 5))), rng.choice(((4, 1, 4, 0), (2, 4, 6, 0), (4, 2, 5, 0))))
    out = []
    for first, rest in zip(starts, rests):
        line, free = [first], 1
        for k in range(1, 7):
            left = 6 - k
            ways = [(line[-1] + s, w) for s, w in ((1, 5), (-1, 5), *(((0, 1), (2, 1), (-2, 1)) if free else ())) if low <= line[-1] + s <= high and abs(line[-1] + s - rest) <= left]
            ways = [(g, w * (0.3 if len(line) > 1 and g == line[-2] else 1)) for g, w in ways] or [(line[-1] + (rest > line[-1]) - (rest < line[-1]), 1)]
            line.append(rng.choices([g for g, _w in ways], [w for _g, w in ways])[0])
            free -= abs(line[-1] - line[-2]) != 1
        out.append(_phrase(*line[:-1], rest))
    return tuple(out)


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: il tema ripetuto, la seconda parte, il ritorno del tema a organo pieno."""
    a, b, end = (names["a"], "verse", 8), (names["b"], "chorus", 8), (names["a"], "end", 8)
    return list(min(([a, end], [a, b, end], [a, a, b, end], [a, a, b, b, end], [a, a, b, a, b, end], [a, a, b, b, a, b, end]),
                    key=lambda s: abs(8 * len(s) - target)))


def chorale_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                  comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] del soprano, l'armonia usata, gli inizi delle frasi e la lunghezza della frase in
    beat. 'seed': il seme del tema per otto, piu' la volta (dalla seconda il canto ha qualche croma di passaggio)."""
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role == "chorus" else "verse"
    song = random.Random(f"{theme}/corale/{part}")
    tune = song.choice(TUNES[part]) if song.random() < 0.25 else composed(song, part == "chorus")
    scale, reach = _seven(scale_pcs, tonic), min(range_high, comfort_high or range_high, 84)
    home = 60 + (tonic - 60) % 12
    while home + 17 > reach and home - 12 >= range_low:
        home -= 12
    harmony = harmony_cls(chords, scale, max(range_low, home - 3), reach)
    steps = sorted((pc - tonic) % 12 for pc in scale)
    notes, cells = [], max(1, int(round(total / CELL)))
    for k in range(cells):
        figure = tune[-1] if k == cells - 1 else tune[k % 4]
        for start, dur, degree in figure:
            t = k * CELL + start
            if t >= total - 1e-6:
                break
            pitch = home + 12 * (degree // 7) + steps[degree % 7]
            notes.append((t, min(dur, total - t), _settle(pitch, _pcs(harmony.chord_at(t)), scale, harmony.low, harmony.high, dur > 1.0 or t % BAR < 1e-6), False))
    notes = led(notes, harmony, scale, pull=0.8, flowing=True)              # posato sugli accordi il canto saltava e ribatteva: torna per gradi
    if turn or role == "end":
        notes = flow(notes, scale, harmony.high)
    return notes, harmony, [0.0], CELL


def _triads(scale, tonic: int, minor: bool) -> list:
    """Gli accordi della scala [(fondamentale, (note))]; in minore anche la dominante maggiore, e niente quinto grado minore."""
    out = []
    for k, pc in enumerate(scale):
        third, fifth = scale[(k + 2) % 7], scale[(k + 4) % 7]
        if minor and (pc - tonic) % 12 == 7:
            third = (pc + 4) % 12
        if (fifth - pc) % 12 == 7:                           # il diminuito resta fuori
            out.append((pc, (pc, third, fifth)))
    return out


def _states(top: int, options: list, given: tuple, strong: bool, taste: dict, lead: int, still: bool, floor: int) -> list:
    """Le disposizioni possibili [(costo, fondamentale, (basso, tenore, contralto, soprano))] degli accordi 'options' sotto 'top'."""
    states = []
    for root, tones in options:
        base = 0.0 if root == given[0] else (9.0 if strong else 1.0) + taste.get(root, 2.0)
        for alto in (p for p in range(top - 1, top - 13, -1) if p % 12 in tones):
            for tenor in (p for p in range(alto - 1, alto - 13, -1) if p % 12 in tones and floor <= p <= 69):
                for bass in (p for p in range(floor - 9, min(tenor, 60)) if p % 12 in (root, tones[1])):
                    pcs = [p % 12 for p in (top, alto, tenor, bass)]
                    cost = base + (0 if tones[1] in pcs else 20) + (0 if bass % 12 == root else 10 if still else 1.5)
                    cost += 4 * max(0, pcs.count(tones[1]) - 1) + (12 if pcs.count(lead) > 1 else 0) + (0 if root in pcs else 12) + 0.1 * abs(bass - 47)
                    states.append((cost, root, (bass, tenor, alto, top)))
    return states


def harmonize(tops: List[int], chords, scale, tonic: int, starts: List[float], rests: set, seed) -> List[tuple]:
    """Le voci [(basso, tenore, contralto)] sotto le note 'tops' del soprano (una per tempo), scelte tutte insieme: il cammino che costa
    meno. 'rests': gli indici delle note del respiro, dove l'accordo sta in fondamentale."""
    rng = random.Random(seed)
    minor = (tonic + 4) % 12 not in scale
    triads, lead = _triads(scale, tonic, minor), (tonic + 11) % 12
    taste = {root: rng.random() * 2.5 for root, _n in triads}
    best: List[tuple] = []                                   # [(costo, stato, cammino)]
    for k, (top, t) in enumerate(zip(tops, starts)):
        span = _span_at(chords, t)
        given = (span.root_pc % 12, tuple(pc % 12 for pc in _pcs(span)[:3]))
        strong = t % 2 < 1e-6 or k in rests
        options = [given] if top % 12 in given[1] else []
        options += [x for x in triads if top % 12 in x[1] and x[0] != given[0]]
        options = options or [given]
        states = _states(top, options, given, strong, taste, lead, k in rests or k == len(tops) - 1, 47)
        if not states:                                       # un canto basso: le voci scendono, o restano dove sono
            states = _states(top, options, given, strong, taste, lead, k in rests, 40)
        if not states:
            low = 36 + (given[0] - 36) % 12
            states = [(0.0, given[0], best[0][2][:3] + (top,) if best else (low, low + 7, low + 12, top))]
        fresh = []
        for cost, root, voices in states:
            if not best:
                fresh.append((cost, root, voices, None))
                continue
            choice = None
            for old in best:
                price = old[0]
                before = old[2]
                for n, (p, q) in enumerate(zip(before, voices)):
                    if n == 3:
                        continue
                    move = abs(p - q)
                    price += move * (0.25 if n == 0 else 0.6) + (6 if move > (7 if n == 0 else 5) and move != 12 else 0) + (3 if n == 0 and move == 0 else 0)
                if choice is not None and price >= choice[0]:
                    continue
                for i in range(4):
                    for j in range(i + 1, 4):
                        gap, was = (voices[j] - voices[i]) % 12, (before[j] - before[i]) % 12
                        if gap in (0, 7) and gap == was and voices[i] != before[i] and voices[j] != before[j]:
                            price += 25                      # le parallele
                if (voices[3] - before[3]) * (voices[0] - before[0]) < 0:
                    price -= 1.5                             # il moto contrario
                if old[1] == root:
                    price += 1.5
                if choice is None or price < choice[0]:
                    choice = (price, old)
            fresh.append((cost + choice[0], root, voices, choice[1]))
        best = sorted(fresh, key=lambda s: (s[0], s[2]))[:40]
    path, state = [], best[0]
    while state is not None:
        path.append(state[2][:3])
        state = state[3]
    return path[::-1]


def _passing(line: List[tuple], scale, every: int, others=None) -> List[tuple]:
    """Le crome di passaggio dove una voce [(inizio, durata, nota)] salta di terza: la nota in mezzo, in levare."""
    out, count = [], 0
    for k, (t, d, p) in enumerate(line):
        after = line[k + 1][2] if k + 1 < len(line) else p
        between = [m for m in range(min(p, after) + 1, max(p, after)) if m % 12 in scale]
        if d == 1.0 and abs(after - p) in (3, 4) and len(between) == 1:
            count += 1
            if count % every == 0 and not (others and others(t + 0.5, between[0])):
                out += [(t, 0.5, p), (t + 0.5, 0.5, between[0])]
                continue
        out.append((t, d, p))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le voci interne e il pedale di una sezione. 'ring': il brano finisce qui, sull'accordo maggiore tenuto."""
    from .bigband import _melody_notes, _write
    sung = _melody_notes(bodies.get("melody") or "") or []
    if not sung:
        return {}
    scale = _seven(scale_pcs, tonic)
    beats = [n for n in sung if n[0] % 1 < 1e-6]
    starts, tops = [n[0] for n in beats], [n[2] for n in beats]
    ends = starts[1:] + [total]
    rests = {k for k in range(len(beats)) if ends[k] - starts[k] >= 2.0 - 1e-6}
    rows = harmonize(tops, chords, scale, tonic, starts, rests, f"{c['seeds']['comp']}/corale/{'verse' if role == 'end' else role}/{turn}")
    voices = [[(t, e - t, row[n]) for t, e, row in zip(starts, ends, rows)] for n in range(3)]
    if ring and (tonic + 4) % 12 not in scale:               # in minore l'ultimo accordo e' maggiore
        voices = [[*v[:-1], (*v[-1][:2], v[-1][2] + 1 if v[-1][2] % 12 == (tonic + 3) % 12 else v[-1][2])] for v in voices]
    if turn or role == "end":
        def hurts(t, pitch):                                 # la croma a un semitono dal canto
            return any(a <= t < a + d - 1e-6 and abs(p - pitch) in (1, 2) for a, d, p, _v in sung)
        voices = [_passing(v, scale, every, hurts) for v, every in zip(voices, (1, 2, 2))]
    weight = {"verse": 70, "chorus": 76, "end": 82}.get(role, 72) + min(2, turn) * 2
    out: Dict[str, str] = {}
    if free_part(c, "bass") and bodies.get("bass"):
        full = role == "end"                                 # l'organo pieno: il pedale anche all'ottava sotto
        out["bass"] = _write([(t, d, [p, p - 12] if full and p - 12 >= 36 else [p], weight + 8) for t, d, p in voices[0]], total, 8)
    if free_part(c, "comp") and bodies.get("comp"):
        marks = sorted({t for v in voices[1:] for t, _d, _p in v})
        inner = []
        for a, b in zip(marks, marks[1:] + [total]):
            inner.append((a, b - a, [next(p for t, d, p in v if t <= a + 1e-6 < t + d) for v in voices[1:]], weight))
        out["comp"] = _write(inner, total, 8)
    return out
