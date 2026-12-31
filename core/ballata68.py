"""La ballata in 6/8 dei brani rapidi: una voce che sale, il pianoforte che culla e il gruppo che entra un poco alla volta.

- il canto ha frasi di due battute per gradi, con l'attacco in levare; nella strofa sta basso, nel ritornello si apre e tiene le note;
- il pianoforte arpeggia con il basso nella mano sinistra; la chitarra entra nella seconda strofa con un arpeggio che lo completa;
- prima strofa: piano e basso; seconda: il bordo del rullante; ritornello: tutta la batteria e gli archi, che cantano una seconda voce;
- in fondo alle frasi il basso scende per gradi.

Prima il ritornello era fatto di quattro note tenute, e nelle strofe basso e batteria tacevano sempre; poi il canto, posato sugli accordi,
ribatteva la stessa nota una volta su tre: ora va per gradi, e ogni brano ha un tema suo.
"""

import random
from typing import Dict, Optional, Tuple

from .insieme import cell_text, free_part, kindred, led, until_change, writer
from .newwave import _at, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

BAR, CELL = 3.0, 6.0
VERSE = (
    (((0, 1, 4), (1, .5, 4), (1.5, 1, 5), (2.5, .5, 4), (3, 1.5, 3), (4.5, .5, 2), (5, .5, 3)), ((0, 1, 4), (1, .5, 3), (1.5, 1, 2), (2.5, .5, 1), (3, 2, 2), (5, .5, 2), (5.5, .5, 3)),
     ((0, 1, 4), (1, .5, 4), (1.5, 1, 5), (2.5, .5, 6), (3, 1.5, 7), (4.5, .5, 6), (5, .5, 5)), ((0, 1, 4), (1, .5, 3), (1.5, 1, 2), (2.5, .5, 3), (3, 2.5, 4))),
    (((0, .5, 2), (.5, .5, 3), (1, .5, 4), (1.5, 1.5, 4), (3, .5, 5), (3.5, .5, 4), (4, .5, 3), (4.5, 1, 2)), ((0, .5, 1), (.5, .5, 2), (1, .5, 3), (1.5, 1.5, 3), (3, .5, 4), (3.5, .5, 3), (4, .5, 2), (4.5, 1, 1)),
     ((0, .5, 2), (.5, .5, 3), (1, .5, 4), (1.5, 1.5, 4), (3, .5, 5), (3.5, .5, 6), (4, .5, 7), (4.5, 1, 6)), ((0, 1, 5), (1, .5, 4), (1.5, 1, 3), (2.5, .5, 2), (3, 2.5, 4))),
    (((0, 1.5, 7), (1.5, 1, 6), (2.5, .5, 5), (3, 1.5, 4), (4.5, .5, 4), (5, .5, 5)), ((0, 1.5, 6), (1.5, 1, 5), (2.5, .5, 4), (3, 1.5, 3), (4.5, .5, 3), (5, .5, 4)),
     ((0, 1.5, 5), (1.5, 1, 4), (2.5, .5, 3), (3, 1.5, 2), (4.5, .5, 3), (5, .5, 4)), ((0, 1, 5), (1, .5, 6), (1.5, 1, 5), (2.5, .5, 4), (3, 2.5, 4))),
)
CHORUS = (
    (((0, 1.5, 9), (1.5, 1, 8), (2.5, .5, 7), (3, 2, 8), (5, .5, 7), (5.5, .5, 8)), ((0, 1.5, 9), (1.5, 1, 10), (2.5, .5, 9), (3, 2, 8), (5, .5, 7), (5.5, .5, 8)),
     ((0, 1.5, 9), (1.5, 1, 10), (2.5, .5, 11), (3, 2, 11), (5, .5, 10), (5.5, .5, 9)), ((0, 1, 8), (1, .5, 9), (1.5, 1, 8), (2.5, .5, 7), (3, 2.5, 7))),
    (((0, 2, 11), (2, .5, 10), (2.5, .5, 9), (3, 1.5, 8), (4.5, .5, 7), (5, 1, 8)), ((0, 2, 10), (2, .5, 9), (2.5, .5, 8), (3, 1.5, 7), (4.5, .5, 6), (5, 1, 7)),
     ((0, 2, 9), (2, .5, 8), (2.5, .5, 9), (3, 1.5, 10), (4.5, .5, 9), (5, 1, 10)), ((0, 1.5, 11), (1.5, .5, 10), (2, .5, 9), (2.5, .5, 8), (3, 2.5, 7))),
    (((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1.5, 9), (3, 1, 10), (4, .5, 9), (4.5, 1.5, 8)), ((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1.5, 11), (3, 1, 10), (4, .5, 9), (4.5, 1.5, 9)),
     ((0, .5, 9), (.5, .5, 10), (1, .5, 11), (1.5, 1.5, 11), (3, 1, 12), (4, .5, 11), (4.5, 1.5, 10)), ((0, 1, 9), (1, .5, 8), (1.5, 1, 9), (2.5, .5, 8), (3, 2.5, 7))),
)
BRIDGE = (
    (((0, 2.5, 5), (2.5, .5, 6), (3, 2, 7), (5, .5, 6), (5.5, .5, 5)), ((0, 2.5, 6), (2.5, .5, 7), (3, 2, 8), (5, .5, 7), (5.5, .5, 6)),
     ((0, 2.5, 7), (2.5, .5, 8), (3, 2, 9), (5, .5, 8), (5.5, .5, 9)), ((0, 1.5, 10), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 9), (3, 2.5, 8))),
)
# il pianoforte: l'ottavo e il gradino dell'accordo (0 la piu' bassa, 3 l'ottava); la chitarra: le note in mezzo
PIANO = ((0, 1, 2, 3, 2, 1), (0, 2, 1, 3, 1, 2), (0, 1, 2, 1, 3, 2))
GUITAR = ((None, 2, 3, None, 1, 2), (None, 1, None, 2, 3, 1), (0, None, 2, None, 3, 2))


def ballad_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme = int(seed) // 8                                 # la ripresa la varia core.riprese
    part = role if role in ("verse", "bridge") else "chorus"
    tune = kindred(random.Random(f"{theme}/ballata68/{part}").choice({"verse": VERSE, "bridge": BRIDGE}.get(part, CHORUS)), f"{theme}/ballata68/{part}",
                   bar=BAR, ways=("doppio", "volta"))
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    plan = [tune[-1] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                       total - BAR if role == "end" else total, lift, 0, role == "end", cell=CELL, bar=BAR)
    return (led(made, harmony, scale, bar=BAR, pull=0.7, pure=0.5, flowing=True), harmony, *rest)


def _hand(span, low: int) -> list:
    """Quattro suoni salendo: l'accordo da 'low' e la sua ottava."""
    grip = sorted({_at(pc, low) for pc in _pcs(span)})[:4]
    return (grip + [grip[0] + 12, grip[1] + 12])[:4]


def drums(bars: int, role: str, seed: int, down: int, crash: bool, fill: bool, turn: int = 0, ring: bool = False) -> dict:
    """Cassa sull'uno e rullante sul quattro (a ottavi); nella strofa il bordo, nel ritornello il piatto grande."""
    song, rng = random.Random(f"{seed}/ballata68/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/ballata68")
    extra, rolls = song.choice(((5,), (2,), (4, 5))), song.sample((((3, "snare"), (4, "tom1"), (5, "floor")), ((2, "tom1"), (3, "tom1"), (4, "tom2"), (5, "floor")), ((4, "snare"), (5, "snare"))), 3)
    loud = role in ("chorus", "end", "loop", "fade", "solo")
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[12 * bar] = (2, "[kick crash]", 84)
            break
        roll = dict(rolls[(bar // 8 + turn) % 3]) if bar == bars - 1 and fill and role != "intro" else {}
        for i in range(6):
            names, velocity = [], 0
            if i == 0 or loud and bar % 2 and i in extra:
                names, velocity = ["kick"], 98 if i == 0 else 82
            if i in roll:
                names, velocity = [roll[i]], 84 + 4 * i
            elif i == 3:
                names.append("snare" if loud else "rimshot")
                velocity = 100 if loud else 76
            if i not in roll:
                names.append("ride" if loud and turn else "hihat")
                velocity = velocity or (58 if i in (2, 5) else 50)
            if bar == 0 and i == 0 and crash and loud:
                names.append("crash")
            cells[12 * bar + 2 * i] = (2, cell_text(names), max(24, min(120, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    scale, bars, sung = _seven(scale_pcs, tonic), int(round(total / BAR)), _melody_notes(bodies.get("melody") or "") or []
    loud, out = role in ("chorus", "end", "loop", "fade", "solo"), {}
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 5)
    line = writer(c, sung, chords, total, total - BAR if ring else total, 8, ((0.0, 3.0, 84),))
    pick = lambda part, pool: random.Random(f"{c['seeds'][part]}/ballata68").choice(pool)
    second = role == "verse" and (turn or opened)

    def rolled(shape, low: int, velocity: int) -> list:
        events = []
        for bar in range(bars):
            for i, rung in enumerate(shape):
                if rung is not None:
                    t = BAR * bar + i / 2.0
                    events.append((t, 0.5, [_hand(_span_at(chords, t), low)[rung]], velocity - (0 if i == 0 else 5 if i == 3 else 9)))
        return events

    if free_part(c, "comp"):
        events = rolled(PIANO[(PIANO.index(pick("comp", PIANO)) + (turn if loud else 0)) % 3], 55, 84 - down)
        if loud:                                             # la mano sinistra: l'accordo sull'uno
            events = [(t, d, sorted({*n, *_hand(_span_at(chords, t), 50)[:2]}) if t % BAR < 1e-6 else n, v) for t, d, n, v in events]
        out["comp"] = line("comp", _clear(events, sung), lambda span: _hand(span, 52))
    if free_part(c, "comp2"):
        events = rolled(pick("comp2", GUITAR), 60, 74 - down) if loud or second or role == "bridge" else []
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _hand(span, 55)[:3]) if events else ""
    if free_part(c, "bass"):
        events = []
        for bar in range(bars) if role != "intro" else ():
            t0 = BAR * bar
            span, half = _span_at(chords, t0), _span_at(chords, t0 + 1.5)
            root, other = _at(span.root_pc, 31), _at(half.root_pc, 31)
            after = _at(_span_at(chords, min(total - 0.01, t0 + BAR)).root_pc, 31)
            if half.root_pc != span.root_pc or not loud and not second:
                events += [(t0, 1.5, [root], 94 - down), (t0 + 1.5, 1.5, [other], 86 - down)] if half.root_pc != span.root_pc else [(t0, 3.0, [root], 92 - down)]
                continue
            fifth = root + 7 if (span.root_pc + 7) % 12 in _pcs(span) else root
            lead = [p for p in (after + s * k for k in (1, 2) for s in ((1,) if after < root else (-1,))) if p % 12 in scale]
            events += [(t0, 1.0, [root], 96 - down), (t0 + 1.0, 0.5, [root], 80 - down), (t0 + 1.5, 1.0, [fifth], 88 - down),
                       (t0 + 2.5, 0.5, [lead[0] if bar % 2 and lead and after != root else fifth], 82 - down)]
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 31)]) if events else ""
    if free_part(c, "pad"):                                  # gli archi: una seconda voce che si muove quando il canto tiene
        events, voice = [], 64 + (tonic % 12 if tonic % 12 < 7 else tonic % 12 - 12)
        for bar in range(bars) if loud or role == "bridge" else ():
            t0 = BAR * bar
            span = _span_at(chords, t0)
            voice = _settle(voice, _pcs(span), scale, 58, 76, True)
            under = _settle(voice - 4, _pcs(span), scale, 53, voice - 2, True)
            change = min(until_change(chords, t0, total), t0 + BAR)
            events.append((t0, min(change - t0, 2.0 if bar % 2 else 3.0), [under, voice, voice + 12] if loud and turn else [under, voice], 72 - down))
            if change < t0 + BAR - 1e-6:
                voice = _settle(voice, _pcs(_span_at(chords, change)), scale, 58, 76, True)
                events.append((change, t0 + BAR - change, [voice], 70 - down))
            elif bar % 2:                                    # due crome per gradi verso la nota dopo
                target = _settle(voice, _pcs(_span_at(chords, min(total - 0.01, t0 + BAR))), scale, 58, 76, True)
                way = [p for p in range(target - 5, target) if p % 12 in scale][-2:]
                events += [(t0 + 2.0 + k / 2.0, 0.5, [p], 70 - down) for k, p in enumerate(way)]
        out["pad"] = line("pad", _clear(events, sung), lambda span: _hand(span, 55)[:3]) if events else ""
    if free_part(c, "drums"):
        shown = loud or second or role == "bridge"
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, crash, fill_last, turn + c.get("_lap", 0), ring), total / 4) if shown else ""
    return out
