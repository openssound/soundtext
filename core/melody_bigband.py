"""Il tema della big band (il carattere "bigband" di core.melody_generate.MELODY_CHARACTERS, nelle sezioni del tema).

La melodia generica del jazz e' una linea a ottavi che sale e scende senza fermarsi: suona come un assolo bebop, non come il
tema di un'orchestra da ballo dell'era dello swing. Quei temi sono riff: una figura corta e sincopata di due battute, con le
pause dentro, che si ripete adattandosi agli accordi; nei buchi rispondono gli ottoni (core.bigband).

  - l'A (otto battute): il riff tre volte (battute 1-2, 3-4, 5-6), con le stesse figure ritmiche e lo stesso profilo, le note
    prese dall'accordo che suona in quel momento; la terza volta a volte sale di una nota dell'accordo (la tensione cresce);
    poi la chiusa della frase alla settima battuta e l'ottava battuta vuota (il fill della batteria, i colpi degli ottoni).
    Nell'ultima A del brano la chiusa finisce sulla tonica tenuta;
  - il ponte (B): una linea piu' cantata sulle note guida (terze e settime degli accordi), una nota lunga ogni due battute e le
    crome che portano alla successiva, e alla fine le crome che salgono verso l'A.

Il riff si sceglie dal seme una volta sola (senza il ruolo della sezione): ogni A del brano ha lo stesso riff.
"""

import random
from typing import List, Optional, Tuple

from .melody_polka import _Line

STATEMENT = 8.0               # beat: le due battute del riff
CENTER = 70                   # il centro cercato per il riff (la tonica vicina al La#4): il registro dove la sezione canta
BRIDGE_UP = 4                 # semitoni: di quanto il centro del ponte sta sopra quello del riff

# Le figure del riff in due battute: (inizio, durata, tipo, indice). Tipo "c": la nota dell'accordo 'indice' gradini sopra
# (sotto se negativo) quella vicina al punto d'appoggio del riff; "a": il semitono sotto quella nota (l'appoggio cromatico);
# "s": il grado della scala sotto quella nota. Le figure sono quelle dei riff dello swing: crome con le ribattute, l'ottavo
# anticipato legato oltre la stanghetta, l'appoggio cromatico; la seconda battuta lascia un buco di almeno un tempo e mezzo,
# dove rispondono gli ottoni. Prima le figure avevano due o tre note per battuta, prese dall'accordo: un arpeggio a singhiozzo.
RIFFS: Tuple[Tuple[Tuple[float, float, str, int], ...], ...] = (
    # le crome che salgono con l'appoggio cromatico (il colore del blues), la nota anticipata legata oltre la stanghetta, la coda
    ((0.0, 0.5, "c", 0), (0.5, 0.5, "a", 1), (1.0, 0.5, "c", 1), (1.5, 0.5, "c", 2), (2.0, 0.5, "c", 1), (2.5, 1.0, "c", 0),
     (3.5, 1.0, "c", 1), (4.5, 0.5, "c", 0), (5.0, 1.0, "c", 1)),
    # la nota ribattuta, l'appoggio e il salto in alto in levare («doo-dat, doo-ba-DAH»), poi la risposta corta
    ((0.0, 0.5, "c", 0), (0.5, 0.5, "a", 1), (1.0, 0.5, "s", 1), (1.5, 0.5, "c", 1), (2.0, 0.5, "c", 0), (2.5, 1.5, "c", 2),
     (4.5, 0.5, "c", 1), (5.0, 1.0, "c", 0)),
    # l'arpeggio a crome che sale, il grado sotto la nota alta e di nuovo su, fermo anticipato sulla battuta dopo
    ((0.0, 0.5, "c", 0), (0.5, 0.5, "c", 1), (1.0, 0.5, "c", 2), (1.5, 0.5, "s", 2), (2.0, 0.5, "c", 1), (2.5, 0.5, "c", 2),
     (3.0, 0.5, "s", 2), (3.5, 1.0, "c", 1)),
    # il ritmo del charleston con la nota lunga in levare, l'appoggio cromatico e la sincope oltre la stanghetta
    ((0.0, 0.5, "c", 2), (1.5, 1.0, "c", 1), (3.0, 0.5, "s", 1), (3.5, 1.5, "c", 1), (5.5, 0.5, "c", 0), (6.0, 0.5, "c", 1)),
    # la linea che scende per gradi in due passi, la nota anticipata oltre la stanghetta e la risposta (con l'appoggio cromatico
    # in discesa le note dell'accordo vicine facevano una scala cromatica)
    ((0.0, 0.5, "c", 2), (0.5, 0.5, "s", 2), (1.0, 1.0, "c", 1), (2.5, 0.5, "c", 1), (3.0, 0.5, "s", 1), (3.5, 1.0, "c", 0),
     (5.0, 0.5, "c", 1), (5.5, 1.0, "c", 0)),
    # la domanda in due colpi e la nota lunga che scavalca la battuta, poi due crome ribattute
    ((0.0, 0.5, "c", 0), (0.5, 0.5, "c", 1), (1.0, 1.0, "c", 1), (2.5, 0.5, "c", 1), (3.0, 0.5, "c", 2), (3.5, 1.5, "c", 1),
     (5.5, 0.5, "a", 0), (6.0, 0.5, "c", 0)),
)

# la chiusa della frase (la settima battuta): aperta (l'ottava battuta vuota) o finale (la tonica tenuta)
_TAIL_OPEN = ((0.0, 0.5, "c", 1), (0.5, 1.0, "c", 0), (2.0, 0.5, "c", 1), (2.5, 1.5, "c", 0))
_TAIL_FINAL = ((0.0, 0.5, "c", 1), (0.5, 0.5, "c", 2), (1.0, 1.0, "c", 1), (2.5, 0.5, "c", 0))


class _Riff:
    def __init__(self, line: _Line, tonic: int):
        self.line, self.tonic = line, tonic

    def base_index(self, tones: List[int], anchor: int) -> int:
        return min(range(len(tones)), key=lambda i: (abs(tones[i] - anchor), tones[i]))

    def pitch(self, t: float, kind: str, k: int, anchor: int) -> int:
        tones = self.line.chord_tones(t) or self.line.scale or [anchor]
        i = max(0, min(len(tones) - 1, self.base_index(tones, anchor) + k))
        p = tones[i]
        if kind == "a":
            p -= 1
        elif kind == "s":
            p = self.line.step(p, -1)
        return max(self.line.lo, min(self.line.hi, p))

    def write(self, figure, t0: float, anchor: int, limit: float) -> List[Tuple[float, float, int, bool]]:
        out = []
        for start, dur, kind, k in figure:
            s = t0 + start
            if s >= limit - 1e-6:
                break
            out.append((s, min(dur, limit - s), self.pitch(s, kind, k, anchor), False))
        return out

    def tonic_near(self, t: float, anchor: int) -> int:
        tones = [m for m in self.line.chord_tones(t) if m % 12 == self.tonic] or self.line.chord_tones(t) or [anchor]
        return min(tones, key=lambda m: (abs(m - anchor), m))


def _kept(line: _Line, t: float, pitch: int) -> Optional[int]:
    """'pitch' se sull'accordo al tempo 't' sta bene (nota dell'accordo, o della scala senza una nota dell'accordo un semitono
    sotto), altrimenti None."""
    pcs = {m % 12 for m in line.chord_tones(t)}
    if not pcs or pitch % 12 in pcs:
        return pitch
    return pitch if (pitch - 1) % 12 not in pcs and pitch % 12 in set(line.scale_pcs) else None


def _register(tonic: int, range_low: int, range_high: int, comfort_high: Optional[int], lift: int):
    reach = min(range_high, comfort_high) if comfort_high else range_high
    center = min((m for m in range(range_low, reach + 1) if m % 12 == tonic), key=lambda m: (abs(m - CENTER), m), default=None)
    if center is None:
        center = (range_low + reach) // 2
    # il riff si appoggia al tetto se serve (hi): l'ottava sotto si sceglie solo se non c'e' spazio nemmeno per la quinta e un
    # tono (prima bastava che mancasse la quinta e un'ottava giusta, e il contralto in re suonava dal re4, la sezione nel grave)
    while center + 5 > reach and center - 12 >= range_low + 5:
        center -= 12
    center -= 3                 # il riff sale dalla nota d'appoggio (fino a tre note dell'accordo sopra): l'appoggio una terza sotto
    center += lift
    lo = max(range_low, center - 9)
    hi = min(reach, center + 10)
    if hi - lo < 12:
        lo, hi = max(range_low, hi - 12), reach
    return center, lo, hi


def chart_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] del tema della big band su 'chords' per 'total' beat, l'armonia usata, gli inizi
    delle frasi e la lunghezza della frase in beat. 'role': "bridge" (il ponte), "end" (l'ultima A: chiude sulla tonica) o
    "theme" (un'A)."""
    rng = random.Random(f"{seed}/bigband")                 # senza il ruolo: ogni A ha lo stesso riff
    center, lo, hi = _register(tonic, range_low, range_high, comfort_high, lift)
    harmony = harmony_cls(chords, list(scale_pcs), lo, hi)
    line = _Line(harmony, scale_pcs, lo, hi)
    riff = _Riff(line, tonic)
    figure = rng.choice(RIFFS)
    climb = rng.random() < 0.45                            # la terza volta il riff sale di una nota dell'accordo
    if role == "bridge":
        return _bridge(line, riff, total, bar_beats, center, rng), harmony, [0.0], max(STATEMENT, total)
    notes: List[Tuple[float, float, int, bool]] = []
    bars = int(round(total / bar_beats))
    statements = max(1, (bars - 2) // 2) if bars >= 4 else 1
    first = line.near_tone(0.0, center)
    for s in range(statements):
        t0 = s * STATEMENT
        anchor = line.next_tone(t0, first, 1) if s == 2 and climb else first
        made = riff.write(figure, t0, anchor, total)
        if s and not (s == 2 and climb):
            # il riff torna con le stesse note (e' un riff: si riconosce perche' non cambia), tranne quelle che sull'accordo di
            # adesso stonerebbero (un semitono sopra una nota dell'accordo): quelle si rifanno sull'accordo
            model = notes[:len(figure)]
            made = [(st, d, _kept(line, st, m[2]) or p, b) for (st, d, p, b), m in zip(made, model)] + made[len(model):]
        notes += made
    tail_at = statements * STATEMENT
    if bars >= 4 and tail_at < total - 1e-6:
        tail = _TAIL_FINAL if role == "end" else _TAIL_OPEN
        notes += riff.write(tail, tail_at, first, total)
        if role == "end":
            land = tail_at + bar_beats                   # la tonica sul primo tempo dell'ultima battuta, sull'accordo finale
            if land < total - 1e-6:
                notes.append((land, total - land, riff.tonic_near(land, first), False))
    return notes, harmony, [0.0], max(STATEMENT, total)


def _bridge(line: _Line, riff: _Riff, total: float, bar_beats: float, center: int, rng: random.Random):
    """Il ponte: ogni due battute una nota guida tenuta (la terza o la settima dell'accordo, vicina alla precedente e al centro;
    nella seconda frase di ogni coppia anticipata di mezzo beat, la risposta alla prima), due crome per grado (in giu' dall'alto, in su dal basso), poi una nota dell'accordo e la pausa; l'ultima battuta sale a crome
    verso l'A."""
    notes: List[Tuple[float, float, int, bool]] = []
    high = center + BRIDGE_UP                              # il ponte canta piu' in alto del riff
    prev = high
    chunk = 2 * bar_beats
    t0 = 0.0
    while t0 < total - 1e-6:
        span = line.harmony.chord_at(t0)
        guides = {(span.root_pc + (span.third or 4)) % 12}
        if span.seventh is not None:
            guides.add((span.root_pc + span.seventh) % 12)
        pool = [m for m in range(line.lo, line.hi + 1) if m % 12 in guides] or line.chord_tones(t0) or [prev]
        # vicina alla nota di prima, ma tirata verso il centro: la linea non scivola in fondo al registro
        g = min(pool, key=lambda m: (abs(m - (prev + high) / 2.0), m))
        last = t0 + chunk >= total - 1e-6
        # la risposta (la seconda frase di ogni coppia) arriva in anticipo: la nota guida sul levare del quattro, legata
        push = 0.5 if int(round(t0 / chunk)) % 2 == 1 and notes and notes[-1][0] + notes[-1][1] <= t0 - 0.5 + 1e-6 else 0.0
        notes.append((t0 - push, 2.5 + push, g, True))
        way = -1 if g >= high else 1                     # le crome scendono dall'alto, salgono dal basso
        a, b = line.step(g, way), line.step(g, 2 * way)
        notes.append((t0 + 2.5, 0.5, a, True))
        notes.append((t0 + 3.0, 0.5, b, True))
        second = t0 + bar_beats
        if second < total - 1e-6:
            land = line.near_tone(second, b, avoid=b)
            if last:
                # l'ultima battuta: la nota dell'accordo e le crome che salgono verso l'A
                notes.append((second, 1.0, land, True))
                run = second + 1.5
                p = land
                while run < total - 1e-6:
                    p = line.step(p, 1)
                    notes.append((run, 0.5, p, True))
                    run += 0.5
            else:
                notes.append((second, 1.5, land, True))
                notes.append((second + 1.5, 0.5, line.step(land, -way if rng.random() < 0.6 else way), True))
            prev = land
        else:
            prev = b
        t0 += chunk
    return notes
