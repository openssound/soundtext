"""Il gruppo della bossa nova: la chitarra col pollice e le tre dita, il contrabbasso sul passo di samba lento.

- il pollice batte l'uno e il tre, le dita suonano l'accordo con la figura sincopata di due battute, dall'introduzione alla fine;
- il pianoforte entra dal primo ritornello con accordi tenuti, e dalla seconda strofa risponde al canto nei respiri;
- a ogni ripresa cambia qualcosa: la figura delle dita, la risposta, il passo del basso. La melodia e la batteria restano le loro.

Prima nella strofa la chitarra teneva una nota sola per mezza battuta e le riprese erano copie.
"""

import random
from typing import Dict

from .insieme import free_part, until_change, writer
from .newwave import _at, _pcs
from .rock import _span_at
from .soul import _clear, _seven, _voicing

FINGERS = ((0, 3, 6, 10, 13), (0, 3, 6, 9, 12, 14), (1, 3, 6, 8, 11, 14))                    # le dita, a crome, su due battute


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _gaps, _melody_notes
    scale, sung = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "end", "loop", "fade", "solo")
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 4)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 76),))
    out: Dict[str, str] = {}
    root = lambda t: _at(_span_at(chords, t).root_pc, 40)
    if free_part(c, "comp"):
        fingers = FINGERS[(random.Random(f"{c['seeds']['comp']}/bossa").randrange(len(FINGERS)) + turn + (1 if loud else 0)) % len(FINGERS)]
        slots = sorted({*fingers, 0, 4, 8, 12})
        events = []
        for cell in range(int(-(-total // 8))):
            for k, slot in enumerate(slots):
                t = 8.0 * cell + slot / 2.0
                if t >= total - 1e-6:
                    break
                span, notes = _span_at(chords, t), []
                if slot % 4 == 0:
                    notes.append(root(t))
                if slot in fingers:
                    notes += [p for p in _voicing(span, 55) if p not in notes]
                after = 8.0 * cell + (slots[k + 1] if k + 1 < len(slots) else 16) / 2.0
                events.append((t, min(after, until_change(chords, t, total)) - t, notes, 82 - down - (0 if slot in fingers else 6)))
        out["comp"] = line("comp", _clear(events, sung), lambda span: [_at(span.root_pc, 40), *_voicing(span, 55)])
    if free_part(c, "comp2"):
        events = []
        if loud:
            for x in chords:
                if x.start_beat < total - 1e-6:
                    late = 0.5 if turn % 2 and x.duration_beats >= 2 else 0.0           # alla ripresa l'accordo arriva in levare
                    events.append((x.start_beat + late, min(x.duration_beats, total - x.start_beat) - late, _voicing(x, 60), 70 - down))
        elif turn and sung:
            events = [(a + s, d, _voicing(_span_at(chords, a + s), 64), 72 - down) for a, b in _gaps(sung, total, 4.0) for s, d in ((0.0, 0.5), (0.5, 1.0)) if a + s + d <= b + 1e-6]
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _voicing(span, 57)) if events else ""
    if free_part(c, "bass"):
        events = []
        for half in range(int(round(total / 2.0))):
            t = 2.0 * half
            span = _span_at(chords, t)
            low = _at(span.root_pc, 28)
            fifth = low + 7 if (span.root_pc + 7) % 12 in _pcs(span) else low
            fifth -= 12 if fifth - 12 >= 28 else 0
            note = fifth if half % 2 and _span_at(chords, t - 2.0) is span else low
            goal = _at(_span_at(chords, min(total - 0.01, t + 2.0)).root_pc, 28)
            step = next((p for p in (goal - 1, goal - 2, goal + 2, goal + 1) if p % 12 in scale and p >= 28), note) if goal != low and (turn or loud) else fifth if note == low else low
            events += [(t, 1.5, [note], 92 - down - (0 if half % 2 == 0 else 2)), (t + 1.5, 0.5, [step], 80 - down)]
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 28)])
    return out
