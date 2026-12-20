"""Il country dei brani rapidi: basso e chitarra che si danno il cambio, la batteria a treno e il banjo che rotola.

- il basso suona fondamentale e quinta sull'uno e sul tre e cammina verso l'accordo dopo; la chitarra risponde sul due e sul quattro;
- la spazzola corre a sedicesimi sul rullante con l'accento sul due e sul quattro;
- il banjo arpeggia a gruppi di tre, tre e due; nella strofa riempie solo dove il canto respira;
- il canto racconta per gradi, con frasi di due battute che si rispondono.

Prima la chitarra teneva gli accordi e il basso prendeva note di passaggio fuori posto.
"""

import random
from typing import Dict, Optional, Tuple

from .insieme import cell_text, free_part, soften, writer
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
VERSE = (
    (((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, 1, 4), (3, 1, 2), (4, 1, 1), (5, 1.5, 2)), ((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, 1, 4), (3, 1, 3), (4, 1, 2), (5, 1.5, 1)),
     ((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, 1, 7), (3, 1, 6), (4, 1, 5), (5, 1.5, 4)), ((0, 1, 5), (1, .5, 4), (1.5, .5, 3), (2, 1, 2), (3, 1, 1), (4, 2.5, 0))),
    (((0, .5, 2), (.5, .5, 3), (1, 1, 4), (2, .5, 4), (2.5, .5, 5), (3, 1, 4), (4, .5, 3), (4.5, 2, 2)), ((0, .5, 1), (.5, .5, 2), (1, 1, 3), (2, .5, 3), (2.5, .5, 4), (3, 1, 3), (4, .5, 2), (4.5, 2, 1)),
     ((0, .5, 2), (.5, .5, 3), (1, 1, 4), (2, .5, 5), (2.5, .5, 6), (3, 1, 7), (4, .5, 6), (4.5, 2, 5)), ((0, 1, 4), (1, .5, 5), (1.5, .5, 4), (2, .5, 3), (2.5, .5, 2), (3, 1, 1), (4, 2.5, 0))),
    (((0, 1.5, 7), (1.5, .5, 6), (2, 1, 5), (3, 1, 4), (4, 1, 5), (5, 1.5, 4)), ((0, 1.5, 5), (1.5, .5, 4), (2, 1, 3), (3, 1, 2), (4, 1, 3), (5, 1.5, 4)),
     ((0, 1.5, 7), (1.5, .5, 6), (2, 1, 7), (3, 1, 8), (4, 1, 7), (5, 1.5, 6)), ((0, 1, 5), (1, 1, 4), (2, .5, 3), (2.5, .5, 2), (3, 1, 1), (4, 2.5, 0))),
)
CHORUS = (
    (((0, 1.5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 8), (4, 1, 9), (5, 1.5, 9)), ((0, 1.5, 8), (1.5, .5, 7), (2, 1, 6), (3, 1, 7), (4, 1, 8), (5, 1.5, 8)),
     ((0, 1.5, 9), (1.5, .5, 10), (2, 1, 11), (3, 1, 10), (4, 1, 9), (5, 1.5, 8)), ((0, 1, 7), (1, .5, 8), (1.5, .5, 9), (2, 1, 8), (3, 1, 6), (4, 2.5, 7))),
    (((0, .5, 7), (.5, .5, 8), (1, 1, 9), (2, 1, 9), (3, .5, 10), (3.5, .5, 9), (4, 2, 8)), ((0, .5, 7), (.5, .5, 8), (1, 1, 9), (2, 1, 8), (3, .5, 7), (3.5, .5, 6), (4, 2, 7)),
     ((0, .5, 7), (.5, .5, 8), (1, 1, 9), (2, 1, 11), (3, .5, 10), (3.5, .5, 9), (4, 2, 10)), ((0, 1, 9), (1, 1, 8), (2, .5, 7), (2.5, .5, 8), (3, 1, 6), (4, 2.5, 7))),
    (((0, 2, 11), (2, .5, 10), (2.5, .5, 9), (3, 1, 8), (4, 2, 9)), ((0, 2, 10), (2, .5, 9), (2.5, .5, 8), (3, 1, 7), (4, 2, 8)),
     ((0, 2, 9), (2, .5, 8), (2.5, .5, 9), (3, 1, 10), (4, 2, 11)), ((0, 1, 10), (1, .5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 6), (4, 2.5, 7))),
)
ROLLS = ((0, 1, 3, 0, 2, 3, 1, 2), (1, 0, 3, 1, 2, 3, 0, 2), (0, 2, 3, 1, 2, 3, 0, 1))       # il banjo, a crome: i gradini dell'accordo


def country_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                  comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    low = role in ("verse", "bridge")
    tune = random.Random(f"{theme}/country/{low}").choice(VERSE if low else CHORUS)
    cells = max(1, int(round(total / CELL)))
    plan = [tune[-1] if k == cells - 1 else tune[(k + (2 if role == "bridge" else 0)) % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, turn, role == "end")
    return (soften(made, harmony), harmony, *rest)


def drums(bars: int, role: str, seed: int, down: int, crash: bool, fill: bool, turn: int = 0, ring: bool = False) -> dict:
    """Il treno: la spazzola a sedicesimi, l'accento sul due e sul quattro, la cassa sull'uno e sul tre."""
    song, rng = random.Random(f"{seed}/country/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/country")
    loud, push = role in ("chorus", "end", "loop", "fade", "solo"), song.random() < 0.5
    rolls = song.sample(((12, 13, 14, 15), (10, 11, 12, 14, 15), (8, 11, 12, 14)), 3)
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (1, "[kick snare]", 104)
            cells[16 * bar + 4] = (1, "[kick crash]", 108)
            break
        roll = rolls[(bar // 8 + turn) % 3] if bar == bars - 1 and fill else ()
        for i in range(16):
            names, velocity = [], 0
            if i in (0, 8) or push and loud and i == 10 and bar % 2:
                names, velocity = ["kick"], 98 if i != 10 else 82
            if i in roll:
                names.append("snare" if i < 14 else "tom1")
                velocity = 88 + i
            elif i in (4, 12):
                names.append("snare")
                velocity = 104
            elif loud or i % 2 == 0 or i % 4 == 3:
                names.append("snare")
                velocity = velocity or (44 if i % 2 == 0 else 34)
            if loud and i % 4 == 2 or not loud and i in (4, 12):
                names.append("hihat_pedal" if not loud else "hihat")
                velocity = max(velocity, 58)
            if bar == 0 and i == 0 and crash:
                names.append("crash")
            if names:
                cells[16 * bar + i] = (1, cell_text(names), max(22, min(120, velocity + rng.randint(-4, 4) - down)))
    return cells


def _grip(span, low: int) -> list:
    """Quattro suoni salendo: l'accordo da 'low' e la sua ottava."""
    grip = sorted({_at(pc, low) for pc in _pcs(span)})[:4]
    return (grip + [p + 12 for p in grip])[:4]


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    scale, bars, sung = _seven(scale_pcs, tonic), int(round(total / 4.0)), _melody_notes(bodies.get("melody") or "") or []
    loud, out = role in ("chorus", "end", "loop", "fade", "solo"), {}
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 4)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 0.5, 96), (1.0, 2.0, 102)))
    rng = random.Random(f"{c['seeds']['comp']}/country")
    upstroke = (rng.random() < 0.5) == (turn % 2 == 0)

    if free_part(c, "comp"):                                 # il colpo sul due e sul quattro, con il ritorno in levare
        events = []
        for bar in range(bars):
            for beat in (0, 1, 2, 3):
                t = 4.0 * bar + beat
                grip = _grip(_span_at(chords, t), 52)
                if beat % 2 == 0:
                    events.append((t, 0.5, grip[:1], 80 - down))
                else:
                    events.append((t, 0.5, grip[1:], 94 - down))
                    if loud or upstroke:
                        events.append((t + 0.5, 0.5, _grip(_span_at(chords, t + 0.5), 52)[2:], 74 - down))
        out["comp"] = line("comp", _clear(events, sung), lambda span: _grip(span, 52))
    if free_part(c, "comp2"):                                # il banjo: intero nel ritornello, nella strofa dove il canto respira
        roll = ROLLS[(random.Random(f"{c['seeds']['comp2']}/country").randrange(3) + turn) % 3]
        quiet = lambda t: not any(n[0] < t + 0.5 - 1e-6 and t < n[0] + n[1] - 1e-6 for n in sung)
        events = [(4.0 * b + k / 2.0, 0.5, [_grip(_span_at(chords, 4.0 * b + k / 2.0), 60)[step]], 84 - down - (0 if k in (0, 3, 6) else 10))
                  for b in range(bars) for k, step in enumerate(roll)]
        if not loud and role not in ("intro", "bridge"):
            events = [e for e in events if quiet(e[0]) or turn and e[0] % 4 >= 2]
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _grip(span, 60)[:3]) if events else ""
    if free_part(c, "bass"):
        events = []
        for half in range(bars * 2):
            t = 2.0 * half
            span = _span_at(chords, t)
            root = _at(span.root_pc, 28)
            same = half and _span_at(chords, t - 0.01).root_pc == span.root_pc and half % 2
            low = root + 7 - (12 if root + 7 - 12 >= 28 else 0) if (span.root_pc + 7) % 12 in _pcs(span) else root
            after = _at(_span_at(chords, min(total - 0.01, t + 2.0)).root_pc, 28)
            walk = half % 4 == 3 and after != root and t + 2.0 < total - 1e-6
            events.append((t, 1.0 if walk else 1.5, [low if same else root], 102 - down))
            if walk:                                         # il passo verso l'accordo dopo
                side = -1 if after > root else 1
                near = next((p for p in (after + side * k for k in (1, 2)) if p % 12 in scale), root)
                events.append((t + 1.0, 1.0, [near], 94 - down))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 28)])
    if free_part(c, "pad"):
        events = [(4.0 * b, 4.0, _grip(_span_at(chords, 4.0 * b), 57)[:3], 60 - down) for b in range(bars)] if loud else []
        out["pad"] = line("pad", _clear(events, sung), lambda span: _grip(span, 57)[:3]) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, crash, fill_last, turn + c.get("_lap", 0), ring), bars)
    return out
