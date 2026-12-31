"""Il folk rurale dei brani rapidi, il blues prima del blues (quello acustico vero e' core.blues_delta): una chitarra che fa da basso, da ritmo e da seconda voce, e chi canta.

I modelli sono i blues piu' vecchi, quelli tramandati e stampati nei primi decenni del Novecento, ormai di tutti: se ne prendono le
forme (il giro di dodici battute, quello di otto, quello del ragtime con le dominanti in fila), i modi di suonare e il dialogo fra
voce e chitarra; le frasi sono scritte qui.

  - tre mani della chitarra: il pollice alternato (basso su ogni tempo, le dita in levare), il basso fermo che batte sulla
    fondamentale con un riff sopra, il passo a due corde (quinta e sesta);
  - la voce canta due battute e ne lascia due alla chitarra; alla fine del giro la discesa sulla tonica ferma e il V;
  - niente batteria: il piede sul primo e sul terzo tempo e, dal secondo giro, un tamburello sul secondo e sul quarto.

Le figure della voce e delle risposte sono in semitoni sopra la tonica (in minore la terza e la sesta si abbassano da sole).
"""

import random
from typing import Dict, List, Optional, Tuple

from .blues import MAJOR_SOLO_DOWN, MAJOR_SOLO_LOW, SOLO_DOWN, SOLO_LOW, SOLO_MID, SOLO_RUN, SOLO_TOP, _Blues
from .insieme import free_part, kindred, led, slowing, two_voices
from .rock import _span_at
from .soul import _clear

CELL = 8.0
SHORT_FORMS = ("country_eight", "ragtime_eight", "minor_eight", "delta_eight", "delta_minor_eight")        # i giri di otto battute

CALLS = (
    ((0, 1, 7), (1, .5, 7), (1.5, .5, 9), (2, 1, 7), (3, .5, 4), (3.5, .5, 3), (4, 2.5, 0)),
    ((.5, .5, 0), (1, .5, 3), (1.5, 1, 4), (2.5, .5, 7), (3, 1, 9), (4, .5, 7), (4.5, 2, 4)),
    ((0, 1.5, 12), (1.5, .5, 9), (2, .5, 7), (2.5, 1, 9), (3.5, .5, 7), (4, .5, 4), (4.5, 2, 0)),
    ((.5, .5, 7), (1, .5, 7), (1.5, .5, 7), (2, .5, 9), (2.5, .5, 7), (3, .5, 4), (3.5, 1, 7), (4.5, .5, 3), (5, 1.5, 0)),
    ((0, .5, 0), (.5, .5, 4), (1, 1.5, 7), (2.5, .5, 9), (3, .5, 7), (3.5, 1, 4), (4.5, .5, 3), (5, 1.5, 4)),
    ((1, .5, 9), (1.5, .5, 7), (2, 1, 9), (3, .5, 7), (3.5, .5, 4), (4, 1, 0), (5, 1.5, -3)),
)
ANSWERS = (
    ((0, .5, 7), (.5, .5, 9), (1, .5, 7), (1.5, 1, 4), (2.5, .5, 3), (3, .5, 0), (3.5, .5, -3), (4, 3, 0)),
    ((0, 1, 9), (1, .5, 7), (1.5, .5, 4), (2, 1, 7), (3, .5, 4), (3.5, .5, 3), (4, 3, 0)),
    ((.5, .5, 4), (1, .5, 7), (1.5, 1, 9), (2.5, .5, 7), (3, .5, 4), (3.5, .5, 0), (4, .5, -3), (4.5, 2.5, 0)),
    ((0, .5, 12), (.5, .5, 9), (1, .5, 7), (1.5, .5, 4), (2, .5, 7), (2.5, .5, 4), (3, .5, 3), (3.5, .5, 4), (4, 3, 0)),
)
# le risposte della chitarra, due battute
LICKS = (
    ((0, .5, 0), (.5, .5, 3), (1, .5, 4), (1.5, .5, 7), (2, 1, 9), (3, .5, 7), (3.5, .5, 4), (4, 1.5, 0)),
    ((0, .5, 12), (.5, .5, 10), (1, .5, 7), (1.5, .5, 10), (2, .5, 7), (2.5, .5, 4), (3, .5, 3), (3.5, .5, 0), (4, 1.5, 0)),
    ((.5, .5, 7), (1, .5, 9), (1.5, 1, 12), (2.5, .5, 9), (3, .5, 7), (3.5, .5, 4), (4, .5, 3), (4.5, 1.5, 4)),
    ((0, 1, 7), (1, .5, 10), (1.5, .5, 7), (2, 1, 7), (3, .5, 4), (3.5, .5, 3), (4, 1.5, 0)),
)
# le dita del pollice alternato: (inizio, durata, voci dell'accordo dal basso)
FINGERS = (
    ((.5, .5, (1,)), (1.5, .5, (2,)), (2.5, .5, (1,)), (3.5, .5, (2,))),
    ((0, 1, (2,)), (1.5, .5, (1,)), (2.5, .5, (2,)), (3, 1, (0, 1))),
    ((.5, 1, (2,)), (1.5, 1, (1,)), (2.5, .5, (2,)), (3.5, .5, (0,))),
    ((1, .5, (0, 1, 2)), (1.5, .5, (2,)), (3, .5, (0, 1, 2)), (3.5, .5, (1,))),
)
# il riff sopra il basso fermo: semitoni sopra la fondamentale dell'accordo, un'ottava su
RIFFS = (
    ((.5, .5, 3), (1, .5, 4), (2, .5, 7), (2.5, .5, 10), (3, .5, 7)), ((1, .5, 0), (1.5, .5, 3), (2, 1, 4), (3.5, .5, 7)),
    ((0, .5, 7), (1, .5, 7), (1.5, .5, 10), (2.5, .5, 7), (3, .5, 4)),
)
HANDS = ("alternato", "fermo", "passo")


def layout(target: int, names: dict, size: int = 12) -> list:
    """I giri di 'size' battute, con l'introduzione se avvicina alla durata chiesta: ogni terzo giro e' della chitarra o del solista."""
    intro, n = min(((i, n) for i in (0, 4) for n in range(1, 30)), key=lambda x: (abs(x[0] + x[1] * size - target), x[0]))
    out = [(names["intro"], "intro", 4)] if intro else []
    for k in range(n):
        role = "chorus" if n == 1 else "end" if k == n - 1 else "solo" if k % 3 == 2 or n == 3 and k == 1 else "verse"
        out.append((names["round"](k + 1), role, size))
    return out


def rustic_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la sezione e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    rng = random.Random(f"{theme}/rustico/{turn if role in ('solo', 'verse') else role}")
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 60 + tonic
    while home + 12 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    harmony = harmony_cls(chords, list(scale_pcs), max(range_low, home - 7), reach)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    singer = _Blues(harmony, tonic, minor, harmony.low, harmony.high)
    cells = max(1, int(round(total / CELL)))
    notes: List[Tuple[float, float, int, bool]] = []
    if role == "solo":
        plan = [rng.choice(SOLO_LOW if minor else MAJOR_SOLO_LOW), rng.choice(SOLO_MID), rng.choice(SOLO_RUN), rng.choice(SOLO_MID), rng.choice(SOLO_TOP)]
        plan = plan[-(cells - 1):] if 0 < cells - 1 < len(plan) else plan[:max(0, cells - 1)]
        for k, figure in enumerate([*plan, rng.choice(SOLO_DOWN if minor else MAJOR_SOLO_DOWN)]):
            notes += singer.write(figure, k * CELL, home, min(total, (k + 1) * CELL))
        return notes, harmony, [0.0], CELL
    rungs = (-5, -3, 0, 3, 5, 7, 10, 12) if minor else (-5, -3, 0, 3, 4, 7, 9, 12)
    # le strofe cantano tutte la stessa aria (prima ognuna ne aveva una sua, e non se ne ricordava nessuna); cambia la risposta che chiude
    air = random.Random(f"{theme}/rustico/aria")
    call, answers = air.choice(CALLS), air.sample(ANSWERS, 2)
    call, reply = kindred((call, answers[turn % 2 if role == "verse" else 0]), f"{theme}/rustico", rungs)
    for k in range(0, cells, 2):                             # due battute la voce, due la chitarra
        last = k >= cells - 2
        notes += singer.write(reply if last and cells > 1 else call, k * CELL, home, min(total, (k + 1) * CELL))
    blue = [(tonic + g) % 12 for g in ((0, 3, 5, 7, 10) if minor else (0, 2, 3, 4, 7, 9))]
    return led(notes, harmony, blue), harmony, [0.0], CELL


# ------------------------------------------------------------ la chitarra

def _low(span) -> int:
    return next(m for m in range(40, 52) if m % 12 == span.root_pc)


def _strings(span, root: int) -> List[int]:
    """Tre note per le dita: la terza, la settima (o la quinta) e la fondamentale sopra il basso."""
    third, top = span.third or 4, 10 if span.seventh is not None else 7
    notes = [root + 12 + third, root + 12 + top - 12 if root > 47 else root + 12 + top, root + 24 if root + 24 <= 71 else root + 12]
    return sorted(set(notes))


def guitar_bar(hand: str, fingers, riff, span, t: float, velocity: int) -> Tuple[list, list]:
    """Una battuta delle due voci della chitarra: ([il pollice], [le dita])."""
    root = _low(span)
    fifth = root + 7 if root < 45 else root - 5
    if hand == "passo":
        low = [(t + k / 2, .5, [root, root + (9 if k in (2, 3, 6, 7) else 7)], velocity - (0 if k % 2 == 0 else 14)) for k in range(8)]
        return low, []
    if hand == "fermo":
        low = [(t + k, 1.0, [root], velocity - (0 if k % 2 == 0 else 5)) for k in range(4)]
        minor = span.third == 3
        return low, [(t + s, d, [root + 12 + (3 if g == 4 and minor else g)], velocity - 8) for s, d, g in riff]
    low = [(t + k, 1.0, [p], velocity - (0 if k % 2 == 0 else 6)) for k, p in enumerate((root, root + 12 if root < 46 else root + 7, fifth, root + 12 if root < 46 else root + 7))]
    grip = _strings(span, root)
    return low, [(t + s, d, sorted({grip[min(i, len(grip) - 1)] for i in which}), velocity - 12) for s, d, which in fingers]


def turnaround(tonic_low: int, t: float, velocity: int) -> Tuple[list, list]:
    """La discesa per semitoni dalla settima sopra la tonica ferma."""
    low = [(t + k, 1.0, [tonic_low], velocity - 6) for k in range(4)]
    return low, [(t + k, 1.0, [tonic_low + 12 + s], velocity) for k, s in enumerate((12, 10, 9, 8))]


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo di settima arpeggiato."""
    from .bigband import _melody_notes, _write
    from .melody_generate import _Harmony
    from .metal import _write as _write_cells
    bars = int(round(total / 4.0))
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 8, "normal": 3}.get(level, 0)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    out: Dict[str, str] = {}
    if free_part(c, "comp"):
        song = random.Random(f"{c['seeds']['comp']}/rustico")          # la mano e' del brano, le risposte cambiano a ogni giro
        hand, riff = song.choice(HANDS), song.choice(RIFFS)
        fingers = song.sample(FINGERS, 2)
        rng = random.Random(f"{c['seeds']['comp']}/rustico/{role}/{turn}")
        home = next(m for m in range(52, 64) if m % 12 == tonic % 12)
        singer = _Blues(_Harmony(chords, list(scale_pcs), home - 3, home + 14), tonic, minor, home - 3, home + 14)
        low: list = []
        high: list = []
        licks = rng.sample(LICKS, 3)
        talks = role in ("verse", "chorus", "end", "loop") and bool(sung)
        whole = bars in (8, 12)
        for bar in range(bars):
            t, span = 4.0 * bar, _span_at(chords, 4.0 * bar)
            if ring and bar == bars - 1:
                root, third = _low(span), span.third or 4
                low.append((t, 4.0, [root], 92 - down))
                high.append((t, 4.0, [root + 7, root + 12, root + 12 + third, root + 22], 84 - down))
                continue
            replies = talks and bar % 4 in (2, 3) and not (whole and bar >= bars - 2)
            if whole and bar == bars - 2 and span.root_pc == tonic % 12 and _span_at(chords, t + 2.0) is span:
                a, b = turnaround(_low(span), t, 92 - down)
            else:
                a, b = guitar_bar("alternato" if replies and hand == "passo" else hand, fingers[bar % 2], riff, span, t, 92 - down)
                late = _span_at(chords, t + 2.0)
                if late is not span:                         # due accordi nella battuta
                    a2, b2 = guitar_bar(hand, fingers[bar % 2], riff, late, t, 92 - down)
                    a, b = [e for e in a if e[0] < t + 2] + [e for e in a2 if e[0] >= t + 2], [e for e in b if e[0] + e[1] <= t + 2] + [e for e in b2 if e[0] >= t + 2]
            low += a
            if replies:
                if bar % 4 == 2:                             # la frase intera, sopra il pollice che continua
                    high += [(s, d, [p], 94 - down) for s, d, p, _b in singer.write(licks[bar // 4 % 3], t, home, min(total, t + CELL))]
            else:
                high += b
        out["comp"] = two_voices(_clear(low, sung), _clear(high, sung), bars, slowing(c, bars, ring))
    if free_part(c, "comp2"):                                # il secondo strumento risponde piano con l'accordo, in fondo alle frasi
        events = [] if role == "intro" else [(4.0 * bar + s, d, _strings(_span_at(chords, 4.0 * bar + s), _low(_span_at(chords, 4.0 * bar + s))), 70 - down)
                                             for bar in range(bars - (1 if ring else 0)) if bar % 4 in (2, 3) or role == "solo" for s, d in ((1.0, .5), (3.0, .5))]
        out["comp2"] = _write(_clear(events, sung), total, 8) if events else ""
    if free_part(c, "drums"):
        cells = {}
        late = role in ("solo", "end", "chorus") or role == "verse" and turn > 0
        for bar in range(bars - (1 if ring else 0)):
            if role == "intro":
                break
            for k in range(4):
                if k % 2 == 0:
                    cells[16 * bar + 4 * k] = (4, "kick", 66 - down)
                elif late:
                    cells[16 * bar + 4 * k] = (4, "tambourine", 58 - down)
        if ring:
            cells[16 * (bars - 1)] = (4, "kick", 74 - down)
        out["drums"] = _write_cells(cells, bars) if cells else ""
    return out
