"""Il tema e l'assolo del jazz (il carattere "standard" di core.melody_generate.MELODY_CHARACTERS: jazz e swing).

La melodia generica a frasi girava intorno alle stesse tre note, con lo stesso ritmo in ogni battuta, e il ponte non si
distingueva dall'A. Qui si scrive come uno standard, con cellule di due battute (la macchina e' quella di core.melody_bossa):

  - l'A (otto battute): la cellula, la cellula in sequenza sugli accordi nuovi, una linea a ottavi che sale al culmine e
    ridiscende, la cadenza con il respiro; nell'ultima A la cadenza chiude sulla tonica;
  - il ponte (B): piu' in alto e piu' disteso, note lunghe sulle terze e sulle settime, e una linea che riporta all'A;
    nelle atmosfere distese ("/lyric") la cellula e' cantabile: note lunghe, un salto e il ritorno, la levata verso la battuta
    dopo; il culmine e' la testa della cellula piu' in alto;
  - l'assolo: linee a ottavi con gli arpeggi e le note d'approccio cromatiche, con le pause in punti diversi. Il primo giro parte
    dalla testa del tema, il secondo ("solo2") sta piu' in alto, corre di piu' e tocca il culmine.

Con "/bop" nel ruolo il linguaggio e' quello del bebop (core.bebop): l'assolo e' fatto di formule sugli accordi, e nei brani
veloci ("/bop/fast") anche il tema: un motto spigoloso, che torna sugli accordi nuovi, e le linee che gli rispondono.

Le note "<" e ">" delle cellule sono gli approcci: il semitono sotto o sopra la nota che segue.
"""

import random
from typing import List, Optional, Tuple

from . import bebop
from .melody_bossa import Cells, register, tidy
from .melody_polka import _Line

CELL = 8.0
PHRASE = 32.0
BRIDGE_UP = 4                 # semitoni: di quanto il centro del ponte sta sopra quello dell'A
SOLO_UP = 2

THEME_CELLS = (
    # l'arpeggio che sale alla nota tenuta in levare, la risposta che scende
    ((0.0, 0.5, 0), (0.5, 0.5, 1), (1.0, 0.5, 2), (1.5, 1.5, 4), (3.0, 0.5, 4), (3.5, 1.5, 2), (5.5, 0.5, "<"), (6.0, 1.5, 0)),
    # parte in levare: tre note in discesa, la nota tenuta oltre la stanghetta
    ((0.5, 0.5, 3), (1.0, 0.5, 2), (1.5, 0.5, 1), (2.0, 1.0, 2), (3.0, 0.5, 2), (3.5, 2.0, 0), (5.5, 0.5, ">"), (6.0, 0.5, 1), (6.5, 1.0, 0)),
    # il charleston, poi la linea che lo completa
    ((0.0, 1.5, 2), (1.5, 1.5, 3), (3.0, 0.5, 3), (3.5, 1.0, 1), (4.5, 0.5, 0), (5.0, 0.5, "<"), (5.5, 2.0, 1)),
    # il salto di sesta e il ritorno per gradi
    ((0.0, 1.0, -1), (1.0, 0.5, 4), (1.5, 1.5, 3), (3.0, 0.5, 3), (3.5, 1.5, 1), (5.5, 0.5, "<"), (6.0, 0.5, 1), (6.5, 1.0, 2)),
)
# il tema disteso: il sospiro, la levata e la nota lunga, il salto di sesta, la frase che parte in ritardo
LYRIC_CELLS = (
    ((0.0, 1.5, 4), (1.5, 0.5, 3), (2.0, 1.5, 2), (3.5, 2.5, 1), (6.5, 0.5, 1), (7.0, 0.5, 1), (7.5, 0.5, 2)),
    ((1.0, 0.5, 0), (1.5, 0.5, 1), (2.0, 0.5, 2), (2.5, 1.5, 4), (4.0, 1.5, 3), (5.5, 0.5, 3), (6.0, 1.5, 2)),
    ((0.0, 1.0, 0), (1.0, 1.0, 4), (2.0, 1.5, 3), (3.5, 0.5, 3), (4.0, 2.5, 1), (7.0, 0.5, 0), (7.5, 0.5, 1)),
    ((0.5, 0.5, 2), (1.0, 1.0, 3), (2.0, 0.5, 2), (2.5, 2.5, 1), (5.0, 0.5, 1), (5.5, 2.0, 0)),
)
LYRIC_CADENCES = (
    ((0.0, 1.5, 3), (1.5, 0.5, 2), (2.0, 1.0, 1), (3.0, 0.5, 2), (3.5, 3.5, None)),
    ((0.0, 1.0, 2), (1.0, 0.5, 3), (1.5, 1.0, 2), (2.5, 0.5, 1), (3.0, 0.5, 0), (3.5, 3.5, None)),
)
# dopo la testa della cellula al culmine: la discesa
DESCENTS = (
    ((4.0, 1.0, 2), (5.0, 0.5, 1), (5.5, 1.5, 0)),
    ((4.0, 0.5, 2), (4.5, 0.5, 1), (5.0, 0.5, 0), (5.5, 0.5, 1), (6.0, 1.5, -1)),
)
# la terza cellula dell'A e la fine del ponte: la linea a ottavi
LINES = (
    ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 0.5, 6), (2.0, 1.0, 5), (3.0, 0.5, 4), (3.5, 0.5, 3), (4.0, 0.5, 2),
     (4.5, 0.5, 3), (5.0, 0.5, 4), (5.5, 1.5, 2)),
    ((0.5, 0.5, 1), (1.0, 0.5, 2), (1.5, 0.5, 3), (2.0, 0.5, 4), (2.5, 1.0, 5), (3.5, 0.5, "<"), (4.0, 0.5, 4), (4.5, 0.5, 3),
     (5.0, 0.5, 2), (5.5, 0.5, 1), (6.0, 1.0, 2)),
    ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 0.5, 4), (1.5, 0.5, 3), (2.0, 0.5, 2), (2.5, 0.5, 1), (3.0, 0.5, 2), (3.5, 1.5, 4),
     (5.0, 0.5, 3), (5.5, 1.5, 2)),
)
BRIDGE_CELLS = (
    ((0.0, 2.5, 2), (2.5, 0.5, 2), (3.0, 0.5, 2), (3.5, 2.0, 3), (5.5, 0.5, 2), (6.0, 1.5, 1)),
    ((0.0, 1.0, 1), (1.0, 2.0, 3), (3.0, 0.5, 2), (3.5, 2.5, 1), (6.5, 1.0, 2)),
    ((0.5, 2.5, 3), (3.0, 0.5, 3), (3.5, 1.0, 1), (4.5, 0.5, 2), (5.0, 2.5, 3)),
)
SOLO_CELLS = (
    ((0.5, 0.5, 0), (1.0, 0.5, 2), (1.5, 0.5, 4), (2.0, 0.5, 3), (2.5, 0.5, 2), (3.0, 0.5, 1), (3.5, 0.5, "<"), (4.0, 0.5, 2),
     (4.5, 0.5, 1), (5.0, 0.5, 0), (5.5, 1.0, 1)),
    ((0.0, 0.5, 4), (0.5, 0.5, 3), (1.0, 0.5, 2), (1.5, 0.5, "<"), (2.0, 0.5, 2), (2.5, 0.5, 4), (3.0, 0.5, 3), (3.5, 1.5, 2),
     (5.5, 0.5, 1), (6.0, 0.5, 2), (6.5, 1.0, 0)),
    ((1.0, 0.5, 1), (1.5, 1.0, 3), (2.5, 0.5, 2), (3.0, 0.5, 1), (3.5, 0.5, ">"), (4.0, 0.5, 0), (4.5, 0.5, 2), (5.0, 0.5, 4),
     (5.5, 0.5, 3), (6.0, 0.5, 2), (6.5, 1.0, 1)),
    ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 0.5, 6), (2.0, 0.5, 5), (2.5, 0.5, 4), (3.0, 0.5, 3), (3.5, 0.5, "<"),
     (4.0, 0.5, 3), (4.5, 0.5, 2), (5.0, 1.0, 1)),
    ((0.5, 0.5, 3), (1.0, 0.5, 3), (1.5, 1.5, 4), (3.5, 0.5, 3), (4.0, 0.5, 2), (4.5, 0.5, 1), (5.0, 0.5, 0), (5.5, 0.5, "<"),
     (6.0, 1.0, 0)),
)
# il motto dei temi veloci: poche note accentate in levare, con i salti; la linea che risponde parte dopo
BOP_CELLS = (
    ((0.0, 0.5, 2), (0.5, 0.5, 4), (1.5, 0.5, 1), (2.0, 0.5, 2), (2.5, 0.5, 0), (3.5, 1.0, 3), (5.5, 0.5, 1), (6.0, 0.5, 2), (6.5, 0.5, 0)),
    ((0.5, 0.5, 4), (1.0, 0.5, 2), (1.5, 0.5, 0), (2.5, 1.0, 3), (4.0, 0.5, 1), (4.5, 0.5, "<"), (5.0, 0.5, 1), (5.5, 0.5, 4), (6.5, 0.5, 2)),
    ((0.0, 0.25, 2), (0.25, 0.25, 3), (0.5, 0.5, 2), (1.0, 0.5, 0), (1.5, 1.0, 4), (3.0, 0.5, 2), (3.5, 1.0, 1), (5.0, 0.5, 0), (5.5, 0.5, 2),
     (6.0, 0.5, 1)),
    ((1.0, 0.5, 0), (1.5, 0.5, 2), (2.0, 0.5, 4), (2.5, 0.5, 1), (3.5, 0.5, 3), (4.0, 0.5, 3), (4.5, 1.0, 1), (6.0, 0.5, ">"), (6.5, 0.5, 0)),
)
_CADENCES = (
    ((0.0, 0.5, 3), (0.5, 0.5, 2), (1.0, 0.5, 1), (1.5, 1.0, 2), (2.5, 0.5, 1), (3.0, 0.5, 0), (3.5, 3.5, None)),
    ((0.5, 0.5, 2), (1.0, 0.5, 3), (1.5, 0.5, 2), (2.0, 1.0, 1), (3.5, 3.5, None)),
    ((0.0, 1.0, 2), (1.0, 0.5, 1), (1.5, 1.5, 0), (3.0, 0.5, 1), (3.5, 3.5, None)),
)


def _bop_theme(cells, harmony, head, part: str, last: bool, t0: float, end: float, center: float, lo: int, hi: int, tonic: int,
               rng: random.Random) -> list:
    """Le otto battute del tema bebop: il motto (nel ponte note lunghe, per contrasto), la linea che risponde, il motto sugli
    accordi nuovi, la linea che chiude; nell'ultima A arriva sulla tonica ('last')."""
    cell, shift = (rng.choice(BRIDGE_CELLS), 0) if part == "bridge" else (head, rng.choice((-2, 0, 2)))
    gap = rng.choice((0.5, 0.5, 1.0))
    out: list = []
    used: dict = {}
    for k, t in enumerate((t0, t0 + 2 * CELL)):
        stop = min(end, t + 2 * CELL)
        out += cells.write(cell, t, center + shift * k, stop, out[-1][2] if out else None)
        prev, a = out[-1][2], t + CELL + gap
        if not k:
            out += bebop.close(harmony, bebop.line(harmony, cells.home, a, stop - 1.5, center + 1, lo, hi, rng, prev, used=used), stop - 0.5, rng)
            continue
        at = stop - 2.5                                    # l'arrivo: in levare, prima del terzo tempo dell'ultima battuta
        home = [m for m in cells.line.chord_tones(at) if m % 12 == tonic]
        land = cells.near(home if last and home else cells.colours(at), center - 1, heard=(at,))
        out += bebop.line(harmony, cells.home, a, at, center - 1, lo, hi, rng, prev, land, used)
        out.append((at, 1.5 if last else 1.0, land, False))
    return out


def jazz_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "theme" (l'A), "end" (l'ultima A, uguale ma chiusa sulla tonica), "bridge", "solo", "solo2";
    con "/lyric" in coda il tema e' disteso; con "/bop" l'assolo e' bebop, con "/fast" anche il tema."""
    role, *manner = role.split("/")
    lyric, bop, fast, second = "lyric" in manner, "bop" in manner, "fast" in manner, role == "solo2"
    part = "solo" if second else role if role in ("bridge", "solo") else "theme"
    rng = random.Random(f"{seed}/jazz/{role if second else part}")             # l'ultima A ha le scelte delle altre
    head = random.Random(f"{seed}/jazz/testa").choice(BOP_CELLS if fast else LYRIC_CELLS if lyric else THEME_CELLS)
    up = {"bridge": BRIDGE_UP, "solo": SOLO_UP}.get(part, 0) + (2 if second else 0)
    center, lo, hi = register(range_low, range_high, comfort_high, up + lift, 8, 11, BRIDGE_UP)
    if bop and part == "solo":
        lo = max(range_low, lo - 5)                        # le linee dell'assolo girano su due ottave
    scale = {pc % 12 for pc in scale_pcs}
    if {(tonic + i) % 12 for i in (4, 7, 8, 9)} <= scale:
        scale.discard((tonic + 8) % 12)                    # la sesta bemolle della scala bebop e' di passaggio, non un grado
    harmony = harmony_cls(chords, list(scale_pcs), lo, hi)
    cells = Cells(_Line(harmony, sorted(scale), lo, hi), tonic, sorted(scale), rootless=True)

    notes: List[Tuple[float, float, int, bool]] = []
    starts: List[float] = []
    prev: Optional[int] = None
    used: dict = {}
    t0 = 0.0
    while t0 < total - 1e-6:
        end = min(total, t0 + PHRASE)
        starts.append(t0)
        if bop and part == "solo":
            quote = []
            if not second and end - t0 > CELL + 1e-6:      # il primo giro parte dalla testa del tema
                quote = cells.write(head, t0, center, end, prev, until=bar_beats)
            made = quote + bebop.chorus(harmony, cells.home, t0, end - t0, center, lo, hi, rng, bar_beats if quote else 0.0,
                                        quote[-1][2] if quote else prev, used)
            notes += made
            prev = made[-1][2] if made else prev
            t0 = end
            continue
        if fast and end - t0 > 2 * CELL + 1e-6:
            made = _bop_theme(cells, harmony, head, part, role == "end" and end >= total - 1e-6, t0, end, center, lo, hi, tonic, rng)
            notes += made
            prev = made[-1][2] if made else prev
            t0 = end
            continue
        count = max(1, int(round((end - t0) / CELL)))
        line, cadence = rng.choice(LINES), rng.choice(LYRIC_CADENCES if lyric and part != "solo" else _CADENCES)
        shift = rng.choice((-2, -2, 2))
        if part == "solo":
            first, other = rng.sample(SOLO_CELLS, 2)
            if second:                                     # il secondo giro: l'idea, la corsa, il culmine
                plan = [(first, 0), (line, 1), (other, 4), (cadence, None)]
            else:                                          # il primo: la testa del tema, poi si allontana
                quote = tuple(n for n in head if n[0] < bar_beats) + tuple(n for n in first if n[0] >= bar_beats)
                plan = [(quote, 0), (first, shift), (other, 3), (cadence, None)]
        elif part == "bridge":
            cell = rng.choice(BRIDGE_CELLS)
            plan = [(cell, 0), (cell, shift), (cell, 1), (line, -3)]         # la linea riporta giu', verso l'A
        else:
            if lyric or rng.random() < 0.5:                # il culmine e' la testa della cellula, piu' in alto
                line = tuple(n for n in head if n[0] < bar_beats) + rng.choice(DESCENTS)
                climb = 4
            else:
                climb = 0
            plan = [(head, 0), (head, shift), (line, climb), (cadence, None)]
        if count < len(plan):                              # una sezione breve: l'inizio e la chiusa
            plan = plan[:count - 1] + plan[-1:]
        for k, (cell, offset) in enumerate(plan):
            t = t0 + k * CELL
            stop = min(end, t + CELL)
            land = None
            anchor = center + (offset or 0)
            if offset is None:
                at = min(stop - 0.5, t + bar_beats)
                home = [m for m in cells.line.chord_tones(at) if m % 12 == tonic]
                pool = home if role == "end" and stop >= total - 1e-6 and home else cells.colours(at)
                land = cells.near(pool, (prev or center) * 0.4 + (center - 1) * 0.6, heard=(at,))
                anchor = land
            made = cells.write(cell, t, anchor, stop, prev, land=land)
            notes += made
            if made:
                prev = made[-1][2]
        t0 = end
    return tidy(notes), harmony, starts, PHRASE
