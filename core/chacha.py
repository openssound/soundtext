"""Il cha-cha-cha dei brani rapidi: il montuno del pianoforte, il coro a botta e risposta con i fiati, la chiusa «cha-cha-cha».

  - il pianoforte ripete una figura sincopata di due battute: un'ottava che cammina fra le note vicine dell'accordo e, fra un
    colpo e l'altro, le due note in mezzo; rada nella strofa, piena nel resto;
  - il ritornello e' un coro: una frase corta, uguale ogni due battute, e nel buco rispondono i fiati; l'introduzione annuncia il
    coro, l'ultimo ritornello lo armonizza;
  - il montuno (l'assolo dei brani lunghi): il solista parte raccolto e sale; a meta' entra il riff dei fiati, sempre uguale;
  - la chiusa: tutti insieme sul quarto tempo, sul suo levare e sul primo della battuta dopo, poi silenzio.

Le figure sono di due battute, in semitoni sopra la tonica; le note che pesano vanno sull'accordo (core.rocknroll._Singer).
"""

import random
from fractions import Fraction
from typing import Dict, List, Optional, Tuple

from .rocknroll import CELL, _Singer
from .ska import SOLO_RUN, SOLO_TOP, _answers, _block, _harmonized, _inside

# il coro: cinque beat, poi tocca ai fiati
CORO = (
    ((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 1.0, 9), (2.0, 0.5, 7), (2.5, 0.5, 5), (3.0, 0.5, 4), (3.5, 1.5, 7)),
    ((0.0, 1.0, 12), (1.0, 0.5, 11), (1.5, 1.0, 9), (2.5, 0.5, 7), (3.0, 0.5, 9), (3.5, 1.5, 7)),
    ((0.5, 0.5, 7), (1.0, 0.5, 9), (1.5, 0.5, 11), (2.0, 1.0, 12), (3.0, 0.5, 11), (3.5, 0.5, 9), (4.0, 1.0, 7)),
    ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 1.0, 7), (2.0, 0.5, 7), (2.5, 0.5, 9), (3.0, 0.5, 7), (3.5, 1.5, 5)),
)
CORO_CLOSE = (
    ((0.0, 0.5, 7), (0.5, 0.5, 9), (1.0, 0.5, 11), (1.5, 1.0, 12), (2.5, 0.5, 11), (3.0, 0.5, 9), (3.5, 0.5, 11), (4.0, 1.0, 12)),
    ((0.0, 1.0, 12), (1.0, 0.5, 11), (1.5, 0.5, 9), (2.0, 1.0, 7), (3.0, 0.5, 9), (3.5, 0.5, 11), (4.0, 1.0, 12)),
)
VERSE = (
    ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 1.0, 4), (2.0, 0.5, 5), (2.5, 1.0, 4), (3.5, 0.5, 2), (4.0, 0.5, 4), (4.5, 0.5, 2), (5.0, 1.0, 0)),
    ((0.5, 0.5, 4), (1.0, 0.5, 5), (1.5, 1.0, 7), (2.5, 0.5, 5), (3.0, 0.5, 4), (3.5, 0.5, 5), (4.0, 0.5, 4), (4.5, 1.5, 2)),
    ((0.0, 1.0, 7), (1.0, 0.5, 5), (1.5, 0.5, 4), (2.0, 0.5, 5), (2.5, 1.0, 7), (3.5, 0.5, 9), (4.0, 0.5, 7), (4.5, 1.5, 5)),
    ((1.0, 0.5, 2), (1.5, 0.5, 4), (2.0, 0.5, 5), (2.5, 1.5, 7), (4.0, 0.5, 5), (4.5, 0.5, 4), (5.0, 1.0, 2)),
)
VERSE_CLOSE = (
    ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 0.5, 7), (1.5, 0.5, 5), (2.0, 0.5, 4), (2.5, 0.5, 2), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 2.0, 0)),
    ((0.0, 1.0, 7), (1.0, 0.5, 5), (1.5, 1.0, 4), (2.5, 0.5, 2), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 2.0, 0)),
)
BRIDGE = (
    ((0.0, 2.0, 9), (2.5, 0.5, 7), (3.0, 0.5, 9), (3.5, 2.5, 7)),
    ((0.0, 2.0, 5), (2.5, 0.5, 4), (3.0, 0.5, 5), (3.5, 2.5, 4)),
)
SOLO_LOW = (
    ((0.5, 0.5, 0), (1.0, 0.5, 2), (1.5, 1.0, 4), (3.5, 0.5, 2), (4.0, 0.5, 4), (4.5, 1.5, 5)),
    ((0.0, 0.5, 4), (0.5, 1.0, 5), (1.5, 1.0, 4), (3.5, 0.5, 5), (4.5, 0.5, 4), (5.0, 0.5, 2), (5.5, 1.0, 4)),
)
SOLO_MID = (
    ((0.0, 0.5, 7), (0.5, 0.5, 5), (1.5, 0.5, 7), (2.0, 0.5, 9), (2.5, 1.0, 7), (3.5, 0.5, 5), (4.5, 0.5, 4), (5.0, 0.5, 5), (5.5, 1.5, 7)),
    ((0.5, 0.5, 4), (1.0, 0.5, 5), (1.5, 1.0, 7), (2.5, 0.5, 9), (3.5, 1.0, 11), (4.5, 0.5, 9), (5.0, 0.5, 7), (5.5, 1.0, 9)),
)
# l'ultima frase: le ultime tre note sono i tre colpi della banda
LAST = (
    ((0.0, 0.5, 7), (0.5, 0.5, 9), (1.0, 1.0, 7), (2.0, 0.5, 5), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 0.5, 0)),
    ((0.0, 0.5, 7), (0.5, 0.5, 9), (1.0, 0.5, 11), (1.5, 1.0, 12), (3.0, 0.5, 9), (3.5, 0.5, 11), (4.0, 0.5, 12)),
)

# le risposte dei fiati, dall'inizio del buco: (inizio, durata, accento)
ANSWERS = (
    ((0.0, 0.5, False), (0.5, 0.5, False), (1.0, 1.0, True)),
    ((0.5, 0.5, False), (1.0, 0.5, False), (1.5, 0.5, True)),
    ((0.5, 1.0, True), (1.5, 0.5, False)),
)
# il riff dei fiati nel montuno, due battute sempre uguali
MAMBO = (
    ((0.0, 0.5), (0.5, 0.5), (1.5, 0.5), (2.5, 0.5), (3.0, 1.0), (6.0, 0.5), (6.5, 0.5), (7.0, 0.5)),
    ((0.5, 0.5), (1.0, 0.5), (2.0, 1.0), (4.5, 0.5), (5.0, 0.5), (6.0, 0.5), (6.5, 0.5), (7.0, 0.5)),
)
# il montuno, due battute a ottavi: "o" l'ottava, "n" l'ottava sulla nota dell'accordo accanto, "i" le due note in mezzo
MONTUNO = (
    ((0.0, "o"), (1.0, "i"), (1.5, "o"), (2.5, "i"), (3.5, "n"), (4.5, "i"), (5.5, "o"), (6.5, "i"), (7.5, "n")),
    ((0.0, "o"), (0.5, "i"), (1.5, "n"), (2.5, "i"), (3.0, "o"), (3.5, "i"), (4.5, "n"), (5.0, "i"), (5.5, "o"), (6.5, "i"), (7.5, "o")),
    ((0.0, "o"), (1.0, "i"), (1.5, "n"), (2.0, "i"), (2.5, "o"), (3.5, "i"), (4.5, "o"), (5.0, "i"), (5.5, "n"), (6.0, "i"), (6.5, "o"), (7.5, "i")),
)
MONTUNO_LIGHT = (
    ((0.0, "o"), (1.5, "i"), (2.5, "o"), (4.5, "i"), (5.5, "n"), (6.5, "i")),
    ((0.0, "o"), (1.0, "i"), (2.5, "n"), (4.5, "o"), (5.5, "i"), (7.0, "i")),
)
CHOP = ((1.0, 0.5), (3.0, 0.5), (3.5, 0.5))        # la chitarra: il 2 e il «cha-cha» del 4
LEVEL = {"light": 0.78, "normal": 0.9}


class _Cantor(_Singer):
    """In minore la settima resta naturale sul V maggiore (la sensibile); sugli accordi maggiori la sesta e' di casa,
    ma non sul primo tempo della battuta."""

    def tones(self, t: float) -> set:
        span = self.harmony.chord_at(t)
        return super().tones(t) | ({(span.root_pc + 9) % 12} if span.third == 4 and not self.minor and t % 4 > 1e-6 else set())

    def write(self, figure, t0: float, base: int, limit: float):
        if not self.minor:
            return super().write(figure, t0, base, limit)
        lead = [n for n, (s, _d, k) in enumerate(figure) if k == 11 and t0 + s < limit - 1e-6
                and self.harmony.chord_at(t0 + s).third == 4]
        out = super().write(figure, t0, base, limit)
        for n in lead:
            if (out[n][2] - base) % 12 == 10:
                out[n] = (out[n][0], out[n][1], out[n][2] + 1, False)
        return out


def chacha_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end" (con i tre colpi in fondo), "solo", "bridge" o la strofa. 'seed': il seme
    del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end") else role if role in ("solo", "bridge") else "verse"
    rng = random.Random(f"{theme}/chacha/{part}")
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 60 + tonic
    while home + 12 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, list(scale_pcs), max(range_low, home - 5), reach)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    singer = _Cantor(harmony, tonic, minor, harmony.low, harmony.high, sevenths=False)
    cells = max(1, int(round(total / CELL)))
    if part == "chorus":
        hook, close = rng.choice(CORO), rng.choice(CORO_CLOSE)
        plan = [close if k % 4 == 3 or (k == cells - 1 and cells > 1) else hook for k in range(cells)]
        if role == "end":
            plan[-1] = LAST[1] if home + 12 <= reach else LAST[0]
    elif part == "solo":
        low, mid, run, top = (rng.choice(t) for t in (SOLO_LOW, SOLO_MID, SOLO_RUN, SOLO_TOP))
        other, close = SOLO_RUN[1 - SOLO_RUN.index(run)], rng.choice(CORO_CLOSE)
        plan = {1: [close], 2: [low, close], 3: [low, run, close], 4: [low, mid, top, close]}.get(cells) or [
            (low, low, mid, mid, run, other, top, close)[k % 8] for k in range(cells)]
        plan[-1] = close
    elif part == "bridge":
        plan = [BRIDGE[k % 2] for k in range(cells - 1)] + [VERSE[1]]
    else:
        order = rng.sample(range(len(VERSE)), len(VERSE))
        first, second, closing = VERSE[order[0]], VERSE[order[1]], rng.choice(VERSE_CLOSE)
        if turn % 2:                                       # la seconda strofa: lo stesso inizio, poi un'altra risposta
            second, closing = VERSE[order[2]], VERSE_CLOSE[1 - VERSE_CLOSE.index(closing)]
        plan = [closing if k == cells - 1 and cells > 1 else (first, second)[k % 2] for k in range(cells)]
    notes: List[Tuple[float, float, int, bool]] = []
    for k, figure in enumerate(plan):
        notes += singer.write(figure, k * CELL, home, min(total, (k + 1) * CELL))
    return [_inside(note, harmony) for note in notes], harmony, [0.0], CELL


def _tones(span) -> List[int]:
    from .melody_generate import _chord_pcs
    return sorted({pc % 12 for pc in _chord_pcs(span)})


def montuno(chords, total: float, figure, factor: float) -> list:
    """Il montuno del pianoforte: l'ottava sulla nota dell'accordo piu' vicina alla precedente, e le due note in mezzo."""
    from .bigband import _chord_at
    out, lead = [], 69
    for k in range(int(round(total / CELL)) or 1):
        for start, what in figure:
            t = k * CELL + start
            if t >= total - 1e-6:
                break
            pcs = _tones(_chord_at(chords, t))
            near = [m for m in range(64, 77) if m % 12 in pcs]
            lead = min(near, key=lambda m: (abs(m - lead), abs(m - 69)))
            if what == "i":
                inner = [m for m in range(lead - 1, lead - 12, -1) if m % 12 in pcs and m % 12 != lead % 12]
                notes = inner[:2]
            else:
                top = lead
                if what == "n":
                    below = [m for m in range(lead - 1, 61, -1) if m % 12 in pcs]
                    top = below[0] if below and lead - below[0] <= 4 else lead
                notes = [top - 12, top]
            out.append((t, 0.5, notes, int((100 if start % 4 == 0 else 92 if what != "i" else 84) * factor)))
    return out


def three_hits(body: str, hits, total: float) -> Optional[str]:
    """Il testo di una parte con la chiusa: fino al quarto tempo della penultima battuta com'era, poi i tre colpi e il silenzio.
    'hits': i tre corpi gia' scritti; None se il testo non si legge."""
    from .arrange import _Item, _emit, _parse
    try:
        grid, unit, items = _parse(body)
        cut, end = Fraction(total) - 5, Fraction(total)
        half = Fraction(1, 2)
        kept = [_Item(i.start, min(i.end, cut), i.body, i.velocity) for i in items if i.start < cut]
        if unit > half:
            grid, unit = "8:", half
        if any((x / unit).denominator != 1 for i in kept for x in (i.start, i.end)):
            return None
        tail = [_Item(cut, cut + half, hits[0], 100), _Item(cut + half, cut + 1, hits[1], 104), _Item(cut + 1, cut + 1 + half, hits[2], 118),
                _Item(cut + 1 + half, end, "r", None)]
        return _emit(grid, unit, kept + tail)
    except Exception:
        return None


def _name(notes) -> str:
    from .rhythm_generate import _note_token
    names = [_note_token(p % 12, p // 12 - 1) for p in sorted(set(notes))]
    return names[0] if len(names) == 1 else "[" + " ".join(names) + "]"


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, bar_beats: float, level: str,
         theme_seed: int, closing: bool, turn: int = 0, last_chorus: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione: il montuno, la chitarra, i fiati e, nella chiusa, i tre colpi di tutti."""
    from .bigband import _chord_at, _lead, _melody_notes, _write
    from .melody_generate import _Harmony
    free = lambda part: bodies.get(part) and not (c["parts"].get(part) or {}).get("style")
    song = random.Random(f"{c['seeds']['comp']}/chacha/montuno")     # la figura e' del brano, non della sezione
    full, light = song.choice(MONTUNO), song.choice(MONTUNO_LIGHT)
    factor = LEVEL.get(level, 1.0)
    made: Dict[str, str] = {}
    if free("comp") and c["styles"].get("comp") == "montuno":
        made["comp"] = _write(montuno(chords, total, light if role in ("verse", "bridge") else full, factor), total, 8)
    if free("comp2") and c["styles"].get("comp2") == "block_chords":
        events = []
        for bar in range(int(round(total / bar_beats))):
            for start, dur in CHOP:
                t = bar * bar_beats + start
                pcs = _tones(_chord_at(chords, t))
                events.append((t, dur, [m for m in range(55, 67) if m % 12 in pcs][:3], int((104 if start == 3.5 else 92) * factor)))
        made["comp2"] = _write(events, total, 8)
    if "horn" in c["instruments"] and not (c["parts"].get("horn") or {}).get("style"):
        events = _horns(c, bodies, chords, role, scale_pcs, tonic, total, bar_beats, theme_seed, turn, last_chorus, _Harmony, _chord_at, _lead,
                        _melody_notes)
        made["horn"] = _write([(s, d, n, int(v * factor)) for s, d, n, v in events], total, 8) if events else ""
    if closing:
        t = total - 4.0
        home = chords[-1]
        for part in ("comp", "comp2", "horn", "bass", "drums"):
            body = made.get(part) or bodies.get(part)
            if not body:
                continue
            if part == "drums":
                hits = ["[timbale_hi conga_open cowbell]", "[timbale_hi conga_open]", "[kick crash timbale_low]"]
            elif part == "bass":
                root = next(m for m in range(33, 45) if m % 12 == home.root_pc)
                fifth = _chord_at(chords, t - 1.0).root_pc
                first = min((m for m in range(28, 48) if m % 12 == fifth), key=lambda m: abs(m - root))
                hits = [_name([first]), _name([first]), _name([root])]
            else:
                low, high = {"comp": (57, 76), "comp2": (55, 67), "horn": (60, 76)}[part]
                hits = []
                for at in (t - 1.0, t - 0.5, t):
                    pcs = _tones(_chord_at(chords, at))
                    pool = [m for m in range(low, high + 1) if m % 12 in pcs]
                    hits.append(_name(pool[-4:] if part == "comp" else pool[:3]))
            text = three_hits(body, hits, total)
            if text:
                made[part] = text
    return made


def _horns(c, bodies, chords, role, scale_pcs, tonic, total, bar_beats, theme_seed, turn, last_chorus, harmony_cls, chord_at, lead_of,
           melody_notes) -> list:
    rng = random.Random(f"{c['seeds']['horn']}/chacha")
    figures, mambo = rng.sample(ANSWERS, len(ANSWERS)), rng.choice(MAMBO)
    events: list = []
    if role == "intro":                                    # il coro, annunciato dai fiati
        notes = chacha_notes(harmony_cls, chords, scale_pcs, tonic, total, bar_beats, 58, 82, 80, "chorus", theme_seed)[0]
        return [(s, d, [p] + _block(p, chord_at(chords, s), scale_pcs), 100) for s, d, p, _b in notes]
    notes = melody_notes(bodies.get("melody") or "")
    if role == "bridge" or not notes:
        prev = None
        for k in range(int(round(total / bar_beats))):
            span = chord_at(chords, k * bar_beats)
            prev = lead_of(span, prev)
            events.append((k * bar_beats, 3.0, [prev] + _block(prev, span, scale_pcs), 78))
        return events if role == "bridge" else []
    if role == "verse":
        return _answers(notes, chords, total, bar_beats, figures[turn % 2], scale_pcs, every=2 if turn == 0 else 1)
    if role == "solo":
        prev = None
        for k in range(int(round(total / CELL))):
            if k * CELL < total / 2 - 1e-6:
                continue
            for start, dur in mambo:
                t = k * CELL + start
                span = chord_at(chords, t)
                prev = lead_of(span, prev)
                events.append((t, dur, [prev] + _block(prev, span, scale_pcs), 94))
        return events
    if last_chorus or role == "end":
        events = _harmonized(notes, chords, 82, scale_pcs)
    return events + _answers(notes, chords, total, bar_beats, figures[0], scale_pcs)
