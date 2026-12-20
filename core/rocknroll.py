"""Il rock'n'roll dei brani rapidi: la forma a giri di dodici battute, la melodia e lo stop-time.

I classici del genere sono blues di dodici battute (I per quattro battute, IV per due, I per due, V, IV, I) cantati veloci:

  - la melodia e' una frase corta di due battute, quasi parlata, che si ripete uguale sul I e si piega sul IV (la terza diventa
    minore, la settima del IV); nei buchi risponde la band; alla nona battuta la risposta, che scende col V e col IV fino alla
    tonica;
  - il ritornello grida: sta all'ottava alta, con le note ribattute;
  - l'assolo del sax e' a ottavi, con la terza minore che scivola sulla maggiore, la sesta e la settima;
  - lo stop-time: la band batte solo il primo tempo delle prime quattro battute, e la voce resta scoperta.

Le figure sono scritte in semitoni sopra la tonica (la risposta: sopra la fondamentale dell'accordo).
"""

import random
from fractions import Fraction
from typing import List, Optional, Tuple

CELL = 8.0                    # beat: le due battute della frase
CYCLE = 48.0                  # beat: il giro di dodici battute
ANSWER = 16.0                 # beat: la risposta, le ultime quattro battute

VERSE_CALLS = (
    ((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 0.5, 7), (1.5, 0.5, 9), (2.0, 0.5, 7), (2.5, 0.5, 4), (3.0, 0.5, 2), (3.5, 1.5, 0)),
    ((0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 0.5, 4), (2.0, 1.0, 7), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 1.0, 0)),
    ((0.0, 0.5, 4), (0.5, 0.5, 4), (1.0, 0.5, 4), (1.5, 1.0, 7), (2.5, 0.5, 4), (3.0, 0.5, 2), (3.5, 1.5, 0)),
    ((0.0, 1.0, 7), (1.0, 0.5, 9), (1.5, 1.0, 7), (2.5, 0.5, 4), (3.0, 0.5, 3), (3.5, 0.5, 2), (4.0, 1.0, 0)),
)
CHORUS_CALLS = (
    ((0.0, 1.0, 12), (1.0, 1.0, 12), (2.0, 0.5, 12), (2.5, 0.5, 10), (3.0, 0.5, 9), (3.5, 1.5, 7), (5.0, 0.5, 9), (5.5, 1.0, 7)),
    ((0.0, 0.5, 7), (0.5, 0.5, 9), (1.0, 0.5, 10), (1.5, 1.5, 12), (3.0, 0.5, 9), (3.5, 1.0, 7), (4.5, 0.5, 9), (5.0, 1.5, 7)),
    ((0.0, 0.5, 12), (0.5, 0.5, 12), (1.0, 0.5, 10), (1.5, 0.5, 12), (2.0, 1.0, 15), (3.0, 0.5, 12), (3.5, 0.5, 10), (4.0, 0.5, 9),
     (4.5, 0.5, 10), (5.0, 1.5, 7)),
)
SOLO_CELLS = (
    ((0.0, 0.5, 3), (0.5, 0.5, 4), (1.0, 0.5, 7), (1.5, 0.5, 9), (2.0, 0.5, 10), (2.5, 0.5, 9), (3.0, 0.5, 7), (3.5, 0.5, 4),
     (4.0, 0.5, 2), (4.5, 0.5, 0), (5.5, 0.5, 7), (6.0, 1.0, 9)),
    ((0.0, 0.5, 12), (0.5, 0.5, 10), (1.0, 0.5, 9), (1.5, 0.5, 10), (2.0, 0.5, 12), (2.5, 0.5, 9), (3.0, 0.5, 7), (3.5, 1.0, 9),
     (4.5, 0.5, 7), (5.0, 0.5, 4), (5.5, 0.5, 2), (6.0, 1.0, 0)),
    ((0.5, 0.5, 12), (1.0, 0.5, 10), (1.5, 0.5, 9), (2.0, 0.5, 7), (2.5, 0.5, 4), (3.0, 0.5, 3), (3.5, 0.5, 2), (4.0, 0.5, 0),
     (4.5, 0.5, 4), (5.0, 0.5, 7), (5.5, 1.5, 9)),
    ((0.0, 1.0, 7), (1.0, 0.5, 3), (1.5, 0.5, 4), (2.0, 1.0, 7), (3.0, 0.5, 3), (3.5, 0.5, 4), (4.0, 0.5, 7), (4.5, 0.5, 9),
     (5.0, 0.5, 10), (5.5, 1.5, 9)),
)
# la risposta: la stessa figura sul V e sul IV (semitoni sopra la fondamentale di ogni accordo), poi la discesa alla tonica
ANSWERS = (
    ((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 0.5, 9), (1.5, 1.0, 7), (2.5, 0.5, 4), (3.0, 0.5, 2), (3.5, 0.5, 0)),
    ((0.0, 1.0, 4), (1.0, 0.5, 4), (1.5, 1.0, 7), (2.5, 0.5, 4), (3.0, 0.5, 2), (3.5, 0.5, 0)),
    ((0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 0.5, 4), (2.0, 1.0, 7), (3.0, 0.5, 4), (3.5, 0.5, 2)),
)
LANDINGS = (
    ((0.0, 0.5, 7), (0.5, 0.5, 4), (1.0, 0.5, 3), (1.5, 0.5, 2), (2.0, 2.0, 0)),
    ((0.0, 0.5, 3), (0.5, 0.5, 4), (1.0, 0.5, 4), (1.5, 0.5, 2), (2.0, 2.0, 0)),
)

class _Singer:
    def __init__(self, harmony, tonic: int, minor: bool, lo: int, hi: int, sevenths: bool = True):
        self.sevenths = sevenths                           # il blues: ogni accordo maggiore ha la sesta e la settima
        self.harmony, self.tonic, self.minor, self.lo, self.hi = harmony, tonic, minor, lo, hi

    def tones(self, t: float) -> set:
        from .melody_generate import _chord_pcs
        span = self.harmony.chord_at(t)
        pcs = set(_chord_pcs(span))
        if span.third == 4 and self.sevenths:
            pcs.add((span.root_pc + 10) % 12)              # ogni accordo maggiore del blues e' una settima
            pcs.add((span.root_pc + 9) % 12)
        return pcs

    def fit(self, pitch: int, t: float, heavy: bool) -> int:
        """La nota sull'accordo: quelle che pesano (sul tempo o tenute) diventano la nota dell'accordo piu' vicina, verso il
        basso a parita' (la terza maggiore sul IV diventa la minore); le altre passano. Fuori dall'estensione: la piu' vicina."""
        pool = [m for m in range(self.lo, self.hi + 1) if m % 12 in self.tones(t)]
        if pool and (heavy and pitch % 12 not in self.tones(t) or not self.lo <= pitch <= self.hi):
            return min(pool, key=lambda m: (abs(m - pitch), m))
        return max(self.lo, min(self.hi, pitch))

    def write(self, figure, t0: float, base: int, limit: float) -> List[Tuple[float, float, int, bool]]:
        """La figura da 't0'. Una nota ribattuta resta la stessa: se un suo attacco pesa, gli altri sullo stesso accordo la seguono
        (altrimenti la terza che si piega sul IV faceva re diesis, mi, re diesis). Le note di passaggio sul tempo (il secondo
        grado, fra due gradi congiunti e non sul primo tempo) restano come sono."""
        plan = []
        for start, dur, k in figure:
            s = t0 + start
            if s >= limit - 1e-6:
                break
            if self.minor:
                k = ({2: 3, 4: 3, 9: 10} if self.sevenths else {4: 3, 9: 8, 11: 10}).get(k, k)      # il blues, o la scala minore
            plan.append((s, min(dur, limit - s), k, self.harmony.chord_at(s).root_pc))
        strong = set()
        for n, (s, dur, k, root) in enumerate(plan):
            around = [plan[m][2] for m in (n - 1, n + 1) if 0 <= m < len(plan)]
            passing = dur <= 0.5 and s % 4 > 1e-6 and len(around) == 2 and all(0 < abs(k - a) <= 2 for a in around)
            if not passing and (dur >= 1.0 or abs(s % 1) < 1e-6):
                strong.add((k, root))
        out = [(s, dur, self.fit(base + k, s, (k, root) in strong), False) for s, dur, k, root in plan]
        return out if self.sevenths else self._apart(plan, out, strong)

    def _apart(self, plan, out, strong):
        """Due note diverse della figura cadute sulla stessa altezza (il mi che scende al re sul V, accanto a un re): quella che non
        pesa si sposta di un grado della scala, dalla parte dove andava la figura."""
        scale = {pc % 12 for pc in self.harmony.scale_pcs}
        for n in range(1, len(out)):
            (_s, _d, k0, _r0), (_s1, _d1, k, root) = plan[n - 1], plan[n]
            if k == k0 or out[n][2] != out[n - 1][2]:
                continue
            m = n if (k, root) not in strong else n - 1 if (k0, _r0) not in strong else None
            if m is None:
                continue
            way = (1 if k > k0 else -1) * (1 if m == n else -1)
            moved = next((out[m][2] + way * j for j in (1, 2, 3) if (out[m][2] + way * j) % 12 in scale), None)
            if moved is not None and self.lo <= moved <= self.hi:
                out[m] = (out[m][0], out[m][1], moved, False)
        return out


def rocknroll_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                    comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end" (come il ritornello, la tonica finale tiene), "solo" o la strofa."""
    part = "chorus" if role in ("chorus", "end") else "solo" if role == "solo" else "verse"
    theme, turn = divmod(int(seed), 8)                     # 'seed': il seme del tema per otto, piu' la volta della sezione
    rng = random.Random(f"{theme}/rocknroll/{part}")
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 60 + tonic                                      # la tonica fra do4 e si4, o un'ottava sotto se la strofa non ci sta
    while home + 10 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, list(scale_pcs), max(range_low, home - 7), reach)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    singer = _Singer(harmony, tonic, minor, harmony.low, harmony.high)
    table = {"chorus": CHORUS_CALLS, "solo": SOLO_CELLS, "verse": VERSE_CALLS}[part]
    call = rng.choice(table)

    notes: List[Tuple[float, float, int, bool]] = []
    starts: List[float] = []
    t0 = 0.0
    while t0 < total - 1e-6:
        end = min(total, t0 + CYCLE)
        if total - end < CELL:                             # un resto di una battuta sta con il giro prima
            end = total
        starts.append(t0)
        answer_at = max(t0, end - ANSWER)
        t, k = t0, 0
        others = [c for c in table if c is not call]
        while t < answer_at - 1e-6:
            # la voce ripete la sua frase; l'assolo la dice due volte e poi va avanti
            figure = call if part != "solo" or k % 4 < 2 else others[(k + int(t0 // CYCLE)) % len(others)]
            if part == "verse" and turn % 2 and k % 4 == 3:   # la seconda strofa: l'ultima volta la voce cambia frase
                figure = others[turn // 2 % len(others)]
            notes += singer.write(figure, t, home, answer_at)
            t += CELL
            k += 1
        answer, landing = rng.choice(ANSWERS), rng.choice(LANDINGS)
        if turn:                                           # le riprese: un'altra risposta, un'altra discesa
            answer, landing = ANSWERS[(ANSWERS.index(answer) + turn) % len(ANSWERS)], LANDINGS[(LANDINGS.index(landing) + turn) % len(LANDINGS)]
        # il V e, un tono sotto, il IV: sotto la tonica nella strofa, sopra nel ritornello e nell'assolo
        floor = home - 7 if part == "verse" and home - 7 >= range_low else home
        bar = answer_at
        while bar < end - CELL - 1e-6:                     # una volta per battuta, sulla fondamentale di ogni accordo
            root = harmony.chord_at(bar).root_pc
            base = next(m for m in range(floor, floor + 12) if m % 12 == root)
            notes += singer.write(answer, bar, base, bar + bar_beats)
            bar += bar_beats
        land_at = max(t0, end - CELL)
        low = part == "verse" or home + 12 > reach
        made = singer.write(landing, land_at, home if low else home + 12 if rng.random() < 0.3 else home, end)
        notes += made
        if role == "end" and end >= total - 1e-6 and end - land_at > bar_beats + 1e-6:
            notes.append((land_at + bar_beats, end - land_at - bar_beats, home, False))       # sull'accordo finale
        t0 = end
    return notes, harmony, starts, CELL


def sections(target: int, names) -> List[Tuple[str, str, int]]:
    """I giri di dodici battute per circa 'target' battute, con un'introduzione e una chiusa di quattro. 'names': i nomi di intro,
    strofa, ritornello, assolo e finale."""
    intro, verse, chorus, solo, end = names
    v, c, s = (verse, "verse", 12), (chorus, "chorus", 12), (solo, "solo", 12)
    plans = {1: [c], 2: [v, c], 3: [v, v, c], 4: [v, c, s, c], 5: [v, c, v, s, c], 6: [v, c, v, c, s, c], 7: [v, c, v, c, s, c, c],
             8: [v, c, v, c, s, s, v, c]}
    n = max(1, int(round((target - 8) / 12.0)))
    middle = list(plans[min(n, 8)])
    while len(middle) < n:                                 # i brani lunghi: altre strofe, ritornelli e assoli prima dell'ultimo
        middle[-1:-1] = [c, s, v][: n - len(middle)]
    return [(intro, "intro", 4)] + middle + [(end, "end", 4)]


def stop_time(body: str, drums: bool = False, bars: int = 4, bar_beats: int = 4) -> str:
    """Le prime 'bars' battute col solo colpo sul primo tempo (la batteria: cassa e rullante, e il rientro alla fine della quarta).
    Se il testo non si legge, o la parte non suona sul primo tempo, resta com'e'."""
    from .arrange import _Item, _emit, _parse
    try:
        grid, unit, items = _parse(body)
    except Exception:
        return body
    stop = Fraction(bars * bar_beats)
    if not items or items[-1].end < stop or not any(i.start == stop for i in items):
        return body                                        # una nota a cavallo della quarta battuta: non si taglia
    out = []
    for k in range(bars):
        t = Fraction(k * bar_beats)
        hit = next((i for i in items if i.start <= t < i.end), None)
        short = t + (unit if drums else max(unit, Fraction(1, 2)))
        if drums:
            out.append(_Item(t, short, "[kick snare]", 112))
        elif hit is None or hit.rest:
            out.append(_Item(t, short, "r", None))
        else:
            out.append(_Item(t, short, hit.body, min(127, (hit.velocity or 90) + 8)))
        close = t + bar_beats
        if drums and k == bars - 1:                        # il rientro: il rullante sull'ultimo tempo
            out.append(_Item(short, close - 1, "r", None))
            half = close - Fraction(1, 2)
            out += [_Item(close - 1, half, "snare", 96), _Item(half, close, "snare", 106)]
        else:
            out.append(_Item(short, close, "r", None))
    try:
        return _emit(grid, unit, out + [i for i in items if i.start >= stop])
    except Exception:
        return body
