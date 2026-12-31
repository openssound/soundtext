"""Il flamenco e la rumba dei brani rapidi: la chitarra che rasguea, quella che canta, le mani, la cassa di legno.

I ritmi del compas e il ventaglio della rumba sono quelli della tradizione; i temi nascono qui, dal vocabolario della falseta: la nota
ribattuta e la vicina di sopra, la scala che scende di corsa, le terzine legate, la caduta sulla casa.

  - il modo e' quello frigio: la casa e' l'accordo maggiore di dominante della tonalita' minore, dove scende la cadenza andalusa, e
    l'accordo un semitono sopra tiene la nota di casa in cima, come sulle corde vuote;
  - il flamenco gira su dodici tempi, quattro battute di tre quarti, con gli accenti sul primo, quarto, settimo, nono e undicesimo:
    chitarra, basso e mani cadono li', non sul primo tempo di ogni battuta, che ne farebbe un valzer; la frase si posa sull'undicesimo;
  - la rumba e' in quattro, a sedicesimi: la mano destra non si ferma mai, l'accento gira a tre e il colpo stoppato cade sul due e sul quattro.

I gradi dei temi si contano sulla scala dalla casa (0 = la casa, 7 = la sua ottava).
"""

import random
from typing import Dict, List, Optional, Tuple

from .insieme import cell_text, free_part, guests, kindred, led, spliced, tale, thirds, turned, writer, with_octave
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

COMPAS = 12.0
ACCENTS = (0, 3, 6, 8, 10)                                   # dentro i dodici tempi
_T = 1 / 3                                                   # una nota della terzina


def _run(start: float, step: float, *degrees) -> tuple:
    """Note tutte uguali una dopo l'altra: la scala picchiettata, le terzine legate."""
    return tuple((start + k * step, step, g) for k, g in enumerate(degrees))


# la falseta: dodici tempi, una domanda...
FALSETA = (
    ((0, 1, 4), *_run(1, .5, 5, 4, 3, 4), (3, 1, 5), *_run(4, .5, 4, 3, 2, 3), (6, 1, 4), *_run(7, .5, 3, 2), (8, 1, 1), *_run(9, .5, 2, 1), (10, 1.5, 0)),
    (*_run(0, .5, 7, 7, 7, 8, 7, 6), (3, 1, 5), *_run(4, .5, 5, 6, 5, 4), (6, 1, 3), *_run(7, .5, 4, 3, 2, 1, 2, 1), (10, 1.5, 0)),
    ((0, 1.5, 8), (1.5, .5, 7), *_run(2, _T, 8, 7, 6), (3, 1.5, 7), (4.5, .5, 5), *_run(5, _T, 6, 5, 4), (6, 1.5, 5), (7.5, .5, 4), *_run(8, _T, 5, 4, 3, 4, 3, 2), (10, 1.5, 1)),
    (*_run(.5, .5, 0, 2, 4), (2, 1, 7), *_run(3.5, .5, 1, 3, 5), (5, 1, 8), *_run(6.5, .5, 0, 2, 4, 7, 6, 5, 4), (10, 1.5, 4)),
    (*_run(1, .5, 4, 5), (2, 1, 4), *_run(4, .5, 3, 4), (5, 1, 3), *_run(7, .5, 2, 3, 2, 1, 1, 2), (10, 1.5, 0)),
    ((0, .5, 7), *_run(.5, .25, 8, 7), *_run(1, .5, 6, 5), (2, 1, 6), (3, .5, 6), *_run(3.5, .25, 7, 6), *_run(4, .5, 5, 4), (5, 1, 5), *_run(6, .5, 5, 4, 3, 4, 3, 2, 1, 2), (10, 1.5, 1)),
    (*_run(0, _T, 4, 5, 4), (1, 1, 7), (2, 1, 5), *_run(3, _T, 3, 4, 3), (4, 1, 5), (5, 1, 4), *_run(6, _T, 2, 3, 2), (7, 1, 4), *_run(8, .5, 3, 2, 1, 2), (10, 1.5, 0)),
)
# ...e la chiusa, che scende di corsa sulla casa
FALL = (
    (*_run(0, .5, 7, 8, 7, 6, 5, 4, 5, 6, 5, 4, 3, 2, 3, 4, 3, 2), *_run(8, _T, 2, 1, 2), *_run(9, .5, 2, 1), (10, 1.5, 0)),
    ((0, 1, 9), *_run(1, .5, 8, 7, 8, 7), (3, 1, 7), *_run(4, .5, 6, 5, 6, 5), (6, 1, 5), *_run(7, .5, 4, 3), *_run(8, _T, 3, 2, 1), *_run(9, .5, 2, 1), (10, 1.5, 0)),
    ((0, 1.5, 7), (1.5, .5, 5), *_run(2, .25, 8, 7, 6, 5, 7, 6, 5, 4, 6, 5, 4, 3), (5, 1, 4), (6, 1, 3), *_run(7, .25, 4, 3, 2, 1), *_run(8, .5, 3, 2, 1, 2), (10, 1.5, 0)),
    (*_run(0, .5, 0, 2, 4, 7, 9, 8), (3, 1, 7), *_run(4, .5, 6, 5, 4, 3), (6, 1, 5), *_run(7, .5, 4, 3, 2, 1, 1, 2), (10, 1.5, 0)),
)
# il canto: poche note, tenute, che girano attorno a un grado e cadono
CANTE = (
    ((1, 1, 4), (2, .5, 4), (2.5, .5, 5), (3, 2, 4), *_run(5, .5, 5, 4), (6, 2, 3), *_run(8, .5, 4, 3), (9, 1, 2), (10, 1.5, 1)),
    ((0, 2, 7), *_run(2, .5, 8, 7), (3, 1.5, 6), *_run(4.5, .5, 7, 6, 5), (6, 2, 5), *_run(8, _T, 6, 5, 4), (9, 1, 5), (10, 1.5, 4)),
    ((.5, .5, 4), (1, .5, 4), (1.5, 1.5, 5), (3.5, .5, 4), (4, .5, 4), (4.5, 1.5, 3), (6.5, .5, 3), (7, 1, 4), *_run(8, .5, 3, 2), (9, 1, 1), (10, 1.5, 0)),
    ((1, .5, 7), (1.5, .5, 7), (2, 1, 8), (3, 2.5, 7), (5.5, .5, 6), (6, 1, 5), *_run(7, _T, 6, 5, 4), (8, 1, 5), *_run(9, .5, 4, 3), (10, 1.5, 4)),
)
CANTE_FALL = (
    ((0, 2, 5), *_run(2, .5, 4, 5), (3, 1.5, 4), *_run(4.5, .5, 3, 2, 3), (6, 1.5, 3), (7.5, .5, 2), *_run(8, _T, 3, 2, 1), (9, 1, 1), (10, 1.5, 0)),
    ((0, 1, 7), *_run(1, .5, 6, 5), (2, 1, 6), (3, 1.5, 5), *_run(4.5, .5, 4, 3, 4), (6, 2, 3), *_run(8, .5, 2, 1), *_run(9, _T, 2, 1, 2), (10, 1.5, 0)),
)
# la rumba: due battute, la nota che spinge sull'ottavo prima, la scaletta di sedicesimi in fondo
VERSO = {"a": (
    (*_run(.5, .5, 7, 7, 8), (2, .75, 7), (2.75, .75, 5), (3.5, 1, 6), *_run(4.5, .5, 5, 5, 6), (6, .75, 5), (6.75, .75, 4)),
    ((0, .75, 3), (.75, .75, 4), (1.5, 1, 5), *_run(2.5, .5, 5, 4), (3.5, 1, 5), *_run(4.5, .25, 6, 5), *_run(5, .5, 4, 3), (6, 1.5, 4)),
    ((0, 1.5, 7), (1.5, .5, 8), (2, .5, 7), (2.5, 1, 6), (3.5, .5, 5), (4, 1.5, 6), (5.5, .5, 7), (6, .5, 6), (6.5, 1, 5)),
    ((.5, .5, 4), *_run(1, .25, 5, 4), (1.5, 1, 3), (2.5, .5, 4), (3, .5, 5), (3.5, 1, 4), *_run(4.5, .5, 3, 2, 3), (6, 1.5, 4)),
    (*_run(0, .25, 7, 8, 7, 6), (1, .5, 5), (1.5, 1, 7), *_run(2.5, .5, 7, 6), (3.5, .5, 5), *_run(4, .25, 6, 7, 6, 5), (5, .5, 4), (5.5, .5, 6), (6, 1.5, 5)),
), "b": (
    (*_run(0, .25, 7, 8, 7, 6, 5, 6, 5, 4), (2, .75, 5), (2.75, .75, 5), (3.5, .5, 4), *_run(4, .25, 5, 6, 5, 4, 3, 4, 3, 2), (6, 1.5, 3)),
    ((.5, .5, 5), (1, .5, 5), (1.5, 1, 4), *_run(2.5, .5, 4, 3), (3.5, 1, 4), *_run(4.5, .5, 3, 3, 2), (6, 1.5, 1)),
    ((0, .75, 8), (.75, .75, 7), (1.5, .5, 5), (2, .75, 7), (2.75, .75, 6), (3.5, .5, 4), (4, .75, 6), (4.75, .75, 5), (5.5, .5, 3), (6, 1.5, 4)),
), "z": (
    (*_run(0, .5, 5, 5, 4), (1.5, 1, 5), *_run(2.5, .5, 4, 3, 2), *_run(4, .25, 3, 2, 1, 2), (5, .5, 1), (5.5, .5, 1), (6, 1.5, 0)),
    (*_run(0, .25, 7, 6, 5, 6, 5, 4, 3, 4, 3, 2, 1, 2), (3, .5, 3), (3.5, .5, 2), (4, .75, 1), (4.75, .75, 2), (5.5, .5, 1), (6, 1.5, 0)),
    ((.5, .5, 3), *_run(1, .5, 4, 5), (2, .75, 4), (2.75, .75, 3), (3.5, 1, 2), *_run(4.5, .5, 3, 2, 1), (6, 1.5, 0)),
)}
ESTRIBILLO = {"a": (
    ((0, .75, 7), (.75, .75, 7), (1.5, .5, 8), (2, .5, 9), (2.5, 1, 8), (3.5, 1, 7), *_run(4.5, .5, 7, 8, 7), (6, 1.5, 6)),
    ((0, 1.5, 9), (1.5, 1.5, 8), (3, .5, 7), (3.5, 1, 8), *_run(4.5, .5, 7, 6, 7), (6, 1.5, 5)),
    (*_run(.5, .5, 7, 9, 9), (2, .75, 9), (2.75, .75, 8), (3.5, 1, 9), *_run(4.5, .5, 8, 7, 8), (6, 1.5, 7)),
    ((0, .5, 7), (.5, 1, 9), (1.5, .5, 8), (2, .5, 7), (2.5, 1, 8), (3.5, .5, 7), (4, .5, 6), (4.5, 1, 7), (5.5, .5, 6), (6, 1.5, 5)),
), "b": (
    ((0, .75, 5), (.75, .75, 5), (1.5, .5, 6), (2, .5, 7), (2.5, 1, 6), (3.5, 1, 5), *_run(4.5, .5, 5, 6, 5), (6, 1.5, 4)),
    (*_run(.5, .5, 6, 7, 6), (2, .75, 5), (2.75, .75, 6), (3.5, 1, 5), *_run(4.5, .5, 4, 5, 4), (6, 1.5, 3)),
), "z": VERSO["z"]}
# il ventaglio della rumba, un segno per sedicesimo: D e U i colpi che pesano (in giu' e in su), d e u quelli di passaggio,
# x il colpo stoppato sulle corde, B il pollice sulla corda bassa
FANS = ("DudUxuDudUdUxuDu", "D.duXuDuudDuxuDU", "DuDuxuUdDuDuxUdu", "B.dUxuUdB.dUxuDu")
_STROKES = {"D": 0, "U": 5, "d": 20, "u": 26, "x": 24, "X": 24, "B": 4}
# il compas della chitarra: (tempo, colpo) sui dodici; D in giu', U in su, x stoppato, R il ventaglio di tre colpi, B il pollice, p il pizzico
MARKS = {
    "marcaje": ((0, "D"), (1, "u"), (1.5, "d"), (2, "u"), (3, "D"), (4, "u"), (4.5, "d"), (5, "u"), (6, "D"), (7, "d"), (7.5, "u"), (8, "D"), (9, "u"), (9.5, "d"), (10, "D"), (11, "x")),
    "rasgueado": ((0, "D"), (1, "R"), (2, "d"), (3, "D"), (4, "R"), (5, "d"), (6, "D"), (7, "R"), (8, "D"), (8.5, "u"), (9, "R"), (10, "D"), (11, "x"), (11.5, "u")),
    "pulgar": ((0, "B"), (.5, "p"), (1, "p"), (1.5, "p"), (2, "b"), (2.5, "p"), (3, "B"), (3.5, "p"), (4, "p"), (4.5, "p"), (5, "b"), (5.5, "p"), (6, "B"), (6.5, "p"), (7, "p"), (7.5, "b"),
               (8, "D"), (9, "R"), (10, "D"), (11, "x")),
    "seco": ((0, "D"), (1, "x"), (2, "x"), (3, "D"), (4, "x"), (5, "x"), (5.5, "u"), (6, "D"), (7, "x"), (7.5, "u"), (8, "D"), (9, "x"), (9.5, "u"), (10, "D"), (11, "x"), (11.5, "x")),
}
PLAYING = (("marcaje", "rasgueado"), ("pulgar", "marcaje"), ("seco", "rasgueado"), ("pulgar", "rasgueado"))      # la strofa e il ritornello


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)] del flamenco: ogni otto battute due giri di dodici tempi; le falsete della chitarra fra le strofe."""
    a, r, s = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["falseta"], "solo", 8)
    head, tail = (names["intro"], "intro", 8), (names["end"], "end", 4)
    body = {8: [a], 16: [a, r], 24: [a, s, r], 32: [a, r, s, r], 40: [a, a, r, s, r], 48: [a, a, r, s, a, r], 64: [a, a, r, s, a, a, r, r],
            80: [a, a, r, s, a, a, r, s, r, r]}
    if target > 98:
        return [head, *([a, a, r, s] * 60)[:max(1, (target - 12 + 4) // 8 - 1)], r, tail]
    if target < 20:
        return [*body[8 if target < 16 else 16], tail]
    return [head, *body[min(body, key=lambda n: abs(n + 12 - target))], tail]


def rumba_layout(target: int, names: dict) -> list:
    """Le sezioni della rumba: le strofe, il ritornello di tutti, la chitarra sola, la chiusa."""
    a, r, s = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["guitar"], "solo", 8)
    head, tail = (names["intro"], "intro", 4), (names["end"], "end", 4)
    body = {8: [r], 16: [a, r], 24: [a, a, r], 32: [a, r, a, r], 40: [a, a, r, s, r], 48: [a, a, r, a, r, r], 56: [a, a, r, s, a, r, r],
            72: [a, a, r, a, r, s, a, r, r]}
    if target > 88:
        return [head, *([a, a, r, s, r] * 50)[:max(1, (target - 8 + 4) // 8 - 1)], r, tail]
    if target < 14:
        return [r, tail]
    return [head, *body[min(body, key=lambda n: abs(n + 8 - target))], tail]


def _home(tonic: int, scale) -> int:
    """La casa del canto: in minore il quinto grado (il modo frigio di dominante), in maggiore la tonica."""
    return tonic if (tonic + 4) % 12 in scale else (tonic + 7) % 12


def _sung(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan, lift, cell, bar):
    made, harmony, *rest = sing(harmony_cls, chords, scale, _home(tonic, scale), total, range_low, range_high, comfort_high, plan, total, lift,
                                cell=cell, bar=bar, ahead=bar == 4.0)
    return (led(made, harmony, scale, bar=bar, pull=0.9, pure=0.2), harmony, *rest)


def falseta_notes(name: str, harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                  comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Il tema del flamenco: il canto nel ritornello, la falseta altrove. 'name' decide il tema; 'seed' per otto e' la ripresa."""
    role = role.partition("/")[0]
    voice = "canto" if role in ("chorus", "loop") else "falseta"
    turn = int(seed) % 8 if voice == "falseta" else 0        # il ritornello torna uguale, la falseta no
    asks, falls = (CANTE, CANTE_FALL) if voice == "canto" else (FALSETA, FALL)
    rng, cells = random.Random(f"{name}/{voice}"), max(1, int(round(total / COMPAS)))
    heads, hearts, tails = (rng.sample(asks, 3) for _k in range(3))
    asks = kindred([spliced(spliced(a, b, 3.0), z, 6.0) for a, b, z in zip(heads, hearts, tails)], f"{name}/{voice}")
    fall = rng.sample(falls, 2)
    first = turn + (1 if role == "solo" else 0)              # chitarra sola: un'altra falseta
    plan = [fall[(turn + (role == "solo")) % 2] if k == cells - 1 else asks[(first + k) % 3] for k in range(cells)]
    return _sung(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan, lift, COMPAS, 3.0)


def rumba_notes(name: str, harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Il tema della rumba: la strofa, il ritornello di tutti, la chitarra sola con le figure piu' fitte."""
    role = role.partition("/")[0]
    kind = "ritornello" if role in ("chorus", "loop") else "sola" if role == "solo" else "strofa"
    bank = ESTRIBILLO if kind == "ritornello" else {**VERSO, "a": VERSO["b"][:1] + VERSO["a"][-2:]} if kind == "sola" else VERSO
    tune, cells = tale(f"{name}/rumba/{kind}", bank), max(1, int(round(total / 8.0)))
    plan = [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    return _sung(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan, lift, 8.0, 4.0)


def _grip(span, home: Optional[int] = None) -> List[int]:
    """L'accordo della chitarra: la fondamentale al basso e le corde sopra; un semitono sopra la casa la corda vuota resta ('home')."""
    pcs = _pcs(span)
    if home is not None and span.root_pc == (home + 1) % 12 and span.third == 4:
        pcs = [*pcs, home % 12]
    root = _at(span.root_pc, 40)
    return ([root] + [m for m in range(max(root + 5, 50), 68) if m % 12 in pcs])[:6]


def compas(bars: int, role: str, seed: str, velocity: int, full: bool, ring: bool) -> dict:
    """Le mani e la cassa di legno sui dodici tempi: chi batte i tempi, chi in mezzo."""
    rng, cells = random.Random(seed), {}
    between = rng.choice(((1, 4, 7, 9, 11), (2, 5, 7, 9), (1, 2, 4, 5, 7, 9, 11)))
    for beat in range(3 * bars):
        here, slot = beat % 12, 4 * beat
        strong = here in ACCENTS
        if ring and beat >= 3 * bars - 3:                    # l'ultimo colpo e' sull'undicesimo tempo
            if beat == 3 * bars - 2:
                cells[slot] = (2, "[kick clap]", velocity + 10)
            continue
        names = ["clap"]
        if role != "intro" or beat >= 12:
            if here in (0, 6):
                names.append("kick")
            elif here in (3, 8, 10):
                names.append("rimshot" if not full else "snare")
        cells[slot] = (1, cell_text(names), max(24, min(116, velocity + (4 if strong else -22) + rng.randint(-3, 3))))
        if here in between and (full or role != "verse"):    # i colpi in mezzo ai tempi
            cells[slot + 2] = (1, "clap", max(24, velocity - 28 + rng.randint(-3, 3)))
        if full and here in (7, 11):
            cells[slot + 3] = (1, "rimshot", max(24, velocity - 30))
    return cells


def palms(bars: int, role: str, seed: str, velocity: int, full: bool, fill: bool, ring: bool, number: int = 0) -> dict:
    """La rumba: la cassa di legno sul tre-tre-due, le mani in contrattempo, le conga nel ritornello. 'number': la variante, altre mani."""
    rng, cells = random.Random(seed), {}
    hands = turned(f"{seed.partition('/')[0]}/mani", number, ((4, 7, 12, 15), (2, 6, 10, 14), (4, 6, 12, 14), (2, 4, 7, 10, 12, 15)))
    box = turned(f"{seed.partition('/')[0]}/cassa", number, ((0, 6, 8), (0, 3, 8, 11), (0, 6, 10)))
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (2, "[kick clap]", velocity + 8)
            break
        last = fill and bar == bars - 1
        for i in range(16):
            names, weight = [], 0
            if i in box and (role != "intro" or bar >= 2):
                names, weight = ["kick"], velocity - (0 if i == 0 else 8)
            if i in (4, 12) and role != "intro":
                names, weight = [*names, "rimshot"], max(weight, velocity - 4)
            if i in hands:
                names, weight = [*names, "clap"], max(weight, velocity - (6 if i % 4 == 0 else 16))
            if full and i in (3, 10, 14):
                names, weight = [*names, "conga_open" if i != 3 else "conga_mute"], max(weight, velocity - 16)
            if last and i >= 10:
                names, weight = ["conga_open" if i % 2 else "conga_low"], velocity - 20 + 3 * (i - 10)
            if not names and role != "intro":                # le dita sulla cassa, fra un colpo e l'altro
                names, weight = ["side_stick"], velocity - 42
            if names:
                cells[16 * bar + i] = (1, cell_text(names), max(24, min(116, weight + rng.randint(-3, 3))))
    return cells


def _bass(chords, total: float, sung, figure: Tuple, cell: float, velocity: int) -> list:
    """'figure': (inizio, durata, la quinta?) dentro 'cell' beat."""
    out = []
    for k in range(int(round(total / cell)) or 1):
        for s, d, fifth in figure:
            t = cell * k + s
            if t >= total - 1e-6:
                break
            span = _span_at(chords, t)
            high = (span.root_pc + 7) % 12
            low = _at(high, 28) if fifth and high in _pcs(span) else _at(span.root_pc, 31)
            if any((p - low) % 12 == 6 for a, e, p, _v in sung if a < t + d and t < a + e):
                low = _at(span.root_pc, 31)
            out.append((t, min(d, total - t), [low], velocity - (0 if s == 0 else 7)))
    return out


def _strokes(name: str, chords, total: float, home: int, down: int, loud: bool) -> list:
    """La chitarra del compas: i colpi di MARKS, ognuno sull'accordo che suona in quel momento."""
    events, marks = [], MARKS[name]
    for turn in range(int(round(total / COMPAS + 0.49))):
        for k, (beat, how) in enumerate(marks):
            t = COMPAS * turn + beat
            if t >= total - 1e-6:
                break
            until = marks[k + 1][0] if k + 1 < len(marks) else 12.0
            grip = _grip(_span_at(chords, t), home)
            top, long = grip[-4:], min(until - beat, 1.0)
            if how == "D":                                   # il colpo pieno, le corde una dopo l'altra
                events.append((t, long if loud or beat == 10 else min(long, 0.5), grip, 98 - down, "$arp"))
            elif how == "R":                                 # il ventaglio delle dita: tre colpi, l'ultimo pesa
                events += [(t + j * _T, _T, _grip(_span_at(chords, t + j * _T), home) if j != 1 else top, (72, 66, 84)[j] - down) for j in range(3)]
            elif how in "du":
                events.append((t, long, grip if how == "d" else top, (78 if how == "d" else 70) - down))
            elif how == "x":
                events.append((t, 0.25, grip[:3], 58 - down))
            elif how in "Bb":                                # il pollice: la fondamentale, poi la quinta
                events.append((t, long, [grip[0] if how == "B" or len(grip) < 2 else grip[1]], (92 if how == "B" else 80) - down))
            else:                                            # le dita, a turno sulle corde sopra
                events.append((t, long, [top[(0, 2, 1, 3)[k % 4] % len(top)]], 74 - down))
    return events


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Chi accompagna il flamenco. 'ring': il brano finisce qui, sul colpo secco all'undicesimo tempo."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    sung, bars, scale = _melody_notes(bodies.get("melody") or "") or [], int(round(total / 3.0)), _seven(scale_pcs, tonic)
    loud = role in ("chorus", "end", "loop")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 8)
    line = writer(c, sung, chords, total, total - 3.0 if ring else total, 48, ((1.0, 0.5, 112),))
    out: Dict[str, str] = {}
    near = with_octave(sung, last_chorus)
    if free_part(c, "comp"):
        soft, full = turned(f"{c['seeds']['comp']}/flamenco", c["variants"][1], PLAYING)
        how = "seco" if role == "solo" else full if loud else "rasgueado" if role == "intro" else soft
        out["comp"] = line("comp", _clear(_strokes(how, chords, total, _home(tonic, scale), down, loud), near), _grip)
    if free_part(c, "bass"):                                 # sugli accenti del compas: due passi di tre, tre passi di due
        steps = ((0.0, 2.5, False), (3.0, 2.5, False), (6.0, 2.0, False), (8.0, 2.0, True), (10.0, 1.5, False)) if loud else ((0.0, 2.5, False), (6.0, 1.5, False), (8.0, 1.5, True), (10.0, 1.5, False))
        out["bass"] = line("bass", _bass(chords, total, sung, steps, COMPAS, 86 - down), lambda span: [_at(span.root_pc, 31)]) if role != "intro" else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(compas(bars, role, f"{c['seeds']['drums']}/{role}/{turn + c.get('_lap', 0)}/flamenco", 86 - down, loud, ring), total / 4.0)
    return guests(c, out, line, chords, sung, total, 58 - down)


def rumba_band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
               last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Chi accompagna la rumba. 'ring': il brano finisce qui, sul colpo secco."""
    from .bigband import _gaps, _melody_notes, _on_grid
    from .metal import _write as _write_cells
    sung, bars, scale = _melody_notes(bodies.get("melody") or "") or [], int(round(total / 4.0)), _seven(scale_pcs, tonic)
    loud, home = role in ("chorus", "end", "loop"), _home(tonic, scale)
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 6)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((0.0, 0.5, 110),))
    out: Dict[str, str] = {}
    near = with_octave(sung, last_chorus)
    halt = total - 4.0 if role in ("verse", "solo") and fill_last and bars >= 8 and not ring else total       # lo stacco: tre colpi di tutti e il vuoto, dove il canto resta solo

    def stopped(events: list, notes) -> list:
        if halt >= total - 1e-6:
            return events
        return [(t, min(d, halt - t), *more) for t, d, *more in events if t < halt - 1e-6] + [(halt + s, d, notes(_span_at(chords, halt + s)), 104 - down) for s, d in ((0.0, .5), (.75, .5), (1.5, .5))]
    if free_part(c, "melody") and role == "chorus" and "Guitar" in c["instruments"].get("melody", "") and not bodies.get("harm") and _on_grid(sung, 0.25):
        both = thirds(sung, chords, scale)                   # il ritornello in terze: chi accompagna scansa anche la seconda voce
        out["melody"] = writer(c, [], chords, total, total, 16, ())("melody", both, None)
        sung = [(t, d, p, v) for t, d, notes, v in both for p in reversed(notes)]
        near = with_octave(sung, last_chorus)
    if free_part(c, "comp"):                                 # il ventaglio non si ferma mai: nella strofa e' solo piu' leggero
        fan, events = turned(f"{c['seeds']['comp']}/rumba", c["variants"][1], FANS), []
        slots = [k for k, how in enumerate(fan) if how != "."]
        for bar in range(bars):
            for k, slot in enumerate(slots):
                t, how = 4.0 * bar + slot / 4.0, fan[slot]
                grip, size = _grip(_span_at(chords, t), home), ((slots[k + 1] if k + 1 < len(slots) else 16) - slot) / 4.0
                notes = grip if how == "D" else grip[:1] if how == "B" else grip[:3] if how in "xX" else grip[-3:] if how in "uU" else grip[1:5]
                events.append((t, size, notes, 100 - down - _STROKES[how]))
        out["comp"] = line("comp", _clear(stopped(events, lambda span: _grip(span, home)), near), _grip)
    if free_part(c, "comp2"):                                # la seconda chitarra: nei silenzi corre giu' per la scala, all'inizio annuncia la chiusa
        events, pool = [], [m for m in range(55, 86) if m % 12 in scale]
        spaces = [(8.0 * k + 5.0, 8.0 * k + 7.5) for k in range(bars // 2)] if role == "intro" else _gaps(sung, total, 4.0) if turn or loud else []
        for a, b in spaces:
            n = min(9, int(round((b - a) * 4)))
            if n < 3:
                continue
            goal = _at(_span_at(chords, min(total - 0.25, a + (n - 1) / 4.0)).root_pc, 62)
            at = min(range(len(pool)), key=lambda k: abs(pool[k] - goal))
            events += [(a + k / 4.0, 0.25, [pool[min(len(pool) - 1, at + n - 1 - k)]], 84 - down) for k in range(n - 1)]
            events.append((a + (n - 1) / 4.0, max(0.25, min(1.0, b - a - (n - 1) / 4.0)), [goal], 88 - down))
        out["comp2"] = line("comp2", _clear(events, near), lambda span: [_at(span.root_pc, 64)]) if events else ""
    if free_part(c, "bass"):
        figure = random.Random(f"{c['seeds']['bass']}/rumba").choice((((0.0, 1.5, False), (1.5, 1.5, True), (3.0, 1.0, False)), ((0.0, 1.5, False), (1.5, 0.5, True), (2.0, 1.0, False), (3.0, 1.0, True))))
        out["bass"] = line("bass", stopped(_bass(chords, total, sung, figure, 4.0, 92 - down), lambda span: [_at(span.root_pc, 31)]), lambda span: [_at(span.root_pc, 31)]) if role != "intro" else ""
    if free_part(c, "drums"):
        hits = palms(bars, role, f"{c['seeds']['drums']}/{role}/{turn + c.get('_lap', 0)}/rumba", 90 - down, loud, fill_last and bars >= 8 and halt >= total - 1e-6, ring, c["variants"][2])
        if halt < total - 1e-6:                              # nello stacco le mani battono i tre colpi, poi solo la rincorsa
            first = int(4 * halt)
            hits = {**{slot: cell for slot, cell in hits.items() if slot < first}, **{first + s: (1, "[kick clap]", 104 - down) for s in (0, 3, 6)},
                    first + 14: (1, "conga_open", 84 - down), first + 15: (1, "conga_open", 90 - down)}
        out["drums"] = _write_cells(hits, bars)
    return guests(c, out, line, chords, sung, total, 60 - down)
