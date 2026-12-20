"""L'elettronica da pista dei brani rapidi: la strofa, la salita e il «drop».

- l'introduzione e' la cassa, poi i piatti e l'arpeggio; la strofa ha il tema accennato; nella salita la cassa sparisce, il rullante
  raddoppia il passo e tutto sale, l'ultimo quarto e' silenzio; nel drop entrano insieme cassa in quattro, basso, accordi e gancio;
- la seconda strofa e' la pausa: accordi lunghi e tema, senza cassa; poi si risale e il drop dura il doppio;
- il basso sta fra un colpo di cassa e l'altro, gli accordi respirano con lei.

Tre famiglie secondo l'atmosfera: "house" (accesa), "trance" (larga, l'arpeggio fitto) e "techno" (scura, quasi una nota sola).
Prima la strofa stava quasi su una nota e la forma era quella di una canzone, senza salita ne' drop.
"""

import random
from typing import Dict, Optional

from .marcia import within
from .newwave import _at
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven, _voicing

CELL = 8.0
KINDS = {"allegra": "house", "festosa": "house", "sensuale": "house", "elegante": "house", "giocosa": "house",
         "tesa": "techno", "oscura": "techno", "misteriosa": "techno", "ipnotica": "techno", "grintosa": "techno"}

# il gancio del drop: (il gancio, la chiusa ogni quattro volte), su due battute; gli accenti cadono ogni tre sedicesimi
HOOKS = {
    "house": (
        (((0, .5, 4), (.75, .5, 4), (1.5, .5, 7), (2.25, .5, 6), (3, .5, 4), (4.75, .5, 4), (5.5, .5, 6), (6.25, .5, 5), (7, .5, 4)),
         ((0, .5, 4), (.75, .5, 4), (1.5, .5, 7), (2.25, .5, 8), (3, 1, 9), (4.75, .5, 8), (5.5, .5, 7), (6.25, .5, 6), (7, 1, 4))),
        (((.5, .5, 7), (1.5, .5, 7), (2.5, .5, 8), (3.25, .75, 7), (4.5, .5, 5), (5.5, .5, 5), (6.5, .5, 6), (7.25, .5, 5)),
         ((.5, .5, 7), (1.5, .5, 7), (2.5, .5, 8), (3.25, .75, 9), (4.5, .5, 8), (5.5, .5, 7), (6.5, 1, 4))),
        (((0, .75, 9), (.75, .75, 7), (1.5, 1, 4), (3, .5, 5), (3.5, .5, 7), (4, .75, 8), (4.75, .75, 6), (5.5, 1.5, 4)),
         ((0, .75, 9), (.75, .75, 7), (1.5, 1, 4), (3, .5, 5), (3.5, .5, 7), (4, .75, 8), (4.75, .75, 9), (5.5, 2, 11))),
    ),
    "trance": (
        (((0, 1.5, 7), (1.5, .5, 6), (2, .5, 7), (2.5, 1, 9), (3.5, .5, 8), (4, 1.5, 6), (5.5, .5, 5), (6, .5, 6), (6.5, 1.5, 4)),
         ((0, 1.5, 7), (1.5, .5, 8), (2, .5, 9), (2.5, 1, 11), (3.5, .5, 10), (4, 1.5, 9), (5.5, .5, 8), (6, 2, 7))),
        (((0, .75, 4), (.75, .75, 7), (1.5, .75, 9), (2.25, .75, 7), (3, 1, 8), (4, .75, 4), (4.75, .75, 6), (5.5, .75, 8), (6.25, .75, 6), (7, 1, 7)),
         ((0, .75, 4), (.75, .75, 7), (1.5, .75, 9), (2.25, .75, 11), (3, 1, 10), (4, .75, 9), (4.75, .75, 8), (5.5, 2, 7))),
        (((0, 3, 9), (3, .5, 8), (3.5, .5, 7), (4, 2.5, 6), (6.5, .5, 4), (7, 1, 6)), ((0, 3, 9), (3, .5, 10), (3.5, .5, 9), (4, 2, 8), (6, 2, 11))),
    ),
    "techno": (
        (((0, .5, 7), (.75, .5, 7), (1.5, .5, 7), (2.5, .5, 8), (3.25, .5, 7), (4, .5, 7), (4.75, .5, 7), (5.5, .5, 7), (6.5, .5, 6), (7.25, .5, 4)),
         ((0, .5, 7), (.75, .5, 7), (1.5, .5, 7), (2.5, .5, 9), (3.25, .5, 8), (4, .5, 7), (4.75, .5, 6), (5.5, 1.5, 4))),
        (((.5, .5, 4), (1.25, .25, 4), (2.5, .5, 4), (3.25, .25, 5), (4.5, .5, 4), (5.25, .25, 4), (6.5, .5, 2)),
         ((.5, .5, 4), (1.25, .25, 4), (2.5, .5, 7), (3.25, .25, 6), (4.5, 2, 4))),
    ),
}
# il tema della strofa: frasi di quattro figure, larghe
VERSES = (
    (((0, 1.5, 4), (1.5, .5, 5), (2, 2, 4), (5, 1, 2), (6, 1.5, 3)), ((0, 1.5, 2), (1.5, .5, 3), (2, 2, 2), (5, 1, 0), (6, 1.5, 1)),
     ((0, 1.5, 4), (1.5, .5, 5), (2, 2, 7), (5, 1, 6), (6, 1.5, 5)), ((0, 1.5, 6), (1.5, .5, 5), (2, 3, 4))),
    (((1, .5, 2), (1.5, .5, 4), (2, 1.5, 5), (3.5, 1.5, 4), (6, 1, 2)), ((1, .5, 2), (1.5, .5, 4), (2, 1.5, 6), (3.5, 1.5, 5), (6, 1, 4)),
     ((1, .5, 2), (1.5, .5, 4), (2, 1.5, 7), (3.5, 1.5, 6), (6, 1, 5)), ((1, .5, 4), (1.5, .5, 3), (2, 1.5, 2), (3.5, 2, 4))),
    (((0, 2.5, 0), (2.5, .5, 2), (3, 2, 4), (6, 1, 3)), ((0, 2.5, 2), (2.5, .5, 1), (3, 2, 0), (6, 1, 1)),
     ((0, 2.5, 2), (2.5, .5, 4), (3, 2, 6), (6, 1, 5)), ((0, 2.5, 4), (2.5, .5, 2), (3, 3, 4))),
)
RISE = (((0, .5, 4), (1, .5, 4), (2, .5, 5), (3, .5, 5), (4, .5, 6), (4.5, .5, 6), (5, .5, 6), (5.5, .5, 6), (6, .25, 7), (6.25, .25, 7), (6.5, .25, 8), (6.75, .25, 8)),)
# il basso: (sedicesimo, durata, salto): mai insieme alla cassa; nella techno lo stesso colpo fitto
BASS = {
    "house": (((2, 2, 0), (6, 2, 0), (10, 2, 12), (14, 2, 0)), ((2, 2, 0), (5, 1, 0), (6, 2, 12), (10, 2, 0), (13, 1, 7), (14, 2, 12)),
              ((2, 1, 0), (3, 1, 0), (6, 2, 12), (10, 1, 0), (11, 1, 7), (14, 2, 12))),
    "trance": (tuple((4 * b + k, 1, 0) for b in range(4) for k in (1, 2, 3)), tuple((4 * b + k, 1, 12 if k == 2 else 0) for b in range(4) for k in (1, 2, 3))),
    "techno": (((2, 1, 0), (3, 1, 0), (6, 1, 0), (7, 1, 0), (10, 1, 0), (11, 1, 0), (13, 1, 12), (14, 1, 0)), ((2, 2, 0), (6, 1, 0), (7, 1, 0), (10, 2, 0), (14, 1, 12), (15, 1, 0))),
}
STABS = {"house": (((2, 2), (5, 1), (8, 2), (11, 1), (14, 2)), ((0, 2), (3, 2), (6, 2), (10, 2), (13, 2))),
         "trance": (((2, 2), (6, 2), (10, 2), (14, 2)), ((0, 2), (3, 2), (6, 2), (9, 2), (12, 3))),
         "techno": (((3, 2), (6, 2), (11, 2)), ((2, 2), (6, 2), (9, 2), (14, 2)))}
ARPS = ((0, 1, 2, 3, 2, 1), (0, 2, 1, 3), (3, 2, 1), (0, 1, 2, 4, 3, 2, 1, 2))


def kind_of(c: dict) -> str:
    return KINDS.get(c["mood"], "trance")


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: strofa, salita (il ruolo del ponte) e drop (il ruolo del ritornello)."""
    verse, rise, drop = (names["verse"], "verse", 8), (names["rise"], "bridge", 4), (names["drop"], "chorus", 8)
    body = {24: (4, [(names["verse"], "verse", 4), rise, drop], 4), 40: (4, [verse, rise, drop, drop], 8),
            56: (4, [verse, rise, drop, verse, rise, drop, drop], 8), 64: (8, [verse, rise, drop, verse, rise, drop, drop], 8),
            80: (8, [verse, rise, drop, drop, verse, verse, rise, drop, drop], 8),
            112: (8, [verse, rise, drop, drop, verse, verse, rise, drop, drop, verse, rise, drop, drop], 8)}
    intro, middle, end = body[min(body, key=lambda n: abs(n - target))]
    return [(names["intro"], "intro", intro), *middle, (names["end"], "end", end)]


def club_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': il ruolo e la famiglia ("chorus/house"). 'seed': il seme del tema per otto, piu' la ripresa."""
    role, _sep, kind = role.partition("/")
    theme, turn = divmod(int(seed), 8)
    part = "verse" if role == "verse" else "rise" if role == "bridge" else "drop"
    rng = random.Random(f"{theme}/elettronica/{part}")
    cells = max(1, int(round(total / CELL)))
    if part == "verse":
        tune = rng.choice(VERSES)
        plan = [tune[-1] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    elif part == "rise":                                    # la nota che martella e sale, sempre piu' fitta
        plan = [tuple((s, d, g + k) for s, d, g in RISE[0]) for k in range(cells)]
    else:
        hook, close = rng.choice(HOOKS[kind or "trance"])
        plan = [close if k % 4 == 3 else hook for k in range(cells)]
    return sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                total - 4.0 if role == "end" else total - 1.0 if part == "rise" else total, lift, turn if part == "verse" else 0, role == "end")


# ------------------------------------------------------------ la pista

def drums(bars: int, role: str, kind: str, seed: int, down: int, crash: bool, turn: int = 0, big: bool = False, ring: bool = False) -> dict:
    """La batteria elettronica: cassa in quattro, battimani, piatto aperto in levare; nella salita il rullante che raddoppia."""
    rng, song = random.Random(f"{seed}/{role}/{bars}/{turn}/elettronica"), random.Random(f"{seed}/elettronica/batteria")
    kicks, cells = ((), (14,), (11, 14)), {}
    extra = kicks[(song.randrange(3) + turn) % 3] if role == "loop" else song.choice(kicks)        # in un loop cambia a ogni giro
    drop, calm = role in ("chorus", "loop"), role == "verse" and turn
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (16, "[crash kick]", 104)
            break
        grown = bar / max(1, bars - 1)
        last = bar == bars - 1
        for i in range(16):
            names, velocity = [], 0
            if role == "bridge":
                if last and i >= 12:                                    # l'attimo di silenzio prima del drop
                    continue
                step = 4 if bar < bars / 2 else 2 if not last else 1
                if i % step == 0:
                    names, velocity = ["snare"], int(58 + 44 * (16 * bar + i) / (16.0 * bars))
                if bar < bars / 2 and i % 4 == 0:
                    names.append("kick")
                    velocity = max(velocity, 88)
            else:
                beat = i % 4 == 0 and not calm and not (last and drop and i == 12 and bars >= 8)
                if beat:
                    names, velocity = ["kick"], 112 if i == 0 else 108
                if drop and bar % 4 == 3 and i in extra:
                    names, velocity = names + ["kick"], 92
                if i % 8 == 4 and (drop or role == "verse" and not calm and bar >= bars / 2):
                    names.append("clap")
                    velocity = max(velocity, 108)
                if i % 4 == 2 and (drop or role in ("verse", "end", "fade") and not calm or role == "intro" and grown >= 0.5):
                    names.append("hihat_open" if drop or kind == "house" and not calm else "hihat")
                    velocity = velocity or 86
                elif i % 2 == 1 and drop and (big or kind != "techno"):
                    names.append("hihat")
                    velocity = velocity or (54 if i % 4 == 1 else 62)
                elif calm and grown >= 0.5 and i % 2 == 0:
                    names, velocity = ["hihat"], int(40 + 30 * grown)
                if big and drop and i % 4 == 0:
                    names.append("ride")
            if i == 0 and bar == 0 and (crash or drop):
                names, velocity = names + ["crash"], max(velocity, 108)
            if names:
                cells[16 * bar + i] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", max(24, min(120, velocity + rng.randint(-2, 2) - down)))
    return cells


def _loop(chords, total: float, figure, notes, velocity: int) -> list:
    out = []
    for bar in range(int(round(total / 4.0))):
        for slot, dur, *what in figure:
            t = 4.0 * bar + slot / 4.0
            out.append((t, dur / 4.0, notes(_span_at(chords, t), *what), velocity - (0 if slot % 4 == 2 else 5)))
    return out


def bass_line(chords, total: float, role: str, kind: str, seed, turn: int, velocity: int) -> list:
    """Nel drop il basso suona fra un colpo di cassa e l'altro; nella strofa la nota lunga; nella salita batte la dominante e poi tace."""
    note = lambda span, jump=0: [_at(span.root_pc, 28) + jump]
    if role in ("chorus", "loop", "end", "fade"):
        return _loop(chords, total, random.Random(f"{seed}/elettronica/basso").choice(BASS[kind]), note, velocity)
    if role == "bridge":
        return [(k / 2.0, 0.25, note(_span_at(chords, k / 2.0)), velocity - 10 + k // 4) for k in range(int(total))]           # fino a meta' salita
    if role == "verse" and not turn:
        return _loop(chords, total, ((2, 2, 0), (6, 2, 0), (10, 2, 0), (14, 2, 0)), note, velocity - 10)
    start = total / 2.0 if role == "intro" else 0.0
    return [(t, 3.5, note(_span_at(chords, t)), velocity - 14) for t in (4.0 * b for b in range(int(round(total / 4.0)))) if t >= start - 1e-6]


def arpeggio(chords, total: float, figure, velocity: int, low: int, rise: bool = False, step: int = 1) -> list:
    """L'arpeggio a sedicesimi: la figura non torna pari con la battuta, cosi' gira; nella salita si sposta in alto e cresce."""
    out = []
    for k in range(0, int(round(4 * total)), step):
        t = k / 4.0
        grown = t / total
        tones = _voicing(_span_at(chords, t), low + (12 if rise and grown >= 0.5 else 0))
        ladder = tones + [p + 12 for p in tones]
        out.append((t, 0.25 * step, [ladder[figure[(k // step) % len(figure)] % len(ladder)]], velocity - (0 if k % 4 == 0 else 8) + (int(18 * grown) - 12 if rise else 0)))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    kind, bars = kind_of(c), int(round(total / 4.0))
    sung = _melody_notes(bodies.get("melody") or "") or []
    drop = role in ("chorus", "loop")
    down = {"light": 5, "normal": 2}.get(level, 0) + (-6 if drop and kind == "techno" else 0 if drop else 9 if kind == "techno" else 5)
    crng, out = random.Random(f"{c['seeds']['comp']}/elettronica"), {}
    stop = total - 4.0 if ring else total

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6] + [(stop, 4.0, final(_span_at(chords, stop)), 88)]
        if role == "bridge":                                # l'ultimo quarto tace tutto
            events = [(t, min(d, total - 1.0 - t), n, v) for t, d, n, v in events if t < total - 1.0 - 1e-6]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, 16) if events else ""

    if free("bass"):
        out["bass"] = line("bass", bass_line(chords, total, role, kind, c["seeds"]["bass"], turn, 108 - down), lambda span: [_at(span.root_pc, 28)])
    if free("comp"):
        stabs = crng.choice(STABS[kind])
        chord = lambda span: _voicing(span, 54)
        if drop or role == "end":
            events = _loop(chords, total, stabs, chord, 96 - down)
        elif role == "intro":
            events = []
        else:                                               # gli accordi lunghi; nella salita crescono
            events = [(4.0 * b, 4.0, chord(_span_at(chords, 4.0 * b)), 84 - down + (6 * b if role == "bridge" else 0)) for b in range(bars)]
        out["comp"] = line("comp", _clear(events, sung), chord)
    if free("comp2"):
        figure = random.Random(f"{c['seeds']['comp2']}/elettronica").choice(ARPS)
        plays = not (role == "verse" and turn == 0 and kind == "house")
        events = arpeggio(chords, total, figure, 86 - down, 60, role == "bridge", 1 if drop or role == "bridge" or kind == "trance" else 2) if plays else []
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _voicing(span, 60)) if events else ""
    for part, low in (("horn", 50), ("pad", 48)):          # gli strati in piu' dell'atmosfera: accordi tenuti nel drop e nella pausa
        if free(part):
            events = [(4.0 * b, 4.0, _voicing(_span_at(chords, 4.0 * b), low), 74 - down) for b in range(bars)] if drop or turn or role == "end" else []
            out[part] = line(part, _clear(events, sung), lambda span, low=low: _voicing(span, low)) if events else ""
    if free("drums"):
        out["drums"] = _write_cells(drums(bars, role, kind, c["seeds"]["drums"], down // 2, crash, turn + c.get("_lap", 0), last_chorus or drop and turn > 0, ring), bars)
    return out
