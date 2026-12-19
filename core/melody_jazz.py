"""Il tema e l'assolo del jazz (il carattere "standard" di core.melody_generate.MELODY_CHARACTERS: jazz e swing).

La melodia generica a frasi girava intorno alle stesse tre note, con lo stesso ritmo in ogni battuta, e il ponte non si
distingueva dall'A. Qui si scrive come uno standard, con cellule di due battute (la macchina e' quella di core.melody_bossa):

  - l'A (otto battute): la cellula, la cellula in sequenza sugli accordi nuovi, una linea a ottavi che sale al culmine e
    ridiscende, la cadenza con il respiro; nell'ultima A la cadenza chiude sulla tonica;
  - il ponte (B): piu' in alto e piu' disteso, note lunghe sulle terze e sulle settime, e una linea che riporta all'A;
  - l'assolo: linee a ottavi con gli arpeggi e le note d'approccio cromatiche, un'idea ripresa in sequenza e poi superata,
    con le pause in punti diversi.

Le note "<" e ">" delle cellule sono gli approcci: il semitono sotto o sopra la nota che segue.
"""

import random
from typing import List, Optional, Tuple

from .melody_bossa import Cells, register, tidy
from .melody_polka import _Line

CELL = 8.0
PHRASE = 32.0
BRIDGE_UP = 4                 # semitoni: di quanto il centro del ponte sta sopra quello dell'A
SOLO_UP = 2

THEME_CELLS = (
    # l'arpeggio che sale alla nota tenuta in levare, la risposta che scende
    ((0.0, 0.5, 0), (0.5, 0.5, 1), (1.0, 0.5, 2), (1.5, 1.5, 4), (3.0, 0.5, 3), (3.5, 1.5, 2), (5.5, 0.5, "<"), (6.0, 1.0, 0)),
    # parte in levare: tre note in discesa, la nota tenuta oltre la stanghetta
    ((0.5, 0.5, 3), (1.0, 0.5, 2), (1.5, 0.5, 1), (2.0, 1.0, 2), (3.5, 2.0, 0), (5.5, 0.5, ">"), (6.0, 0.5, 1), (6.5, 1.0, 0)),
    # il charleston, poi la linea che lo completa
    ((0.0, 1.5, 2), (1.5, 1.0, 3), (3.0, 0.5, 2), (3.5, 1.0, 1), (4.5, 0.5, 0), (5.0, 0.5, "<"), (5.5, 2.0, 1)),
    # il salto di sesta e il ritorno per gradi
    ((0.0, 1.0, -1), (1.0, 0.5, 4), (1.5, 1.5, 3), (3.0, 0.5, 2), (3.5, 1.5, 1), (5.5, 0.5, "<"), (6.0, 0.5, 1), (6.5, 1.0, 2)),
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
    ((0.0, 2.5, 2), (2.5, 0.5, 1), (3.0, 0.5, 2), (3.5, 2.0, 3), (5.5, 0.5, 2), (6.0, 1.0, 1)),
    ((0.0, 1.0, 1), (1.0, 2.0, 3), (3.0, 0.5, 2), (3.5, 2.5, 1), (6.5, 1.0, 2)),
    ((0.5, 2.5, 3), (3.0, 0.5, 2), (3.5, 1.0, 1), (4.5, 0.5, 2), (5.0, 2.0, 3)),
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
_CADENCES = (
    ((0.0, 0.5, 3), (0.5, 0.5, 2), (1.0, 0.5, 1), (1.5, 1.0, 2), (2.5, 0.5, 1), (3.0, 0.5, 0), (3.5, 2.5, None)),
    ((0.5, 0.5, 2), (1.0, 0.5, 3), (1.5, 0.5, 2), (2.0, 1.0, 1), (3.5, 2.5, None)),
    ((0.0, 1.0, 2), (1.0, 0.5, 1), (1.5, 1.5, 0), (3.0, 0.5, 1), (3.5, 2.5, None)),
)


def jazz_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "theme" (l'A), "end" (l'ultima A, uguale ma chiusa sulla tonica), "bridge", "solo"."""
    part = role if role in ("bridge", "solo") else "theme"
    rng = random.Random(f"{seed}/jazz/{part}")             # l'ultima A ha le scelte delle altre
    up = {"bridge": BRIDGE_UP, "solo": SOLO_UP}.get(part, 0)
    center, lo, hi = register(range_low, range_high, comfort_high, up + lift, 8, 11, BRIDGE_UP)
    scale = {pc % 12 for pc in scale_pcs}
    if {(tonic + i) % 12 for i in (4, 7, 8, 9)} <= scale:
        scale.discard((tonic + 8) % 12)                    # la sesta bemolle della scala bebop e' di passaggio, non un grado
    harmony = harmony_cls(chords, list(scale_pcs), lo, hi)
    cells = Cells(_Line(harmony, sorted(scale), lo, hi), tonic, sorted(scale), rootless=True)

    notes: List[Tuple[float, float, int, bool]] = []
    starts: List[float] = []
    prev: Optional[int] = None
    t0 = 0.0
    while t0 < total - 1e-6:
        end = min(total, t0 + PHRASE)
        starts.append(t0)
        count = max(1, int(round((end - t0) / CELL)))
        line, cadence = rng.choice(LINES), rng.choice(_CADENCES)
        shift = rng.choice((-2, -2, 2))
        if part == "solo":
            first, second = rng.sample(SOLO_CELLS, 2)
            plan = [(first, 0), (first, shift), (second, 3), (cadence, None)]
        elif part == "bridge":
            cell = rng.choice(BRIDGE_CELLS)
            plan = [(cell, 0), (cell, shift), (cell, 1), (line, -3)]         # la linea riporta giu', verso l'A
        else:
            cell = rng.choice(THEME_CELLS)
            plan = [(cell, 0), (cell, shift), (line, 0), (cadence, None)]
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
