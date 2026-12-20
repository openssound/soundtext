"""La ballata lenta dei brani rapidi: il canto a frasi lunghe, il pianoforte e il gruppo che cresce.

- due strofe e due o tre ritornelli anche a tempo lento: nei brani da due minuti la storia ci sta tutta;
- il canto sale per gradi e tiene le note in fondo alle frasi; nel ritornello si apre in alto;
- prima strofa: pianoforte e, da meta', il basso; seconda: il bordo del rullante e la chitarra; ritornello: tutti, con gli archi che cantano
  una seconda voce; l'ultimo ritornello e' il piu' pieno.

Prima un brano di due minuti aveva una strofa e un ritornello soli, con due note per battuta.
"""

import random
from typing import Dict, Optional, Tuple

from .ballata68 import _hand
from .insieme import cell_text, free_part, soften, until_change, writer
from .marcia import flow
from .newwave import _at, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
VERSE = (
    (((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, 1.5, 4), (3.5, .5, 3), (4, 1, 2), (5, .5, 3), (5.5, 1.5, 4)), ((0, 1, 3), (1, .5, 3), (1.5, .5, 4), (2, 1.5, 3), (3.5, .5, 2), (4, 1, 1), (5, .5, 2), (5.5, 1.5, 3)),
     ((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, 1.5, 7), (3.5, .5, 6), (4, 1, 5), (5, .5, 4), (5.5, 1.5, 5)), ((0, 1, 4), (1, .5, 3), (1.5, .5, 2), (2, 1.5, 3), (3.5, .5, 2), (4, 3, 4))),
    (((0, .5, 2), (.5, .5, 3), (1, 1.5, 4), (2.5, .5, 5), (3, 1, 4), (4, .5, 3), (4.5, 2, 2)), ((0, .5, 1), (.5, .5, 2), (1, 1.5, 3), (2.5, .5, 4), (3, 1, 3), (4, .5, 2), (4.5, 2, 1)),
     ((0, .5, 2), (.5, .5, 3), (1, 1.5, 4), (2.5, .5, 5), (3, 1, 6), (4, .5, 7), (4.5, 2, 6)), ((0, .5, 5), (.5, .5, 4), (1, 1.5, 3), (2.5, .5, 2), (3, 1, 3), (4, 3, 4))),
    (((0, 1.5, 7), (1.5, .5, 6), (2, 1, 5), (3, 1, 4), (4, 1, 5), (5, 1.5, 4)), ((0, 1.5, 6), (1.5, .5, 5), (2, 1, 4), (3, 1, 3), (4, 1, 4), (5, 1.5, 3)),
     ((0, 1.5, 5), (1.5, .5, 4), (2, 1, 3), (3, 1, 2), (4, .5, 3), (4.5, .5, 4), (5, 1.5, 5)), ((0, 1.5, 6), (1.5, .5, 5), (2, 1, 4), (3, 1, 3), (4, 3, 4))),
)
CHORUS = (
    (((0, 2, 9), (2, .5, 8), (2.5, .5, 7), (3, 1, 8), (4, 1.5, 9), (5.5, .5, 8), (6, 1, 7), (7, 1, 8)), ((0, 2, 9), (2, .5, 10), (2.5, .5, 9), (3, 1, 8), (4, 1.5, 7), (5.5, .5, 8), (6, 1, 9), (7, 1, 8)),
     ((0, 2, 9), (2, .5, 10), (2.5, .5, 11), (3, 1, 10), (4, 1.5, 11), (5.5, .5, 10), (6, 1, 9), (7, 1, 8)), ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 8), (4, 3, 7))),
    (((0, 1, 7), (1, .5, 8), (1.5, 1.5, 9), (3, 1, 10), (4, 1.5, 9), (5.5, .5, 8), (6, 1.5, 7)), ((0, 1, 7), (1, .5, 8), (1.5, 1.5, 9), (3, 1, 11), (4, 1.5, 10), (5.5, .5, 9), (6, 1.5, 8)),
     ((0, 1, 9), (1, .5, 10), (1.5, 1.5, 11), (3, 1, 12), (4, 1.5, 11), (5.5, .5, 10), (6, 1.5, 9)), ((0, 1, 8), (1, .5, 9), (1.5, 1.5, 8), (3, 1, 6), (4, 3, 7))),
    (((0, 1.5, 11), (1.5, .5, 10), (2, 1, 9), (3, 1, 8), (4, 2, 9), (6, 1, 8)), ((0, 1.5, 10), (1.5, .5, 9), (2, 1, 8), (3, 1, 7), (4, 2, 8), (6, 1, 7)),
     ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 9), (3, 1, 10), (4, 2, 11), (6, 1, 10)), ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 8), (4, 3, 7))),
)
PIANO = ((0, 1, 2, 3, 2, 1, 2, 1), (0, 2, 3, 2, 1, 2, 3, 2), (0, 1, 2, 1, 3, 1, 2, 1))
GUITAR = ((None, 2, None, 3, None, 1, 2, 3), (None, 3, 2, None, 1, None, 3, 2), (0, None, 2, 3, None, 2, None, 1))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)] vicine a 'target' battute: sempre almeno due ritornelli se c'e' posto."""
    verse, chorus, bridge = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["bridge"], "bridge", 4)
    body = ([verse, chorus], [verse, chorus, bridge, chorus], [verse, chorus, verse, chorus], [verse, chorus, verse, chorus, bridge, chorus],
            [verse, verse, chorus, verse, chorus, (names["bridge"], "bridge", 8), chorus], [verse, verse, chorus, verse, chorus, (names["bridge"], "bridge", 8), verse, chorus, chorus])
    edge = 2 if target < 36 else 4
    return [(names["intro"], "intro", edge), *min(body, key=lambda b: abs(sum(n for *_names, n in b) + 2 * edge - target)), (names["end"], "end", edge)]


def slow_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    low = role in ("verse", "bridge")
    tune = random.Random(f"{theme}/ballata/{low}").choice(VERSE if low else CHORUS)
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    plan = [tune[-1] if k == cells - 1 and role != "bridge" else tune[(k + (2 if role == "bridge" else 0)) % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift + (3 if role == "bridge" else 0), 0, role == "end")
    if turn % 2:
        made = flow(made, scale, min(range_high, comfort_high or range_high), True)
    return (soften(made, harmony), harmony, *rest)


def drums(bars: int, role: str, seed: int, down: int, crash: bool, fill: bool, turn: int = 0, ring: bool = False) -> dict:
    """La cassa sull'uno, il rullante sul due e sul quattro; nella strofa il bordo, nell'ultimo ritornello il piatto grande."""
    song, rng = random.Random(f"{seed}/ballata/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/ballata")
    kicks = song.choice(((0, 7, 8), (0, 8, 11), (0, 10)))
    rolls = song.sample((((10, "snare"), (12, "tom1"), (13, "tom1"), (14, "floor")), ((12, "snare"), (13, "snare"), (14, "snare"), (15, "snare")), ((8, "tom1"), (10, "tom1"), (12, "tom2"), (14, "floor"))), 3)
    loud = role in ("chorus", "end", "loop", "fade", "solo")
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (1, "[kick crash]", 84)
            break
        roll = dict(rolls[(bar // 8 + turn) % 3]) if bar == bars - 1 and fill else {}
        for i in range(16):
            names, velocity = [], 0
            if i in roll:
                names, velocity = [roll[i]], 80 + i
            elif not roll or i < min(roll):
                if i in (kicks if loud else (0, 8)):
                    names, velocity = ["kick"], 98 if i == 0 else 86
                if i in (4, 12):
                    names.append("snare" if loud else "rimshot")
                    velocity = 100 if loud else 78
                if i % 2 == 0:
                    names.append("ride" if loud and turn else "hihat")
                    velocity = velocity or (58 if i % 4 == 0 else 46)
            if bar == 0 and i == 0 and crash and loud:
                names.append("crash")
            if names:
                cells[16 * bar + i] = (1, cell_text(names), max(24, min(118, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    scale, bars, sung = _seven(scale_pcs, tonic), int(round(total / 4.0)), _melody_notes(bodies.get("melody") or "") or []
    loud, out = role in ("chorus", "end", "loop", "fade", "solo"), {}
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 5)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 84),))
    second = role == "verse" and (turn or opened) or role == "bridge"

    def rolled(part: str, shapes, low: int, velocity: int) -> list:
        shape = shapes[(random.Random(f"{c['seeds'][part]}/ballata").randrange(len(shapes)) + (turn if loud else 0)) % len(shapes)]
        events = []
        for bar in range(bars):
            for k, rung in enumerate(shape):
                if rung is not None:
                    t = 4.0 * bar + k / 2.0
                    events.append((t, 0.5, [_hand(_span_at(chords, t), low)[rung]], velocity - (0 if k == 0 else 5 if k == 4 else 9)))
        return events

    if free_part(c, "comp"):
        events = rolled("comp", PIANO, 55, 84 - down)
        if loud:                                             # la mano sinistra: l'accordo sull'uno e sul tre
            events = [(t, d, sorted({*n, *_hand(_span_at(chords, t), 50)[:2]}) if t % 2 < 1e-6 else n, v) for t, d, n, v in events]
        out["comp"] = line("comp", _clear(events, sung), lambda span: _hand(span, 52))
    if free_part(c, "comp2"):
        events = rolled("comp2", GUITAR, 60, 74 - down) if loud or second else []
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _hand(span, 55)[:3]) if events else ""
    if free_part(c, "bass"):
        events = []
        for bar in range(bars) if role != "intro" else ():
            t0 = 4.0 * bar
            if role == "verse" and not second and bar < bars / 2:                            # la prima meta' della prima strofa: solo il pianoforte
                continue
            span, half = _span_at(chords, t0), _span_at(chords, t0 + 2.0)
            root, other = _at(span.root_pc, 28), _at(half.root_pc, 28)
            after = _at(_span_at(chords, min(total - 0.01, t0 + 4.0)).root_pc, 28)
            if not loud:
                events += [(t0, 2.0, [root], 92 - down), (t0 + 2.0, 2.0, [other], 84 - down)] if other != root else [(t0, 4.0, [root], 90 - down)]
                continue
            lead = next((p for p in ((after - 1, after - 2) if after > other else (after + 1, after + 2)) if p % 12 in scale), other) if after != other else other
            events += [(t0, 1.5, [root], 96 - down), (t0 + 1.5, 0.5, [root], 80 - down), (t0 + 2.0, 1.5, [other], 90 - down), (t0 + 3.5, 0.5, [lead if bar % 2 else other], 82 - down)]
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 28)]) if events else ""
    if free_part(c, "pad"):                                  # gli archi: una seconda voce che si muove quando il canto tiene
        events, voice, t = [], 64 + (tonic % 12 if tonic % 12 < 7 else tonic % 12 - 12), 0.0
        while t < total - 1e-6 and (loud or role == "bridge"):
            end = min(until_change(chords, t, total), t + 4.0 - t % 4.0)
            pcs = _pcs(_span_at(chords, t))
            voice = _settle(voice, pcs, scale, 58, 76, True)
            under = _settle(voice - 4, pcs, scale, 53, voice - 2, True)
            notes = [under, voice, voice + 12] if turn or last_chorus else [under, voice]
            if end - t >= 4.0 - 1e-6 and int(t // 4) % 2 and end < total - 1e-6:             # due crome per gradi verso la nota dopo
                target = _settle(voice, _pcs(_span_at(chords, end)), scale, 58, 76, True)
                way = [p for p in range(target - 5, target) if p % 12 in scale][-2:]
                events += [(t, 3.0, notes, 72 - down), *((end - 1.0 + k / 2.0, 0.5, [p], 70 - down) for k, p in enumerate(way))]
            else:
                events.append((t, end - t, notes, 72 - down))
            t = end
        out["pad"] = line("pad", _clear(events, sung), lambda span: _hand(span, 55)[:3]) if events else ""
    if free_part(c, "horn"):
        events = [(4.0 * b, 4.0, _hand(_span_at(chords, 4.0 * b), 53)[:2], 66 - down) for b in range(bars)] if loud else []
        out["horn"] = line("horn", _clear(events, sung), lambda span: _hand(span, 53)[:2]) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, crash, fill_last, turn + c.get("_lap", 0), ring), bars) if loud or second else ""
    return out
