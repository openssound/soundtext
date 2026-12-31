"""Il jazz modale dei brani rapidi: pochi accordi che stanno fermi a lungo, e una scala per volta al posto delle progressioni.

  - il tema e' rado: una figura di due battute, la sua risposta, una salita per quarte e una chiusa lunga. I modelli sono i canti
    tradizionali gia' modali (dorici, misolidi) e i canti a botta e risposta, che non hanno autore: qui se ne prende il modo di
    muoversi, non le note;
  - il ponte e' lo stesso tema in un'altra tonalita' (un semitono, un tono o una quarta sopra), poi si torna a casa;
  - il pianoforte suona accordi per quarte che scivolano di un grado della scala; il contrabbasso tiene un ostinato sotto il tema
    e cammina negli assoli;
  - l'assolo sviluppa un motivo: lo dice, lo ripete spostato, lo allarga e lo chiude; ogni assolo parte piu' in alto.

I gradi delle figure si contano sulla scala del modo (0 = la tonica, 7 = l'ottava).
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, kindred, led, writer
from .newwave import _at, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear

CELL = 8.0                    # beat: due battute

# i temi: (proposta, risposta, salita, chiusa)
THEMES = (
    (((0, 1.5, 4), (1.5, .5, 3), (2, 3, 4)), ((0, 1.5, 4), (1.5, .5, 3), (2, 1, 2), (3, 3, 0)),
     ((.5, .5, 2), (1, .5, 3), (1.5, 1.5, 6), (3, .5, 5), (3.5, 2.5, 4)), ((0, 1, 3), (1, .5, 2), (1.5, .5, 1), (2, 4, 0))),
    (((0, .5, 0), (.5, .5, 3), (1, 3, 6)), ((1.5, .5, 6), (2, .5, 5), (2.5, 3.5, 4)),
     ((0, .5, 1), (.5, .5, 4), (1, 2, 7), (3, .5, 6), (3.5, 2.5, 4)), ((.5, .5, 4), (1, .5, 3), (1.5, .5, 2), (2, 4, 0))),
    (((0, 2, 4), (2, 1, 6), (3, 3, 5)), ((0, 2, 4), (2, 1, 2), (3, 3, 3)),
     ((0, 2, 4), (2, 1, 6), (3, 1, 7), (4, 2.5, 8)), ((0, 1.5, 6), (1.5, .5, 5), (2, 1, 4), (3, 3, 2))),
    (((.5, .5, 0), (1, .5, 2), (1.5, .5, 3), (2, 1.5, 4), (3.5, .5, 3), (4, 1.5, 2)), ((.5, .5, 0), (1, .5, 2), (1.5, .5, 3), (2, 1.5, 4), (3.5, 2.5, 6)),
     ((.5, .5, 4), (1, .5, 5), (1.5, .5, 6), (2, 1.5, 7), (3.5, .5, 6), (4, 1.5, 4)), ((.5, .5, 3), (1, .5, 2), (1.5, .5, 1), (2, 3.5, 0))),
    (((0, 3, 7), (3, .5, 6), (3.5, .5, 4), (4, 2, 3)), ((0, 1, 4), (1, 1, 3), (2, 4, 2)),
     ((0, 3, 6), (3, .5, 4), (3.5, .5, 3), (4, 2, 4)), ((0, 1, 2), (1, 1, 1), (2, 4, 0))),
    (((1, .5, 2), (1.5, 1, 4), (2.5, .5, 2), (3, 3, 3)), ((1, .5, 2), (1.5, 1, 4), (2.5, .5, 6), (3, 3, 4)),
     ((1, .5, 6), (1.5, 1, 7), (2.5, .5, 6), (3, 1, 4), (4, 2, 5)), ((1, .5, 4), (1.5, 1, 3), (2.5, .5, 1), (3, 3, 0))),
)
# la coda: la testa del tema, sempre piu' rada, sulla tonica
TAGS = (((0, 1.5, 4), (1.5, .5, 3), (2, 4, 0)), ((0, .5, 0), (.5, .5, 3), (1, 5, 4)), ((0, 2, 2), (2, 1, 1), (3, 4, 0)))

# i ritmi dell'assolo, su due battute: (inizio, durata)
MOTIFS = (
    ((.5, .5), (1, .5), (1.5, 1), (3, .5), (3.5, 1.5)), ((0, 1), (1.5, .5), (2, .5), (2.5, 1.5)), ((1, .5), (1.5, .5), (2, .5), (2.5, .5), (3, 1.5)),
    ((0, .5), (.5, 1), (1.5, .5), (3, 1), (4, 1.5)), ((.5, 1), (2, .5), (2.5, 1), (4, .5), (4.5, 1.5)))
RUNS = (
    tuple((k / 2, .5) for k in range(9)) + ((4.5, 1.5),), ((0, .5), (.5, .5), (1, .5), (1.5, .5), (2, 1), (3, .5), (3.5, .5), (4, .5), (4.5, .5), (5, 1.5)),
    ((.5, .5), (1, .5), (1.5, .5), (2, .5), (2.5, .5), (3, .5), (3.5, .5), (4, 1), (5, .5), (5.5, 1.5)))
CLOSES = (((0, .5), (.5, .5), (1, .5), (1.5, .5), (2, 3)), ((0, 1), (1, .5), (1.5, 3)), ((.5, .5), (1, .5), (1.5, 1), (2.5, 3)))

# il contrabbasso: (inizio, durata, grado sopra la fondamentale dell'accordo), due battute
OSTINATI = (
    ((0, 1.5, 0), (1.5, .5, 4), (2, 2, 7), (4, 1.5, 0), (5.5, .5, 4), (6, 1, 6), (7, 1, 4)),
    ((0, 1, 0), (1, 1, 4), (2, 1, 6), (3, 1, 7), (4, 1, 6), (5, 1, 4), (6, 2, 0)),
    ((0, 1.5, 0), (1.5, 2, 0), (3.5, .5, 4), (4, 1.5, 0), (5.5, 1.5, 7), (7, 1, 4)),
    ((0, 2, 0), (2, 1.5, 4), (3.5, .5, 6), (4, 2, 7), (6, 1, 4), (7, 1, 1)),
)
# il pianoforte, su due battute: (inizio, durata, di quanti gradi si sposta il blocco di quarte)
VAMPS = (
    ((2, 1.5, 1), (3.5, .5, 0)), ((1.5, .5, 1), (2, 1.5, 0), (5.5, .5, 1), (6, 1.5, 0)), ((0, 1.5, 1), (1.5, 2.5, 0), (5.5, 1.5, 1)),
    ((0, 3, 1), (4, 3, 0)), ((2.5, .5, 0), (3, 1, 1), (6.5, .5, 1), (7, 1, 0)),
)


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: il tema, il ponte in un'altra tonalita', gli assoli, il ritorno e la coda."""
    v, b, s, c = (names["theme"], "verse", 8), (names["bridge"], "bridge", 8), (names["solo"], "solo", 8), (names["back"], "chorus", 8)
    body = {24: [v, c], 32: [v, s, c], 40: [v, s, b, c], 48: [v, v, s, b, c], 56: [v, v, s, s, b, c], 80: [v, v, b, v, s, s, s, b, c],
            112: [v, v, b, v, s, s, s, s, s, s, s, b, c]}
    form = body[min(body, key=lambda n: abs(n - target))]
    for k in range((target - 112) // 8):                     # i brani lunghi: altri assoli, e il tema che torna ogni tre
        form = [*form[:-2], v if k % 4 == 3 else s, *form[-2:]]
    return [(names["intro"], "intro", 4), *form, (names["end"], "end", 4)]


def away(seed: int) -> int:
    """Di quanti semitoni si sposta il ponte."""
    return random.Random(f"{seed}/modale/ponte").choice((1, 1, 2, 3, 5))


def _ladder(scale, low: int, high: int) -> List[int]:
    return [m for m in range(low, high + 1) if m % 12 in scale]


def improvise(harmony, scale, tonic: int, total: float, seed: str, turn: int) -> list:
    """L'assolo: il motivo, il motivo spostato, la corsa, la chiusa."""
    rng = random.Random(f"{seed}/assolo/{turn}")
    pool = _ladder(scale, harmony.low, harmony.high)
    near = lambda p: min(range(len(pool)), key=lambda k: abs(pool[k] - p))
    cells = max(1, int(round(total / CELL)))
    base = near(harmony.low + 6 + min(5, 2 * turn))
    notes, at = [], base
    rhythm, moves = MOTIFS[0], []
    for k in range(cells):
        place = k % 4 if k < cells - 1 else 3
        if place in (0, 1) and not (place == 1 and moves):
            rhythm = rng.choice(MOTIFS)
            way = rng.choice((1, 1, -1))
            moves = [0] + [way * rng.choice((1, 1, 1, 2, 3, -1)) for _ in rhythm[1:]]
        if place == 1:                                       # il motivo ripetuto, un poco piu' su
            start, steps = base + rng.choice((1, 2, 2)), moves
        elif place == 0:
            start, steps = base, moves
        else:
            rhythm = rng.choice(RUNS if place == 2 else CLOSES)
            start = min(len(pool) - 3, base + (3 if place == 2 else 5))
            way, steps = (1 if place == 2 else -1), [0]
            for n in range(1, len(rhythm)):                  # la corsa sale e scende per gradi, con qualche terza
                if place == 2 and rng.random() < 0.25:
                    way = -way
                steps.append(way * (2 if rng.random() < 0.2 else 1))
        at = max(0, min(len(pool) - 1, start))
        for n, ((s, d), step) in enumerate(zip(rhythm, steps)):
            t = k * CELL + s
            if t >= total - 1e-6:
                break
            at += step
            if at >= len(pool) or at < 0:
                at -= 2 * step
            at = max(0, min(len(pool) - 1, at))
            pitch, span = pool[at], harmony.chord_at(t)
            if d >= 1.0 or t % 4 < 1e-6:
                pitch = _settle(pitch, _pcs(span), scale, harmony.low, harmony.high, True)
                at = near(pitch)
            stop = min([x.start_beat for x in harmony.chords if x.start_beat > t + 1e-6 and pitch % 12 not in _pcs(x)] + [t + d, total])
            notes.append((t, stop - t, pitch, False))
        if place == 3:
            base = near(harmony.low + 6 + min(5, 2 * turn)) + min(3, k // 4)
            moves = []
    return notes


def modal_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la sezione e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    scale = sorted({pc % 12 for pc in scale_pcs})
    cells = max(1, int(round(total / CELL)))
    tune = kindred(random.Random(f"{theme}/modale").choice(THEMES), f"{theme}/modale")
    if role == "end" and cells < 4:
        tag = random.Random(f"{theme}/modale/coda").choice(TAGS)
        plan = [tag] * cells
    else:
        plan = [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, turn if role == "verse" else 0, role == "end")
    if role == "solo":
        made = improvise(harmony, scale, tonic, total, str(theme), turn)
    return (led(made, harmony, scale, True), harmony, *rest)


# ------------------------------------------------------------ il quartetto

def _above(span, scale, low: int, degree: int) -> int:
    """La nota 'degree' gradi sopra la fondamentale dell'accordo, che sta da 'low' in su."""
    root = _at(span.root_pc, low)
    steps = [root] + [m for m in range(root + 1, root + 25) if m % 12 in scale]
    return steps[min(degree, len(steps) - 1)]


def fourths(span, scale, shift: int, low: int) -> List[int]:
    """Il blocco di quarte nella scala, 'shift' gradi sopra la fondamentale, con la terza in cima."""
    ladder = _ladder(scale, low, low + 30)
    root = _at(span.root_pc, low)
    at = min(range(len(ladder)), key=lambda k: abs(ladder[k] - root)) + shift
    at = at if at + 8 < len(ladder) else at - len(scale)
    return [ladder[max(0, at) + k] for k in (0, 3, 6)] + [ladder[max(0, at) + 8]]


def ostinato(chords, total: float, scale, figure, velocity: int) -> list:
    out = []
    for cell in range(int(round(total / CELL)) or 1):
        for s, d, g in figure:
            t = cell * CELL + s
            if t < total - 1e-6:
                note = _above(_span_at(chords, t), scale, 31, g)
                out.append((t, min(d, total - t), [note if note <= 52 else note - 12], velocity - (0 if s % 4 == 0 else 6)))
    return out


def stroll(chords, total: float, scale, seed: str, velocity: int) -> list:
    """Il contrabbasso cammina sulla scala: la fondamentale ogni due battute, in mezzo la linea sale e scende per gradi."""
    rng, pool = random.Random(f"{seed}/passeggio"), _ladder(scale, 28, 52)
    out, at, way = [], 0, 1
    for beat in range(int(round(total))):
        span = _span_at(chords, float(beat))
        fresh = beat == 0 or _span_at(chords, beat - 1.0) is not span
        if fresh or beat % 8 == 0:
            roots = [p for p in range(28, 53) if p % 12 == span.root_pc]
            note = min(roots, key=lambda p: (abs(p - (out[-1][2][0] if out else 38)), p))
            way = 1 if note < 41 else -1
        else:
            here = min(range(len(pool)), key=lambda k: abs(pool[k] - at))
            if beat % 8 == 4 and rng.random() < 0.6 or not 0 < here < len(pool) - 1:
                way = 1 if here < len(pool) // 2 else -1
            step = here + way * (2 if rng.random() < 0.25 else 1)
            note = pool[max(0, min(len(pool) - 1, step))]
            if beat % 4 == 2:
                note = _settle(note, _pcs(span), scale, 28, 52, True)
        out.append((float(beat), 1.0, [note], velocity - (0 if beat % 4 in (0, 2) else 4)))
        at = note
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo lasciato suonare."""
    from .bigband import _melody_notes
    scale = sorted({pc % 12 for pc in scale_pcs})
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 6, "normal": 2}.get(level, 0) + (5 if role in ("intro", "end") else 0)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 82),))
    pick = lambda part, pool, extra="": pool[random.Random(f"{c['seeds'][part]}/modale{extra}").randrange(len(pool))]
    out: Dict[str, str] = {}
    if free_part(c, "bass"):
        if role in ("solo", "bridge") or role == "chorus" and c["bpm"] >= 120:
            events = stroll(chords, total, scale, f"{c['seeds']['bass']}/{role}/{turn}", 96 - down)
        else:
            events = ostinato(chords, total, scale, pick("bass", OSTINATI), 96 - down)
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 28)])
    for part, low in (("comp", 50), ("comp2", 55)):
        if not free_part(c, part):
            continue
        vamp = pick(part, VAMPS, "" if role != "solo" else f"/{turn}")
        first = 1 if role == "intro" else 0                   # nell'introduzione il contrabbasso comincia da solo
        events = [(cell * CELL + s, min(d, total - cell * CELL - s), fourths(_span_at(chords, cell * CELL + s), scale, k, low),
                   84 - down - (0 if s % 2 == 0 else 5)) for cell in range(first, int(round(total / CELL)) or 1) for s, d, k in vamp if cell * CELL + s < total - 1e-6]
        out[part] = line(part, _clear(events, sung), lambda span, low=low: fourths(span, scale, 0, low))
    return out
