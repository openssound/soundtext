"""La melodia della polka da liscio (il carattere "polka" di core.melody_generate.MELODY_CHARACTERS).

La melodia generica a frasi, anche con il carattere dei balli, restava una canzone: per grado, con le note ribattute, la minima
di cadenza ogni due battute, nel registro medio. La polka da balera ha un suo vocabolario, e qui si scrive con quello, a
mezze battute (una mezza battuta del 4/4 e' una battuta di 2/4, la misura della polka):

  - le volate: quattro semicrome per grado che portano a una nota dell'accordo sul tempo;
  - l'arpeggio che sale (o scende) sulle note dell'accordo, a crome o a semicrome;
  - la nota di volta cromatica: la nota, il semitono sotto, la nota (la-sol#-la);
  - le crome ribattute a coppie e la semiminima che salta su una nota dell'accordo (il «pa-pa-PA»);
  - in cadenza il «ta-ta» staccato (due crome con le pause), o la semiminima e la pausa a meta' periodo.

La forma e' il periodo di otto battute di 2/4 (quattro di 4/4): due battute di motivo, le stesse due ripetute sugli accordi che
seguono, due battute che salgono al culmine e la cadenza, aperta (sospesa) nella prima frase e chiusa nella seconda, che
riprende il motivo uguale: e' la ripetizione a farla restare in testa. Il ritornello ha un suo motivo, piu' semplice (piu'
semiminime e crome ribattute, meno semicrome) e sta piu' in alto della strofa. Il trio, una quarta sopra, e' cantabile: note
puntate e semiminime. La ripresa della strofa e l'ultimo ritornello tornano fioriti ("verse2", "chorus2"). Il registro e' quello dove il clarinetto e la
fisarmonica cantano sopra l'«um-pa» (la tonica fra il La4 e il Mi5 come centro), non quello medio della canzone.
"""

import random
from typing import Dict, List, Optional, Tuple

HALF = 2.0                    # beat: la mezza battuta del 4/4, la battuta di 2/4 della polka
PHRASE_HALVES = 8             # il periodo: otto battute di 2/4
CENTER = 74                   # il centro cercato per la tonica della strofa (Re5); il ritornello sta piu' su
TRIO_CENTER = 73              # il centro del trio
CHORUS_UP = 4                 # semitoni: di quanto il centro del ritornello sta sopra quello della strofa

# le figure di una mezza battuta per la strofa (piu' semicrome e volate) e per il ritornello (piu' semplice, da cantare)
_VERSE_CELLS = {"volata": 3, "arp16": 3, "volta": 3, "arp": 2, "papa": 1}
_CHORUS_CELLS = {"papa": 3, "salto": 3, "arp": 2, "volta": 2, "pair": 1}
_CLIMB_CELLS = {"volata": 3, "arp": 3, "arp16": 2}          # la terza battuta del periodo: sale verso il culmine
# il trio: cantabile, a semiminime e note puntate
_TRIO_CELLS = {"lunga": 3, "canto": 3, "salto": 2}
_TRIO_CLIMB = {"canto": 2, "arp": 2}
_TRIO_BEFORE = {"lunga": 2, "salto": 2}
_BEFORE_CADENCE = {"salto": 3, "papa": 3, "volta": 1}


class _Line:
    """Le note che la melodia puo' usare: la scala e gli accordi dentro il registro [lo, hi]."""

    def __init__(self, harmony, scale_pcs, lo: int, hi: int):
        from .melody_generate import _chord_pcs
        self.harmony, self.scale_pcs, self.lo, self.hi = harmony, list(scale_pcs), lo, hi
        self._chord_pcs = _chord_pcs
        self.scale = [m for m in range(lo, hi + 1) if m % 12 in self.scale_pcs]

    def chord_tones(self, t: float) -> List[int]:
        pcs = self._chord_pcs(self.harmony.chord_at(t))
        return [m for m in range(self.lo, self.hi + 1) if m % 12 in pcs]

    def root(self, t: float) -> int:
        return self.harmony.chord_at(t).root_pc

    def step(self, pitch: int, k: int) -> int:
        """'k' gradi della scala da 'pitch' (una nota fuori scala parte dalla nota della scala piu' vicina)."""
        if not self.scale:
            return pitch
        i = min(range(len(self.scale)), key=lambda j: (abs(self.scale[j] - pitch), self.scale[j]))
        return self.scale[max(0, min(len(self.scale) - 1, i + k))]

    def near_tone(self, t: float, target: float, avoid: Optional[int] = None) -> int:
        tones = self.chord_tones(t) or self.scale or [int(round(target))]
        pool = [m for m in tones if m != avoid] or tones
        return min(pool, key=lambda m: (abs(m - target), m))

    def next_tone(self, t: float, pitch: int, direction: int, count: int = 1) -> int:
        """La 'count'-esima nota dell'accordo sopra (direction 1) o sotto (-1) 'pitch'; al bordo del registro si ferma."""
        tones = self.chord_tones(t)
        out = pitch
        for _ in range(count):
            further = [m for m in tones if (m - out) * direction > 0]
            if not further:
                return out
            out = min(further, key=lambda m: abs(m - out))
        return out


def _bounce(move, pitch: int, direction: int) -> Tuple[int, int]:
    """La nota dopo 'pitch' secondo 'move(nota, direzione)' e la direzione presa: al bordo del registro, dove 'move' resterebbe
    sulla stessa nota, la linea torna indietro (prima le note che non ci stavano si schiacciavano sull'ultima: re si si si)."""
    out = move(pitch, direction)
    if out == pitch:
        direction = -direction
        out = move(pitch, direction)
    return out, direction


def _walk(move, first: int, direction: int, count: int) -> Tuple[List[int], int]:
    """'count' note da 'first' con '_bounce', e la direzione dell'ultimo passo."""
    out = [first]
    while len(out) < count:
        pitch, direction = _bounce(move, out[-1], direction)
        out.append(pitch)
    return out, direction


def _cell(kind: str, line: _Line, t: float, prev: int, center: float, direction: int) -> List[Tuple[float, Optional[int]]]:
    """Le note [(durata, nota o None = pausa)] di una figura di mezza battuta che parte al beat 't', dopo la nota 'prev'. La
    direzione si rovescia vicino al bordo del registro; la prima nota e' una nota dell'accordo vicina a 'prev', tirata un po'
    verso il centro."""
    if direction > 0 and prev > line.hi - 7:
        direction = -1
    elif direction < 0 and prev < line.lo + 7:
        direction = 1
    first = line.near_tone(t, prev + 0.35 * (center - prev), avoid=prev)      # non ribatte la nota con cui finiva la figura prima
    tone = lambda p, way: line.next_tone(t, p, way)
    if kind == "arp":                                        # quattro crome sulle note dell'accordo
        (a, b, c, d), _way = _walk(tone, first, direction, 4)
        return [(0.5, a), (0.5, b), (0.5, c), (0.5, d)]
    if kind == "arp16":                                      # quattro semicrome d'arpeggio, poi la semiminima un gradino indietro
        (a, b, c, d), _way = _walk(tone, first, direction, 4)
        return [(0.25, a), (0.25, b), (0.25, c), (0.25, d), (1.0, c)]
    if kind == "volata":                                     # quattro semicrome per grado e la nota d'arrivo sul tempo
        run, way = _walk(line.step, line.step(first, 0), direction, 4)
        land = line.near_tone(t + 1.0, line.step(run[-1], way), avoid=run[-1])
        return [(0.25, run[0]), (0.25, run[1]), (0.25, run[2]), (0.25, run[3]), (1.0, land)]
    if kind == "volta":                                      # la nota, il semitono sotto, la nota; poi su e giu' per grado
        up, way = _bounce(tone, first, direction)
        turn = first - 1 if first > line.lo else line.step(first, 1)
        return [(0.5, first), (0.25, turn), (0.25, first), (0.5, up), (0.5, line.step(up, -way))]
    if kind == "papa":                                       # due crome di passaggio e la semiminima sulla nota dell'accordo
        target, way = _bounce(tone, first, direction)
        middle = line.step(first, way)
        if middle == target:
            target = _bounce(tone, target, way)[0]
        return [(0.5, first), (0.5, middle), (1.0, target)]
    if kind == "pair":                                       # crome ribattute a coppie: pa-pa, pa-pa
        up = _bounce(tone, first, direction)[0]
        return [(0.5, first), (0.5, first), (0.5, up), (0.5, up)]
    if kind == "salto":                                      # la semiminima in alto, poi due crome che scendono per grado
        high = line.next_tone(t, first, 1, 2) if direction > 0 else line.next_tone(t, first, 1)
        return [(1.0, high), (0.5, line.step(high, -1)), (0.5, line.step(high, -2))]
    if kind == "lunga":                                      # la semiminima puntata e la croma che porta avanti
        return [(1.5, first), (0.5, _bounce(line.step, first, direction)[0])]
    if kind == "canto":                                      # due semiminime sulle note dell'accordo
        return [(1.0, first), (1.0, _bounce(tone, first, direction)[0])]
    raise ValueError(kind)


def _flourish(notes, line: _Line, rng: random.Random):
    """La ripresa fiorita: le stesse note, con la semiminima che diventa un gruppetto e le crome per salto riempite da una
    semicroma di passaggio. Le note sui tempi restano le stesse; la cadenza non si tocca."""
    out = []
    for i, (s, d, p, b) in enumerate(notes):
        later = notes[i + 1] if i + 1 < len(notes) else None
        joined = later is not None and abs(later[0] - (s + d)) < 1e-6
        if joined and abs(d - 1.0) < 1e-6 and p in line.scale and rng.random() < 0.7:
            up, down = line.step(p, 1), line.step(p, -1)
            turn = (p, up, p, down) if later[2] <= p else (p, down, p, up)
            out += [(s + 0.25 * k, 0.25, q, b) for k, q in enumerate(turn)]
        elif joined and abs(d - 0.5) < 1e-6 and 3 <= abs(later[2] - p) <= 5 and p in line.scale and rng.random() < 0.6:
            out += [(s, 0.25, p, b), (s + 0.25, 0.25, line.step(p, 1 if later[2] > p else -1), b)]
        else:
            out.append((s, d, p, b))
    return out


def _cadence(kind: str, line: _Line, t: float, prev: int, tonic: int, final: bool) -> List[Tuple[float, Optional[int]]]:
    """La mezza battuta di cadenza. Aperta: la semiminima su una nota dell'accordo (non la tonica) e la pausa. Chiusa: il
    «ta-ta» staccato, la quinta (o la nota dell'accordo vicina) e la tonica; alla fine del brano la tonica tiene."""
    tones = line.chord_tones(t)
    if kind == "open":
        pool = [m for m in tones if m % 12 != tonic] or tones
        land = min(pool, key=lambda m: (abs(m - prev), m)) if pool else prev
        return [(1.0, land), (1.0, None)]
    homes = [m for m in tones if m % 12 == tonic] or tones or [prev]
    home = min(homes, key=lambda m: (abs(m - prev), m))
    if final:
        return [(0.5, line.near_tone(t, home + 4, avoid=home)), (0.5, None), (1.0, home)]
    above = [m for m in tones if m > home and m % 12 != tonic]
    lead = min(above, key=lambda m: m) if above else line.near_tone(t, home + 7, avoid=home)
    return [(0.5, lead), (0.5, None), (0.5, home), (0.5, None)]


def _pick(table: Dict[str, int], rng: random.Random, avoid=()) -> str:
    names = [n for n in table if n not in avoid] or list(table)
    return rng.choices(names, weights=[table[n] for n in names])[0]


def _register(tonic: int, range_low: int, range_high: int, comfort_high: Optional[int], role: str, lift: int):
    """(centro, nota piu' bassa, nota piu' alta) della melodia: la tonica vicina a CENTER, il ritornello piu' su."""
    reach = min(range_high, comfort_high) if comfort_high else range_high
    center = min((m for m in range(range_low, reach + 1) if m % 12 == tonic), key=lambda m: (abs(m - CENTER), m), default=None)
    if center is None:
        center = (range_low + reach) // 2
    while center + 7 > reach and center - 12 >= range_low + 5:       # sopra il centro almeno una quinta
        center -= 12
    if role == "chorus":
        center += CHORUS_UP
    elif role == "trio":                                     # dove lo strumento canta, qualunque sia la tonica del trio
        center = max(range_low + 8, min(TRIO_CENTER, reach - 9))
    center += lift
    lo = max(range_low, center - 8)
    hi = min(reach, center + 12)
    if hi - lo < 12:
        lo, hi = max(range_low, hi - 12), reach
    return center, lo, hi


def polka_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0, closing: bool = True):
    """Le note [(inizio, durata, MIDI, frase-B?)] della polka su 'chords' per 'total' beat, l'armonia usata, gli inizi delle
    frasi e la lunghezza del periodo in beat. 'closing': l'ultima nota tiene (la fine del brano o della sezione)."""
    again = role.endswith("2")                              # la ripresa: lo stesso tema, fiorito
    role = role.rstrip("2")
    rng = random.Random(f"{seed}/polka/{role}")
    center, lo, hi = _register(tonic, range_low, range_high, comfort_high, role, lift)
    harmony = harmony_cls(chords, list(scale_pcs), lo, hi)
    line = _Line(harmony, scale_pcs, lo, hi)
    chorus = role == "chorus"
    trio = role == "trio"
    cells = _CHORUS_CELLS if chorus else _TRIO_CELLS if trio else _VERSE_CELLS
    climbs, befores = (_TRIO_CLIMB, _TRIO_BEFORE) if trio else (_CLIMB_CELLS, _BEFORE_CADENCE)
    n_halves = max(1, int(round(total / HALF)))
    # il motivo (due mezze battute) e le direzioni: si sceglie una volta e torna uguale
    motif = [(_pick(cells, rng), rng.choice((1, 1, -1))) for _ in range(2)]
    if motif[0][0] == motif[1][0] and len(cells) > 1:
        motif[1] = (_pick(cells, rng, avoid=(motif[0][0],)), motif[1][1])
    climb = [(_pick(climbs, rng), 1), (_pick(cells, rng), -1)]
    before = (_pick(befores, rng), -1)

    notes: List[Tuple[float, float, int, bool]] = []
    starts: List[float] = []
    prev = center
    phrase = 0
    h = 0
    first_phrase_notes: List[Tuple[float, float, int, bool]] = []
    while h < n_halves:
        length = min(PHRASE_HALVES, n_halves - h)
        start = h * HALF
        starts.append(start)
        last_phrase = h + length >= n_halves
        consequent = phrase % 2 == 1
        if length >= 8:
            plan = [motif[0], motif[1], motif[0], motif[1]]
            if consequent:
                # la seconda frase sale da un'altra parte, poi chiude
                plan += [(_pick(climbs, rng, avoid=(climb[0][0],)), 1), climb[1], before]
            else:
                plan += [climb[0], climb[1], before]
            plan += [("closed" if consequent or last_phrase else "open", 0)]
        elif length >= 4:
            plan = [motif[0], motif[1]] + [before] * (length - 3) + [("closed" if last_phrase else "open", 0)]
        else:
            plan = [motif[0]] * (length - 1) + [("closed" if last_phrase else "open", 0)]
        repeat_from = first_phrase_notes if consequent and length >= 8 and first_phrase_notes else None
        written: List[Tuple[float, float, int, bool]] = []
        for k, (kind, direction) in enumerate(plan):
            t = (h + k) * HALF
            if repeat_from is not None and k < 4:
                # il motivo torna uguale, se gli accordi sono gli stessi della prima frase (altrimenti si riscrive sugli accordi)
                offset = t - (h - PHRASE_HALVES + k) * HALF
                same = all(set(line._chord_pcs(harmony.chord_at(t + x * 0.5)))
                           == set(line._chord_pcs(harmony.chord_at(t - offset + x * 0.5))) for x in range(4))
                old = [n for n in repeat_from if t - offset - 1e-6 <= n[0] < t - offset + HALF - 1e-6]
                if same and old:
                    for s, d, p, b in old:
                        written.append((s + offset, d, p, b))
                    prev = old[-1][2]
                    continue
            if kind in ("open", "closed"):
                part = _cadence(kind, line, t, prev, tonic, final=last_phrase and closing)
            else:
                part = _cell(kind, line, t, prev, center + (3 if 4 <= k < 6 else 0), direction)
            u = t
            for d, p in part:
                if p is not None:
                    p = max(lo, min(hi, p))
                    written.append((u, d, p, False))
                    prev = p
                u += d
        if not consequent:
            first_phrase_notes = written
        notes += written
        h += length
        phrase += 1
    if again:
        notes = _flourish(notes, line, random.Random(f"{seed}/polka/{role}/fioriture"))
    return notes, harmony, starts, PHRASE_HALVES * HALF
