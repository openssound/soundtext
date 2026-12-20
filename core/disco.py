"""La disco dei brani rapidi: cassa in quattro, piatto aperto in levare, basso a ottave, chitarra a sedicesimi e archi che corrono.

- la chitarra gratta sedicesimi sulle corde alte, sempre la stessa figura; l'organo risponde in levare nel ritornello;
- il basso salta d'ottava a ogni croma e a fine giro sale per gradi all'accordo dopo;
- gli archi tengono la nota nella strofa e nel ritornello salgono di corsa verso la frase dopo; i fiati riempiono i vuoti del canto;
- il canto ha un gancio di due battute che torna.

Prima la chitarra teneva gli accordi, il basso si fermava a meta' battuta e gli archi erano un tappeto.
"""

import random
from typing import Dict, Optional, Tuple

from .insieme import cell_text, free_part, soften, until_change, writer
from .newwave import _at, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven, _voicing

CELL = 8.0
VERSE = (
    (((0, 1, 4), (1, .5, 5), (1.5, 1, 7), (2.5, .5, 6), (3, .5, 5), (3.5, 1.5, 4)), ((0, 1, 4), (1, .5, 3), (1.5, 1, 2), (2.5, .5, 3), (3, .5, 4), (3.5, 1.5, 5)),
     ((0, 1, 4), (1, .5, 5), (1.5, 1, 7), (2.5, .5, 8), (3, .5, 9), (3.5, 1.5, 8)), ((0, .5, 7), (.5, .5, 6), (1, .5, 5), (1.5, 1, 4), (2.5, .5, 3), (3, .5, 2), (3.5, 2, 4))),
    (((0, .5, 7), (.5, 1, 7), (1.5, .5, 6), (2, .5, 5), (2.5, 1, 6), (3.5, 1, 5), (4.5, 1, 4)), ((0, .5, 5), (.5, 1, 5), (1.5, .5, 4), (2, .5, 3), (2.5, 1, 4), (3.5, 1.5, 2)),
     ((0, .5, 7), (.5, 1, 7), (1.5, .5, 8), (2, .5, 9), (2.5, 1, 8), (3.5, 1, 7), (4.5, 1, 6)), ((0, .5, 5), (.5, .5, 6), (1, .5, 7), (1.5, 1, 6), (2.5, .5, 5), (3, .5, 4), (3.5, 2, 4))),
    (((0, 1.5, 2), (1.5, .5, 3), (2, .5, 4), (2.5, 1, 5), (3.5, 1.5, 4)), ((0, 1.5, 4), (1.5, .5, 5), (2, .5, 6), (2.5, 1, 7), (3.5, 1.5, 6)),
     ((0, 1.5, 7), (1.5, .5, 6), (2, .5, 5), (2.5, 1, 6), (3.5, 1.5, 7)), ((0, .5, 8), (.5, .5, 7), (1, .5, 6), (1.5, 1, 5), (2.5, 1, 4), (3.5, 2, 4))),
)
CHORUS = (
    (((0, .5, 9), (.5, .5, 9), (1, .5, 10), (1.5, 1, 11), (2.5, .5, 10), (3, .5, 9), (3.5, 1.5, 8)), ((0, .5, 8), (.5, .5, 8), (1, .5, 9), (1.5, 1, 10), (2.5, .5, 9), (3, .5, 8), (3.5, 1.5, 7)),
     ((0, .5, 9), (.5, .5, 9), (1, .5, 10), (1.5, 1, 11), (2.5, .5, 12), (3, .5, 11), (3.5, 1.5, 10)), ((0, .5, 9), (.5, .5, 8), (1, .5, 7), (1.5, 1, 8), (2.5, .5, 9), (3, .5, 8), (3.5, 2, 7))),
    (((0, 1.5, 11), (1.5, 1, 10), (2.5, 1, 9), (3.5, 1.5, 8)), ((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1, 10), (2.5, 1, 9), (3.5, 1.5, 8)),
     ((0, 1.5, 11), (1.5, 1, 10), (2.5, 1, 9), (3.5, 1.5, 10)), ((0, .5, 9), (.5, .5, 8), (1, .5, 9), (1.5, 1, 8), (2.5, 1, 7), (3.5, 2, 7))),
    (((0, .5, 7), (.5, 1, 9), (1.5, 1, 8), (2.5, 1, 7), (3.5, .5, 8), (4, 1, 9)), ((0, .5, 7), (.5, 1, 8), (1.5, 1, 7), (2.5, 1, 6), (3.5, .5, 7), (4, 1, 8)),
     ((0, .5, 7), (.5, 1, 9), (1.5, 1, 10), (2.5, 1, 11), (3.5, .5, 10), (4, 1, 9)), ((0, .5, 8), (.5, 1, 9), (1.5, 1, 8), (2.5, .5, 7), (3, .5, 6), (3.5, 2, 7))),
)
# la chitarra: i sedicesimi che suonano ("x" l'accordo, "." la corda stoppata)
CHOPS = ("x.xx..x..xx.x.x.", "..x.x.xx..x.x.xx", "x..xx.x.x..xx.x.")
BASS = ((0, 1, 0, 1, 0, 1, 0, 1), (0, 1, 0, 1, 0, 2, 0, 1), (0, 1, 1, 0, 0, 1, 2, 1))      # a crome: 0 la fondamentale, 1 l'ottava, 2 la quinta
HORNS = (((10, 1), (11, 1), (14, 2)), ((8, 1), (11, 1), (14, 2)), ((9, 2), (12, 1), (14, 1)))


def disco_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = "strofa" if role in ("verse", "bridge") else "gancio"
    tune = random.Random(f"{theme}/disco/{part}").choice(VERSE if part == "strofa" else CHORUS)
    cells = max(1, int(round(total / CELL)))
    plan = [tune[-1] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    if role == "bridge":                                     # il ponte: la strofa dalla sua terza frase, piu' alta
        plan = [tune[(k + 2) % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                total - 4.0 if role == "end" else total, lift, turn, role == "end")
    return (soften(made, harmony), harmony, *rest)


def drums(bars: int, role: str, seed: int, down: int, crash: bool, fill: bool, turn: int = 0, ring: bool = False) -> dict:
    """Cassa in quattro, il piatto aperto in ogni levare, rullante e battimani sul due e sul quattro."""
    song, rng = random.Random(f"{seed}/disco/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/disco")
    busy, rolls = song.random() < 0.6, song.sample(((12, 13, 14, 15), (10, 12, 14, 15), (8, 10, 12, 13, 14, 15)), 3)
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar], cells[16 * bar + 6] = (1, "[kick snare]", 112), (1, "[kick crash]", 116)
            break
        roll = rolls[(bar // 8 + turn) % 3] if bar == bars - 1 and fill else (14, 15) if bar % 4 == 3 else ()
        bare = role == "intro" and bar < bars / 2
        for i in range(16):
            names, velocity = [], 0
            if i % 4 == 0:
                names, velocity = ["kick"], 112 if i == 0 else 106
            if i % 8 == 4 and not bare:
                names += ["snare", "clap"] if role in ("chorus", "end", "loop", "fade", "solo") else ["snare"]
                velocity = 108
            if i in roll and not bare:
                names.append(("tom1", "tom2", "floor")[min(2, (i - 10) // 2)] if len(roll) > 4 and i >= 12 else "snare")
                velocity = max(velocity, 78 + 2 * (i - 8))
            elif i % 4 == 2:
                names.append("hihat_open")
                velocity = velocity or 88
            elif i % 2 == 1 and busy and not bare or i % 4 == 0:
                names.append("hihat")
                velocity = velocity or 52
            if bar == 0 and i == 0 and crash:
                names.append("crash")
            if names:
                cells[16 * bar + i] = (1, cell_text(names), max(24, min(122, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    scale, bars, sung = _seven(scale_pcs, tonic), int(round(total / 4.0)), _melody_notes(bodies.get("melody") or "") or []
    loud, out = role in ("chorus", "end", "loop", "fade", "solo"), {}
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 5)
    stop = total - 4.0 if ring else total
    line = writer(c, sung, chords, total, stop, 16, ((0.0, 0.5, 100), (1.5, 2.0, 104)))
    seeded = lambda part: random.Random(f"{c['seeds'][part]}/disco")

    if free_part(c, "comp"):
        chop, events = seeded("comp").choice(CHOPS), []
        for bar in range(bars):
            for i, mark in enumerate(chop):
                if mark == "x":
                    t = 4.0 * bar + i / 4.0
                    events.append((t, 0.25, _voicing(_span_at(chords, t), 60)[-3:], 92 - down - (0 if i % 4 == 2 else 10)))
        out["comp"] = line("comp", _clear(events, sung), lambda span: _voicing(span, 60)[-3:])
    if free_part(c, "comp2"):                                # l'organo: in levare, solo quando si apre
        events = [(4.0 * b + s, 0.5, _voicing(_span_at(chords, 4.0 * b + s), 55), 78 - down) for b in range(bars) for s in (0.5, 1.5, 2.5, 3.5)] if loud else []
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _voicing(span, 55)) if events else ""
    if free_part(c, "bass"):
        figure, events = seeded("bass").choice(BASS), []
        for bar in range(bars):
            for k, step in enumerate(figure):
                t = 4.0 * bar + k / 2.0
                span = _span_at(chords, t)
                root = _at(span.root_pc, 28)
                fifth = root + 7 if (span.root_pc + 7) % 12 in _pcs(span) else root + 12
                note = (root, root + 12, fifth)[step]
                after = _at(_span_at(chords, min(total - 0.01, 4.0 * (bar + 1))).root_pc, 28)
                if k >= 6 and bar % 2 and after != root and bar < bars - 1:              # sale (o scende) per gradi all'accordo dopo
                    way = [p for p in range(min(root, after) - 4, max(root, after) + 5) if p % 12 in scale and p != after]
                    near = sorted(way, key=lambda p: (abs(p - after), p))[:2]
                    note = sorted(near, key=lambda p: -abs(p - after))[k - 6]
                events.append((t, 0.5 if step != 1 else 0.25, [note], 102 - down - (0 if step != 1 else 6)))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 28)])
    if free_part(c, "pad"):                                  # gli archi
        events, hold = [], None
        for bar in range(bars) if role != "intro" or bars >= 8 else ():
            t0, span = 4.0 * bar, _span_at(chords, 4.0 * bar)
            hold = _settle(hold or 72 + (tonic % 12 if tonic % 12 < 7 else tonic % 12 - 12), _pcs(span), scale, 67, 84, True)
            run = loud and bar % 2 and bar < bars - 1
            change = until_change(chords, t0, total)
            events.append((t0, min(3.0 if run else 4.0, change - t0), [hold - 12, hold] if loud else [hold], 70 - down))
            if change < t0 + 3.0 - 1e-6:
                hold = _settle(hold, _pcs(_span_at(chords, change)), scale, 67, 84, True)
                events.append((change, (3.0 if run else 4.0) - (change - t0), [hold - 12, hold] if loud else [hold], 68 - down))
            if run:
                target = _settle(hold, _pcs(_span_at(chords, t0 + 4.0)), scale, 67, 84, True)
                steps = [p for p in range(target - 12, target) if p % 12 in scale][-4:]
                events += [(t0 + 3.0 + k / 4.0, 0.25, [p - 12, p], 76 + 4 * k - down) for k, p in enumerate(steps)]
        out["pad"] = line("pad", _clear(events, sung), lambda span: _voicing(span, 64)) if events else ""
    if free_part(c, "horn"):                                 # i fiati: dove il canto tace, nella seconda battuta
        answer, events = HORNS[(seeded("horn").randrange(3) + turn) % 3], []
        for bar in range(1, bars, 2) if loud or role == "bridge" or turn else ():
            for slot, dur in answer:
                t = 4.0 * bar + slot / 4.0
                events.append((t, dur / 4.0, _voicing(_span_at(chords, t), 60), 90 - down))
        out["horn"] = line("horn", _clear(events, sung), lambda span: _voicing(span, 60)) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, crash, fill_last, turn + c.get("_lap", 0), ring), bars)
    return out
