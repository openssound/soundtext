"""La marcia dei brani rapidi: la banda che sfila, con le sue parti.

- la fanfara, la prima parte (la strofa) puntata e squillante, la seconda (il ritornello) piu' larga, poi il Trio una quarta sopra:
  la prima volta piano e cantabile, la seconda con tutta la banda e l'ottavino che ricama sopra;
- la tuba batte il passo (fondamentale e quinta), gli ottoni rispondono in levare («um-pa»), i corni cantano il controcanto quando
  il tema tiene la nota; prima del gran finale lo scontro fra i bassi e gli squilli;
- il tamburo ha la sua figura, con le rullate corte, e rulla in fondo alle frasi; la chiusa sono i tre colpi.

Prima la strofa girava su due note, gli accordi erano quelli di una canzone e il Trio non c'era.
"""

import random
from typing import Dict, Optional, Tuple

from .balcanico import _grip
from .newwave import _at, _degree, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
HITS = ((0.0, 0.25), (0.5, 0.25), (1.0, 0.75))            # i tre colpi dell'ultima battuta

# un tema: quattro figure di due battute (proposta, risposta, proposta, chiusa), in quarti e gradi della scala
FIRST = (
    (((0, .75, 4), (.75, .25, 4), (1, 1, 7), (2, .75, 7), (2.75, .25, 6), (3, 1, 7), (4, 1, 9), (5, 1, 7), (6, 2, 4)),
     ((0, .75, 5), (.75, .25, 5), (1, 1, 6), (2, .75, 8), (2.75, .25, 7), (3, 1, 6), (4, 1, 7), (5, 1, 8), (6, 2, 6)),
     ((0, .75, 4), (.75, .25, 4), (1, 1, 7), (2, .75, 7), (2.75, .25, 6), (3, 1, 7), (4, 1, 9), (5, 1, 8), (6, 2, 7)),
     ((0, .75, 5), (.75, .25, 6), (1, 1, 7), (2, 1, 9), (3, 1, 8), (4, .75, 7), (4.75, .25, 6), (5, 1, 8), (6, 2, 7))),
    (((0, 1, 0), (1, .5, 2), (1.5, .5, 4), (2, 1.5, 7), (3.5, .5, 6), (4, .5, 5), (4.5, .5, 6), (5, .5, 5), (5.5, .5, 4), (6, 2, 2)),
     ((0, 1, 1), (1, .5, 3), (1.5, .5, 5), (2, 1.5, 8), (3.5, .5, 7), (4, .5, 6), (4.5, .5, 7), (5, .5, 6), (5.5, .5, 5), (6, 2, 4)),
     ((0, 1, 0), (1, .5, 2), (1.5, .5, 4), (2, 1.5, 7), (3.5, .5, 8), (4, .5, 9), (4.5, .5, 8), (5, .5, 7), (5.5, .5, 5), (6, 2, 4)),
     ((0, .5, 7), (.5, .5, 6), (1, .5, 5), (1.5, .5, 4), (2, 1, 3), (3, 1, 5), (4, .5, 4), (4.5, .5, 3), (5, 1, 1), (6, 2, 0))),
    (((0, .5, 7), (.5, .25, 7), (.75, .25, 7), (1, 1, 7), (2, .5, 6), (2.5, .5, 7), (3, 1, 8), (4, 1.5, 7), (5.5, .5, 5), (6, 2, 4)),
     ((0, .5, 5), (.5, .25, 5), (.75, .25, 5), (1, 1, 5), (2, .5, 4), (2.5, .5, 5), (3, 1, 6), (4, 1.5, 5), (5.5, .5, 3), (6, 2, 2)),
     ((0, .5, 7), (.5, .25, 7), (.75, .25, 7), (1, 1, 7), (2, .5, 6), (2.5, .5, 7), (3, 1, 8), (4, 1.5, 9), (5.5, .5, 8), (6, 2, 7)),
     ((0, .5, 8), (.5, .25, 8), (.75, .25, 8), (1, 1, 9), (2, 1, 8), (3, 1, 6), (4, 1, 7), (5, .5, 4), (5.5, .5, 6), (6, 2, 7))),
    (((0, 1.5, 4), (1.5, .5, 5), (2, 1, 4), (3, 1, 2), (4, 1.5, 7), (5.5, .5, 6), (6, 2, 5)),
     ((0, 1.5, 5), (1.5, .5, 6), (2, 1, 5), (3, 1, 3), (4, 1.5, 8), (5.5, .5, 7), (6, 2, 6)),
     ((0, 1.5, 4), (1.5, .5, 5), (2, 1, 4), (3, 1, 2), (4, .75, 7), (4.75, .25, 8), (5, 1, 9), (6, 2, 7)),
     ((0, 1.5, 7), (1.5, .5, 8), (2, 1, 9), (3, 1, 7), (4, 1, 8), (5, 1, 6), (6, 2, 7))),
)
SECOND = (
    (((0, 1, 7), (1, .5, 8), (1.5, .5, 7), (2, 1, 9), (3, 1, 7), (4, 1, 11), (5, .75, 9), (5.75, .25, 8), (6, 2, 7)),
     ((0, 1, 8), (1, .5, 9), (1.5, .5, 8), (2, 1, 6), (3, 1, 8), (4, 1, 7), (5, .5, 6), (5.5, .5, 5), (6, 2, 4)),
     ((0, 1, 7), (1, .5, 8), (1.5, .5, 7), (2, 1, 9), (3, 1, 7), (4, 1, 11), (5, .75, 10), (5.75, .25, 9), (6, 2, 8)),
     ((0, 1, 9), (1, .5, 10), (1.5, .5, 9), (2, 1, 8), (3, 1, 6), (4, .75, 8), (4.75, .25, 9), (5, 1, 8), (6, 2, 7))),
    (((0, 2, 9), (2, .75, 8), (2.75, .25, 7), (3, 1, 8), (4, 2, 7), (6, .5, 4), (6.5, .5, 5), (7, 1, 6)),
     ((0, 2, 8), (2, .75, 7), (2.75, .25, 6), (3, 1, 7), (4, 2, 6), (6, .5, 4), (6.5, .5, 6), (7, 1, 8)),
     ((0, 2, 9), (2, .75, 8), (2.75, .25, 7), (3, 1, 9), (4, 2, 11), (6, .5, 10), (6.5, .5, 9), (7, 1, 8)),
     ((0, 1, 9), (1, 1, 10), (2, .75, 9), (2.75, .25, 8), (3, 1, 7), (4, 1, 6), (5, 1, 8), (6, 2, 7))),
    (((0, .5, 4), (.5, .5, 4), (1, .5, 4), (1.5, .5, 7), (2, 1.5, 9), (3.5, .5, 8), (4, .5, 7), (4.5, .5, 8), (5, .5, 9), (5.5, .5, 7), (6, 2, 8)),
     ((0, .5, 4), (.5, .5, 4), (1, .5, 4), (1.5, .5, 6), (2, 1.5, 8), (3.5, .5, 7), (4, .5, 6), (4.5, .5, 7), (5, .5, 8), (5.5, .5, 6), (6, 2, 7)),
     ((0, .5, 4), (.5, .5, 4), (1, .5, 4), (1.5, .5, 7), (2, 1.5, 11), (3.5, .5, 10), (4, .5, 9), (4.5, .5, 8), (5, .5, 7), (5.5, .5, 9), (6, 2, 8)),
     ((0, .5, 6), (.5, .5, 7), (1, .5, 8), (1.5, .5, 9), (2, 1.5, 10), (3.5, .5, 9), (4, 1, 8), (5, 1, 6), (6, 2, 7))),
)
TRIO = (
    (((0, 2, 4), (2, 1, 5), (3, 1, 4), (4, 2, 2), (6, 1, 3), (7, 1, 4)), ((0, 2, 5), (2, 1, 6), (3, 1, 5), (4, 3, 3), (7, 1, 3)),
     ((0, 2, 4), (2, 1, 5), (3, 1, 7), (4, 2, 9), (6, 1, 8), (7, 1, 7)), ((0, 2, 6), (2, 1, 5), (3, 1, 6), (4, 3, 7))),
    (((0, 3, 2), (3, 1, 3), (4, 3, 4), (7, 1, 2)), ((0, 3, 5), (3, 1, 4), (4, 3, 3), (7, 1, 1)),
     ((0, 3, 4), (3, 1, 5), (4, 2, 7), (6, 2, 9)), ((0, 2, 8), (2, 1, 6), (3, 1, 5), (4, 3, 7))),
    (((0, 1, 4), (1, 1, 3), (2, 2, 4), (4, 1, 7), (5, 1, 5), (6, 2, 4)), ((0, 1, 3), (1, 1, 2), (2, 2, 3), (4, 1, 6), (5, 1, 4), (6, 2, 3)),
     ((0, 1, 4), (1, 1, 3), (2, 2, 4), (4, 1, 9), (5, 1, 8), (6, 2, 7)), ((0, 1, 8), (1, 1, 7), (2, 1, 6), (3, 1, 5), (4, 3, 7))),
)
FANFARE = (
    (((0, .5, 4), (.5, .25, 4), (.75, .25, 4), (1, 1, 7), (2, .5, 4), (2.5, .25, 4), (2.75, .25, 4), (3, 1, 9), (4, 1, 7), (5, .5, 9), (5.5, .5, 7), (6, 2, 4)),
     ((0, 1, 8), (1, .5, 6), (1.5, .5, 8), (2, 1, 6), (3, 1, 5), (4, 3, 4))),
    (((0, .75, 0), (.75, .25, 2), (1, 1, 4), (2, .75, 2), (2.75, .25, 4), (3, 1, 7), (4, .75, 4), (4.75, .25, 7), (5, 1, 9), (6, 2, 7)),
     ((0, .75, 8), (.75, .25, 8), (1, 1, 8), (2, .75, 6), (2.75, .25, 6), (3, 1, 6), (4, 3, 4))),
)
CLASH = (((0, 4, 11), (4, 4, 10), (8, 4, 9), (12, 4, 7)), ((0, 2, 7), (2, 2, 7), (4, 4, 10), (8, 2, 9), (10, 2, 9), (12, 4, 8)))      # i bassi dello scontro, in sedicesimi
CALLS = (((0, 1, 4), (1, 1, 4), (2, 2, 4), (4, 1, 4), (5, 1, 4), (6, 2, 4), (8, 4, 7), (12, 4, 4)), ((0, 2, 4), (2, 1, 4), (3, 1, 4), (4, 4, 7), (8, 2, 4), (10, 2, 7), (12, 4, 9)))
# il tamburo: {sedicesimo: peso} su due battute; il colpo leggero prima di quello pesante e' la rullata corta
STREET = (
    ({0: 3, 3: 1, 4: 3, 6: 1, 7: 1, 8: 3, 10: 1, 12: 3, 14: 1, 15: 1}, {0: 3, 2: 1, 3: 1, 4: 3, 6: 2, 8: 3, 9: 1, 10: 2, 11: 1, 12: 3, 14: 2}),
    ({0: 3, 4: 3, 5: 1, 6: 2, 7: 1, 8: 3, 12: 3, 13: 1, 14: 2, 15: 1}, {0: 3, 2: 2, 4: 3, 6: 2, 8: 3, 9: 1, 10: 1, 11: 1, 12: 3}),
    ({0: 3, 2: 1, 3: 1, 4: 3, 7: 1, 8: 3, 10: 1, 11: 1, 12: 3, 15: 1}, {0: 3, 2: 1, 3: 1, 4: 3, 6: 1, 7: 1, 8: 3, 10: 3, 12: 3, 14: 1, 15: 1}),
)


def layout(target: int, names: dict, breaks: bool = True) -> list:
    """Le sezioni [(nome, ruolo, battute)]: le due parti, il Trio piano e il Trio di tutta la banda, con lo scontro in mezzo."""
    first, second = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8)
    trio, clash = (names["trio"], "bridge", 8), [(names["break"], "solo", 4)] if breaks else []
    body = {24: [first, second], 40: [first, second, trio, trio], 60: [first, second, first, second, trio, *clash, trio],
            80: [first, second, first, second, trio, trio, *clash, trio, *clash, trio],
            112: [first, first, second, second, first, first, second, second, trio, trio, *clash, trio, *clash, trio]}
    return [(names["intro"], "intro", 4), *body[min(body, key=lambda n: abs(n - target))], (names["end"], "end", 4)]


def within(events: list, name: str, sung) -> list:
    """Le note di una parte dentro l'estensione del suo strumento: quelle fuori si spostano d'ottava, o tacciono se li' urtano la voce.
    La tuba fa eccezione: suona il basso vero, sotto l'estensione del catalogo."""
    from .instruments import get_instrument
    if name == "Tuba":
        return events
    low, high, out = get_instrument(name).range_low, get_instrument(name).range_high, []
    for t, d, notes, velocity, *marks in events:
        voice = {p for a, b, p, _v in sung if a < t + d - 1e-6 and t < a + b - 1e-6}
        kept = {p if low <= p <= high else p + 12 * (-((p - low) // 12) if p < low else -((p - high + 11) // 12)) for p in notes}
        kept = sorted(p for p in kept if low <= p <= high and (p in notes or not any(abs(p - v) == 1 for v in voice)))
        if kept:
            out.append((t, d, kept, velocity, *marks))
    return out


def flow(notes: list, scale, top: int, turns: bool = False) -> list:
    """Il canto per gradi: una nota di passaggio in levare dove il tema salta di terza e, con 'turns', la nota vicina fra due note uguali."""
    out, turned = [], -8.0
    for k, (t, d, p, mark) in enumerate(notes):
        after = notes[k + 1] if k + 1 < len(notes) else None
        step = None
        if after and d >= 1.0 and abs(after[0] - t - d) < 1e-6 and (t + d) % 1 < 1e-6:
            between = [q for q in range(min(p, after[2]) + 1, max(p, after[2])) if q % 12 in scale]
            if len(between) == 1:
                step = between[0]
            elif turns and p == after[2] and t - turned >= 6:       # di rado, se no sembra un trillo
                turned, step = t, next(q for q in range(p + 1, p + 4) if q % 12 in scale)
                step = step if step <= top else next(q for q in range(p - 1, p - 4, -1) if q % 12 in scale)
        out += [(t, d, p, mark)] if step is None else [(t, d - 0.5, p, mark), (t + d - 0.5, 0.5, step, mark)]
    return out


def march_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la parte e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = {"verse": "prima", "intro": "fanfara", "solo": "scontro", "bridge": "trio", "end": "trio"}.get(role, "seconda")
    rng = random.Random(f"{theme}/marcia/{part}")
    cells = max(1, int(round(total / CELL)))
    if part == "scontro":                                  # gli squilli rispondono ai bassi: la seconda battuta di ogni due
        call = rng.choice(CALLS)
        plan = [tuple((4 + s / 4.0, d / 4.0, g) for s, d, g in call)] * cells
    else:
        tune = rng.choice({"prima": FIRST, "fanfara": FANFARE, "trio": TRIO}.get(part, SECOND))
        plan = [tune[-1] if k == cells - 1 else tune[k % len(tune)] for k in range(cells)]
    made, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                       total - 4.0 if role == "end" else total, lift, turn if part == "prima" else 0, role == "end")
    return (flow(made, _seven(scale_pcs, tonic), min(range_high, comfort_high or range_high), part == "trio") if part in ("prima", "seconda", "trio") else made, *rest)


# ------------------------------------------------------------ la banda

def tuba(chords, total: float, scale, velocity: int, walk: bool = True) -> list:
    """Il passo: fondamentale e quinta sui quarti; in fondo alla frase sale per gradi verso l'accordo che arriva."""
    out, bars = [], int(round(total / 4.0))
    for bar in range(bars):
        for beat in range(4):
            t = 4.0 * bar + beat
            span, after = _span_at(chords, t), _span_at(chords, min(total - 0.01, 4.0 * (bar + 1)))
            root = _at(span.root_pc, 34)
            fifth = _at((span.root_pc + 7) % 12 if (span.root_pc + 7) % 12 in _pcs(span) else span.root_pc, 34)
            note = root if beat % 2 == 0 else fifth
            if walk and bar % 4 == 3 and bar < bars - 1 and beat >= 2:      # due passi della scala prima dell'arrivo
                goal = _at(after.root_pc, 34)
                below = [p for p in range(goal - 6, goal) if p % 12 in scale and p >= 33]
                if len(below) >= 2:
                    note = below[-2 + beat - 2]
            out.append((t, 0.5, [note], velocity - (0 if beat == 0 else 5 if beat == 2 else 9)))
    return out


def afterbeats(chords, total: float, scale, velocity: int, low: int, long: bool = False) -> list:
    """Gli ottoni in levare, «pa» dopo ogni passo della tuba."""
    return [(k + 0.5, 0.5 if long else 0.25, _grip(_span_at(chords, k + 0.5), scale, low), velocity - (0 if k % 2 == 0 else 4)) for k in range(int(round(total)))]


def counter(chords, sung, total: float, scale, low: int, high: int, velocity: int, busy: bool) -> list:
    """Il controcanto dei corni: le note guida in bianche, e un passo di crome quando il tema tiene la nota."""
    out, prev = [], low + 9
    long = [(t, t + d) for t, d, _p, _v in sung if d >= 1.5]
    t = 0.0
    while t < total - 1e-6:
        span, held = _span_at(chords, t), any(a - 1e-6 <= t and b >= t + 1.5 - 1e-6 for a, b in long)
        roof = min([p for s, d, p, _v in sung if s < t + 2 and s + d > t] or [high + 3]) - 2
        prev = _settle(min(prev, max(low, min(high, roof))), _pcs(span), scale, low, max(low + 5, min(high, roof)), True)
        if busy and held:
            way = 1 if prev < low + 9 else -1
            pool = [p for p in range(low, high + 1) if p % 12 in scale]
            i = min(range(len(pool)), key=lambda k: abs(pool[k] - prev))
            for k in range(4):
                note = pool[max(0, min(len(pool) - 1, i + way * k))]
                out.append((t + k / 2.0, 0.5, [_settle(note, _pcs(_span_at(chords, t + k / 2.0)), scale, low, high, k % 2 == 0)], velocity - (0 if k == 0 else 4)))
            prev = out[-1][2][0]
        else:
            out.append((t, 2.0, [prev], velocity - 4))
        t += 2.0
    return out


def piccolo(chords, sung, total: float, scale, velocity: int, grand: bool) -> list:
    """L'ottavino: nel gran finale ricama a crome e sedicesimi sopra il tema; altrove solo una volata quando il tema tiene la nota."""
    out, pool = [], [p for p in range(74, 95) if p % 12 in scale]
    held = [(t, d) for t, d, _p, _v in sung if d >= 1.5]
    if not grand:
        for t, d in held:
            if t % 8 >= 6 - 1e-6 and t + 2 <= total + 1e-6:              # la coda di ogni figura di due battute
                top = _settle(86, _pcs(_span_at(chords, t + 1)), scale, 79, 92, True)
                i = min(range(len(pool)), key=lambda k: abs(pool[k] - top))
                run = [pool[max(0, i - 4 + k)] for k in range(4)]
                out += [(t + 0.5 + k / 4.0, 0.25, [p], velocity - 8 + 2 * k) for k, p in enumerate(run)] + [(t + 1.5, 0.5, [top], velocity)]
        return out
    at = len(pool) // 2
    for beat in range(int(round(total))):
        span, bar = _span_at(chords, beat), beat % 8
        want = pool[at] + (5 if bar in (1, 2, 5) else -4)
        top = _settle(want, _pcs(span), scale, 76, 93, True)
        i = min(range(len(pool)), key=lambda k: abs(pool[k] - top))
        if bar in (3, 7):                                               # il trillo scritto
            up = pool[min(len(pool) - 1, i + 1)]
            out += [(beat + k / 4.0, 0.25, [top if k % 2 == 0 else up], velocity - 4) for k in range(4)]
        else:
            step = 1 if bar % 2 == 0 else -1
            out += [(float(beat), 0.5, [top], velocity), (beat + 0.5, 0.5, [pool[max(0, min(len(pool) - 1, i + step))]], velocity - 6)]
        at = i
    return out


def drums(bars: int, role: str, seed: int, down: int, crash: bool, turn: int = 0, fill: bool = True, hits: bool = False) -> dict:
    """Il tamburo con la sua figura di due battute, la grancassa sul passo, i piatti nel forte; la rullata in fondo alla sezione."""
    rng = random.Random(f"{seed}/{role}/{bars}/{turn}/marcia")
    figure = random.Random(f"{seed}/marcia/tamburo").choice(STREET)
    soft, loud = role == "bridge" and not turn, role in ("chorus", "end", "loop") or role == "bridge" and turn
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        last = bar == bars - 1
        if last and hits:
            cells.update({16 * bar: (1, "[snare kick]", 100), 16 * bar + 2: (1, "[snare kick]", 106), 16 * bar + 4: (1, "[crash kick]", 120)})
            break
        roll = last and fill or role == "intro" and bar % 2 == 1
        for i in range(16):
            names, velocity = [], 0
            weight = figure[bar % 2].get(i, 0)
            if roll and i >= 8:
                weight, velocity = 1, 62 + 5 * (i - 8)
            if soft and weight == 1 and not roll:
                weight = 0
            if weight:
                names, velocity = ["snare"], velocity or (0, 52, 74, 94)[weight]
            if i % 8 == 0 or loud and i % 4 == 0:
                names.append("kick")
                velocity = max(velocity, 98 if i == 0 else 88)
            if i == 0 and (bar == 0 and crash or loud and bar % 2 == 0) or loud and turn and role == "bridge" and i == 8:
                names.append("crash")
            if names:
                cells[16 * bar + i] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]",
                                       max(24, min(122, velocity + rng.randint(-3, 3) - down - (18 if soft else 0))))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi tre colpi."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    scale, bars = _seven(scale_pcs, tonic), int(round(total / 4.0))
    sung = _melody_notes(bodies.get("melody") or "") or []
    soft, grand = role == "bridge" and not turn, role == "bridge" and turn or role == "end"
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if role in ("chorus", "end", "loop") or grand else 14 if soft else 7)
    stop = total - 4.0 if ring else total
    out: Dict[str, str] = {}

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6]
            events += [(stop + t, d, final(stop + t), 100 + 6 * i) for i, (t, d) in enumerate(HITS)]
        events = events if part == "melody" else within(events, c["instruments"][part], sung)
        return _write(events, total, 16) if events else ""

    chord = lambda low: lambda t: _grip(_span_at(chords, t), scale, low)
    home = _at(tonic, 34)
    if free("melody") and ring and sung:
        note = _settle(sung[-1][2], [tonic % 12] if tonic % 12 in _pcs(_span_at(chords, stop)) else _pcs(_span_at(chords, stop)), scale, 40, 110, True)
        out["melody"] = line("melody", [(t, d, [p], v) for t, d, p, v in sung], lambda t: [note])
    if role == "solo":                                       # lo scontro: i bassi scendono all'unisono, gli squilli rispondono
        figure = random.Random(f"{c['seeds']['bass']}/marcia").choice(CLASH)
        fall = lambda low, velocity: [(t0 + s / 4.0, d / 4.0, [_settle(_at(tonic, low) + _degree(scale, tonic, g - 7), _pcs(_span_at(chords, t0 + s / 4.0)), scale, low, low + 26, False)],
                                       velocity - (0 if s == 0 else 5)) for t0 in range(0, int(total), 8) for s, d, g in figure]
        punch = [(t0 + 4.0 + b, 0.25, None, 96) for t0 in range(0, int(total), 8) for b in (0.0, 2.0)]
        if free("bass"):
            out["bass"] = line("bass", fall(34, 108) + [(t, d, [_at(_span_at(chords, t).root_pc, 34)], v) for t, d, _n, v in punch], lambda t: [home])
        if free("horn"):
            out["horn"] = line("horn", fall(52, 96), chord(55))
        if free("comp"):
            out["comp"] = line("comp", _clear([(t, d, _grip(_span_at(chords, t), scale, 53), v - 6) for t, d, _n, v in punch], sung), chord(53))
        if free("comp2"):
            out["comp2"] = ""
    else:
        if free("bass"):
            out["bass"] = line("bass", tuba(chords, total, scale, 108 - down), lambda t: [home])
        if free("comp"):
            out["comp"] = line("comp", _clear(afterbeats(chords, total, scale, 92 - down, 53), sung), chord(53))
        if free("horn"):
            events = [] if role == "intro" and sung else counter(chords, sung, total, scale, 53, 70, 90 - down, role != "bridge" or bool(turn))
            if role == "intro" and sung:                     # la fanfara: i corni sotto gli squilli, sulle note dell'accordo
                events = [(t, d, [_settle(p - 7, _pcs(_span_at(chords, t)), scale, 53, 74, True)], 88) for t, d, p, _v in sung]
            out["horn"] = line("horn", _clear(events, sung), chord(55))
        if free("comp2"):
            events = piccolo(chords, sung, total, scale, 88 - down // 2, bool(grand) or role == "chorus" and bool(turn)) if role in ("verse", "chorus", "bridge", "end", "loop") and not soft else []
            out["comp2"] = line("comp2", _clear(events, sung), lambda t: [_settle(86, _pcs(_span_at(chords, t)), scale, 79, 92, True)]) if events else ""
    if free("drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, crash, turn, fill_last, ring), bars)
    return out
