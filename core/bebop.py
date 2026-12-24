"""Le linee bebop del jazz: gli assoli, e il tema dei brani veloci (core.melody_jazz).

Una linea bebop e' fatta di formule imparate sugli accordi e legate fra loro. Qui le formule sono scritte per intervalli dalla
fondamentale, una per accordo, e la linea sceglie quelle che si legano meglio:

  - sui tempi stanno le note dell'accordo (o la nona e la sesta, che lo colorano), in levare le note di passaggio: e' quello che fa
    la scala bebop, con il semitono in piu' che rimette in pari gli ottavi;
  - la dominante che risolve porta anche le note alterate (la nona bemolle e aumentata, la tredicesima bemolle), che scendono di
    un semitono sull'accordo che arriva;
  - l'ultima nota di una formula sta a un passo dalla prima della formula dopo: la linea arriva sulla terza o sulla quinta
    dell'accordo nuovo, spesso circondata da sopra e da sotto;
  - le due semicrome e l'ottavo, con lo swing, suonano come una terzina.

Le frasi hanno lunghezze diverse, partono in punti diversi della battuta e fra l'una e l'altra si respira.
"""

import random
from typing import List, Optional, Tuple


def _run(*pitches, start: float = 0.0) -> tuple:
    """Gli ottavi di fila da 'start'."""
    return tuple((start + 0.5 * i, 0.5, p) for i, p in enumerate(pitches))


# la formula: (inizio, durata, semitoni sopra la fondamentale); riempie quattro beat, o due
MINOR = {4: (
    _run(3, 7, 10, 14, 12, 10, 9, 7),
    _run(12, 11, 10, 9, 7, 5, 3, 2),                       # la settima maggiore di passaggio
    _run(2, 3, 7, 10, 14, 12, 10, start=0.5),              # l'arpeggio dalla terza alla nona, dopo una pausa
    _run(3, 7, 10, 14, 12, 11, 10, 8),                     # l'ultima circonda da sotto la terza della dominante
    _run(10, 9, 7, 5, 3, 2, 0, -1),
    _run(0, 2, 3, 5, 7, 10, 9, 7),
    _run(7, 5, 3, 2, 0, 3, 7, 10),
    ((0.0, 0.25, 3), (0.25, 0.25, 5), (0.5, 0.5, 3), (1.0, 0.5, 0), (1.5, 0.5, 3), (2.0, 0.5, 7), (2.5, 0.5, 10), (3.0, 0.5, 14), (3.5, 0.5, 12)),
    ((0.0, 0.5, 14), (0.5, 0.5, 12), (1.0, 0.25, 3), (1.25, 0.25, 7), (1.5, 0.5, 10), (2.0, 0.5, 14), (2.5, 0.5, 12), (3.0, 0.5, 10), (3.5, 0.5, 8)),
    ((0.0, 1.0, 7), (1.0, 0.5, 3), (1.5, 1.0, 10), (2.5, 0.5, 9), (3.0, 0.5, 7), (3.5, 0.5, 5)),
), 2: (_run(3, 7, 10, 9), _run(10, 9, 7, 5), _run(7, 5, 3, 2), _run(12, 11, 10, 8), _run(3, 2, 0, -1), _run(0, 2, 3, 7),
       ((0.0, 0.25, 3), (0.25, 0.25, 7), (0.5, 0.5, 10), (1.0, 0.5, 14), (1.5, 0.5, 12)))}
HALF_DIMINISHED = {4: (
    _run(3, 6, 10, 12, 10, 8, 6, 5),
    _run(12, 11, 10, 8, 6, 5, 3, 1),
    _run(2, 3, 6, 10, 12, 10, 8, start=0.5),
    _run(10, 8, 6, 5, 3, 6, 10, 8),
    ((0.0, 0.5, 12), (0.5, 0.5, 10), (1.0, 0.25, 3), (1.25, 0.25, 6), (1.5, 0.5, 10), (2.0, 0.5, 12), (2.5, 0.5, 11), (3.0, 0.5, 10), (3.5, 0.5, 8)),
), 2: (_run(3, 6, 10, 8), _run(10, 8, 6, 5), _run(6, 5, 3, 1), _run(12, 11, 10, 8), _run(0, 3, 6, 5))}
DOMINANT = {4: (
    _run(12, 11, 10, 9, 7, 5, 4, 2),                       # la scala bebop della dominante
    _run(4, 7, 10, 14, 12, 10, 9, 7),
    _run(10, 9, 7, 5, 4, 7, 10, 9),
    _run(4, 5, 7, 9, 10, 9, 7, 5),
    _run(3, 4, 7, 10, 14, 12, 10, start=0.5),
    ((0.0, 0.25, 12), (0.25, 0.25, 14), (0.5, 0.5, 12), (1.0, 0.5, 10), (1.5, 0.5, 9), (2.0, 0.5, 7), (2.5, 0.5, 5), (3.0, 0.5, 4), (3.5, 0.5, 2)),
    ((0.0, 0.5, 10), (0.5, 1.0, 14), (1.5, 0.5, 12), (2.0, 0.5, 10), (2.5, 0.5, 9), (3.0, 0.5, 7), (3.5, 0.5, 5)),
), 2: (_run(10, 9, 7, 5), _run(4, 7, 10, 9), _run(7, 5, 4, 2), _run(12, 11, 10, 9), _run(4, 2, 0, -2),
       ((0.0, 0.25, 4), (0.25, 0.25, 7), (0.5, 0.5, 10), (1.0, 0.5, 14), (1.5, 0.5, 12)))}
# la dominante che risolve una quinta sotto
ALTERED = {4: (
    _run(4, 7, 10, 13, 12, 10, 8, 7),                      # l'arpeggio diminuito dalla terza
    _run(15, 13, 12, 10, 8, 7, 4, 8),
    _run(3, 4, 7, 10, 13, 12, 10, start=0.5),
    _run(12, 13, 10, 8, 7, 5, 4, 8),
    _run(10, 13, 12, 10, 8, 7, 4, 1),
    ((0.0, 0.5, 7), (0.5, 0.5, 3), (1.0, 0.25, 4), (1.25, 0.25, 7), (1.5, 0.5, 10), (2.0, 0.5, 13), (2.5, 0.5, 12), (3.0, 0.5, 10), (3.5, 0.5, 8)),
    ((0.0, 0.5, 10), (0.5, 0.5, 8), (1.0, 0.5, 7), (1.5, 1.0, 13), (2.5, 0.5, 12), (3.0, 0.5, 10), (3.5, 0.5, 8)),
), 2: (_run(4, 7, 10, 13), _run(13, 12, 10, 8), _run(15, 13, 12, 10), _run(10, 8, 7, 8), _run(7, 5, 4, 8), _run(4, 3, 1, -2),
       ((0.0, 0.25, 4), (0.25, 0.25, 7), (0.5, 0.5, 10), (1.0, 0.5, 13), (1.5, 0.5, 10)))}
MAJOR = {4: (
    _run(4, 7, 11, 14, 12, 11, 9, 7),
    _run(12, 11, 9, 8, 7, 5, 4, 2),                        # la scala bebop maggiore: la sesta bemolle di passaggio
    _run(3, 4, 7, 11, 9, 7, 5, start=0.5),
    _run(16, 14, 12, 11, 9, 8, 7, 5),
    _run(7, 9, 12, 14, 16, 14, 12, 9),
    ((0.0, 0.5, 9), (0.5, 0.5, 8), (1.0, 0.5, 7), (1.5, 0.5, 3), (2.0, 0.25, 4), (2.25, 0.25, 7), (2.5, 0.5, 11), (3.0, 0.5, 14), (3.5, 0.5, 12)),
    ((0.0, 0.25, 7), (0.25, 0.25, 9), (0.5, 0.5, 7), (1.0, 0.5, 4), (1.5, 0.5, 2), (2.0, 0.5, 0), (2.5, 0.5, 4), (3.0, 0.5, 7), (3.5, 0.5, 9)),
    ((0.0, 1.0, 4), (1.0, 0.5, 7), (1.5, 1.0, 9), (2.5, 0.5, 8), (3.0, 0.5, 7), (3.5, 0.5, 5)),
), 2: (_run(4, 7, 9, 7), _run(7, 8, 9, 11), _run(12, 11, 9, 7), _run(9, 8, 7, 5), _run(7, 5, 4, 2), _run(4, 2, 0, -1),
       ((0.0, 0.25, 4), (0.25, 0.25, 7), (0.5, 0.5, 11), (1.0, 0.5, 14), (1.5, 0.5, 12)))}
DIMINISHED = {4: (_run(3, 6, 9, 12, 9, 8, 6, 5), _run(12, 11, 9, 8, 6, 5, 3, 2), _run(0, 3, 6, 9, 12, 11, 9, 8)),
              2: (_run(3, 6, 9, 12), _run(9, 8, 6, 5), _run(12, 11, 9, 8), _run(6, 5, 3, 2))}
# senza settima ne' terza (sus, quinte vuote, aumentati): le note dell'accordo e la nona
PLAIN = {4: (_run(12, 7, 0, 2, 7, 5, 7, 12),), 2: (_run(0, 2, 7, 5), _run(7, 12, 7, 5), _run(12, 7, 0, 2))}

# le frasi di otto battute: (attacco, fine) in beat; fra l'una e l'altra si respira
PHRASES = (
    ((0.5, 8.5), (10.5, 20.0), (21.5, 30.0)),
    ((1.0, 12.0), (13.5, 18.5), (20.5, 30.5)),
    ((0.0, 5.5), (7.5, 18.0), (20.0, 23.5), (25.0, 30.5)),
    ((0.5, 14.5), (16.5, 22.0), (23.5, 30.0)),
    ((1.5, 6.5), (8.5, 22.5), (24.5, 30.5)),
)
LEAP = 4                      # semitoni: oltre, fra una formula e l'altra, e' un salto
QUIET = 0.4                   # quante frasi chiudono su un ottavo secco in levare


def kind_of(span, following) -> dict:
    """Le formule dell'accordo; 'following' e' l'accordo che arriva."""
    if span.third == 3 and not span.has_fifth:
        return HALF_DIMINISHED if span.seventh == 10 else DIMINISHED
    if span.third is None or not span.has_fifth:
        return PLAIN
    if span.third == 3:
        return MINOR
    if span.seventh == 10:
        return ALTERED if following is not None and (following.root_pc - span.root_pc) % 12 == 5 else DOMINANT
    return MAJOR


def _colours(span) -> set:
    """Le note su cui la frase puo' fermarsi, dalla fondamentale: l'accordo e la nona (la sesta sui maggiori)."""
    out = {0, 2} if span.has_fifth else {0}
    out |= {i for i in (span.third, span.seventh) if i is not None}
    out |= {7} if span.has_fifth else {6} if span.third == 3 else set()
    if span.third == 4 and span.has_fifth:
        out.add(9)
        if span.seventh == 11:
            out.discard(0)                                 # a un semitono dalla settima maggiore
    return out


def _fitted(cell, span, home) -> Optional[tuple]:
    """La formula nella scala del brano: la nona, la quarta e la sesta prendono l'alterazione della tonalita' (il III e il VI in
    maggiore, il IV lidio). None se cosi' due note di fila diventano uguali."""
    if span.third is None or not span.has_fifth:
        return cell
    inside = lambda i: (span.root_pc + i) % 12 in home
    swap = {}
    if span.seventh != 10 or span.third == 3:
        if not inside(2) and inside(1):
            swap[2] = 1
        if span.third == 3 and not inside(9) and inside(8):
            swap[9] = 8
        if span.third == 4 and not inside(5) and inside(6):
            swap[5] = 6
    if not swap:
        return cell
    out = tuple((s, d, p + swap.get(p % 12, p % 12) - p % 12) for s, d, p in cell)
    if any(a[2] == b[2] for a, b in zip(out, out[1:])):
        return None
    # una nota spostata sul tempo farebbe un semitono con l'accordo
    return None if any(abs(s % 1) < 1e-6 and p != q for (s, _d, p), (_s, _e, q) in zip(out, cell)) else out


def segments(harmony, start: float, end: float) -> List[Tuple[float, float]]:
    """I pezzi (inizio, lunghezza 4, 2 o 1) da 'start' a 'end', uno per formula: la battuta intera se l'accordo non cambia."""
    out, t = [], start - start % 1
    while t < end - 1e-6:
        size = next(n for n in (4, 2, 1) if n == 1 or t % n < 1e-6 and all(
            harmony.chord_at(t + k * 0.5) is harmony.chord_at(t) for k in range(2 * n)))
        out.append((t, float(size)))
        t += size
    return out


def line(harmony, home, start: float, end: float, center: float, lo: int, hi: int, rng: random.Random, prev: Optional[int] = None,
         land: Optional[int] = None, used: Optional[dict] = None) -> list:
    """La linea [(inizio, durata, MIDI, False)] da 'start' a 'end': una formula per accordo, scelte tutte insieme perche' si leghino
    a un passo l'una dall'altra e restino intorno a 'center'. 'prev': la nota che suona prima; 'land': la nota d'arrivo, che parte
    a 'end'; 'used': quante volte ogni formula e' gia' servita (si aggiorna): le altre vengono prima."""
    used = {} if used is None else used
    paths: list = [(0.0, prev, [], [])]
    for t, size in segments(harmony, start, end):
        span = harmony.chord_at(t)
        following = harmony.chord_at(t + size) if harmony.chord_at(t + size) is not span else None
        found = []
        for number, raw in enumerate(kind_of(span, following)[int(max(size, 2))]):
            fit = _fitted(raw, span, home)
            cell = [n for n in fit or () if n[0] < size and start - 1e-6 <= t + n[0] < end - 1e-6]
            if not cell:
                if fit and t + size > end - 1e-6:          # la formula parte dopo la fine della frase
                    found.append((3.0, [], None))
                continue
            name = (span.third, span.seventh, following is None, size, number)
            taste = 4.0 * rng.random() + 2.5 * used.get(name, 0)
            for octave in range(-2, 9):
                root = span.root_pc + 12 * octave
                made = [(t + s, d, root + p, False) for s, d, p in cell]
                if all(lo <= n[2] <= hi for n in made):
                    middle = sum(n[2] for n in made) / len(made)
                    found.append((taste + 0.22 * abs(middle - center), made, name))
        step = []
        for cost, made, name in found:
            if not made:
                best = min(paths, key=lambda w: w[0])
                step.append((best[0] + cost, best[1], best[2], best[3]))
                continue
            first = made[0][2]
            joined = lambda w: 0.0 if w[1] is None else 6.0 if w[1] == first else (
                0.4 * abs(w[1] - first) if abs(w[1] - first) <= LEAP else 2.0 + 0.8 * (abs(w[1] - first) - LEAP)) + (
                2.5 if name in w[3] else 0.0)
            best = min(paths, key=lambda w: w[0] + joined(w))
            step.append((best[0] + joined(best) + cost, made[-1][2], best[2] + made, best[3] + [name]))
        paths = step or paths
    if land is not None:
        paths = [(w[0] + (0 if w[1] is None else 8.0 if w[1] == land else 0.9 * abs(w[1] - land)), *w[1:]) for w in paths]
    _cost, _last, notes, names = min(paths, key=lambda w: w[0])
    for name in names:
        used[name] = used.get(name, 0) + 1
    return list(notes)


def close(harmony, notes: list, limit: float, rng: random.Random) -> list:
    """La chiusa di una frase: l'ultima nota e' dell'accordo o lo colora; e' un ottavo secco, o si tiene fino a 'limit'."""
    notes = list(notes)
    while len(notes) > 3 and (notes[-1][2] - harmony.chord_at(notes[-1][0]).root_pc) % 12 not in _colours(harmony.chord_at(notes[-1][0])):
        notes.pop()
    if notes and rng.random() >= QUIET:
        s, _d, p, mark = notes[-1]
        until, t = min(limit, s + 1.5), s + 0.5
        while t < until - 1e-6 and (p - harmony.chord_at(t).root_pc) % 12 in _colours(harmony.chord_at(t)):
            t += 0.5
        notes[-1] = (s, max(0.5, min(t, until) - s), p, mark)
    return notes


def chorus(harmony, home, t0: float, total: float, center: float, lo: int, hi: int, rng: random.Random, skip: float = 0.0,
           prev: Optional[int] = None, used: Optional[dict] = None) -> list:
    """Le otto battute di un assolo da 't0': le frasi di PHRASES, con l'arco che sale verso la terza. 'skip': i beat gia' scritti."""
    used = {} if used is None else used
    out: list = []
    plan = rng.choice([p for p in PHRASES if not skip or p[0][1] >= skip + 2.0])
    for k, (a, b) in enumerate(plan):
        a = max(a, skip)
        b = min(b, total - 1.0)
        if b - a < 1.5:
            continue
        limit = plan[k + 1][0] - 0.5 if k + 1 < len(plan) else total - 0.5
        height = center + (0, 2, 3, 0)[k] if k + 1 < len(plan) else center
        made = close(harmony, line(harmony, home, t0 + a, t0 + b, height, lo, hi, rng, prev if a == skip or not out else None, used=used),
                     t0 + min(limit, total), rng)
        out += made
        prev = made[-1][2] if made else prev
    return out
