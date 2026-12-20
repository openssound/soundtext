"""Il samba dei brani rapidi: il tamburo grave sul due, il tamburino che parla e le chitarre a sedicesimi.

- una battuta vale due battute di samba: il colpo grave leggero sull'uno e sul tre, forte sul due e sul quattro;
- la chitarra ha la sua figura sincopata, la seconda chitarra gratta alta e fitta; il basso segue il tamburo grave;
- il canto parte dopo il battere e corre a sedicesimi; a fine giro tutti si fermano e restano le percussioni.

Prima le chitarre suonavano in semiminime e mancava il colpo grave sul due.
"""

import random
from typing import Dict, Optional, Tuple

from .insieme import cell_text, free_part, soften, until_change, writer
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven, _voicing

CELL = 8.0
VERSE = (
    (((0, .5, 4), (.5, .25, 5), (.75, .75, 6), (1.5, .25, 5), (1.75, .75, 4), (2.5, .5, 3), (3, .75, 4), (3.75, 1.25, 2)), ((0, .5, 3), (.5, .25, 4), (.75, .75, 5), (1.5, .25, 4), (1.75, .75, 3), (2.5, .5, 2), (3, .75, 3), (3.75, 1.25, 1)),
     ((0, .5, 4), (.5, .25, 5), (.75, .75, 6), (1.5, .25, 7), (1.75, .75, 8), (2.5, .5, 7), (3, .75, 6), (3.75, 1.25, 7)), ((0, .5, 6), (.5, .25, 5), (.75, .75, 4), (1.5, .25, 3), (1.75, .75, 2), (2.5, .5, 3), (3, 2, 4))),
    (((0, .75, 7), (.75, .75, 6), (1.5, .5, 5), (2, .75, 6), (2.75, .75, 5), (3.5, 1.5, 4)), ((0, .75, 6), (.75, .75, 5), (1.5, .5, 4), (2, .75, 5), (2.75, .75, 4), (3.5, 1.5, 3)),
     ((0, .75, 5), (.75, .75, 6), (1.5, .5, 7), (2, .75, 8), (2.75, .75, 7), (3.5, 1.5, 6)), ((0, .5, 5), (.5, .5, 4), (1, .5, 3), (1.5, .75, 2), (2.25, .75, 3), (3, 2, 4))),
    (((0, .25, 4), (.25, .5, 4), (.75, .5, 5), (1.25, .25, 4), (1.5, 1, 3), (2.5, .5, 4), (3, .5, 5), (3.5, 1.5, 4)), ((0, .25, 5), (.25, .5, 5), (.75, .5, 6), (1.25, .25, 5), (1.5, 1, 4), (2.5, .5, 5), (3, .5, 6), (3.5, 1.5, 5)),
     ((0, .25, 6), (.25, .5, 6), (.75, .5, 7), (1.25, .25, 6), (1.5, 1, 5), (2.5, .5, 6), (3, .5, 7), (3.5, 1.5, 8)), ((0, .5, 7), (.5, .25, 6), (.75, .75, 5), (1.5, .5, 4), (2, .5, 3), (2.5, .5, 2), (3, 2, 4))),
)
CHORUS = (
    (((0, .75, 9), (.75, .75, 9), (1.5, .5, 10), (2, .75, 11), (2.75, .75, 10), (3.5, 1.5, 9)), ((0, .75, 8), (.75, .75, 8), (1.5, .5, 9), (2, .75, 10), (2.75, .75, 9), (3.5, 1.5, 8)),
     ((0, .75, 9), (.75, .75, 9), (1.5, .5, 10), (2, .75, 11), (2.75, .75, 12), (3.5, 1.5, 11)), ((0, .5, 10), (.5, .25, 9), (.75, .75, 8), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 7), (3, 2, 7))),
    (((0, 1.5, 11), (1.5, .25, 10), (1.75, .75, 9), (2.5, .5, 8), (3, .75, 9), (3.75, 1.25, 8)), ((0, 1.5, 10), (1.5, .25, 9), (1.75, .75, 8), (2.5, .5, 7), (3, .75, 8), (3.75, 1.25, 7)),
     ((0, 1.5, 9), (1.5, .25, 10), (1.75, .75, 11), (2.5, .5, 10), (3, .75, 9), (3.75, 1.25, 10)), ((0, .75, 9), (.75, .75, 8), (1.5, .5, 9), (2, .75, 8), (2.75, .25, 6), (3, 2, 7))),
    (((0, .25, 7), (.25, .5, 8), (.75, .75, 9), (1.5, .25, 8), (1.75, .75, 9), (2.5, .5, 10), (3, 1.5, 9)), ((0, .25, 6), (.25, .5, 7), (.75, .75, 8), (1.5, .25, 7), (1.75, .75, 8), (2.5, .5, 9), (3, 1.5, 8)),
     ((0, .25, 7), (.25, .5, 8), (.75, .75, 9), (1.5, .25, 10), (1.75, .75, 11), (2.5, .5, 10), (3, 1.5, 11)), ((0, .5, 10), (.5, .5, 9), (1, .5, 8), (1.5, .75, 9), (2.25, .75, 8), (3, 2, 7))),
)
GUITAR = ((0, 3, 6, 7, 10, 12, 15), (0, 2, 5, 8, 10, 13, 15), (1, 3, 6, 8, 11, 14))            # la figura sincopata, a sedicesimi
STRUM = ("x.xxx.xx.xx.x.xx", "xx.xx.x.xx.xx.xx", "x.xx.xx.x.xx.xxx")
TALK = ((0, 2, 4, 5, 7, 9, 11, 12, 14), (0, 2, 3, 5, 7, 8, 10, 12, 13, 15), (1, 3, 4, 6, 8, 10, 11, 13, 15))       # il tamburino
BELLS = ((0, 3, 6, 8, 10, 13), (0, 2, 5, 8, 11, 14))


def samba_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    low = role in ("verse", "bridge")
    tune = random.Random(f"{theme}/samba/{low}").choice(VERSE if low else CHORUS)
    cells = max(1, int(round(total / CELL)))
    plan = [tune[-1] if k == cells - 1 else tune[(k + (2 if role == "bridge" else 0)) % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, turn, role == "end")
    return (soften(made, harmony), harmony, *rest)


def drums(bars: int, role: str, seed: int, down: int, crash: bool, fill: bool, turn: int = 0, ring: bool = False) -> dict:
    """Il grave (cassa leggera sull'uno, tamburo grande sul due), i sonagli a sedicesimi e il tamburino; nell'introduzione entrano uno alla volta."""
    song, rng = random.Random(f"{seed}/samba/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/samba")
    talk, bell = song.choice(TALK), BELLS[(song.randrange(2) + turn) % 2]
    calls = song.sample(((8, 10, 11, 12, 14, 15), (8, 9, 11, 12, 13, 15), (10, 11, 12, 13, 14, 15)), 3)
    loud = role in ("chorus", "end", "loop", "fade", "solo")
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar], cells[16 * bar + 3] = (1, "[kick snare]", 112), (1, "[floor crash]", 116)
            break
        shown = 4 if role != "intro" else 1 + int(4 * bar / bars)
        call = calls[(bar // 8 + turn) % 3] if bar == bars - 1 and fill else ()
        for i in range(16):
            names, velocity = [], 0
            if i in (0, 8):
                names, velocity = ["kick"], 80
            if i in (4, 12):
                names, velocity = ["floor"], 108
            if i in (7, 15) and not call:
                names, velocity = ["kick"], 72
            if call and i >= 8:
                names.append("timbale_hi" if i in call else "hihat")
                velocity = max(velocity, 98 if i in call else 44)
            else:
                if shown >= 3 and i in talk:
                    names.append("rimshot")
                    velocity = max(velocity, 78 if role == "verse" and not turn else 86)
                if shown >= 4 and loud and i in bell:
                    names.append("cowbell")
                    velocity = max(velocity, 74)
                if shown >= 2 or i % 4 == 0:
                    names.append("tambourine" if loud and i % 4 in (0, 3) else "hihat")
                    velocity = velocity or (62 if i % 4 in (0, 3) else 44)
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
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 4)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((0.0, 0.5, 100), (0.75, 1.0, 106)))
    halt = total - 2.0 if fill_last and bars >= 8 and role in ("verse", "chorus", "solo") else total          # restano le percussioni
    pick = lambda part, pool: pool[(random.Random(f"{c['seeds'][part]}/samba").randrange(len(pool)) + (turn if loud else 0)) % len(pool)]

    if free_part(c, "comp"):
        figure, events = pick("comp", GUITAR), []
        for bar in range(bars) if role != "intro" else ():
            for k, slot in enumerate(figure):
                t = 4.0 * bar + slot / 4.0
                if t < halt - 1e-6:
                    after = 4.0 * bar + (figure[k + 1] if k + 1 < len(figure) else 16) / 4.0
                    events.append((t, min(after, until_change(chords, t, total)) - t if slot % 4 else 0.25, _voicing(_span_at(chords, t), 52), 88 - down - (0 if slot % 4 else 8)))
        out["comp"] = line("comp", _clear(events, sung), lambda span: _voicing(span, 52)) if events else ""
    if free_part(c, "comp2"):
        strum = pick("comp2", STRUM)
        events = [(4.0 * b + i / 4.0, 0.25, _voicing(_span_at(chords, 4.0 * b + i / 4.0), 64)[-3:], 82 - down - (0 if i % 4 in (0, 3) else 10))
                  for b in range(bars) for i, mark in enumerate(strum) if mark == "x" and 4.0 * b + i / 4.0 < halt - 1e-6] if loud or role == "verse" and turn or role == "bridge" else []
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _voicing(span, 64)[-3:]) if events else ""
    if free_part(c, "bass"):
        events = []
        for half in range(bars * 2) if role != "intro" else ():
            t0 = 2.0 * half
            span = _span_at(chords, t0)
            root = _at(span.root_pc, 31)
            fifth = root + 7 if (span.root_pc + 7) % 12 in _pcs(span) else root
            fifth -= 12 if fifth - 12 >= 28 else 0
            after = _at(_span_at(chords, min(total - 0.01, t0 + 2.0)).root_pc, 31)
            if t0 >= halt - 1e-6:
                events.append((t0, 0.5, [root], 100 - down))
                continue
            lead = next((p for p in (after - 1, after - 2, after + 1, after + 2) if p % 12 in scale), root) if after != root else root
            mid = _at(_span_at(chords, t0 + 1.0).root_pc, 31)
            events += [(t0, 0.75, [root], 90 - down), (t0 + 0.75, 0.25, [fifth if mid == root else mid], 80 - down),
                       (t0 + 1.0, 0.75, [fifth if mid == root else mid], 104 - down), (t0 + 1.75, 0.25, [lead], 82 - down)]
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 31)]) if events else ""
    for part, low in (("pad", 60), ("horn", 60)):
        if free_part(c, part):
            events = [(4.0 * b + s, d, _voicing(_span_at(chords, 4.0 * b + s), low), 80 - down) for b in range(1, bars, 2) for s, d in ((2.75, 0.25), (3.0, 0.5))] if loud else []
            out[part] = line(part, _clear(events, sung), lambda span, low=low: _voicing(span, low)) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, crash, fill_last, turn + c.get("_lap", 0), ring), bars)
    return out
