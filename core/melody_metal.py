"""Il tema del metal: un motivo di due battute in sequenza sugli accordi, il ritornello a note larghe, l'assolo a sedicesimi.

Prima la melodia ripeteva una nota lunga e una corta sulla stessa terza. Qui un motivo e' scritto in gradi della scala sopra la
fondamentale dell'accordo, e si sposta con gli accordi (la sequenza); la seconda meta' della frase sale al culmine e chiude sulla
tonica. Strofa, ritornello e assolo scelgono dal seme un motivo ciascuno: la strofa sta bassa e martellata, con la seconda bemolle e
la quinta diminuita; prima cantava per gradi come una canzone.
"""

import random
from typing import List, Optional, Tuple

PHRASE = 16.0

# motivi di una battuta: (inizio, durata, gradi sopra la fondamentale); i gradi pari sono note dell'accordo, "t" la quinta diminuita.
# La strofa martella la tonica, scivola sulla seconda bemolle e poi lascia respirare il riff
VERSE = (
    (((0.0, 0.5, 0), (0.5, 0.5, 0), (1.0, 0.5, 0), (1.5, 0.5, 1), (2.0, 1.5, 0)), ((0.0, 0.5, 2), (0.5, 0.5, 1), (1.0, 1.5, 0))),
    (((0.0, 0.75, 0), (0.75, 0.75, 2), (1.5, 0.5, 1), (2.0, 1.5, 0)), ((0.0, 0.5, 4), (0.5, 0.5, "t"), (1.0, 0.5, 3), (1.5, 1.5, 2))),
    (((0.0, 1.0, 4), (1.0, 0.5, "t"), (1.5, 0.5, 3), (2.0, 0.5, 2), (2.5, 0.5, 1), (3.0, 1.0, 0)),
     ((0.0, 0.5, 0), (0.5, 0.5, 0), (1.0, 0.5, 1), (1.5, 1.5, 0))),
    (((0.0, 0.5, 0), (0.5, 0.25, 0), (0.75, 0.25, 0), (1.0, 0.5, 2), (1.5, 0.25, 0), (1.75, 0.25, 0), (2.0, 0.5, 3), (2.5, 0.5, 2),
      (3.0, 0.5, 1), (3.5, 0.5, 0)), ((0.0, 1.0, 2), (1.0, 0.5, 1), (1.5, 1.5, 0))),
    (((0.0, 1.5, 0), (1.5, 0.5, 1), (2.0, 1.5, 2)), ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 0.5, 4), (1.5, 1.5, 2))),
)
# il ritornello: note lunghe, che le due chitarre tengono in terza
CHORUS = (
    (((0.0, 3.0, 4), (3.0, 1.0, 5)), ((0.0, 2.0, 4), (2.0, 1.0, 2), (3.0, 1.0, 3))),
    (((0.0, 1.5, 7), (1.5, 0.5, 6), (2.0, 2.0, 4)), ((0.0, 1.5, 5), (1.5, 0.5, 4), (2.0, 2.0, 2))),
    (((0.0, 2.0, 4), (2.0, 2.0, 7)), ((0.0, 3.0, 6), (3.0, 0.5, 5), (3.5, 0.5, 4))),
    (((0.0, 1.0, 2), (1.0, 1.0, 4), (2.0, 2.0, 7)), ((0.0, 1.5, 6), (1.5, 0.5, 5), (2.0, 2.0, 4))),
)


def _run(steps, dur=0.25):
    return tuple((k * dur, dur, step) for k, step in enumerate(steps))


SOLO = (
    # la scala a gruppi di quattro
    (_run((0, 1, 2, 3, 1, 2, 3, 4, 2, 3, 4, 5, 4, 3, 2, 1)), ((0.0, 1.0, 4), (1.0, 0.5, 5), (1.5, 0.5, 4), (2.0, 1.5, 2))),
    # l'arpeggio che sale e scende
    (_run((0, 2, 4, 7, 6, 5, 4, 2, 0, 2, 4, 7, 6, 5, 4, 3)), ((0.0, 0.5, 2), (0.5, 0.5, 4), (1.0, 2.0, 7))),
    # il pedale: la nota alta torna fra quelle che scendono
    (_run((7, 4, 7, 5, 7, 4, 7, 3, 4, 3, 4, 2, 3, 2, 1, 0)), _run((4, 5, 4, 3, 2, 3, 2, 1), 0.5)),
    # l'arpeggio a ventaglio, su e giu' per due ottave
    (_run((0, 2, 4, 7, 9, 11, 9, 7, 4, 7, 9, 11, 9, 7, 4, 2)), _run((4, 5, 4, 2, 4, 5, 7, 5, 4, 2, 1, 0)) + ((3.0, 1.0, 2),)),
    # la nota ribattuta col plettro, che scende un semitono o un tono alla volta
    (_run((7, 7, 7, 7, 6, 6, 6, 6, 5, 5, 5, 5, 4, 4, 4, 4)), ((0.0, 0.5, 5), (0.5, 0.5, 4), (1.0, 0.5, 2), (1.5, 2.0, 4))),
    # crome che cantano, poi la volata
    (((0.0, 1.0, 4), (1.0, 0.5, 5), (1.5, 0.5, 7), (2.0, 1.0, 6), (3.0, 1.0, 4)), _run((7, 6, 5, 4, 6, 5, 4, 3, 5, 4, 3, 2, 4, 3, 2, 1))),
)


class _Guitar:
    def __init__(self, harmony, scale_pcs, low: int, high: int):
        self.harmony, self.scale, self.low, self.high = harmony, {pc % 12 for pc in scale_pcs}, low, high

    def local(self, t: float) -> set:
        """La scala sull'accordo: la nota della scala a un semitono da una nota dell'accordo che la scala non ha le lascia il posto."""
        from .melody_generate import _chord_pcs
        tones = {pc % 12 for pc in _chord_pcs(self.harmony.chord_at(t))}
        outside = tones - self.scale
        return {pc for pc in self.scale if not any((pc - o) % 12 in (1, 11) for o in outside)} | tones

    def pitch(self, t: float, root: int, step, heavy: bool) -> int:
        from .melody_generate import _chord_pcs
        if step == "t":
            return root + 6
        pool = [m for m in range(root - 24, root + 37) if m % 12 in self.local(t)]
        at = min(range(len(pool)), key=lambda i: abs(pool[i] - root)) + step      # l'accordo puo' cambiare a meta' battuta
        pitch = pool[max(0, min(len(pool) - 1, at))]
        if heavy:
            tones = {pc % 12 for pc in _chord_pcs(self.harmony.chord_at(t))}
            pitch = min((m for m in pool if m % 12 in tones), key=lambda m: (abs(m - pitch), m))
        return pitch

    def bar(self, t0: float, root: int, cell, climb: int = 0):
        """Una battuta del motivo, tutta alla stessa ottava: se esce dal registro si sposta intera, non nota per nota."""
        changes = {round(span.start_beat, 3) for span in self.harmony.chords}
        figure = [(t0 + s, d, self.pitch(t0 + s, root, k if k == "t" else k + climb, s == 0.0 or d >= 1.0 or round(t0 + s, 3) in changes))
                  for s, d, k in cell]
        top, bottom = max(p for _s, _d, p in figure), min(p for _s, _d, p in figure)
        shift = 0
        while top + shift > self.high:
            shift -= 12
        if bottom + shift < self.low and top + shift + 12 <= self.high:
            shift += 12
        return [(s, d, p + shift) for s, d, p in figure]


def metal_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end" (il ritornello, poi la tonica tenuta), "solo" o la strofa."""
    part = "chorus" if role in ("chorus", "end") else "solo" if role == "solo" else "verse"
    theme, turn = divmod(int(seed), 8)                     # 'seed': il seme del tema per otto, piu' la volta della sezione
    rng = random.Random(f"{theme}/metal/{part}")
    table = {"chorus": CHORUS, "solo": SOLO, "verse": VERSE}[part]
    order = rng.sample(range(len(table)), len(table))
    reach = min(range_high, comfort_high) if comfort_high else range_high
    center = {"verse": 64, "chorus": 69, "solo": 70}[part] + lift
    center = min(center, reach - 9)
    low, high = max(range_low, center - 9), min(reach, center + 16)
    harmony = harmony_cls(chords, list(scale_pcs), low, high)
    player = _Guitar(harmony, scale_pcs, low, high)

    def root_near(t: float, around: int) -> int:
        pc = harmony.chord_at(t).root_pc % 12
        return min((m for m in range(around - 11, around + 12) if m % 12 == pc), key=lambda m: (abs(m - around), -m))

    notes: List[Tuple[float, float, int, bool]] = []
    starts: List[float] = []
    bar, bars = 0, int(round(total / bar_beats))
    root = root_near(0.0, center - 2)
    while bar < bars:
        t0 = bar * bar_beats
        in_phrase = bar % 4
        if in_phrase == 0:
            starts.append(t0)
            root = root_near(t0, center - 2)
        phrase = bar // 4
        # la frase: motivo, risposta, motivo in sequenza, chiusa; l'assolo cambia motivo a ogni frase
        # (nelle riprese la seconda frase ha un altro motivo: la prima resta quella che si riconosce)
        again = turn if turn and part != "solo" and phrase % 2 else 0
        motif = table[order[((phrase if part == "solo" else phrase // 2 if part == "verse" else 0) + again) % len(table)]]
        root = root_near(t0, root if in_phrase else center - 2)
        final = bar == bars - 1
        if final or (in_phrase == 3 and phrase % 2 == 1):
            last = notes[-1][2] if notes else center + 5     # la chiusa parte vicino a dove il tema e' arrivato, non una nona sotto
            near = lambda pc: min((m for m in range(low, high + 1) if m % 12 == pc % 12),
                                  key=lambda m: (abs(m + 4 - last) + abs(m - center) / 2.0, m))
            tonic_note = near(tonic)
            span = harmony.chord_at(t0)
            from .melody_generate import _chord_pcs
            if tonic % 12 not in {pc % 12 for pc in _chord_pcs(span)}:
                tonic_note = near(span.root_pc)
            figure = [(t0, min(3.0 if not (final and role == "end") else 4.0, total - t0), tonic_note)]
            if not (final and role == "end"):
                up, between = (next((m for m in range(tonic_note + a, tonic_note + b) if ok(m)), tonic_note) for a, b, ok in (
                    (3, 8, lambda m: m % 12 in {pc % 12 for pc in _chord_pcs(harmony.chord_at(t0))}),
                    (1, 4, lambda m: m % 12 in player.local(t0 + 1.0))))
                figure = [(t0, 1.0, up), (t0 + 1.0, 0.5, between), (t0 + 1.5, 2.0, tonic_note)]
        else:
            cell = motif[1] if in_phrase in (1, 3) else motif[0]
            climb = 2 if in_phrase == 2 and part != "verse" and phrase % 2 == 1 else 0        # il culmine: un accordo piu' su
            figure = player.bar(t0, root, cell, climb)
        notes += [(s, min(d, total - s), p, False) for s, d, p in figure if s < total - 1e-6]
        bar += 1
    return notes, harmony, starts, PHRASE
