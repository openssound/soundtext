"""Il funk dei brani rapidi: tutto sull'uno, un riff di basso di due battute e le altre parti negli spazi che lascia.

- il basso ha il suo riff a sedicesimi, sempre lo stesso: pesa sull'uno e salta d'ottava;
- il clavinet suona figure corte dove il basso tace, la chitarra stoppata riempie i sedicesimi che restano;
- la batteria ha la cassa col basso, i fantasmi del rullante e il piatto aperto prima della ripresa;
- il canto chiama con frasi corte e i fiati rispondono; nel ritornello il gancio torna a ogni giro.

Prima il basso andava a semiminime, il clavinet dava un accordo a battuta e i fiati un colpo ogni tanto.
"""

import random
from typing import Dict, Optional, Tuple

from .insieme import cell_text, free_part, soften, writer
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven, _voicing

CELL = 8.0
VERSE = (
    (((0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, .5, 4), (2, .5, 3), (2.5, 1, 4)), ((0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, .5, 6), (2, .5, 7), (2.5, 1, 6))),
    (((0, .5, 7), (.5, .25, 7), (.75, .75, 6), (1.5, .5, 5), (2, .5, 4), (2.5, 1, 5)), ((0, .5, 7), (.5, .25, 7), (.75, .75, 8), (1.5, .5, 7), (2, .5, 6), (2.5, 1, 4))),
    (((0, .75, 2), (.75, .25, 3), (1, .5, 4), (1.5, 1, 4), (2.5, .5, 3), (3, 1, 2)), ((0, .75, 4), (.75, .25, 5), (1, .5, 6), (1.5, 1, 7), (2.5, .5, 6), (3, 1, 4))),
)
CHORUS = (
    (((0, .5, 9), (.5, .25, 9), (.75, .75, 8), (1.5, .5, 7), (2, .5, 8), (2.5, 1, 7)), ((0, .5, 9), (.5, .25, 9), (.75, .75, 10), (1.5, .5, 11), (2, .5, 10), (2.5, 1, 9))),
    (((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1, 9), (2.5, .5, 8), (3, 1, 7)), ((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1, 11), (2.5, .5, 10), (3, 1, 9))),
    (((0, .25, 8), (.25, .75, 9), (1, .25, 8), (1.25, .75, 7), (2, .5, 6), (2.5, 1, 7)), ((0, .25, 8), (.25, .75, 9), (1, .25, 10), (1.25, .75, 11), (2, .5, 10), (2.5, 1, 9))),
)
# i riff: (sedicesimo, durata, passo) su due battute; passi: r fondamentale, o ottava, s settima sotto l'ottava, q quinta, u quarta, a la nota che porta alla ripresa
RIFFS = (
    ((0, 3, "r"), (3, 1, "o"), (6, 1, "s"), (7, 1, "o"), (10, 2, "r"), (14, 1, "q"), (15, 1, "s"), (16, 3, "r"), (19, 1, "o"), (22, 2, "q"), (26, 1, "u"), (27, 1, "q"), (30, 2, "a")),
    ((0, 2, "r"), (4, 1, "r"), (6, 1, "o"), (9, 1, "s"), (10, 2, "q"), (16, 2, "r"), (20, 1, "r"), (22, 1, "o"), (24, 1, "s"), (26, 1, "q"), (27, 1, "u"), (28, 2, "q"), (31, 1, "a")),
    ((0, 4, "r"), (7, 1, "o"), (8, 1, "o"), (11, 1, "s"), (13, 1, "q"), (14, 2, "r"), (16, 4, "r"), (23, 1, "o"), (25, 1, "s"), (26, 1, "o"), (28, 1, "u"), (29, 1, "q"), (30, 2, "a")),
    ((0, 2, "r"), (2, 1, "r"), (5, 1, "o"), (8, 2, "s"), (11, 1, "q"), (12, 2, "o"), (16, 2, "r"), (18, 1, "r"), (21, 1, "o"), (24, 1, "q"), (25, 1, "s"), (27, 2, "q"), (30, 1, "u"), (31, 1, "a")),
)
CHUCKS = ((2, 5, 9, 12), (4, 7, 11, 13), (3, 5, 8, 12), (2, 4, 10, 13))                    # la chitarra stoppata
ANSWERS = (((20, 1), (22, 1), (25, 2), (28, 3)), ((22, 1), (23, 1), (26, 3)), ((20, 2), (23, 1), (24, 1), (26, 1), (28, 4)))     # i fiati, su due battute


def funk_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = "strofa" if role in ("verse", "bridge") else "gancio"
    ask, close = random.Random(f"{theme}/funk/{part}").choice(VERSE if part == "strofa" else CHORUS)
    cells = max(1, int(round(total / CELL)))
    plan = [(close if k % 2 else ask) if role != "bridge" else (ask if k % 2 else close) for k in range(cells)]
    if turn % 2 or role == "solo":                           # la ripresa e l'assolo: la frase rilancia nella seconda battuta
        plan = [(*f, (4.5, .5, f[-1][2] + 1), (5, 1, f[-1][2])) if k % 2 else f for k, f in enumerate(plan)]
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                total - 4.0 if role == "end" else total, lift, 0, role == "end")
    from .gospel import blue
    return (blue(soften(made, harmony), harmony, _seven(scale_pcs, tonic), tonic, False), harmony, *rest)


def riff_of(c: dict) -> tuple:
    return random.Random(f"{c['seeds']['bass']}/funk").choice(RIFFS)


def drums(bars: int, role: str, seed: int, riff, down: int, crash: bool, fill: bool, turn: int = 0, ring: bool = False) -> dict:
    """La cassa col basso, il rullante sul due e sul quattro coi fantasmi, il piatto a crome aperto prima della ripresa."""
    song, rng = random.Random(f"{seed}/funk/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/funk")
    ghosts, rolls = song.choice(((7, 9, 15), (3, 9, 11), (7, 10, 15))), song.sample(((11, 13, 14, 15), (8, 10, 11, 13, 14), (10, 12, 13, 15)), 3)
    kicks = {slot for slot, _d, step in riff if step == "r" or slot % 16 in (10, 11)}
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar], cells[16 * bar + 3] = (1, "[kick snare]", 112), (1, "[kick crash]", 116)
            break
        roll = rolls[(bar // 8 + turn) % 3] if bar == bars - 1 and fill else ()
        for i in range(16):
            names, velocity = [], 0
            if i + 16 * (bar % 2) in kicks and i not in (4, 12):
                names, velocity = ["kick"], 112 if i == 0 else 98
            if i in (4, 12):
                names.append("snare")
                velocity = 108
            elif i in roll:
                names.append("snare")
                velocity = max(velocity, 94)
            elif i in ghosts and role != "intro":
                names.append("snare")
                velocity = max(velocity, 38)
            if i == 14 and bar % 2:
                names.append("hihat_open")
                velocity = max(velocity, 82)
            elif i % 2 == 0:
                names.append("hihat")
                velocity = velocity or (72 if i % 4 == 0 else 60)
            if bar == 0 and i == 0 and crash:
                names.append("crash")
            if names:
                cells[16 * bar + i] = (1, cell_text(names), max(22, min(122, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    scale, bars, sung = _seven(scale_pcs, tonic), int(round(total / 4.0)), _melody_notes(bodies.get("melody") or "") or []
    loud, out, riff = role in ("chorus", "end", "loop", "fade", "solo"), {}, riff_of(c)
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 4)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((0.0, 0.5, 100), (0.75, 1.0, 106)))
    cells = range(int(round(total / CELL)) + (1 if bars % 2 else 0))
    busy = {slot for slot, _d, _s in riff}

    def seventh_of(span) -> bool:
        """L'accordo semplice che nel funk porta la settima minore: tonica, quarto e quinto grado, e i minori."""
        return len(_pcs(span)) == 3 and (span.third == 3 or span.third == 4 and (span.root_pc - tonic) % 12 in (0, 5, 7))

    def spiced(t: float, low: int) -> list:
        """L'accordo di 't' con la sua settima minore, se il canto non le sta a un semitono."""
        span = _span_at(chords, t)
        flat = (span.root_pc + 10) % 12
        if not seventh_of(span) or any((p - flat) % 12 in (1, 11) for a, d, p, _v in sung if a < t + 0.5 and t < a + d):
            return _voicing(span, low)
        return sorted(_at(pc, low) for pc in (*_pcs(span)[1:], flat))

    def bass_note(span, step: str, after) -> int:
        root, pcs = _at(span.root_pc, 28), _pcs(span)
        seventh = next((p for p in (root + 10, root + 11) if p % 12 in pcs), next((p for p in (root + 10, root + 11) if p % 12 in scale), root + 12))
        seventh = root + 10 if seventh_of(span) else seventh
        fifth = root + 7 if (span.root_pc + 7) % 12 in pcs or (span.root_pc + 7) % 12 in scale else root
        fourth = root + 5 if (span.root_pc + 5) % 12 in scale else fifth
        target = _at(after.root_pc, 28)
        lead = next(p for p in (target - 1, target - 2, target - 3) if p % 12 in scale) if target > 29 else target + 2
        return {"r": root, "o": root + 12, "s": seventh, "q": fifth, "u": fourth, "a": lead}[step]

    if free_part(c, "bass"):
        events = []
        for cell in cells:
            for slot, dur, step in riff:
                t = CELL * cell + slot / 4.0
                if t >= total - 1e-6:
                    break
                after = _span_at(chords, min(total - 0.01, CELL * (cell + 1)))
                events.append((t, dur / 4.0, [bass_note(_span_at(chords, t), step, after)], (106 if slot % 16 == 0 else 96) - down))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 28)])
    if free_part(c, "comp"):                                 # il clavinet: dove il basso tace
        rng = random.Random(f"{c['seeds']['comp']}/funk")
        holes = [i for i in range(32) if i not in busy and i % 16 not in (0, 4, 12)]
        picked = sorted(rng.sample(holes, min(len(holes), 9)))
        events = [(CELL * k + s / 4.0, 0.25, spiced(CELL * k + s / 4.0, 57)[-3:], 92 - down - (8 if s % 4 in (1, 3) else 0))
                  for k in cells for s in picked if CELL * k + s / 4.0 < total - 1e-6]
        out["comp"] = line("comp", _clear(events, sung), lambda span: _voicing(span, 57))
    if free_part(c, "comp2"):                                # la chitarra stoppata: due note alte, sempre uguali
        chuck = random.Random(f"{c['seeds']['comp2']}/funk").choice(CHUCKS)
        events = [(4.0 * b + s / 4.0, 0.25, _voicing(_span_at(chords, 4.0 * b + s / 4.0), 64)[:2], 82 - down) for b in range(bars) for s in chuck] \
            if loud or role == "intro" or turn or opened else []
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _voicing(span, 64)[:2]) if events else ""
    if free_part(c, "horn"):                                 # i fiati: la risposta nella seconda battuta, quando il canto tace
        answer = ANSWERS[(random.Random(f"{c['seeds']['horn']}/funk").randrange(3) + turn) % 3]
        shown = [k for k in cells if loud or k % 2] if role != "intro" else [k for k in cells if k % 2]
        events = [(CELL * k + s / 4.0, d / 4.0, spiced(CELL * k + s / 4.0, 60), 94 - down) for k in shown for s, d in answer
                  if CELL * k + s / 4.0 < total - 1e-6]
        out["horn"] = line("horn", _clear(events, sung), lambda span: _voicing(span, 60)) if events else ""
    if free_part(c, "pad"):
        events = [(4.0 * b, 4.0, _voicing(_span_at(chords, 4.0 * b), 60)[:2], 58 - down) for b in range(bars)] if loud else []
        out["pad"] = line("pad", _clear(events, sung), lambda span: _voicing(span, 60)[:2]) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], riff, down // 2, crash, fill_last, turn + c.get("_lap", 0), ring), bars)
    return out
