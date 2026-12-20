"""Il pop dei brani rapidi: il gancio strumentale, la strofa asciutta e il ritornello che si apre.

- una figura di due battute (il gancio) apre il brano al pianoforte, sopra la chitarra che arpeggia, e torna nei ritornelli, agli archi;
- nella strofa la chitarra arpeggia e il basso sta con la cassa; dalla seconda strofa entra il pianoforte sul tre piu' tre piu' due;
- nel ritornello la chitarra plettra tutta la battuta, il basso va a crome e il piatto si apre;
- le atmosfere lente hanno la cassa rada e il rullante sul tre; la melodia ripete la prima frase, la sposta e poi chiude.

Prima i ritornelli erano copie uno dell'altro e mancava una figura da ricordare.
"""

import random
from typing import Dict, Optional, Tuple

from .insieme import cell_text, free_part, soften, until_change, writer
from .newwave import _at, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _seven

CELL = 8.0
VERSE = (
    (((0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, 1, 4), (2.5, .5, 3), (3, 2.5, 2)), ((0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, 1, 4), (2.5, .5, 3), (3, 1, 2), (4, 2, 1)),
     ((0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, 1, 7), (2.5, .5, 6), (3, 1, 5), (4, 2, 6)), ((0, .5, 5), (.5, .5, 5), (1, .5, 4), (1.5, 1, 3), (2.5, .5, 2), (3, 1, 3), (4, 2, 4))),
    (((0, 1, 2), (1, .5, 3), (1.5, .5, 4), (2, 1.5, 4), (3.5, .5, 5), (4, 1, 4), (5, 1, 2)), ((0, 1, 1), (1, .5, 2), (1.5, .5, 3), (2, 1.5, 3), (3.5, .5, 4), (4, 1, 3), (5, 1, 1)),
     ((0, 1, 2), (1, .5, 3), (1.5, .5, 4), (2, 1.5, 5), (3.5, .5, 6), (4, 1, 7), (5, 1, 6)), ((0, 1, 5), (1, .5, 4), (1.5, .5, 3), (2, 1.5, 2), (3.5, .5, 3), (4, 2, 4))),
    (((0, .5, 7), (.5, .5, 7), (1, .5, 6), (1.5, 1, 5), (2.5, .5, 6), (3, 1, 5), (4, 1.5, 4)), ((0, .5, 5), (.5, .5, 5), (1, .5, 4), (1.5, 1, 3), (2.5, .5, 4), (3, 1, 3), (4, 1.5, 2)),
     ((0, .5, 7), (.5, .5, 7), (1, .5, 8), (1.5, 1, 9), (2.5, .5, 8), (3, 1, 7), (4, 1.5, 6)), ((0, .5, 5), (.5, .5, 5), (1, .5, 6), (1.5, 1, 5), (2.5, .5, 4), (3, 1, 3), (4, 2, 4))),
)
CHORUS = (
    (((0, 1, 9), (1, .5, 9), (1.5, 1, 10), (2.5, .5, 9), (3, .5, 8), (3.5, 1.5, 9), (5, .5, 8), (5.5, 1, 7)), ((0, 1, 8), (1, .5, 8), (1.5, 1, 9), (2.5, .5, 8), (3, .5, 7), (3.5, 1.5, 8), (5, .5, 7), (5.5, 1, 6)),
     ((0, 1, 9), (1, .5, 9), (1.5, 1, 10), (2.5, .5, 11), (3, .5, 10), (3.5, 1.5, 11), (5, .5, 10), (5.5, 1, 9)), ((0, 1, 8), (1, .5, 9), (1.5, 1, 8), (2.5, .5, 7), (3, 1, 8), (4, 2, 7))),
    (((0, 1.5, 11), (1.5, 1, 10), (2.5, .5, 9), (3, 1, 8), (4, 1, 9), (5, .5, 8), (5.5, .5, 7), (6, 1, 8)), ((0, .5, 8), (.5, .5, 8), (1, .5, 9), (1.5, 1, 10), (2.5, .5, 9), (3, 1, 8), (4, 1, 7), (5, .5, 8), (5.5, .5, 9), (6, 1, 10)),
     ((0, 1.5, 11), (1.5, 1, 10), (2.5, .5, 9), (3, 1, 10), (4, 1, 11), (5, .5, 10), (5.5, .5, 9), (6, 1, 10)), ((0, .5, 10), (.5, .5, 9), (1, .5, 8), (1.5, 1, 9), (2.5, .5, 8), (3, 1, 6), (4, 2, 7))),
    (((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1, 11), (2.5, .5, 10), (3, 1, 9), (4, 1, 8), (5, .5, 7), (5.5, 1, 8)), ((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1, 10), (2.5, .5, 9), (3, 1, 8), (4, 1.5, 7)),
     ((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1, 11), (2.5, .5, 12), (3, 1, 11), (4, 1.5, 10)), ((0, .5, 9), (.5, .5, 8), (1, .5, 7), (1.5, 1, 8), (2.5, .5, 9), (3, 1, 8), (4, 2, 7))),
)
# il gancio: (inizio, durata, grado), su due battute
HOOKS = (((0, .5, 7), (.5, .5, 9), (1, .5, 8), (1.5, 1, 7), (2.5, .5, 5), (3, 1, 4), (4, .5, 5), (4.5, .5, 7), (5, 1.5, 8)),
         ((0, .75, 9), (.75, .75, 8), (1.5, .5, 7), (2, .75, 8), (2.75, .75, 7), (3.5, 1.5, 5), (5, .5, 6), (5.5, 1.5, 7)),
         ((0, .5, 4), (.5, .5, 5), (1, 1, 7), (2, .5, 7), (2.5, .5, 8), (3, 1, 9), (4, .5, 8), (4.5, .5, 7), (5, 2, 8)))
PICKING = ((0, 2, 1, 3, 2, 1, 3, 2), (0, 1, 2, 3, 1, 2, 3, 1), (0, 2, 3, 2, 1, 2, 3, 2))
STRUMS = ("x.x.xxx.x.xxx.xx", "x...x.xx..xxx.x.", "x.xxx.x.x.x.xxx.")
KICKS = ((0, 7, 10), (0, 6, 8, 11), (0, 3, 10))


def pop_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
              comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    low = role in ("verse", "bridge")
    tune = random.Random(f"{theme}/pop/{low}").choice(VERSE if low else CHORUS)
    cells = max(1, int(round(total / CELL)))
    plan = [tune[-1] if k == cells - 1 else tune[(k + (2 if role == "bridge" else 0)) % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, turn if low else 0, role == "end")
    return (soften(made, harmony), harmony, *rest)


def _grip(span, low: int) -> list:
    """Quattro suoni salendo: l'accordo da 'low' e la sua ottava."""
    grip = sorted({_at(pc, low) for pc in _pcs(span)})[:4]
    return (grip + [p + 12 for p in grip])[:4]


def _block(span, low: int) -> list:
    """L'accordo intero dalla fondamentale: nel testo si scrive con la sua sigla (C, Am7)."""
    root = _at(span.root_pc, low)
    return sorted(root + (pc - root) % 12 for pc in _pcs(span))


def _spare(events: list, sung) -> list:
    """Gli accordi senza le note a un semitono dalla voce: la settima cede il posto al canto che tiene la tonica."""
    out = []
    for t, dur, notes, velocity in events:
        voice = {n[2] for n in sung if n[0] < t + dur - 1e-6 and t < n[0] + n[1] - 1e-6}
        kept = [m for m in notes if not any(abs(m - v) == 1 for v in voice)]
        if kept:
            out.append((t, dur, kept, velocity))
    return out


def hook(chords, total: float, scale, tonic: int, seed, low: int, high: int, velocity: int) -> list:
    """Il gancio strumentale: sempre la stessa figura, sulle note dell'accordo che passa."""
    figure = random.Random(f"{seed}/pop/gancio").choice(HOOKS)
    from .newwave import _degree
    home, out = low + (tonic - low) % 12 - 12, []
    for cell in range(int(round(total / CELL))):
        for s, d, g in figure:
            t = CELL * cell + s
            pcs = _pcs(_span_at(chords, t))
            end = min(t + d, until_change(chords, t, total))
            out.append((t, max(0.25, end - t), [_settle(home + _degree(scale, tonic, g), pcs, scale, low, high, d >= 1.0 or s % 4 < 1e-6)], velocity))
    return out


def drums(bars: int, role: str, seed: int, slow: bool, down: int, crash: bool, fill: bool, turn: int = 0, ring: bool = False,
          level: str = "normal") -> dict:
    """Rullante sul due e sul quattro (sul tre nelle atmosfere lente); nel ritornello il piatto aperto e i battimani.
    'level': l'intensita' della sezione; leggera dirada piatto e cassa, piena porta il piatto a sedicesimi."""
    song, rng = random.Random(f"{seed}/pop/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/pop")
    kicks = song.choice(KICKS)
    rolls = song.sample((((10, "snare"), (12, "tom1"), (14, "tom2"), (15, "floor")), ((12, "snare"), (13, "snare"), (14, "tom1"), (15, "floor")), ((8, "tom1"), (10, "tom1"), (12, "tom2"), (14, "floor"))), 3)
    loud = role in ("chorus", "end", "loop", "fade", "solo")
    light, full = level == "light", level not in ("light", "normal")
    kicks = kicks[::2] if light else kicks
    back = (8,) if slow else (4, 12)
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (1, "[kick crash]", 104)
            break
        roll = dict(rolls[(bar // 8 + turn) % 3]) if bar == bars - 1 and fill and role != "intro" else {}
        for i in range(16):
            names, velocity = [], 0
            if i in roll:
                names, velocity = [roll[i]], 84 + i
            elif not roll or i < min(roll):
                if i in (kicks if not slow else (0, 10) if bar % 2 else (0, 7)) and i not in back:
                    names, velocity = ["kick"], 106 if i == 0 else 92
                if i in back and role != "intro":
                    names += ["snare", "clap"] if loud and not slow else ["snare"] if loud or turn else ["rimshot"]
                    velocity = 106 if loud else 96
                if i % (4 if light else 2) == 0 and not (slow and i % 4 and role == "verse" and not turn):
                    names.append("hihat_open" if loud and i % 8 == 6 and not slow else "ride" if loud and turn > 1 else "hihat")
                    velocity = velocity or (72 if i % 4 == 0 else 58)
                elif (turn and loud and i % 4 == 3 or full) and not slow and not light:
                    names.append("hihat")
                    velocity = velocity or 40
            if bar == 0 and i == 0 and crash:
                names.append("crash")
            if names:
                cells[16 * bar + i] = (1, cell_text(names), max(24, min(120, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    scale, bars, sung = _seven(scale_pcs, tonic), int(round(total / 4.0)), _melody_notes(bodies.get("melody") or "") or []
    loud, out = role in ("chorus", "end", "loop", "fade", "solo"), {}
    slow = (c.get("styles") or {}).get("drums") == "halftime"
    down = {"light": 5, "normal": 2}.get(level, 0) + (3 if slow else 0) + (0 if loud else 5)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((0.0, 4.0, 88),))
    pick = lambda part, pool: pool[(random.Random(f"{c['seeds'][part]}/pop").randrange(len(pool)) + (turn if loud else 0)) % len(pool)]
    seed, whole = c["seeds"]["melody"], lambda span: _block(span, 52)

    if free_part(c, "comp"):
        if role == "intro" and not free_part(c, "comp2"):    # senza il pianoforte il gancio e' della chitarra
            events = hook(chords, total, scale, tonic, seed, 60, 79, 86 - down)
        elif loud and not slow:
            strum = pick("comp", STRUMS)
            events = [(4.0 * b + i / 4.0, 0.25, _block(_span_at(chords, 4.0 * b + i / 4.0), 52), 88 - down - (0 if i % 4 == 0 else 8)) for b in range(bars) for i, m in enumerate(strum) if m == "x"]
        else:
            shape, events = pick("comp", PICKING), []
            for bar in range(bars):
                for k, rung in enumerate(shape):
                    t = 4.0 * bar + k / 2.0
                    events.append((t, 0.5, [_grip(_span_at(chords, t), 52)[rung]], 86 - down - (0 if k % 4 == 0 else 8)))
        out["comp"] = line("comp", _spare(events, sung), whole)
    if free_part(c, "comp2"):                                # il pianoforte: tre piu' tre piu' due
        events = hook(chords, total, scale, tonic, seed, 60, 79, 88 - down) if role == "intro" else []
        for bar in range(bars) if loud or role == "bridge" or role == "verse" and turn else ():
            for s, d in ((0.0, 1.5), (1.5, 1.5), (3.0, 1.0)) if not slow else ((0.0, 2.0), (2.0, 2.0)):
                t = 4.0 * bar + s
                events.append((t, min(d, until_change(chords, t, total) - t), _block(_span_at(chords, t), 55), 76 - down - (0 if s == 0 else 5)))
        out["comp2"] = line("comp2", _spare(events, sung), lambda span: _block(span, 55)) if events else ""
    if free_part(c, "bass"):
        events, kicks = [], random.Random(f"{c['seeds']['drums']}/pop/batteria").choice(KICKS)
        for bar in range(bars) if role != "intro" else ():
            slots = tuple(range(0, 16, 2)) if loud and not slow else (0, 8) if slow else kicks
            for k, slot in enumerate(slots):
                t = 4.0 * bar + slot / 4.0
                span = _span_at(chords, t)
                root = _at(span.root_pc, 28)
                after = _at(_span_at(chords, min(total - 0.01, 4.0 * (bar + 1))).root_pc, 28)
                until = 4.0 * bar + (slots[k + 1] if k + 1 < len(slots) else 16) / 4.0
                note, change = root, until_change(chords, t, total)
                if slot == 14 and after != root and bar % 2:
                    note = next((p for p in ((after - 1, after - 2) if after > root else (after + 1, after + 2)) if p % 12 in scale), root)
                elif loud and turn and slot == 6:
                    note = root + 12
                events.append((t, max(0.25, min(until, change) - t), [note], 100 - down - (0 if slot == 0 else 7)))
                if change < until - 1e-6 and not loud:
                    events.append((change, until - change, [_at(_span_at(chords, change).root_pc, 28)], 92 - down))
        out["bass"] = line("bass", sorted(events, key=lambda e: e[0]), lambda span: [_at(span.root_pc, 28)]) if events else ""
    if free_part(c, "pad"):                                  # gli archi: il tappeto, e il gancio dal secondo ritornello
        if loud and turn and not slow:
            events = hook(chords, total, scale, tonic, seed, 64, 83, 76 - down)
        else:
            events, t = [], 0.0
            while t < total - 1e-6 and (loud or role == "bridge"):
                end = min(until_change(chords, t, total), t + 4.0 - t % 4.0)
                events.append((t, end - t, _block(_span_at(chords, t), 57), 66 - down))
                t = end
        out["pad"] = line("pad", _spare(events, sung), lambda span: _block(span, 57)) if events else ""
    if free_part(c, "horn"):
        events = [(4.0 * b, 4.0, _grip(_span_at(chords, 4.0 * b), 53)[:2], 70 - down) for b in range(bars)] if loud else []
        out["horn"] = line("horn", _spare(events, sung), lambda span: _grip(span, 53)[:2]) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], slow, down // 2, crash, fill_last, turn + c.get("_lap", 0), ring, level), bars)
    return out
