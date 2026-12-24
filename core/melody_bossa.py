"""La melodia della bossa nova (il carattere "bossa" di core.melody_generate.MELODY_CHARACTERS).

La melodia generica a frasi, sul passo della bossa, restava ferma: note lunghe sul battere, fondamentali e quinte, strofa e
ritornello quasi uguali. Il canto della bossa ha un suo modo di muoversi, e qui si scrive con quello:

  - cellule di due battute, sincopate: le note importanti partono in levare e scavalcano la stanghetta (l'ottavo anticipato,
    gia' sull'accordo che arriva);
  - le note tenute sono quelle che colorano l'accordo: terza, settima, nona, sesta; la fondamentale arriva alla fine;
  - la sequenza: la cellula torna uguale nel ritmo, un gradino piu' in basso (a volte piu' in alto), sugli accordi nuovi;
  - la strofa parla: ambito stretto, note ribattute, pause; il ritornello canta: parte piu' in alto, apre con un salto e
    ridiscende per gradi.

La forma e' la frase di otto battute: la cellula, la cellula spostata, la salita (la testa della cellula due volte, dal punto
piu' alto) e la cadenza con il respiro. Nelle sezioni di quattro battute: la cellula e la cadenza.
"""

import random
from typing import List, Optional, Tuple

from .melody_polka import _Line

CELL = 8.0                    # beat: le due battute della cellula
PHRASE = 32.0                 # beat: la frase di otto battute
CENTER = 70                   # il centro della strofa (La#4), piu' in basso se lo strumento non arriva al culmine del ritornello
RUB = 2.1                     # semitoni: quanto lontano si cerca una nota che non strida con l'accordo
CHORUS_UP = 5                 # semitoni: di quanto il centro del ritornello sta sopra quello della strofa

# Le cellule: (inizio, durata, gradi della scala sopra o sotto la nota d'appoggio).
VERSE_CELLS = (
    # parla in levare sulla stessa nota, poi la nota di volta tenuta oltre la stanghetta
    ((0.5, 0.5, 0), (1.0, 0.5, 0), (1.5, 1.0, 1), (2.5, 0.5, 0), (3.0, 0.5, -1), (3.5, 2.0, 0), (6.0, 0.5, -1), (6.5, 1.0, 0)),
    # la nota lunga, la volta, e la discesa per gradi in sincope
    ((0.0, 1.0, 2), (1.0, 0.5, 1), (1.5, 1.5, 2), (3.0, 0.5, 1), (3.5, 1.5, 0), (5.0, 0.5, -1), (5.5, 1.5, 0)),
    # le note ribattute, la risposta un gradino sotto
    ((0.0, 0.5, 1), (0.5, 0.5, 1), (1.5, 0.5, 1), (2.0, 0.5, 2), (2.5, 1.0, 1), (3.5, 2.0, 0), (6.0, 0.5, 0), (6.5, 1.0, 1)),
    # l'onda che scende e risale
    ((0.0, 1.5, 2), (1.5, 0.5, 1), (2.0, 0.5, 0), (2.5, 1.0, 1), (3.5, 2.0, -1), (5.5, 0.5, 0), (6.0, 0.5, 1), (6.5, 1.0, 0)),
)
CHORUS_CELLS = (
    # l'arpeggio che sale alla nota tenuta in sincope, poi scende per gradi
    ((0.0, 0.5, -2), (0.5, 0.5, 0), (1.0, 0.5, 2), (1.5, 2.0, 4), (3.5, 1.0, 3), (4.5, 0.5, 2), (5.0, 0.5, 1), (5.5, 2.0, 2)),
    # il salto di sesta e la discesa
    ((0.0, 1.5, -1), (1.5, 2.0, 4), (3.5, 1.0, 3), (4.5, 1.0, 2), (5.5, 2.0, 1)),
    # in alto da subito, con la nota ribattuta
    ((0.5, 0.5, 3), (1.0, 0.5, 3), (1.5, 1.0, 4), (2.5, 1.0, 3), (3.5, 1.5, 1), (5.0, 0.5, 0), (5.5, 2.0, 1)),
    # le due note lunghe anticipate
    ((0.0, 1.0, 1), (1.0, 0.5, 2), (1.5, 2.0, 4), (3.5, 2.0, 2), (5.5, 0.5, 1), (6.0, 0.5, 2), (6.5, 1.0, 0)),
)
# la cadenza: due battute, l'ultima nota (il grado None) e' quella d'arrivo, anticipata di un ottavo
_VERSE_CADENCES = (
    ((0.0, 1.0, 2), (1.0, 0.5, 1), (1.5, 1.0, 0), (2.5, 0.5, 1), (3.0, 0.5, 0), (3.5, 3.0, None)),
    ((0.5, 0.5, 2), (1.0, 0.5, 1), (1.5, 1.5, 2), (3.0, 0.5, 1), (3.5, 3.0, None)),
)
# nel ritornello la cadenza scende da dove arriva la salita
_CHORUS_CADENCES = (
    ((0.0, 1.0, 5), (1.0, 0.5, 4), (1.5, 1.0, 3), (2.5, 0.5, 2), (3.0, 0.5, 1), (3.5, 3.0, None)),
    ((0.5, 0.5, 5), (1.0, 0.5, 4), (1.5, 1.0, 3), (2.5, 0.5, 2), (3.0, 0.5, 1), (3.5, 3.0, None)),
)


class Cells:
    """Scrive le cellule di due battute sugli accordi (la bossa, e il jazz di core.melody_jazz)."""

    def __init__(self, line: _Line, tonic: int, scale_pcs, rootless: bool = False):
        self.line, self.tonic = line, tonic
        self.rootless = rootless                           # il jazz: sul primo tempo anche la nona e la sesta (vedi _downbeat)
        self.home = {pc % 12 for pc in scale_pcs}
        if (tonic + 3) % 12 in self.home and (tonic + 11) % 12 in self.home and (tonic + 10) % 12 not in self.home:
            # in minore la settima naturale: la sensibile la porta la dominante (vedi scale)
            self.home = self.home - {(tonic + 11) % 12} | {(tonic + 10) % 12}

    def _chord(self, span) -> List[Tuple[int, int]]:
        """Gli intervalli dell'accordo e da che parte sta, in semitoni, la nota della scala che sostituiscono."""
        out = [(0, 1)]
        if span.third is not None:
            out.append((span.third, -1 if span.third == 4 else 1))
        if span.has_fifth:
            out.append((7, 1))
        elif span.third == 3 and (span.root_pc + 6) % 12 in self.home:
            out.append((6, 1))                             # il semidiminuito: la quinta diminuita
        if span.seventh is not None:
            out.append((span.seventh, -1 if span.seventh == 11 else 1))
        return out

    def scale(self, t: float) -> List[int]:
        """La scala sull'accordo: quella del brano, con le note dell'accordo al posto di quelle che alterano."""
        span = self.line.harmony.chord_at(t)
        chord = self._chord(span)
        tones = {(span.root_pc + i) % 12 for i, _side in chord}
        pcs = set(self.home)
        for i, side in chord:
            pc = (span.root_pc + i) % 12
            if pc not in pcs and (pc + side) % 12 not in tones:
                pcs.discard((pc + side) % 12)
            pcs.add(pc)
        return [m for m in range(self.line.lo, self.line.hi + 1) if m % 12 in pcs]

    def colours(self, t: float) -> List[int]:
        """Le note che si possono tenere: quelle dell'accordo (la fondamentale no, se ce ne sono altre), la nona e la sesta
        (l'undicesima sui minori), se sono della scala e non stanno un semitono sopra una nota dell'accordo."""
        span = self.line.harmony.chord_at(t)
        tones = {(span.root_pc + i) % 12 for i, _side in self._chord(span)}
        scale = self.scale(t)
        pcs = {m % 12 for m in scale}
        held = {pc for pc in tones if pc != span.root_pc} or set(tones)
        if span.has_fifth:
            for i in (2, 9 if span.third == 4 else 5):
                pc = (span.root_pc + i) % 12
                if pc in pcs and (pc - 1) % 12 not in tones:
                    held.add(pc)
        return [m for m in scale if m % 12 in held] or scale

    def _downbeat(self, t: float, target: float) -> List[int]:
        """Il primo tempo del jazz: le note dell'accordo e i colori che non stridono, la settima solo se le altre sono piu' lontane.
        Negli standard la fondamentale e' un quarto dei primi tempi, le tensioni un quinto, la settima meno di un decimo."""
        span = self.line.harmony.chord_at(t)
        pool = sorted(set(self.line.chord_tones(t)) | set(self.colours(t)))
        clean = [m for m in pool if not self.rubs(m, t)]
        rest = [m for m in clean if span.seventh is None or (m - span.root_pc) % 12 != span.seventh]
        return rest if rest and min(abs(m - target) for m in rest) <= 1 else clean

    def rubs(self, pitch: int, *times: float) -> bool:
        """La nota sta a un semitono da una nota degli accordi che suonano in 'times' (anche la settima maggiore contro la
        fondamentale), o fa il tritono col basso."""
        for t in times:
            span = self.line.harmony.chord_at(t)
            bass = span.bass_pc if span.bass_pc is not None else span.root_pc
            tones = {(span.root_pc + i) % 12 for i, _side in self._chord(span)}
            if (pitch - 1) % 12 in tones or (pitch + 1) % 12 in tones or (pitch - bass) % 12 == 6:
                return True
        return False

    def near(self, pool: List[int], target: float, avoid: Optional[int] = None, heard: Tuple[float, ...] = ()) -> int:
        """La nota di 'pool' piu' vicina a 'target'; quelle che stridono con gli accordi dei momenti 'heard' solo se le altre
        sono lontane."""
        pool = [m for m in pool if m != avoid] or pool
        return min(pool, key=lambda m: (abs(m - target) + (RUB if heard and self.rubs(m, *heard) else 0), m))

    def write(self, cell, t0: float, anchor: float, limit: float, prev: Optional[int], land: Optional[int] = None,
              until: float = 1e9):
        """Le note della cellula da 't0' con la nota d'appoggio vicina ad 'anchor'. Le note lunghe e quelle anticipate sono
        note di colore dell'accordo su cui cadono, le altre gradi della scala; il profilo non si appiattisce: una nota che nella
        cellula si muove non ribatte la precedente."""
        out: List[Tuple[float, float, int, bool]] = []
        last = None
        for start, dur, k in cell:
            if start >= until - 1e-6 or t0 + start >= limit - 1e-6:
                break
            s = t0 + start
            # una nota in levare tenuta si sente sull'accordo del tempo che scavalca
            at = s + 0.5 if dur >= 1.0 and abs(s % 1 - 0.5) < 1e-6 and s + 0.5 < limit - 1e-6 else s
            heard = (s, at) if at > s else (s,)            # l'anticipata suona mezzo tempo anche sull'accordo che finisce
            scale = self.scale(at)
            if k in ("<", ">"):                            # l'approccio cromatico: si conosce quando c'e' la nota che segue
                out.append((s, min(dur, limit - s), k, False))
                continue
            if k is None:
                p = land if land is not None else self.near(self.colours(at), anchor)
            else:
                i = scale.index(self.near(scale, anchor)) + k
                p = scale[max(0, min(len(scale) - 1, i))]
                moved = prev if last is not None and last != k else None
                if last == k and abs(p - prev) <= 2 and prev in scale and not self.rubs(prev, *heard):
                    p = prev                               # la nota ribattuta resta quella
                elif dur >= 1.0 or abs(s % 1) < 1e-6:
                    # le note tenute sono di colore, quelle di passaggio sul tempo basta che non stridano
                    if abs(s % 4) < 1e-6:                  # sul primo tempo l'accordo; i colori stanno nelle anticipate
                        pool = self.line.chord_tones(at) or scale
                        if self.rootless:                  # il jazz: anche la nona e la sesta, la settima piu' di rado
                            pool = self._downbeat(at, p) or pool
                    else:
                        pool = self.colours(at) if dur >= 1.0 or abs(s % 2) < 1e-6 else scale
                    p0, p = p, self.near(pool, p, avoid=moved, heard=heard)
                    if moved is not None and abs(k - last) == 1 and abs(p - moved) > 4:
                        # un passo della cellula non diventa un salto: piuttosto la fondamentale
                        p = self.near(sorted(set(pool) | set(self.line.chord_tones(at))), p0, avoid=moved,
                                      heard=heard)
                elif p == moved:
                    p = self.near(scale, p + (1 if k > last else -1), avoid=moved)
                last = k
            if out and out[-1][2] in ("<", ">"):
                near = p - 1 if out[-1][2] == "<" else p + 1
                out[-1] = (out[-1][0], out[-1][1], max(self.line.lo, min(self.line.hi, near)), False)
            out.append((s, min(dur, limit - s), p, False))
            prev = p
        return [n for n in out if n[2] not in ("<", ">")]


def register(range_low: int, range_high: int, comfort_high: Optional[int], up: int, below: int, above: int, room: int):
    """(centro, nota piu' bassa, nota piu' alta): il centro comune delle sezioni spostato di 'up', con 'below' semitoni sotto e
    'above' sopra; 'room': di quanto sale la sezione piu' alta del brano, che deve starci."""
    reach = min(range_high, comfort_high) if comfort_high else range_high
    center = max(range_low + 6, min(CENTER, reach - room - 8)) + up       # sopra la sezione piu' alta resta una sesta
    lo = max(range_low, center - below)
    hi = min(reach, center + above)
    if hi - lo < 12:
        lo, hi = max(range_low, hi - 12), reach
    return min(center, hi - 4), lo, hi


def tidy(notes):
    """Una voce sola: una nota non copre la successiva."""
    return [(s, min(d, notes[i + 1][0] - s) if i + 1 < len(notes) else d, p, b) for i, (s, d, p, b) in enumerate(notes)]


def bossa_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] della bossa su 'chords' per 'total' beat, l'armonia usata, gli inizi delle
    frasi e la lunghezza della frase in beat. 'role': "chorus" (il ritornello e il finale) o la strofa e il resto."""
    rng = random.Random(f"{seed}/bossa/{role}")
    chorus = role == "chorus"
    # la strofa in un ambito stretto, il ritornello piu' su e piu' largo
    center, lo, hi = register(range_low, range_high, comfort_high, lift + (CHORUS_UP if chorus else 0), 7 if chorus else 6,
                              12 if chorus else 9, CHORUS_UP)
    harmony = harmony_cls(chords, list(scale_pcs), lo, hi)
    bossa = Cells(_Line(harmony, scale_pcs, lo, hi), tonic, scale_pcs)
    cell = rng.choice(CHORUS_CELLS if chorus else VERSE_CELLS)
    cadence = rng.choice(_CHORUS_CADENCES if chorus else _VERSE_CADENCES)
    shift = rng.choice((-2, -2, -3, 2))                    # la sequenza: di solito scende
    climb = rng.choice((3, 4))

    notes: List[Tuple[float, float, int, bool]] = []
    starts: List[float] = []
    t0 = 0.0
    while t0 < total - 1e-6:
        length = min(PHRASE, total - t0)
        end = t0 + length
        starts.append(t0)
        closing = chorus and end >= total - 1e-6
        prev = None

        def add(part):
            nonlocal prev
            notes.extend(part)
            if part:
                prev = part[-1][2]

        body_end = max(t0, end - CELL)                     # le ultime due battute sono della cadenza
        if length < CELL - 1e-6:
            body_end = end
        t, k = t0, 0
        while t < body_end - 1e-6:
            if k == 2:
                # la salita: la testa della cellula dal punto piu' alto, e subito dopo un gradino sotto
                add(bossa.write(cell, t, center + climb, body_end, prev, until=bar_beats - 0.5))
                add(bossa.write(cell, t + bar_beats, center + climb - 2, body_end, prev, until=bar_beats - 0.5))
            else:
                add(bossa.write(cell, t, center + (shift if k % 2 else 0), body_end, prev))
            t += CELL
            k += 1
        if body_end < end - 1e-6:
            at = min(end - 0.5, body_end + bar_beats)
            pool = bossa.colours(at)
            if closing:                                    # il ritornello chiude: la tonica, se e' nell'accordo che arriva
                home = [m for m in bossa.line.chord_tones(at) if m % 12 == tonic]
                pool = home or pool
            else:                                          # la strofa resta aperta
                pool = [m for m in pool if m % 12 != tonic] or pool
            land = bossa.near(pool, center - 1, heard=(body_end + bar_beats - 0.5, at))
            add(bossa.write(cadence, body_end, land, end, prev, land=land))
        t0 = end
    return tidy(notes), harmony, starts, PHRASE
