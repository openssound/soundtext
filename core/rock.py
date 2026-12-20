"""Il rock dei brani rapidi: tre modi, secondo l'atmosfera.

- il riff (tesa, epica, oscura, drammatica, grintosa): una figura di chitarra sulla scala blues, diversa per ogni brano, che il
  basso raddoppia e la cassa segue; il ritornello si apre sui power chord;
- l'inno (allegra, energica, festosa, avventurosa): accordi pieni che si appoggiano sulla quarta sospesa, basso a crome;
- la ballata (malinconica): l'arpeggio pulito da solo, la band che entra a strati, le chitarre distorte dal ritornello in poi.

Prima c'erano accordi a quarti o a crome con le settime del pop, senza una figura da riconoscere, e strofe e ritornelli uguali.
La voce canta frasi corte e lascia il buco, dove la seconda chitarra (o l'organo) risponde; l'assolo cresce per registro.
"""

import random
from typing import Dict, List, Optional, Tuple

from .grunge import _guitars, _riff_bass, _span_at, _verse_bass, riff_attacks
from .metal import _token, _write as _write_cells
from .newwave import _at, _degree, _make_room, _pcs, _settle

CELL = 8.0

# i riff: (sedicesimo, durata, semitoni sopra la fondamentale) su due battute; le note estranee alla scala si accomodano
RIFFS = {
    "salita": ((0, 3, 0), (3, 1, 0), (4, 2, 3), (6, 2, 5), (8, 4, 0), (12, 2, -2), (14, 2, 0),
               (16, 3, 0), (19, 1, 0), (20, 2, 3), (22, 2, 5), (24, 2, 7), (26, 2, 5), (28, 4, 3)),
    "caduta": ((0, 2, 12), (2, 2, 10), (4, 2, 7), (6, 4, 5), (10, 2, 3), (12, 4, 0),
               (16, 2, 12), (18, 2, 10), (20, 2, 7), (22, 4, 5), (26, 2, 7), (28, 4, 0)),
    "passo": ((0, 2, 0), (2, 2, 0), (4, 2, 7), (6, 2, 5), (8, 2, 0), (10, 2, 0), (12, 2, 3), (14, 2, 5),
              (16, 2, 0), (18, 2, 0), (20, 2, 7), (22, 2, 5), (24, 2, 3), (26, 2, 0), (28, 4, -2)),
    "levare": ((0, 2, 0), (3, 3, 0), (6, 2, 3), (8, 2, 5), (11, 3, 3), (14, 2, 0),
               (16, 2, 0), (19, 3, 0), (22, 2, 3), (24, 2, 5), (26, 2, 6), (28, 4, 7)),
    "martello": ((0, 1, 0), (1, 1, 0), (2, 2, 0), (4, 2, 10), (6, 2, 12), (8, 1, 0), (9, 1, 0), (10, 2, 0), (12, 2, 7), (14, 2, 5),
                 (16, 1, 0), (17, 1, 0), (18, 2, 0), (20, 2, 10), (22, 2, 12), (24, 2, 7), (26, 2, 5), (28, 4, 3)),
    "largo": ((0, 6, 0), (6, 2, 3), (8, 6, 5), (14, 2, 3), (16, 6, 0), (22, 2, -2), (24, 4, 3), (28, 4, 5)),
    "domanda": ((0, 2, 0), (2, 2, 3), (4, 4, 5), (12, 2, 5), (14, 2, 3), (16, 2, 0), (18, 2, 3), (20, 4, 7), (28, 2, 5), (30, 2, 3)),
    "boogie": ((0, 2, 0), (2, 2, 7), (4, 2, 10), (6, 2, 7), (8, 2, 12), (10, 2, 7), (12, 2, 10), (14, 2, 7),
               (16, 2, 0), (18, 2, 7), (20, 2, 10), (22, 2, 7), (24, 4, 5), (28, 4, 3)),
}
# i power chord del ritornello (i segni di core.metal); la seconda battuta porta al giro dopo
CHORDS = (("X-----X-X---X-x-", "X-----X-X-X-X---"), ("X---X---X-X-X---", "X---X---X---x-X-"), ("X-x-X-x-X-x-X-X-", "X-x-X-x-X---X---"),
          ("X-------X-----X-", "X-------X---X---"), ("X-----X-----X---", "X-----X-----X-X-"))
# l'inno: A l'accordo pieno, S la sua quarta sospesa
ANTHEM = (("A---A-S-A---..A-", "A---A-S-A-S-A---"), ("A-----S-A---....", "A-----S-A-A-S-A-"), ("A-A-..A-S---A---", "A-A-..A-S-A-....")  ,
          ("A---..S-A---..A-", "A---..S-A---A-A-"))
# la ballata: quale nota dell'accordo, a crome, su una battuta
PICKS = ((0, 2, 3, 4, 3, 2, 3, 2), (0, 2, 3, 2, 4, 2, 3, 2), (0, 1, 2, 3, 4, 3, 2, 1), (0, 2, 4, 3, 2, 4, 3, 2))
# le risposte nei buchi della voce: (croma, durata, semitoni sopra la tonica) della scala blues
LICKS = (((0, 1, 7), (1, 1, 10), (2, 2, 12)), ((0, 1, 15), (1, 1, 12), (2, 1, 10), (3, 1, 7)), ((0, 1, 12), (1, 1, 10), (2, 2, 7)),
         ((0, 2, 10), (2, 1, 12), (3, 1, 15)), ((0, 1, 5), (1, 1, 6), (2, 2, 7)))
BASS = {"crome": (0, 0, 0, 0, 0, 0, 0, 0), "ottava": (0, 0, 0, 12, 0, 0, 7, 7), "giro": (0, 0, 7, 7, 0, 0, "3", 2), "spinta": (0, 0, 0, 0, 7, 7, 10, 7)}

# la voce: (inizio, durata, grado), in quarti, su due battute. La strofa: frasi corte, poi il buco
VERSE = (
    ((0.0, 1.0, 4), (1.0, 0.5, 4), (1.5, 0.5, 3), (2.0, 1.0, 2), (3.0, 0.5, 1), (3.5, 1.5, 0)),
    ((0.0, 0.5, 2), (0.5, 0.5, 3), (1.0, 1.0, 4), (2.0, 0.5, 4), (2.5, 0.5, 3), (3.0, 2.0, 2)),
    ((0.0, 1.5, 4), (1.5, 0.5, 3), (2.0, 0.5, 2), (2.5, 0.5, 3), (3.0, 0.5, 2), (3.5, 1.5, 0)),
    ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 3), (1.5, 1.5, 4), (3.0, 0.5, 3), (3.5, 1.5, 2)),
    ((0.0, 1.0, 4), (1.0, 0.5, 4), (1.5, 0.5, 6), (2.0, 1.5, 4), (3.5, 0.5, 3), (4.0, 1.0, 2)),
)
VERSE_CLOSE = (
    ((0.0, 1.0, 2), (1.0, 0.5, 2), (1.5, 0.5, 3), (2.0, 1.5, 4), (3.5, 0.5, 5), (4.0, 2.5, 6)),
    ((0.0, 0.5, 4), (0.5, 0.5, 3), (1.0, 1.0, 4), (2.0, 1.0, 5), (3.0, 1.0, 6), (4.0, 2.5, 4)),
)
CHORUS = (
    (((0.0, 2.0, 7), (2.0, 0.5, 6), (2.5, 1.5, 4), (4.0, 1.0, 5), (5.0, 1.0, 4), (6.0, 1.5, 2)),
     ((0.0, 2.0, 7), (2.0, 0.5, 6), (2.5, 1.5, 4), (4.0, 1.0, 5), (5.0, 2.5, 6))),
    (((0.0, 1.0, 4), (1.0, 1.0, 6), (2.0, 2.0, 7), (4.0, 1.5, 7), (5.5, 0.5, 6), (6.0, 1.5, 4)),
     ((0.0, 1.0, 4), (1.0, 1.0, 6), (2.0, 2.0, 7), (4.0, 1.0, 8), (5.0, 2.5, 7))),
    (((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 1.0, 8), (2.0, 1.5, 7), (4.0, 0.5, 6), (4.5, 0.5, 6), (5.0, 0.5, 5), (5.5, 2.0, 4)),
     ((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 1.0, 8), (2.0, 1.5, 9), (4.0, 1.0, 8), (5.0, 2.5, 7))),
    (((0.0, 3.0, 9), (3.0, 1.0, 8), (4.0, 2.5, 7), (6.5, 0.5, 6), (7.0, 0.5, 5)),
     ((0.0, 3.0, 9), (3.0, 1.0, 8), (4.0, 3.0, 7))),
)
CHORUS_CLOSE = (
    ((0.0, 1.5, 9), (1.5, 0.5, 8), (2.0, 1.5, 7), (3.5, 0.5, 6), (4.0, 1.0, 4), (5.0, 2.5, 7)),
    ((0.0, 1.0, 7), (1.0, 1.0, 6), (2.0, 1.0, 4), (3.0, 1.0, 3), (4.0, 3.0, 0)),
)
# l'assolo, in gradi della scala blues senza la nota blu (cinque per ottava): due battute a frase
SOLO = (
    ((0.0, 1.5, 5), (1.5, 0.5, 4), (2.0, 0.5, 5), (2.5, 1.0, 3), (4.0, 0.5, 2), (4.5, 0.5, 3), (5.0, 0.5, 4), (5.5, 1.5, 5)),
    ((0.0, 0.5, 5), (0.5, 0.5, 6), (1.0, 1.0, 7), (2.0, 0.5, 6), (2.5, 0.5, 5), (3.0, 0.5, 6), (3.5, 2.0, 5), (6.0, 0.5, 4), (6.5, 0.5, 5)),
    ((0.0, 0.5, 7), (0.5, 0.5, 6), (1.0, 0.5, 5), (1.5, 0.5, 7), (2.0, 0.5, 6), (2.5, 0.5, 5), (3.0, 1.0, 4), (4.0, 1.0, 5), (5.0, 2.0, 3)),
    ((0.0, 2.0, 7), (2.0, 0.5, 8), (2.5, 0.5, 7), (3.0, 0.5, 6), (3.5, 0.5, 7), (4.0, 2.5, 5)),
)
SOLO_CLIMB = ((0.0, 0.5, 5), (0.5, 0.5, 6), (1.0, 0.5, 7), (1.5, 0.5, 6), (2.0, 0.5, 7), (2.5, 0.5, 8), (3.0, 0.5, 9), (3.5, 0.5, 8),
              (4.0, 0.5, 9), (4.5, 3.0, 10))

_FILLS = (
    {8: "snare", 9: "snare", 10: "tom1", 11: "tom1", 12: "tom2", 13: "tom2", 14: "floor", 15: "floor"},
    {10: "snare", 12: "tom1", 13: "tom1", 14: "floor", 15: "floor"},
    {12: "snare", 13: "snare", 14: "tom1", 15: "floor"},
    {8: "snare kick", 11: "snare kick", 14: "snare", 15: "snare"},
)
_KICKS = ((0, 8, 10), (0, 7, 8), (0, 6, 10), (0, 8, 11), (0, 3, 8, 10))


def kind_of(c: dict) -> str:
    """Il modo del brano: "ballata", "inno" o "riff"."""
    return "ballata" if c["mood"] == "malinconica" else "inno" if c["mood"] in ("allegra", "energica", "festosa", "avventurosa") else "riff"


def riff_of(comp_seed: int) -> Tuple[str, tuple]:
    name = random.Random(f"{comp_seed}/rock").choice(sorted(RIFFS))
    return name, RIFFS[name]


def _seven(scale_pcs, tonic: int) -> List[int]:
    """La scala di sette note del modo del brano (quella del genere ne ha sei, con la nota blu)."""
    steps = (0, 2, 3, 5, 7, 8, 10) if (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs} else (0, 2, 4, 5, 7, 9, 10)
    return sorted((tonic + s) % 12 for s in steps)


# ------------------------------------------------------------ la voce e l'assolo

def rock_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end", "solo" o la strofa. 'seed': il seme del tema per otto, piu' quante
    volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end", "loop") else "solo" if role == "solo" else "verse"
    rng = random.Random(f"{theme}/rock/{part}")
    scale = _seven(scale_pcs, tonic)
    minor = (tonic + 3) % 12 in scale
    five = [(tonic + s) % 12 for s in ((0, 3, 5, 7, 10) if minor else (0, 2, 4, 7, 9))]
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 55 + (tonic - 55) % 12
    while home + 17 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, scale, max(range_low, home - 5), reach)
    cells = max(1, int(round(total / CELL)))
    stop = total - 4.0 if role == "end" else total
    degrees = scale
    if part == "chorus":
        (hook, answer), close = rng.choice(CHORUS), rng.choice(CHORUS_CLOSE)
        if turn:                                           # dal secondo ritornello: il gancio resta, la terza frase e la chiusa cambiano
            close = CHORUS_CLOSE[(CHORUS_CLOSE.index(close) + turn) % len(CHORUS_CLOSE)]
        third = CHORUS[([h for h, _a in CHORUS].index(hook) + turn) % len(CHORUS)][0]
        plan = [close if k % 4 == 3 or (k == cells - 1 and cells > 1) else third if k % 4 == 2 else (hook, answer)[k % 2] for k in range(cells)]
    elif part == "solo":                                   # una frase, la stessa variata, un'altra, la salita fino in cima
        degrees = five
        order = rng.sample(range(len(SOLO)), len(SOLO))
        plan = [SOLO_CLIMB if k == cells - 1 else SOLO[order[(k // 2) % len(order) if k % 4 < 2 else (k // 2 + 1) % len(order)]] for k in range(cells)]
    else:
        order = rng.sample(range(len(VERSE)), len(VERSE))
        first, second = VERSE[order[0]], VERSE[order[1 + turn % 2]]
        plan = [rng.choice(VERSE_CLOSE) if k == cells - 1 and cells > 1 else (first, second)[k % 2] for k in range(cells)]
    notes: List[Tuple[float, float, int, bool]] = []
    for k, figure in enumerate(plan):
        for start, dur, degree in figure:
            t = k * CELL + start
            if t >= stop - 1e-6:
                break
            dur = min(dur, stop - t)
            pcs = _pcs(harmony.chord_at(t))
            # i gradi dell'assolo stanno nelle cinque note; le note forti passano sull'accordo
            pitch = _settle(home + _degree(degrees, tonic, degree), pcs, scale, harmony.low, harmony.high, t % 4 < 1e-6 or dur >= 1.5)
            for span in harmony.chords:
                if t + 1e-6 < span.start_beat < t + dur - 1e-6 and pitch % 12 not in _pcs(span):
                    dur = span.start_beat - t
                    break
            notes.append((t, dur, pitch, False))
    if role == "end":
        pcs = _pcs(harmony.chord_at(stop))
        pitch = _settle(home + 7, [tonic % 12] if tonic % 12 in pcs else pcs, scale, harmony.low, harmony.high, True)
        notes.append((stop, 3.0, pitch, False))
    return notes, harmony, [0.0], CELL


# ------------------------------------------------------------ la band

def riff_notes(chords, bars: int, riff, scale: List[int], low: int = 40) -> list:
    """[(sedicesimo, durata, nota)] del riff, spostato sulla fondamentale di ogni accordo; un accordo nuovo ferma la nota."""
    out = []
    for at0 in range(0, 16 * bars, 32):
        for start, dur, step in riff:
            at = at0 + start
            if at >= 16 * bars:
                break
            span = _span_at(chords, at / 4.0)
            change = next((int(round(4 * s.start_beat)) for s in chords if at < 4 * s.start_beat - 1e-6 < at + dur - 1e-6), None)
            root = _at(span.root_pc, low)
            note = root + step if step in (0, 12) else _settle(root + step, _pcs(span), scale, low - 2 if low > 40 else low, low + 30, False)
            out.append((at, min(dur, (change or 10 ** 6) - at, 16 * bars - at), note))
    return out


def _chord_cells(attacks, sung, velocity: int) -> dict:
    """L'inno: l'accordo pieno (A) o sospeso (S) nel registro della chitarra."""
    cells = {}
    for at, dur, sign, span in attacks:
        root = _at(span.root_pc, 43)
        third = 5 if sign == "S" else (span.third or 4)
        notes = [root, root + 7, root + 12, root + 12 + third]
        voice = {n[2] for n in sung if n[0] < (at + dur) / 4.0 - 1e-6 and at / 4.0 < n[0] + n[1] - 1e-6}
        kept = [m for m in notes if m == root or not any(abs(m - v) == 1 for v in voice)]
        cells[at] = (dur, "[" + " ".join(_token(m) for m in kept) + "]" if len(kept) > 1 else _token(root), velocity - (0 if at % 8 == 0 else 7))
    return cells


def _anthem_attacks(chords, bars: int, pattern, ring: bool) -> list:
    out = []
    for bar in range(bars):
        text = "A" + "-" * 15 if ring and bar == bars - 1 else pattern[bar % 2]
        slot = 0
        while slot < 16:
            if text[slot] in "AS":
                end = slot + 1
                while end < 16 and text[end] == "-":
                    end += 1
                a, b = 16 * bar + slot, 16 * bar + end
                cuts = [a, *(int(round(4 * s.start_beat)) for s in chords if a < 4 * s.start_beat < b), b]
                out += [(x, y - x, text[slot] if x == a else "A", _span_at(chords, x / 4.0)) for x, y in zip(cuts, cuts[1:])]
                slot = end
            else:
                slot += 1
    return out


def _arpeggio(chords, total: float, pick, velocity: int) -> list:
    out = []
    for k in range(int(round(total * 2))):
        span = _span_at(chords, 0.5 * k)
        root = _at(span.root_pc, 43)
        tones = [root] + [m for m in range(root + 5, root + 28) if m % 12 in {span.root_pc % 12, (span.root_pc + 7) % 12,
                                                                             (span.root_pc + (span.third or 4)) % 12}]
        out.append((0.5 * k, 0.5, [tones[pick[k % 8]]], velocity - (0 if k % 4 == 0 else 8)))
    return out


def _held(chords, total: float, low: int, velocity: int, power: bool = False) -> list:
    """Gli accordi tenuti: la triade (l'organo) o il power chord (la chitarra distorta della ballata)."""
    changes = sorted({4.0 * b for b in range(int(total / 4))} | {s.start_beat for s in chords if s.start_beat < total})
    out = []
    for a, b in zip(changes, changes[1:] + [total]):
        span = _span_at(chords, a)
        root = _at(span.root_pc, low)
        out.append((a, b - a, [root, root + 7, root + 12] if power else
                    sorted(_at((span.root_pc + s) % 12, low) for s in (0, span.third or 4, 7)), velocity))
    return out


def _licks(chords, sung, total: float, tonic: int, scale, seed, velocity: int) -> list:
    """La seconda chitarra risponde alla voce: una frase corta in ogni buco di almeno due quarti."""
    from .bigband import _gaps
    rng, out = random.Random(seed), []
    home = _at(tonic, 55)
    pair = rng.sample(LICKS, 2)
    for n, (a, b) in enumerate(g for g in _gaps(sung, total, 4.0) if g[1] - g[0] >= 2.0 - 1e-6):
        start = b - 2.0                                    # appoggiata alla frase che arriva
        for croma, dur, step in pair[n % 2]:
            t = start + 0.5 * croma
            out.append((t, 0.5 * dur, [_settle(home + step, _pcs(_span_at(chords, t)), scale, 52, 81, croma == 0)], velocity))
    return out


def drums(bars: int, role: str, seed: int, kicks_at, stage: str, down: int, fill_last: bool, last_chorus: bool, crash: bool,
          first: int = 0, ring: bool = False, turn: int = 0) -> dict:
    """La batteria. 'stage': "piano" (la ballata che comincia: cassa, bacchetta sul bordo e charleston), "strofa" (charleston
    chiuso) o "forte" (ride o piatto aperto). 'kicks_at': i sedicesimi della cassa, se segue il riff."""
    song, rng = random.Random(f"{seed}/rock"), random.Random(f"{seed}/{role}/{bars}/{turn}/rock")
    kicks, launch = song.choice(_KICKS), song.choice(_FILLS)
    hand = song.choice(("ride", "hihat_open")) if stage == "forte" else "hihat"
    cells: dict = {}
    for bar in range(first, bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (16, "[crash kick]", 116)
            break
        fill = launch if bar == bars - 1 and fill_last and stage != "piano" or bar == bars - 1 and fill_last and role == "verse" else (
            rng.choice(_FILLS) if bar % 8 == 7 and stage == "forte" else {})
        start = min(fill, default=16)
        for i in range(16):
            at, names, velocity = 16 * bar + i, [], 70
            if i >= start:
                names, velocity = fill.get(i, "").split(), 108
            else:
                snare = i in (4, 12)
                kick = not snare and (at in kicks_at or i == 0 if kicks_at else i in (kicks if stage != "piano" else (0, 10)))
                if kick:
                    names.append("kick")
                    velocity = 102
                if snare:
                    names.append("rimshot" if stage == "piano" else "snare")
                    velocity = 92 if stage == "piano" else 112
                if i == 0 and (crash and bar == first or stage == "forte" and bar % 4 == 0 or last_chorus and bar % 2 == 0):
                    names.append("crash")
                elif i % 2 == 0 and (stage != "forte" or hand == "ride" or last_chorus or i % 4 == 0):
                    names.append(hand)
            if names:
                cells[at] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]",
                             max(24, min(124, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'turn': quante strofe sono passate; 'opened': un ritornello c'e'
    gia' stato (la ballata non torna piu' piano come all'inizio); 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    if "Guitar" not in c["instruments"].get("comp", ""):
        return {}                                          # un altro organico: restano le parti scritte dagli stili
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    kind, scale, bars = kind_of(c), _seven(scale_pcs, tonic), int(round(total / 4.0))
    loud = role in ("chorus", "end", "loop", "solo")
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 6, "normal": 3}.get(level, 0) if loud else 8 if kind == "ballata" else 14
    pick = lambda part, pool: random.Random(f"{c['seeds'][part]}/rock/{kind}").choice(pool)
    out: Dict[str, str] = {}
    first = bars // 2 if role == "intro" and bars >= 2 else 0           # l'introduzione: la chitarra da sola, poi la band
    later = lambda cells: {at: cell for at, cell in cells.items() if at >= 16 * first}
    text = lambda cells: _write_cells(cells, bars) if cells else ""
    late = lambda events: [e for e in events if e[0] >= 4.0 * first - 1e-6]
    line = lambda events, grid=8: _write(events, total, grid) if events else ""
    kicks_at: set = set()
    pattern = BASS[pick("bass", sorted(BASS))]
    last_bar = [(total - 4.0, 4.0)] if ring else []

    def closed(events: list, notes) -> list:
        """Nell'ultima battuta del brano resta l'accordo tenuto."""
        return events if not last_bar else [e for e in events if e[0] < total - 4.0 - 1e-6] + [(total - 4.0, 4.0, notes, events[0][3])]
    end_root = _span_at(chords, total - 4.0).root_pc

    if kind == "ballata":
        stage = "forte" if loud else "strofa" if opened or role == "bridge" else "piano"
        if free("comp"):
            events = _arpeggio(chords, total, PICKS[(PICKS.index(pick("comp", PICKS)) + turn) % len(PICKS)], 92 - down)
            root = _at(end_root, 43)
            out["comp"] = line(closed(_make_room(events, sung, chords), [root, root + 7, root + 12, root + 12 + (_span_at(chords, total).third or 4)]))
        if free("comp2"):
            if not loud:
                out["comp2"] = ""
            elif last_chorus or role == "solo":
                attacks = riff_attacks(chords, bars, pick("comp2", CHORDS), scale, 0, ring)
                out["comp2"] = text(_guitars(attacks, sung, down, False)[0])
            else:
                attacks = riff_attacks(chords, bars, ("X" + "-" * 15,) * 2, scale, 0, ring)
                out["comp2"] = text(_guitars(attacks, sung, down, False)[0])
        if free("pad"):
            out["pad"] = line(_make_room(_held(chords, total, 55, 84 - down), sung, chords)) if loud or stage == "strofa" else ""
        if free("bass"):
            if stage == "piano":
                events = [(a, d, [_at(_span_at(chords, a).root_pc, 28)], 92 - down) for a, d, _n, _v in _held(chords, total, 40, 0)]
                out["bass"] = line(late(events))
            else:
                out["bass"] = line(closed(_verse_bass(chords, total, pattern, 100 - down // 2, scale), [_at(end_root, 28)]))
    else:
        stage = "forte" if loud else "strofa"
        riffing = kind == "riff" and role in ("intro", "verse", "solo", "fade", "bridge")
        if riffing:
            _name, riff = riff_of(c["seeds"]["comp"])
            notes = riff_notes(chords, bars, riff, scale)
            main = {at: (dur, _token(note) if dur < 3 or role == "verse" else f"[{_token(note)} {_token(note + 7)}]",
                         (106 if at % 4 == 0 else 98) - down) for at, dur, note in notes}
            if turn and role == "verse":                   # la strofa che torna: in fondo a ogni frase la chitarra sale all'ottava
                main = {at: (d, _token(note + 12) if at % 64 >= 56 else main[at][1], main[at][2]) for at, d, note in notes}
            kicks_at = {at for at, _d, _n in notes if at % 16 not in (4, 12) and at % 2 == 0}
            low = {at: (dur, _token(note - 12), (102 if at % 4 == 0 else 95) - down // 2) for at, dur, note in notes}
        elif kind == "riff":
            mine = pick("comp", CHORDS)
            attacks = riff_attacks(chords, bars, (mine[0], CHORDS[(CHORDS.index(mine) + turn) % len(CHORDS)][1]), scale, 0, ring)
            main = _guitars(attacks, sung, down, False)[0]
            kicks_at = {at for at, _d, sign, _r in attacks if sign != "x"}
            low = _riff_bass(attacks, down)
        else:
            patterns = random.Random(f"{c['seeds']['comp']}/rock/inno").sample(ANTHEM, 3)
            attacks = _anthem_attacks(chords, bars, patterns[2 * (turn % 2) if not loud or role == "solo" else 1 + turn % 2], ring)
            main = _chord_cells(attacks, sung, 104 - down)
            low = None
        if free("comp"):
            out["comp"] = text(main)
        if free("bass"):
            if low is None or kind == "riff" and loud and role != "solo":
                events = closed(_verse_bass(chords, total, pattern, 104 - down // 2, scale), [_at(end_root, 28)])
                out["bass"] = line(late(events))
            else:
                out["bass"] = text(later(low))
        if free("comp2"):
            if loud:
                out["comp2"] = line(_make_room(_held(chords, total, 55, 88 - down), sung, chords))
            elif role == "verse":
                out["comp2"] = line(_licks(chords, sung, total, tonic, scale, f"{c['seeds']['comp2']}/{turn}/rock", 96))
            else:
                out["comp2"] = ""
    if free("drums"):
        start = first if kind != "ballata" else bars if role == "intro" else bars // 2 if stage == "piano" and role == "verse" else 0
        hits = drums(bars, role, c["seeds"]["drums"], kicks_at, stage, down // 2, fill_last, last_chorus, crash or role == "intro",
                     start, ring, turn)
        out["drums"] = text(hits)
    return out
