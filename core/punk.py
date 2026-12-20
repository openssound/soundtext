"""Il gruppo punk dei brani rapidi: chitarra e basso a crome insieme, gli stop e la batteria che tira dritto.

- il basso suona le stesse crome della chitarra e cambia nota con lei; a fine giro sale o scende all'accordo dopo;
- nella strofa la chitarra stoppa le corde e apre sull'accordo nuovo, nel ritornello lascia suonare;
- in fondo alla strofa tutti si fermano un attimo prima del ritornello;
- la batteria raddoppia nella strofa, passa al piatto nel ritornello e cambia la rullata ogni volta.

Prima il basso teneva le note in semiminime mentre le chitarre cambiavano accordo. La melodia e' in core.melody_punk.
"""

import random
from typing import Dict, Tuple

from .insieme import cell_text, free_part, writer
from .newwave import _at, _pcs
from .rock import _span_at
from .soul import _clear, _seven

# la strofa: le crome aperte (le altre sono stoppate); il ritornello: tutte, con gli accenti
OPEN = ((0, 3), (0, 3, 6), (0, 2, 5), (0,))
ACCENTS = ((0, 4), (0, 3, 6), (0, 3, 4, 7))
KICKS = (((0, 4, 6), (0, 6, 10)), ((0, 6, 8), (0, 6, 8, 14)), ((0, 2, 8, 10), (0, 2, 10)))   # a sedicesimi, su due battute


def drums(bars: int, role: str, seed: int, down: int, crash: bool, fill: bool, stop: bool, turn: int = 0, ring: bool = False) -> dict:
    """Il rullante sul due e sul quattro, il piatto a crome; nell'ultimo quarto della strofa il colpo e il silenzio."""
    song, rng = random.Random(f"{seed}/punk/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/punk")
    kicks = song.sample(KICKS, 3)[1 if role in ("chorus", "end", "loop", "fade") else 0]
    rolls = song.sample((((8, "snare"), (10, "snare"), (12, "tom1"), (14, "floor")), ((8, "tom1"), (9, "tom1"), (10, "tom2"), (12, "floor"), (14, "floor")),
                         ((12, "snare"), (13, "snare"), (14, "snare"), (15, "snare"))), 3)
    top = "crash" if song.random() < 0.3 else "ride"
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            for slot in (0, 6):
                cells[16 * bar + slot] = (1, "[kick snare crash]", 118)
            break
        if role == "intro" and bar < bars / 2 and bars >= 4:                                # l'attacco: la chitarra sola, il pedale conta
            for i in (0, 4, 8, 12):
                cells[16 * bar + i] = (1, "hihat_pedal", 70)
            continue
        roll = dict(rolls[(bar // 8 + turn) % 3]) if bar == bars - 1 and fill and not stop else {}
        for i in range(0, 16, 1 if roll else 2):
            if stop and bar == bars - 1 and i >= 10:
                continue
            names, velocity = [], 0
            if i in roll:
                names, velocity = [roll[i]], 104
            else:
                if i in kicks[bar % 2] and (not roll or i < 8):
                    names, velocity = ["kick"], 110
                if i in (4, 12):
                    names.append("snare")
                    velocity = 114
                if i % 2 == 0 and not (roll and i >= min(roll)):
                    names.append("hihat" if role in ("verse", "bridge", "intro") else top if i % 4 == 0 else "hihat_open")
                    velocity = velocity or 84
            if i == 0 and (crash and bar == 0 or role == "chorus" and bar % 4 == 0):
                names.append("crash")
            if names:
                cells[16 * bar + i] = (1, cell_text(list(dict.fromkeys(names))), max(30, min(124, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    scale, bars, sung = _seven(scale_pcs, tonic), int(round(total / 4.0)), _melody_notes(bodies.get("melody") or "") or []
    loud, out = role in ("chorus", "end", "loop", "fade"), {}
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 4)
    halt = role == "verse" and fill_last and bars >= 8                                      # lo stop prima del ritornello
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 0.5, 112), (1.5, 2.5, 116)))
    rng = random.Random(f"{c['seeds']['comp']}/punk")
    opens, accents = OPEN[(rng.randrange(4) + turn) % 4], ACCENTS[(rng.randrange(3) + turn) % 3]
    ride_up = (rng.random() < 0.5) == (turn % 2 == 0)

    def power(span) -> list:
        root = _at(span.root_pc, 40)
        fifth = root + 7 if (span.root_pc + 7) % 12 in _pcs(span) else root + 6
        return [root, fifth, root + 12]

    def silent(t: float) -> bool:
        return halt and t >= total - 1.5 - 1e-6

    eighths = [k / 2.0 for k in range(bars * 8) if not silent(k / 2.0)]
    if free_part(c, "comp"):
        events = []
        for t in eighths:
            slot, span = int(round(t % 4 * 2)), _span_at(chords, t)
            fresh = any(abs(s.start_beat - t) < 1e-6 for s in chords)
            wide = loud or role in ("solo", "intro") or slot in opens or fresh
            events.append((t, 0.5, power(span) if wide else power(span)[:1], (104 if slot in accents or fresh else 94) - down - (0 if wide else 12)))
        out["comp"] = line("comp", _clear(events, sung), power)
    if free_part(c, "bass"):
        events = []
        for t in eighths if role != "intro" else [t for t in eighths if t >= total / 2 - 1e-6]:
            slot, bar, span = int(round(t % 4 * 2)), int(t // 4), _span_at(chords, t)
            root, note = _at(span.root_pc, 28), None
            after = _at(_span_at(chords, min(total - 0.01, 4.0 * (bar + 1))).root_pc, 28)
            if slot >= 6 and bar % 2 and after != root and not any(abs(s.start_beat - t) < 1e-6 for s in chords):
                side = -1 if after > root else 1                                            # verso l'accordo dopo, per gradi
                near = [p for k in range(1, 6) for p in [after + side * k] if p % 12 in scale]
                note = near[1] if slot == 6 and len(near) > 1 else near[0]
            elif loud and ride_up and slot in (3, 7) and bar % 2 == 0:
                note = root + 12
            events.append((t, 0.5, [root if note is None else note], (106 if slot % 4 == 0 else 98) - down))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 28)])
    if free_part(c, "comp2"):
        events = [(t, 0.5, power(_span_at(chords, t))[1:], 84 - down) for t in eighths] if loud else []
        out["comp2"] = line("comp2", _clear(events, sung), power) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, crash, fill_last, halt, turn + c.get("_lap", 0), ring), bars)
    return out
