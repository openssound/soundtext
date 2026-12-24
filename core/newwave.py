"""La new wave dei brani rapidi: il riff di synth, il basso a crome, la chitarra a figure di poche note, la drum machine.

  - il riff di synth, uno per brano: apre l'introduzione, torna nei buchi del canto e sta sotto la voce nell'ultimo ritornello;
  - il basso dritto a crome (pulsante, a ottave o melodico); nella variante nervosa a sedicesimi, asciutto;
  - la chitarra pulita suona figure smorzate di poche note con la loro eco scritta; nel ritornello apre gli accordi;
  - la batteria e' una macchina: niente colpi fantasma, niente ritardi;
  - la strofa e' quasi parlata, il ritornello e' ampio; la parte strumentale ricomincia dalla drum machine e rimette dentro basso,
    synth e chitarra uno alla volta; la chiusura e' un colpo secco di tutti.

Le figure del synth e della melodia sono in gradi della scala (0 la tonica, 7 l'ottava), quelle della chitarra in note
dell'accordo (0 la piu' bassa), quelle del basso in semitoni sopra la fondamentale.
"""

import random
from typing import Dict, List, Optional, Tuple

CELL = 8.0                    # beat: due battute

# il riff di synth, due battute
RIFFS_BRIGHT = (
    ((0.0, 0.5, 4), (0.5, 0.5, 4), (1.0, 0.5, 7), (1.5, 0.5, 4), (2.5, 0.5, 6), (3.0, 0.5, 5), (3.5, 0.5, 4), (4.0, 0.5, 2), (4.5, 0.5, 2),
     (5.0, 0.5, 4), (5.5, 1.0, 1)),
    ((0.0, 1.0, 7), (1.0, 0.5, 6), (1.5, 0.5, 4), (2.0, 1.0, 5), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 1.5, 4), (5.5, 0.5, 2), (6.0, 1.0, 1)),
    ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 1.0, 5), (2.5, 0.5, 4), (3.5, 0.5, 4), (4.0, 0.5, 0), (4.5, 0.5, 2), (5.0, 0.5, 4),
     (5.5, 1.0, 2)),
    ((0.0, 0.5, 4), (1.0, 0.5, 4), (1.5, 0.5, 5), (2.0, 0.5, 4), (2.5, 1.0, 2), (4.0, 0.5, 4), (5.0, 0.5, 4), (5.5, 0.5, 5), (6.0, 1.0, 7)),
    ((0.0, 0.5, 7), (0.5, 0.5, 4), (1.0, 0.5, 5), (1.5, 0.5, 7), (2.0, 0.5, 4), (2.5, 0.5, 5), (3.0, 1.0, 7), (4.0, 0.5, 8), (4.5, 0.5, 4),
     (5.0, 0.5, 5), (5.5, 0.5, 8), (6.0, 1.0, 7)),
)
RIFFS_DARK = (
    ((0.0, 1.5, 4), (1.5, 0.5, 5), (2.0, 1.0, 4), (3.0, 1.0, 2), (4.0, 1.5, 3), (5.5, 0.5, 2), (6.0, 1.5, 1)),
    ((0.0, 2.0, 7), (2.0, 1.0, 6), (3.0, 1.0, 5), (4.0, 2.0, 4), (6.0, 1.0, 5)),
    ((0.0, 1.0, 2), (1.0, 1.0, 4), (2.0, 1.5, 7), (3.5, 0.5, 6), (4.0, 1.0, 5), (5.0, 1.0, 4), (6.0, 1.5, 2)),
    ((0.0, 0.5, 4), (0.5, 0.5, 4), (1.0, 1.0, 5), (2.0, 0.5, 4), (2.5, 1.5, 2), (4.0, 0.5, 4), (4.5, 0.5, 4), (5.0, 1.0, 5), (6.0, 1.5, 8)),
)

# la strofa quasi parlata
VERSE = (
    ((0.5, 0.5, 4), (1.0, 0.5, 4), (1.5, 0.5, 3), (2.0, 0.5, 4), (2.5, 1.0, 2), (4.5, 0.5, 2), (5.0, 0.5, 3), (5.5, 0.5, 2), (6.0, 1.0, 1)),
    ((0.0, 0.5, 2), (0.5, 0.5, 2), (1.0, 0.5, 3), (1.5, 1.0, 4), (3.0, 0.5, 3), (3.5, 0.5, 2), (4.0, 1.0, 1)),
    ((0.5, 0.5, 2), (1.0, 0.5, 3), (1.5, 0.5, 4), (2.0, 0.5, 4), (2.5, 0.5, 5), (3.0, 0.5, 4), (3.5, 0.5, 3), (4.0, 1.0, 2)),
    ((0.0, 0.5, 4), (0.5, 0.5, 3), (1.0, 0.5, 4), (1.5, 0.5, 4), (2.0, 1.0, 5), (3.5, 0.5, 4), (4.0, 0.5, 3), (4.5, 0.5, 2), (5.0, 1.0, 1)),
)
VERSE_CLOSE = (
    ((0.5, 0.5, 4), (1.0, 0.5, 3), (1.5, 0.5, 4), (2.0, 0.5, 5), (2.5, 0.5, 4), (3.0, 0.5, 3), (3.5, 0.5, 2), (4.0, 1.5, 1)),
    ((0.0, 0.5, 2), (0.5, 0.5, 3), (1.0, 1.0, 4), (2.0, 0.5, 5), (2.5, 0.5, 6), (3.0, 1.0, 5), (4.0, 1.5, 4)),
)
# il ritornello: (la frase, la sua risposta)
CHORUS = (
    (((0.0, 1.5, 4), (1.5, 0.5, 5), (2.0, 2.0, 7), (4.0, 1.5, 6), (5.5, 0.5, 5), (6.0, 1.5, 4)),
     ((0.0, 1.5, 4), (1.5, 0.5, 5), (2.0, 2.0, 7), (4.0, 1.5, 8), (5.5, 0.5, 7), (6.0, 1.5, 6))),
    (((0.0, 1.0, 7), (1.0, 0.5, 8), (1.5, 1.5, 9), (3.0, 1.0, 8), (4.0, 2.5, 7)),
     ((0.0, 1.0, 7), (1.0, 0.5, 8), (1.5, 1.5, 9), (3.0, 1.0, 8), (4.0, 1.0, 6), (5.0, 1.5, 5))),
    (((0.0, 0.5, 4), (0.5, 1.0, 7), (1.5, 0.5, 6), (2.0, 1.5, 7), (3.5, 0.5, 8), (4.0, 2.0, 7), (6.0, 1.0, 5)),
     ((0.0, 0.5, 4), (0.5, 1.0, 7), (1.5, 0.5, 6), (2.0, 1.5, 7), (3.5, 0.5, 8), (4.0, 2.5, 9))),
)
CHORUS_CLOSE = (
    ((0.0, 1.5, 9), (1.5, 0.5, 8), (2.0, 1.0, 7), (3.0, 1.0, 6), (4.0, 2.5, 7)),
    ((0.0, 1.0, 5), (1.0, 1.0, 6), (2.0, 1.5, 7), (3.5, 0.5, 6), (4.0, 2.5, 7)),
)
# in minore il ritornello non si apre: ricade
CHORUS_DARK = (
    (((0.0, 2.0, 4), (2.0, 0.5, 3), (2.5, 1.5, 2), (4.0, 1.5, 5), (5.5, 0.5, 4), (6.0, 1.5, 2)),
     ((0.0, 2.0, 4), (2.0, 0.5, 3), (2.5, 1.5, 2), (4.0, 1.0, 1), (5.0, 2.0, 0))),
    (((0.0, 1.0, 7), (1.0, 1.0, 6), (2.0, 2.0, 4), (4.0, 1.0, 5), (5.0, 0.5, 4), (5.5, 2.0, 2)),
     ((0.0, 1.0, 7), (1.0, 1.0, 6), (2.0, 2.0, 4), (4.0, 1.0, 3), (5.0, 0.5, 2), (5.5, 2.0, 1))),
    (((0.0, 1.5, 2), (1.5, 0.5, 3), (2.0, 2.0, 4), (4.0, 1.5, 5), (5.5, 0.5, 5), (6.0, 1.5, 4)),
     ((0.0, 1.5, 2), (1.5, 0.5, 3), (2.0, 2.0, 4), (4.0, 1.0, 7), (5.0, 1.0, 6), (6.0, 1.5, 5))),
)
CHORUS_CLOSE_DARK = (
    ((0.0, 1.5, 7), (1.5, 0.5, 6), (2.0, 1.0, 5), (3.0, 1.0, 4), (4.0, 1.0, 2), (5.0, 2.5, 0)),
    ((0.0, 1.0, 7), (1.0, 1.0, 5), (2.0, 1.5, 4), (3.5, 0.5, 2), (4.0, 1.0, 1), (5.0, 2.5, 0)),
)
# la parte strumentale: il solista entra per ultimo
RISE = (
    ((0.0, 1.0, 4), (1.0, 1.0, 5), (2.0, 2.0, 6), (4.0, 1.0, 5), (5.0, 1.0, 6), (6.0, 1.5, 7)),
    ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 1.0, 6), (2.0, 0.5, 5), (2.5, 0.5, 6), (3.0, 1.0, 7), (4.0, 0.5, 6), (4.5, 0.5, 7), (5.0, 2.0, 8)),
)

# la chitarra smorzata: (sedicesimo, nota dell'accordo)
FIGURES = (
    ((0, 0), (3, 1), (6, 2), (10, 1), (12, 0)),
    ((0, 2), (4, 1), (6, 2), (8, 0), (14, 1)),
    ((2, 1), (4, 2), (8, 1), (10, 0), (14, 2)),
    ((0, 0), (2, 0), (6, 1), (8, 2), (12, 1)),
)
# la chitarra cupa: arpeggi a crome, note che risuonano
ARPEGGIOS = ((0, 1, 2, 3, 2, 1, 2, 1), (0, 2, 1, 3, 1, 2, 1, 2), (3, 2, 1, 2, 0, 1, 2, 1))
# la chitarra nervosa: bicordi secchi, con molto silenzio
NERVOUS = ((2, 3, 7, 10, 11), (0, 3, 6, 11, 14), (3, 4, 10, 12, 15))
# il ritornello: gli accordi aperti (sedicesimo, durata)
OPEN = (((0, 6), (6, 2), (8, 8)), ((0, 3), (3, 3), (6, 4), (10, 6)), ((0, 8), (8, 4), (12, 4)))

# il basso a crome, in semitoni ("3" e' la terza dell'accordo)
PULSES = {"pulsante": (0, 0, 0, 0, 0, 0, 0, 0), "ottave": (0, 12, 0, 12, 0, 12, 0, 12), "spinta": (0, 0, 0, 7, 0, 0, 7, 12)}
# il basso cupo porta lui la melodia, nel registro alto: i gradi 2 e 14 passano per la scala
MELODIC = {"discesa": (12, 12, 14, 12, 7, 7, "3", 2), "giro": (0, 0, 7, 12, 14, 12, 7, "3"), "salita": (0, 2, "3", 7, 7, "3", 7, 12),
           "dondolo": (7, 7, 12, 12, 7, "3", 2, 0)}
MELODIC_LOW = 35
DRY = (((0, 2, 0), (3, 1, 0), (6, 1, 12), (8, 2, 0), (14, 1, 7)), ((0, 2, 0), (4, 1, 0), (7, 1, 12), (10, 2, 7), (14, 1, 0)))

# la drum machine: {sedicesimo: pezzi}
_HATS = {i: "hihat" for i in range(0, 16, 2)}


def _grid(hands: Dict[int, str], kick, snare) -> Dict[int, str]:
    return {i: " ".join((["kick"] if i in kick else []) + (["snare"] if i in snare else []) + ([hands[i]] if i in hands else []))
            for i in range(16) if i in hands or i in kick or i in snare}


_OPEN_HATS = {**_HATS, 2: "hihat_open", 6: "hihat_open", 10: "hihat_open", 14: "hihat_open"}
_GROOVES = {
    "macchina": _grid(_HATS, (0, 8, 10), (4, 12)),
    "spezzata": _grid(_HATS, (0, 6, 8), (4, 12)),
    "dritta": _grid(_HATS, (0, 4, 8, 12), (4, 12)),
    "tom": {**_grid(_HATS, (0, 8), (4, 12)), 6: "floor hihat", 7: "floor", 14: "tom2 hihat"},
    "sedicesimi": _grid({i: "hihat" for i in range(16)}, (0, 6, 10), (4, 12)),
    "aperta": _grid(_OPEN_HATS, (0, 4, 8, 12), (4, 12)),
    # i tom davanti a tutto, il rullante solo in fondo
    "tribale": {0: "kick floor", 3: "floor", 4: "hihat", 6: "floor", 8: "kick tom2", 10: "floor", 12: "snare hihat", 14: "tom2"},
    "marcia": {0: "kick floor", 2: "floor", 4: "snare", 6: "floor", 7: "floor", 8: "kick floor", 10: "floor", 12: "snare", 14: "tom2", 15: "floor"},
    "scheletro": _grid({0: "hihat", 4: "hihat", 8: "hihat", 12: "hihat"}, (0, 8), ()),
}
_FILLS = (
    {12: "snare", 13: "snare", 14: "snare", 15: "snare"},
    {8: "tom1", 10: "tom1", 12: "tom2", 14: "floor"},
    {10: "snare", 12: "tom1", 13: "tom1", 14: "tom2", 15: "floor"},
)


def is_nervous(c: dict) -> bool:
    """La variante asciutta a sedicesimi: quella del sapore con la chitarra a colpi."""
    return c["styles"].get("comp") == "scratch"


def _scale_on(chord_pcs, scale) -> List[int]:
    """La scala sopra un accordo: dove l'accordo ha una nota estranea, la nota della scala a un semitono le lascia il posto."""
    foreign = [pc for pc in chord_pcs if pc not in scale]
    return sorted({pc for pc in scale if not any((pc - f) % 12 in (1, 11) for f in foreign)} | set(foreign))


def _degree(scale: List[int], tonic: int, degree: int) -> int:
    octave, step = divmod(degree, len(scale))
    return 12 * octave + sorted((pc - tonic) % 12 for pc in scale)[step]


def _settle(pitch: int, pcs, scale, low: int, high: int, strong: bool) -> int:
    """La nota piu' vicina dell'accordo (sui tempi forti e nelle note tenute) o della scala sopra quell'accordo."""
    allowed = set(pcs) if strong else set(_scale_on(pcs, scale))
    pool = [m for m in range(low, high + 1) if m % 12 in allowed]
    return min(pool, key=lambda m: (abs(m - pitch), m)) if pool else pitch


def _pcs(span) -> List[int]:
    from .melody_generate import _chord_pcs
    return [pc % 12 for pc in _chord_pcs(span)]


def newwave_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                  comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end", "solo" (la parte strumentale) o la strofa. 'seed': il seme del tema
    per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end") else "solo" if role == "solo" else "verse"
    rng = random.Random(f"{theme}/newwave/{part}")
    scale = sorted({pc % 12 for pc in scale_pcs})
    reach = min(range_high, comfort_high) if comfort_high else range_high
    minor = (tonic + 4) % 12 not in scale
    home, top = 53 + (tonic - 53) % 12 if minor else 60 + tonic, 16 if part != "verse" else 10        # in minore la voce e' bassa, da baritono
    while home + top > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, scale, max(range_low, home - 3), reach)
    cells, first_cell = max(1, int(round(total / CELL))), 0
    if part == "chorus":
        (hook, answer), close = rng.choice(CHORUS_DARK if minor else CHORUS), rng.choice(CHORUS_CLOSE_DARK if minor else CHORUS_CLOSE)
        plan = [close if k % 4 == 3 or (k == cells - 1 and cells > 1) else (hook, answer)[k % 2] for k in range(cells)]
    elif part == "solo":
        first_cell = cells // 2 if cells >= 8 else cells - 1
        plan = [None] * first_cell + [(RISE + CHORUS[theme % len(CHORUS)])[(k + theme) % 4] for k in range(cells - first_cell - 1)] + [RISE[theme % 2]]
    else:
        order = rng.sample(range(len(VERSE)), len(VERSE))
        first, second, closing = VERSE[order[0]], VERSE[order[1]], rng.choice(VERSE_CLOSE)
        if turn % 2:                                       # la seconda strofa comincia uguale e poi cambia strada
            second, closing = VERSE[order[2]], VERSE_CLOSE[1 - VERSE_CLOSE.index(closing)]
        plan = [closing if k == cells - 1 and cells > 1 else (first, second)[k % 2] for k in range(cells)]
    notes: List[Tuple[float, float, int, bool]] = []
    for k, figure in enumerate(plan):
        for start, dur, degree in figure or ():
            t = k * CELL + start
            if t >= total - 1e-6 or role == "end" and t >= total - 4.0 - 1e-6:
                break
            dur = min(dur, total - t)
            pitch = _settle(home + _degree(scale, tonic, degree), _pcs(harmony.chord_at(t)), scale, harmony.low, harmony.high,
                            t % 4 < 1e-6 or dur >= 1.5)
            for span in harmony.chords:                    # una nota tenuta si ferma dove l'accordo nuovo non ce l'ha
                if t + 1e-6 < span.start_beat < t + dur - 1e-6 and pitch % 12 not in _pcs(span):
                    dur = span.start_beat - t
                    break
            if role == "end":
                dur = min(dur, total - 4.0 - t)
            notes.append((t, dur, pitch, False))
    if role == "end":                                      # l'ultima nota cade col colpo di tutti
        t = total - 4.0
        pcs = _pcs(harmony.chord_at(t))
        pitch = _settle(notes[-1][2] if notes else home + 7, [tonic % 12] if tonic % 12 in pcs else pcs, scale, harmony.low, harmony.high, True)
        notes.append((t, 1.0, pitch, False))
    return notes, harmony, [0.0], CELL


# ------------------------------------------------------------ la band

def _at(pc: int, low: int) -> int:
    return low + (pc - low) % 12


def _triad(span, low: int) -> List[int]:
    return [m for m in range(low, low + 12) if m % 12 in {span.root_pc % 12, (span.root_pc + 7) % 12 if (span.root_pc + 7) % 12 in _pcs(span)
                                                          else span.root_pc % 12, (span.root_pc + (span.third or 4)) % 12}]


def riff_events(chords, a: float, b: float, riff, scale, tonic: int, low: int, velocity: int, whole: bool = True) -> list:
    """Il riff di synth fra i beat 'a' e 'b': in giro continuo, o una volta sola da 'a' (la risposta al canto)."""
    from .bigband import _chord_at
    out, t0 = [], a
    home = _at(tonic, low)
    while t0 < b - 1e-6:
        for start, dur, degree in riff:
            t = t0 + start
            if t >= b - 1e-6:
                break
            pitch = _settle(home + _degree(scale, tonic, degree), _pcs(_chord_at(chords, t)), scale, home - 3, home + 19, t % 4 < 1e-6 or dur >= 1.5)
            out.append((t, min(dur, b - t), [pitch], velocity - (0 if start % 2 == 0 else 6)))
        if not whole:
            break
        t0 += CELL
    return out


def _bass(chords, total: float, pattern, velocity: int, scale, low: int = 28) -> list:
    """Il basso a crome; l'ultima croma prima di un accordo nuovo ci arriva per grado."""
    from .bigband import _chord_at
    out = []
    for k in range(int(round(total * 2))):
        t = 0.5 * k
        span = _chord_at(chords, t)
        root = _at(span.root_pc, low)
        step = pattern[k % 8]
        note = root + ((span.third or 4) if step == "3" else step)
        if step in (2, 14):
            note = _settle(note, _pcs(span), scale, low, low + 30, False)
        after = _chord_at(chords, t + 0.5)
        if after.root_pc != span.root_pc and k % 2 and t + 0.5 < total:
            goal = _at(after.root_pc, low)
            near = [m for m in range(goal - 2, goal + 3) if m != goal and m >= low and m % 12 in _scale_on(_pcs(span), scale)]
            note = min(near, key=lambda m: (abs(m - note), m)) if near else note
        out.append((t, 0.5, [note], velocity - (0 if k % 2 == 0 else 7)))
    return out


def _dry_bass(chords, total: float, figure, velocity: int) -> list:
    from .bigband import _chord_at
    out = []
    for bar in range(int(round(total / 4.0))):
        for slot, dur, step in figure:
            t = 4.0 * bar + slot / 4.0
            out.append((t, dur / 4.0, [_at(_chord_at(chords, t).root_pc, 28) + step], velocity - (0 if slot % 4 == 0 else 8)))
    return out


def _guitar(chords, total: float, kind: str, figure, velocity: int, low: int = 52) -> list:
    """La chitarra: "figura" (note smorzate con l'eco), "arpeggio", "nervosa" (bicordi secchi) o "aperta" (gli accordi)."""
    from .bigband import _chord_at
    out = []
    for bar in range(int(round(total / 4.0))):
        t0, cells = 4.0 * bar, {}
        tones = lambda t: [m for m in range(low, low + 24) if m % 12 in _pcs(_chord_at(chords, t))]
        if kind == "aperta":
            for slot, dur in figure:
                cells[slot] = (dur, _triad(_chord_at(chords, t0 + slot / 4.0), 55), velocity - (0 if slot == 0 else 6))
        elif kind == "arpeggio":
            for k, i in enumerate(figure):
                cells[2 * k] = (2, [tones(t0 + k / 2.0)[i]], velocity - (0 if k % 4 == 0 else 6))
        elif kind == "nervosa":
            for slot in figure:
                cells[slot] = (1, _triad(_chord_at(chords, t0 + slot / 4.0), 59)[:2], velocity - (0 if slot % 4 == 0 else 5))
        else:
            for slot, i in figure:
                cells[slot] = (1, [tones(t0 + slot / 4.0)[i + 1]], velocity - (0 if slot % 4 == 0 else 4))
            for slot, i in figure:                         # l'eco, una croma col punto dopo: solo dove c'e' posto
                if slot + 3 < 16 and slot + 3 not in cells:
                    cells[slot + 3] = (1, [tones(t0 + (slot + 3) / 4.0)[i + 1]], velocity - 28)
        out += [(t0 + slot / 4.0, dur / 4.0, notes, v) for slot, (dur, notes, v) in cells.items()]
    return out


def drums(bars: int, role: str, seed: int, dark: bool, nervous: bool, soft: int, fill_last: bool, last_chorus: bool, crash: bool,
          final: bool) -> str:
    """La drum machine: lo stesso disegno a ogni battuta, le stesse velocity, un fill solo all'ultima."""
    from .metal import _write
    song, rng = random.Random(f"{seed}/newwave"), random.Random(f"{seed}/{role}/{bars}/newwave")
    verse = "sedicesimi" if nervous else song.choice(("tribale", "marcia", "tom") if dark else ("macchina", "spezzata", "dritta"))
    chorus = song.choice(("macchina", "spezzata") if dark else ("aperta", "dritta") if not nervous else ("macchina", "spezzata"))
    if chorus == verse:
        chorus = "spezzata" if verse == "macchina" else "macchina" if dark else "aperta"
    cells = {}
    for bar in range(bars):
        last = bar == bars - 1
        if last and final:
            cells[16 * bar] = (4, "[crash kick]", 116)
            break
        if role == "solo":
            groove = "scheletro" if bar < bars // 4 else verse if bar < 3 * bars // 4 else chorus
        elif role in ("chorus", "end", "loop"):
            groove = chorus
        else:
            groove = "scheletro" if role == "intro" and bar < bars // 2 else verse
        hits = dict(_GROOVES[groove])
        fill = rng.choice(_FILLS) if last and fill_last else {}
        if fill:
            hits = {**{i: h for i, h in hits.items() if i < min(fill)}, **fill}
        if bar == 0 and crash or last_chorus and bar % 2 == 0:
            hits[0] = "kick crash"
        for i, names in hits.items():
            parts = names.split()
            if last_chorus and not dark and "snare" in parts and i not in fill:
                parts.append("clap")
            velocity = 110 if "snare" in parts else 104 if "kick" in parts else 92 if parts[0] in ("tom1", "tom2", "floor") else 72
            velocity = max(24, min(124, velocity - soft + (4 if last_chorus else 0)))
            cells[16 * bar + i] = (1, parts[0] if len(parts) == 1 else "[" + " ".join(parts) + "]", velocity)
    return _write(cells, bars)


def _make_room(events: list, sung: list, chords) -> list:
    """La voce bassa canta nell'ottava dell'accompagnamento: una nota a un semitono da lei le lascia il posto, passando (in un
    accordo) all'ottava accanto e (da sola) alla nota dell'accordo piu' vicina."""
    from .bigband import _chord_at
    out = []
    for t, dur, notes, velocity in events:
        voice = {n[2] for n in sung if n[0] < t + dur - 1e-6 and t < n[0] + n[1] - 1e-6}
        clear = lambda m: not any(abs(m - v) == 1 for v in voice)
        if len(notes) == 1:
            pcs = _pcs(_chord_at(chords, t))
            pool = [m for m in range(notes[0] - 12, notes[0] + 13) if m % 12 in pcs and clear(m)]
            kept = notes if clear(notes[0]) or not pool else [min(pool, key=lambda m: (abs(m - notes[0]), -m))]
        else:
            kept = sorted({next((m for m in (n, n + 12, n - 12) if clear(m)), n) for n in notes})
        out.append((t, dur, kept, velocity))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, last_chorus: bool = False,
         fill_last: bool = True, crash: bool = False, final: float = 0.0) -> Dict[str, str]:
    """Le parti riscritte di una sezione. 'final': quanti beat dura il colpo che chiude il brano (0: la sezione non lo chiude)."""
    from .bigband import _chord_at, _gaps, _melody_notes, _write
    from .blues import _keep
    free = lambda part: bodies.get(part) and not (c["parts"].get(part) or {}).get("style")
    nervous, scale = is_nervous(c), sorted(pc % 12 for pc in scale_pcs)
    dark = c["styles"].get("bass") == "riff8"
    minor = (tonic + 4) % 12 not in scale
    down = {"light": 12, "normal": 5}.get(level, 0)
    loud = role in ("chorus", "end", "loop")
    made: Dict[str, str] = {}
    sung = _melody_notes(bodies.get("melody") or "") or []

    def since(events: list, start: float) -> list:
        """Nella parte strumentale ogni strumento entra al suo turno, nell'introduzione a meta'."""
        return [e for e in events if e[0] >= start - 1e-6]
    quarter = 4.0 * max(1, round(total / 16.0))
    entry = {"bass": quarter, "comp2": 2 * quarter, "comp": 3 * quarter, "pad": 3 * quarter} if role == "solo" else (
        {"bass": 4.0 * (int(total / 4) // 2), "comp": 4.0 * (int(total / 4) // 2), "pad": 0.0 if dark else 4.0 * (int(total / 4) // 2)} if role == "intro" else {})

    if free("bass"):
        rng = random.Random(f"{c['seeds']['bass']}/newwave")
        if nervous:
            events = _dry_bass(chords, total, rng.choice(DRY), 104 - down)
        else:
            calm, full = rng.choice(sorted(MELODIC if dark else PULSES)), rng.choice(sorted(PULSES))
            if calm == full:
                full = "ottave" if calm != "ottave" else "spinta"
            events = _bass(chords, total, (PULSES if loud else MELODIC if dark else PULSES)[full if loud else calm], 102 - down, scale,
                           MELODIC_LOW if dark and not loud else 28)
            from .riprese import run_up                    # quando la sezione torna, il basso corre verso l'accordo dopo
            events = run_up(events, chords, scale, c.get("_turn", 0), total, sung)
        made["bass"] = (events, 16 if nervous else 8, 28)
    if free("comp") and "Guitar" in c["instruments"]["comp"]:
        rng = random.Random(f"{c['seeds']['comp']}/newwave")
        kind = "aperta" if loud else "nervosa" if nervous else "arpeggio" if dark else "figura"
        figure = {"aperta": OPEN, "nervosa": NERVOUS, "arpeggio": ARPEGGIOS, "figura": FIGURES}
        picks = {k: rng.choice(v) for k, v in sorted(figure.items())}
        made["comp"] = (_guitar(chords, total, kind, picks[kind], (78 if kind == "nervosa" else 90) - down, 57 if minor else 52), 16, 55)
    if free("comp2"):
        rng = random.Random(f"{c['seeds']['comp2']}/newwave")
        riff = rng.choice(RIFFS_DARK if minor else RIFFS_BRIGHT)
        if role in ("intro", "solo", "fade"):
            made["comp2"] = (riff_events(chords, 0.0, total, riff, scale, tonic, 60, 100 - down), 8, 60)
        elif loud and not last_chorus and role != "end":
            changes = sorted({4.0 * b for b in range(int(total / 4))} | {s.start_beat for s in chords if s.start_beat < total})
            made["comp2"] = ([(a, b - a, _triad(_chord_at(chords, a), 57), 76 - down) for a, b in zip(changes, changes[1:] + [total])], 8, 57)
        elif loud:                                         # l'ultimo ritornello: il riff sotto la voce, con l'accordo
            events = riff_events(chords, 0.0, total, riff, scale, tonic, 48, 100 - down)
            made["comp2"] = ([(t, d, n + [m for m in _triad(_chord_at(chords, t), 57) if m > n[0] + 2], v) for t, d, n, v in events], 8, 57)
        else:
            events = []
            for a, b in _gaps(sung, total, 4.0) if sung else [(0.0, total)]:
                if b - a >= 2.0 - 1e-6:
                    events += riff_events(chords, a, min(b, a + 4.0), riff, scale, tonic, 60, 94 - down, whole=False)
            made["comp2"] = (events, 8, 60) if events else ([], 8, 60)
    if free("pad"):                                        # gli archi sintetici: quinte aperte con la nona, nel ritornello la triade
        changes = sorted({4.0 * b for b in range(int(total / 4))} | {s.start_beat for s in chords if s.start_beat < total})
        held = []
        for a, b in zip(changes, changes[1:] + [total]):
            span = _chord_at(chords, a)
            root = _at(span.root_pc, 43 if minor else 55)
            ninth = [root + 14 - 12 * (root > 60)] if (span.root_pc + 2) % 12 in scale else []
            fifth = [root + 7] if (span.root_pc + 7) % 12 in _pcs(span) else []
            notes = _triad(span, 60) if loud and not minor else [root] + fifth + (_triad(span, 55) if loud else ninth)
            if minor:                                      # la nota ferma in alto: la quinta del tono, la stessa su ogni accordo
                still = _at(tonic + 7, 67)
                if not any((still - pc) % 12 in (1, 11) for pc in _pcs(span)):
                    notes = notes + [still]
            held.append((a, b - a, notes, 104 - down))
        made["pad"] = (held, 8, 60)
    out: Dict[str, str] = {}
    for part, (events, grid, low) in made.items():
        events = since(events, entry.get(part, 0.0))
        if final:
            span = _chord_at(chords, total - 4.0)
            notes = [_at(span.root_pc, 28)] if part == "bass" else _triad(span, low)
            events = [(t, min(d, total - 4.0 - t), n, v) for t, d, n, v in events if t < total - 4.0 - 1e-6] + [(total - 4.0, final, notes, 104)]
        if minor and part != "bass":
            events = _make_room(events, sung, chords)
        out[part] = _write(events, total, grid) if events else ""
    if final:                                              # tappeti e fiati si fermano con gli altri
        for part in (p for p in ("pad", "horn") if p not in made):
            text = _keep(bodies[part], [(total - 4.0, final, _triad(_chord_at(chords, total - 4.0), 60), 80)], [(total - 4.0, total)]) if free(part) else None
            if text:
                out[part] = text
    if free("drums"):
        out["drums"] = drums(int(round(total / 4.0)), role, c["seeds"]["drums"], dark, nervous, down // 2, fill_last, last_chorus, crash, bool(final))
    return out
