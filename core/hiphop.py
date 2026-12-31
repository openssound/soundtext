"""L'hip hop dei brani rapidi: il campione di due battute che gira sempre uguale, il basso profondo sulla cassa, il rullante in
ritardo, le strofe quasi vuote (lo spazio e' di chi rappa), il gancio corto nel ritornello e i vuoti, dove la batteria sparisce.

Prima c'erano la chitarra distorta e i fiati a colpi, il basso ripeteva la fondamentale a ogni battuta, un synth cantava anche
nella strofa e la batteria riempiva con i tom del rock.
"""

import random
from typing import Dict, Optional

from .newwave import _at, _degree, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven, _voicing

CELL = 8.0
SNARES = (4, 12)

# il gancio: (il gancio, come risponde la quarta volta), in quarti su due battute: poche note, poi silenzio
HOOKS = (
    (((0.0, 0.5, 4), (0.5, 0.5, 4), (1.5, 1.0, 2), (3.0, 0.5, 3), (3.5, 1.5, 4)), ((0.0, 0.5, 4), (0.5, 0.5, 4), (1.5, 1.0, 2), (3.0, 0.5, 1), (3.5, 2.0, 0))),
    (((0.0, 1.0, 7), (1.5, 0.5, 6), (2.0, 0.5, 4), (3.0, 1.0, 6), (4.0, 1.5, 4)), ((0.0, 1.0, 7), (1.5, 0.5, 6), (2.0, 0.5, 4), (3.0, 1.0, 3), (4.0, 2.0, 2))),
    (((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 4), (2.0, 1.5, 4), (4.0, 0.5, 3), (4.5, 1.5, 2)), ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 4), (2.0, 1.0, 6), (4.0, 2.0, 4))),
    (((0.0, 0.5, 7), (1.0, 0.5, 7), (2.0, 0.5, 7), (2.5, 0.5, 6), (3.0, 1.5, 4)), ((0.0, 0.5, 7), (1.0, 0.5, 7), (2.0, 0.5, 8), (2.5, 0.5, 7), (3.0, 2.0, 7))),
    # ganci che si muovono di piu' (gli altri stanno su tre note): l'arco, la discesa, la salita in due riprese, il giro in levare
    (((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 1.0, 6), (2.5, 0.5, 7), (3.0, 0.5, 6), (3.5, 1.5, 5), (5.5, 0.5, 4), (6.0, 1.0, 2)), ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 1.0, 6), (2.5, 0.5, 7), (3.0, 0.5, 8), (3.5, 0.5, 7), (4.0, 2.5, 6))),
    (((0.0, 1.5, 9), (1.5, 0.5, 8), (2.0, 1.0, 7), (3.5, 0.5, 5), (4.0, 1.0, 4), (5.5, 0.5, 5), (6.0, 1.0, 7)), ((0.0, 1.5, 9), (1.5, 0.5, 8), (2.0, 1.0, 7), (3.5, 0.5, 6), (4.0, 1.0, 4), (5.0, 2.0, 2))),
    (((0.0, 0.5, 2), (0.5, 0.5, 3), (1.0, 1.0, 4), (2.5, 0.5, 7), (3.0, 0.5, 8), (3.5, 1.5, 9), (5.5, 0.5, 8), (6.0, 1.0, 7)), ((0.0, 0.5, 2), (0.5, 0.5, 3), (1.0, 1.0, 4), (2.5, 0.5, 7), (3.0, 0.5, 6), (3.5, 0.5, 5), (4.0, 2.5, 4))),
    (((0.0, 0.5, 6), (1.5, 0.5, 7), (2.5, 0.5, 8), (3.5, 1.0, 9), (5.0, 0.5, 8), (5.5, 0.5, 7), (6.0, 1.5, 6)), ((0.0, 0.5, 6), (1.5, 0.5, 7), (2.5, 0.5, 8), (3.5, 1.0, 7), (5.0, 0.5, 6), (5.5, 0.5, 5), (6.0, 1.5, 4))),
)
# la cassa, su due battute; il basso la segue
KICKS = ((0, 7, 10, 16, 23, 26), (0, 3, 10, 16, 18, 26), (0, 10, 11, 16, 22, 27), (0, 6, 9, 16, 26, 27), (0, 2, 10, 16, 19, 25))
# il campione: (sedicesimo, durata, che cosa) su due battute: "t" l'accordo, "b" la nota bassa, un numero: il grado del motivo in alto
LOOPS = {
    "piano": ((0, 4, "t"), (6, 2, 4), (8, 2, 5), (10, 4, 4), (16, 4, "t"), (22, 2, 2), (24, 2, 3), (26, 4, 2)),
    "taglio": ((0, 3, "t"), (3, 3, "t"), (8, 2, 7), (10, 2, 6), (12, 4, 4), (16, 3, "t"), (19, 3, "t"), (26, 2, 4), (28, 2, 2)),
    "carillon": ((0, 2, "b"), (2, 2, 4), (4, 2, 7), (6, 2, 4), (8, 4, 6), (16, 2, "b"), (18, 2, 4), (20, 2, 7), (22, 2, 4), (24, 4, 3)),
    "coda": ((0, 6, "t"), (7, 1, 2), (8, 2, 4), (10, 2, 6), (14, 2, 4), (16, 6, "t"), (24, 2, 3), (26, 4, 2)),
}


def hook_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)]: lo stesso gancio tre volte e la sua risposta."""
    theme = int(seed) // 8
    hook, answer = random.Random(f"{theme}/hiphop").choice(HOOKS)
    cells = max(1, int(round(total / CELL)))
    plan = [answer if k % 4 == 3 or k == cells - 1 and cells > 1 else hook for k in range(cells)]
    if role == "intro":                                      # l'introduzione lo fa sentire una volta, sul campione nudo; poi la strofa lascia lo spazio a chi rappa
        plan = [*[()] * (cells - 1), hook]
    return sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                total - 4.0 if role == "end" else total, lift, 0, role == "end")


# ------------------------------------------------------------ il beat

def kicks_of(c: dict) -> tuple:
    return random.Random(f"{c['seeds']['drums']}/hiphop").choice(KICKS)


def silences(role: str, bars: int, turn: int) -> list:
    """I vuoti della strofa: [(battuta, dal sedicesimo)]: la batteria tace li', e nell'ultimo tace anche il basso."""
    if role != "verse" or bars < 4:
        return []
    return [(bars - 1, 8)] if not turn else [(bars // 2 - 1, 12), (bars - 1, 4)]


def bass_line(chords, total: float, kicks, seed, velocity: int) -> list:
    """Una frase di due battute sui colpi di cassa, tenuta fino al colpo dopo; la seconda volta finisce in un altro modo."""
    rng = random.Random(f"{seed}/hiphop/basso")
    steps = [0 if slot % 16 == 0 else rng.choice((0, 0, 7, 12, "7")) for slot in kicks]
    tails = [rng.choice((7, "3", "7")), "a"]
    out = []
    for k, at0 in enumerate(range(0, int(round(4 * total)), 32)):
        for n, slot in enumerate(kicks):
            t = (at0 + slot) / 4.0
            if t >= total - 1e-6:
                break
            end = min(total, (at0 + (kicks[n + 1] if n + 1 < len(kicks) else 30)) / 4.0)
            step = tails[k % 2] if n == len(kicks) - 1 else steps[n]
            span, after = _span_at(chords, t), _span_at(chords, min(total - 0.01, (at0 + 32) / 4.0))
            if step == "a" and t + 1 < (at0 + 32) / 4.0 - 1.0:
                step = 0
            root = _at(span.root_pc, 28)
            if step == "a":
                goal = _at(after.root_pc, 28)
                note = root + 7 if goal == root else goal + 1 if goal % 12 not in (4, 5) else goal + 2
            else:
                seventh = 11 if (span.root_pc + 11) % 12 in _pcs(span) else 10
                note = root + ((span.third or 4) if step == "3" else seventh if step == "7" else step)
            out.append((t, max(0.25, min(end - t, 1.5) - (0.25 if end - t > 0.5 else 0.0)), [note], velocity - (0 if slot % 16 == 0 else 5)))
    return out


def sample(chords, total: float, figure, scale, tonic: int, velocity: int, low: int, thin: bool = False) -> list:
    """Il campione: gli accordi e il motivo in alto, uguali a ogni giro. 'thin': solo il motivo (il filtro chiuso)."""
    out, home = [], _at(tonic, low + 5)
    for at0 in range(0, int(round(4 * total)), 32):
        for slot, dur, what in figure:
            t = (at0 + slot) / 4.0
            if t >= total - 1e-6:
                break
            span = _span_at(chords, t)
            if isinstance(what, str):
                if thin:
                    continue
                notes = _voicing(span, low)
                notes = notes if what == "t" else notes[:1]
            else:
                notes = [_settle(home + _degree(scale, tonic, what), _pcs(span), scale, low, low + 22, slot % 4 == 0 or dur >= 4)]
            out.append((t, min(dur / 4.0, total - t), notes, velocity - (0 if isinstance(what, str) else 4)))
    return out


def strings(role: str, chords, total: float, scale, tonic: int, turn: int, velocity: int) -> list:
    """Gli archi: una nota sola tenuta in alto nella strofa (dalla seconda), l'accordo corto sul battere nel ritornello."""
    out, bars = [], int(round(total / 4.0))
    prev = _at(tonic, 67)
    for bar in range(bars):
        span = _span_at(chords, 4.0 * bar)
        if role in ("chorus", "end", "loop"):
            for slot, dur in ((0, 2), (3, 3)) if bar % 2 == 0 else ((0, 4),):
                t = 4.0 * bar + slot / 4.0
                out.append((t, dur / 4.0, _voicing(_span_at(chords, t), 60), velocity))
        elif role in ("verse", "bridge", "solo") and (turn or bar >= bars // 2):
            prev = _settle(prev, _pcs(span), scale, 64, 79, True)
            out.append((4.0 * bar, 4.0, [prev], velocity - 8))
    return out


def drums(bars: int, role: str, kicks, seed: int, down: int, crash: bool, turn: int = 0, gaps=(), first: int = 0, ring: bool = False) -> dict:
    """La batteria: charleston a crome, rullante sul due e sul quattro, colpi fantasma; niente tom, la spinta la danno i vuoti."""
    rng, song = random.Random(f"{seed}/{role}/{bars}/{turn}/hiphop"), random.Random(f"{seed}/hiphop/batteria")
    ghosts, loud, cells = song.choice(((7, 15), (9,), (7, 9), (15,))), role in ("chorus", "end", "loop", "fade"), {}
    quiet = {(bar, i) for bar, start in gaps for i in range(start, 16)}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (16, "[crash kick]", 100)
            break
        for i in range(16):
            names, velocity = [], 56
            if (bar, i) in quiet or bar < first and i % 2:
                continue
            if bar >= first and i + 16 * (bar % 2) in kicks:
                names.append("kick")
                velocity = 104 if i == 0 else 96
            if bar >= first and i in SNARES:
                names += ["snare", "clap"] if loud else ["snare"]
                velocity = 108
            elif bar >= first and i in ghosts and not names:
                names, velocity = ["snare"], 36
            if i == 0 and bar == 0 and crash:
                names.append("crash")
            elif i == 14 and loud and bar % 2:
                names.append("hihat_open")
            elif i % 2 == 0:
                names.append("hihat")
                velocity = max(velocity, 70 if i % 4 == 0 else 54)
            if names:
                cells[16 * bar + i] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]",
                                       max(20, min(120, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    scale, bars, kicks = _seven(scale_pcs, tonic), int(round(total / 4.0)), kicks_of(c)
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 5, "normal": 2}.get(level, 0) if role in ("chorus", "end", "loop", "fade") else 11
    gaps, out = silences(role, bars, turn), {}

    def line(events: list, low: Optional[int] = None) -> str:
        if ring:
            span = _span_at(chords, total - 4.0)
            final = [_at(span.root_pc, 28)] if low is None else _voicing(span, low)
            events = [(t, min(d, total - 4.0 - t), n, v) for t, d, n, v in events if t < total - 4.0 - 1e-6] + [(total - 4.0, 4.0, final, 86)]
        return _write(events, total, 16) if events else ""

    if free("bass"):                                       # nell'introduzione entra a meta'; nell'ultimo vuoto tace con la batteria
        events = bass_line(chords, total, kicks, c["seeds"]["bass"], 106 - down // 2)
        if role == "intro":
            events = [e for e in events if e[0] >= total / 2.0 - 1e-6]
        if gaps:
            hush = 4.0 * gaps[-1][0] + gaps[-1][1] / 4.0
            events = [(t, min(d, hush - t), n, v) for t, d, n, v in events if t < hush - 1e-6]
        out["bass"] = line(events)
    if free("comp"):
        figure = LOOPS[random.Random(f"{c['seeds']['comp']}/hiphop").choice(sorted(LOOPS))]
        events = sample(chords, total, figure, scale, tonic, 92 - down, 55)
        if role == "bridge":
            events = sample(chords, total, figure, scale, tonic, 92 - down, 55, thin=True)
        out["comp"] = line(_clear(events, sung), 55)
    if free("comp2"):
        events = strings(role, chords, total, scale, tonic, turn, 84 - down)
        out["comp2"] = line(_clear(events, sung), 60) if events else ""
    if free("drums"):
        first = bars // 2 if role == "intro" else 0
        out["drums"] = _write_cells(drums(bars, role, kicks, c["seeds"]["drums"], down // 2, crash, turn, gaps, first, ring), bars)
    return out
