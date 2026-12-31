"""La melodia del punk: frasi corte di due battute, gridate su poche note, a crome dritte.

  - la strofa e' quasi parlata: una nota ribattuta che si muove di un grado o due, poi la band da sola; la frase torna tre volte e
    la quarta chiude sulla tonica;
  - il ritornello e' uno slogan in alto, con la risposta del coro in semiminime nella battuta dopo;
  - l'assolo e' corto: un riff di poche note ribattute, non una scala.

Le figure sono in semitoni sopra la tonica; le note che pesano vanno sull'accordo (core.rocknroll._Singer).
"""

import random
from typing import List, Optional, Tuple

from .rocknroll import CELL, _Singer

VERSE_LINES = (
    ((0.0, 0.5, 4), (0.5, 0.5, 4), (1.0, 0.5, 4), (1.5, 0.5, 4), (2.0, 0.5, 2), (2.5, 0.5, 4), (3.0, 0.5, 2), (3.5, 0.5, 0),
     (4.0, 1.0, 0)),
    ((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 0.5, 7), (1.5, 0.5, 9), (2.0, 1.0, 7), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 1.0, 0)),
    ((0.5, 0.5, 0), (1.0, 0.5, 4), (1.5, 0.5, 4), (2.0, 0.5, 4), (2.5, 0.5, 2), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 1.0, 0)),
    ((0.0, 1.0, 7), (1.0, 0.5, 7), (1.5, 0.5, 9), (2.0, 0.5, 7), (2.5, 0.5, 4), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 1.0, 4)),
    # che camminano per gradi
    ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 1.0, 7), (2.0, 0.5, 5), (2.5, 0.5, 4), (3.0, 1.0, 2), (4.0, 0.5, 4), (4.5, 1.0, 2)),
    ((0.5, 0.5, 7), (1.0, 0.5, 7), (1.5, 0.5, 5), (2.0, 1.0, 4), (3.0, 0.5, 5), (3.5, 0.5, 4), (4.0, 1.5, 2)),
    ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 1.0, 4), (2.5, 0.5, 5), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 1.0, 0)),
)
CHORUS_LINES = (
    ((0.0, 1.0, 12), (1.0, 0.5, 12), (1.5, 0.5, 12), (2.0, 0.5, 10), (2.5, 0.5, 9), (3.0, 1.0, 7), (4.0, 1.0, 12), (5.0, 1.0, 12)),
    ((0.0, 0.5, 7), (0.5, 0.5, 9), (1.0, 1.0, 12), (2.0, 0.5, 12), (2.5, 0.5, 10), (3.0, 1.0, 9), (4.0, 1.0, 9), (5.0, 1.0, 7)),
    ((0.0, 0.5, 12), (0.5, 0.5, 12), (1.0, 0.5, 12), (1.5, 0.5, 14), (2.0, 1.0, 12), (3.0, 1.0, 10), (4.0, 1.0, 7), (5.0, 1.0, 9)),
    ((0.0, 1.5, 12), (1.5, 0.5, 11), (2.0, 1.0, 9), (3.0, 1.0, 7), (4.0, 1.0, 9), (5.0, 1.0, 7)),
    ((0.0, 0.5, 7), (0.5, 1.0, 9), (1.5, 0.5, 9), (2.0, 1.0, 11), (3.0, 1.0, 12), (4.0, 1.0, 11), (5.0, 1.0, 9)),
    ((0.0, 1.0, 14), (1.0, 1.0, 12), (2.0, 0.5, 12), (2.5, 0.5, 11), (3.0, 1.0, 9), (4.0, 1.0, 11), (5.0, 1.0, 12)),
)
SOLO_LINES = (
    ((0.0, 0.5, 12), (0.5, 0.5, 12), (1.0, 0.5, 14), (1.5, 0.5, 12), (2.0, 0.5, 12), (2.5, 0.5, 10), (3.0, 0.5, 9), (3.5, 0.5, 7),
     (4.0, 0.5, 7), (4.5, 0.5, 9), (5.0, 1.0, 7)),
    ((0.0, 0.5, 7), (0.5, 0.5, 9), (1.0, 0.5, 12), (1.5, 0.5, 12), (2.0, 0.5, 14), (2.5, 0.5, 12), (3.0, 0.5, 10), (3.5, 0.5, 9),
     (4.0, 0.5, 7), (4.5, 0.5, 9), (5.0, 1.0, 7)),
    ((0.0, 0.5, 4), (0.5, 0.5, 4), (1.0, 0.5, 5), (1.5, 0.5, 7), (2.0, 0.5, 7), (2.5, 0.5, 9), (3.0, 0.5, 12), (3.5, 0.5, 10),
     (4.0, 1.0, 9), (5.0, 1.0, 7)),
)
# la quarta frase: si chiude sulla tonica, il ritornello in alto
CLOSES = {
    "verse": (((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 0.5, 7), (1.5, 0.5, 4), (2.0, 0.5, 4), (2.5, 0.5, 2), (3.0, 0.5, 4), (3.5, 0.5, 2),
               (4.0, 1.5, 0)),),
    "chorus": (((0.0, 0.5, 12), (0.5, 0.5, 12), (1.0, 0.5, 14), (1.5, 0.5, 12), (2.0, 0.5, 9), (2.5, 0.5, 7), (3.0, 0.5, 9),
                (3.5, 0.5, 11), (4.0, 2.0, 12)),
               ((0.0, 1.0, 12), (1.0, 0.5, 9), (1.5, 0.5, 7), (2.0, 0.5, 4), (2.5, 0.5, 4), (3.0, 0.5, 2), (3.5, 0.5, 2),
                (4.0, 2.0, 0))),
    "solo": (((0.0, 0.5, 12), (0.5, 0.5, 9), (1.0, 0.5, 12), (1.5, 0.5, 9), (2.0, 0.5, 7), (2.5, 0.5, 4), (3.0, 0.5, 4), (3.5, 0.5, 2),
              (4.0, 2.0, 0)),),
}


def punk_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end" (il ritornello), "solo" o la strofa."""
    part = "chorus" if role in ("chorus", "end") else "solo" if role == "solo" else "verse"
    theme, turn = divmod(int(seed), 8)                     # 'seed': il seme del tema per otto, piu' la volta della sezione
    rng = random.Random(f"{theme}/punk/{part}")
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 60 + tonic
    while home + 14 > reach and home - 12 >= range_low:    # lo slogan sta all'ottava sopra: deve starci
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, list(scale_pcs), max(range_low, home - 3), reach)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    singer = _Singer(harmony, tonic, minor, harmony.low, harmony.high, sevenths=False)
    table = {"chorus": CHORUS_LINES, "solo": SOLO_LINES, "verse": VERSE_LINES}[part]
    line, close = rng.choice(table), rng.choice(CLOSES[part])
    other = table[(table.index(line) + turn + (part == "verse")) % len(table)]                # la terza volta la frase e' un'altra
    close = CLOSES[part][(CLOSES[part].index(close) + turn) % len(CLOSES[part])]
    # ogni brano ha lo slogan suo: un gesto di ritmo e uno di profilo (prima le frasi erano le stesse quattro per tutti)
    from .insieme import kindred
    line, other, close = kindred((line, other, close), f"{theme}/punk/{part}", (0, 2, 4, 5, 7, 9, 11, 12, 14), ways=("puntato", "unito", "pari"))
    notes: List[Tuple[float, float, int, bool]] = []
    starts: List[float] = []
    t = 0.0
    while t < total - 1e-6:
        if abs(t % (4 * CELL)) < 1e-6:
            starts.append(t)
        ending = abs(t % (4 * CELL) - 3 * CELL) < 1e-6 or t + CELL >= total - 1e-6
        notes += singer.write(close if ending and total > CELL else other if abs(t % (4 * CELL) - 2 * CELL) < 1e-6 else line, t, home, min(total, t + CELL))
        t += CELL
    from .insieme import led, soften
    from .soul import _seven
    # posate sugli accordi, le frasi saltavano piu' di com'erano scritte: tornano per gradi, le note ribattute dello slogan restano
    return led(soften(notes, harmony), harmony, _seven(scale_pcs, tonic), pull=0.6, pure=0.5, hold=1.0), harmony, starts, CELL
