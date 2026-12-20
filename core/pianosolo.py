"""Il pianoforte solo dei brani rapidi: la destra canta, la sinistra apre gli accordi in un arpeggio largo.

- la sinistra ha una figura sola per sezione: il basso e le note dell'accordo distese sopra, senza mai coprire il canto;
- la strofa canta a mezza voce; alla ripresa e' fiorita e la sinistra si muove di piu'; nel ritornello la destra raddoppia le note
  lunghe alla sesta o alla terza sotto e la sinistra parte dall'ottava bassa; l'ultimo e' il piu' pieno.

Prima la sinistra alternava bassi e accordi con vuoti a caso, sempre nello stesso registro.
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, soften, writer
from .marcia import flow
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
VERSE = (
    (((0, 1.5, 4), (1.5, .5, 3), (2, 1, 4), (3, 1, 5), (4, 2, 4), (6, 1, 2)), ((0, 1.5, 3), (1.5, .5, 2), (2, 1, 3), (3, 1, 4), (4, 3, 3)),
     ((0, 1.5, 4), (1.5, .5, 5), (2, 1, 6), (3, 1, 7), (4, 2, 6), (6, 1, 5)), ((0, 1.5, 4), (1.5, .5, 3), (2, 1, 2), (3, 1, 3), (4, 3, 4))),
    (((0, 1, 2), (1, 1, 4), (2, 2, 5), (4, 1, 4), (5, 1, 3), (6, 1.5, 2)), ((0, 1, 1), (1, 1, 3), (2, 2, 4), (4, 1, 3), (5, 1, 2), (6, 1.5, 1)),
     ((0, 1, 2), (1, 1, 4), (2, 2, 7), (4, 1, 6), (5, 1, 5), (6, 1.5, 4)), ((0, 1, 5), (1, 1, 4), (2, 1, 3), (3, 1, 2), (4, 3, 4))),
    (((0, 2, 7), (2, 1, 6), (3, 1, 5), (4, 1, 6), (5, 2, 4)), ((0, 2, 5), (2, 1, 4), (3, 1, 3), (4, 1, 4), (5, 2, 2)),
     ((0, 2, 4), (2, 1, 5), (3, 1, 6), (4, 1, 7), (5, 2, 8)), ((0, 1, 7), (1, 1, 6), (2, 1, 5), (3, 1, 3), (4, 3, 4))),
)
CHORUS = (
    (((0, 2, 9), (2, 1, 10), (3, 1, 9), (4, 2, 8), (6, 1, 7), (7, 1, 8)), ((0, 2, 9), (2, 1, 8), (3, 1, 7), (4, 3, 6)),
     ((0, 2, 9), (2, 1, 10), (3, 1, 11), (4, 2, 10), (6, 1, 9), (7, 1, 8)), ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 6), (4, 3, 7))),
    (((0, 1, 7), (1, 1, 8), (2, 2, 11), (4, 1, 10), (5, 1, 9), (6, 1.5, 8)), ((0, 1, 7), (1, 1, 8), (2, 2, 10), (4, 1, 9), (5, 1, 8), (6, 1.5, 7)),
     ((0, 1, 7), (1, 1, 8), (2, 2, 11), (4, 1, 12), (5, 1, 11), (6, 1.5, 10)), ((0, 1, 9), (1, 1, 8), (2, 1, 7), (3, 1, 8), (4, 3, 7))),
)
# la sinistra: i gradini (il basso, la quinta, l'ottava, la decima e su) per otto crome
LEFT = {"soft": ((0, 1, 2, 3, 2, 1, 2, 1), (0, 1, 3, 2, 1, 2, 3, 2)), "full": ((0, 1, 2, 3, 4, 3, 2, 1), (0, 2, 3, 4, 1, 3, 4, 2))}


def solo_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    low = role in ("verse", "bridge")
    tune = random.Random(f"{theme}/pianosolo/{low}").choice(VERSE if low else CHORUS)
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    plan = [tune[-1] if k == cells - 1 else tune[(k + (2 if role == "bridge" else 0)) % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, 0, role == "end")
    if low and turn % 2:
        made = flow(made, scale, min(range_high, comfort_high or range_high), True)
    return (soften(made, harmony), harmony, *rest)


def spread(span, low: int = 36) -> List[int]:
    """L'accordo disteso: il basso, la quinta, l'ottava, la decima, la dodicesima."""
    root, pcs = _at(span.root_pc, low), _pcs(span)
    above = [p for p in range(root + 5, root + 31) if p % 12 in pcs]
    fifth = next((p for p in above if p % 12 == (root + 7) % 12), above[0])
    return ([root, fifth] + [p for p in above if p > fifth])[:5]


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le due mani di una sezione. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    sung = _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "end", "loop", "fade")
    down, out = {"light": 4, "normal": 2}.get(level, 0) + (0 if loud else 6), {}
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 66),))
    if free_part(c, "comp"):
        shapes = LEFT["full" if loud or turn else "soft"]
        shape = shapes[(random.Random(f"{c['seeds']['comp']}/pianosolo").randrange(2) + turn) % 2]
        events, bars = [], int(round(total / 4.0))
        for bar in range(bars):
            for k, rung in enumerate(shape):
                t = 4.0 * bar + k / 2.0
                span = _span_at(chords, t)
                fresh = k and _span_at(chords, t - 0.5) is not span                              # l'accordo nuovo riparte dal basso
                tones = spread(span)
                notes = [tones[0 if fresh else min(rung, len(tones) - 1)]]
                if k == 0 and loud and notes[0] - 12 >= 24:
                    notes = [notes[0] - 12, notes[0]]
                swell = 4 if bar % 4 == 2 else 0
                events.append((t, 0.5, notes, 78 - down + swell - (0 if k == 0 or fresh else 10)))
        out["comp"] = line("comp", _clear(events, sung), lambda span: spread(span)[:4])
    if free_part(c, "melody") and sung and loud:             # la destra raddoppia le note lunghe, sotto
        events = []
        for t, d, p, v in sung:
            pcs = _pcs(_span_at(chords, t))
            under = [q for q in range(p - 9, p - 2) if q % 12 in pcs and q >= 58 and (p - q) in (3, 4, 8, 9)]
            events.append((t, d, [under[0] if turn else under[-1], p] if under and d >= (1.0 if turn else 2.0) else [p], v))
        if _on_eighths(sung):
            out["melody"] = _write(events, total, 8)
    return out


def _on_eighths(notes) -> bool:
    return all(abs(t * 2 - round(t * 2)) < 1e-6 and abs(d * 2 - round(d * 2)) < 1e-6 for t, d, _p, _v in notes)
