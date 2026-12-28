"""L'orchestrale dei brani rapidi: un piccolo pezzo da concerto, con le famiglie dell'orchestra che si parlano.

- l'introduzione: il pedale dei violoncelli, gli archi che crescono e il richiamo dei corni;
- la strofa e' il primo tema, a un legno solo: in fondo alle frasi risponde un altro legno; la ripresa ha il controcanto dei corni;
- il ritornello e' il secondo tema, largo: gli archi lo raddoppiano in accordi, i corni e i timpani lo sostengono;
- lo sviluppo prende la testa del primo tema e la porta di accordo in accordo, dal solista agli archi, mentre i timpani rullano;
- la chiusa riprende il secondo tema e finisce su un accordo di tutti.

Tre famiglie secondo l'atmosfera: "lirico" (archi tenuti, arpa), "danza" (archi leggeri in levare), "epico" (l'ostinato degli archi).
Prima era una canzone suonata dagli archi: un accordo per battuta, la strofa quasi ferma, niente sviluppo ne' percussioni.
"""

import random
from typing import Dict, List, Optional, Tuple

from .balcanico import _grip
from .marcia import counter, flow, within
from .newwave import _at, _degree, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .insieme import kindred
from .scene import SCENES, backdrop, scene_of
from .soul import _clear, _seven

CELL = 8.0
KINDS = {"allegra": "danza", "festosa": "danza", "giocosa": "danza", "elegante": "danza",
         "epica": "epico", "energica": "epico", "avventurosa": "epico", "drammatica": "epico", "tesa": "epico", "grintosa": "epico", "oscura": "epico"}

# un tema: quattro figure di due battute, in quarti e gradi della scala
FIRST = {
    "lirico": (
        (((0, 1.5, 4), (1.5, .5, 5), (2, 2, 7), (4, 1.5, 6), (5.5, .5, 5), (6, 2, 4)), ((0, 1.5, 5), (1.5, .5, 4), (2, 2, 3), (4, 1, 2), (5, 1, 3), (6, 2, 1)),
         ((0, 1.5, 4), (1.5, .5, 5), (2, 2, 9), (4, 1.5, 8), (5.5, .5, 7), (6, 2, 5)), ((0, 1, 6), (1, 1, 5), (2, 1, 4), (3, 1, 1), (4, 3, 0))),
        (((0, 1, 0), (1, 2.5, 5), (3.5, .5, 4), (4, 1, 3), (5, 1, 2), (6, 2, 1)), ((0, 1, 1), (1, 2.5, 6), (3.5, .5, 5), (4, 1, 4), (5, 1, 3), (6, 2, 2)),
         ((0, 1, 2), (1, 2.5, 7), (3.5, .5, 6), (4, 1, 8), (5, 1, 7), (6, 2, 6)), ((0, 1, 5), (1, 1, 4), (2, 1, 3), (3, 1, 1), (4, 3, 0))),
        (((0, .5, 4), (.5, .5, 5), (1, .5, 4), (1.5, .5, 3), (2, 2, 2), (4, .5, 3), (4.5, .5, 4), (5, 1, 5), (6, 2, 4)),
         ((0, .5, 3), (.5, .5, 4), (1, .5, 3), (1.5, .5, 2), (2, 2, 1), (4, .5, 2), (4.5, .5, 3), (5, 1, 4), (6, 2, 2)),
         ((0, .5, 4), (.5, .5, 5), (1, .5, 6), (1.5, .5, 7), (2, 2, 8), (4, .5, 7), (4.5, .5, 6), (5, 1, 5), (6, 2, 7)),
         ((0, 1.5, 6), (1.5, .5, 5), (2, 1, 4), (3, 1, 3), (4, 1, 1), (5, 3, 0))),
    ),
    "danza": (
        (((0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, .5, 4), (2, 1, 7), (3, 1, 4), (4, .5, 3), (4.5, .5, 4), (5, .5, 5), (5.5, .5, 3), (6, 2, 4)),
         ((0, .5, 3), (.5, .5, 3), (1, .5, 4), (1.5, .5, 3), (2, 1, 6), (3, 1, 3), (4, .5, 2), (4.5, .5, 3), (5, .5, 4), (5.5, .5, 2), (6, 2, 1)),
         ((0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, .5, 4), (2, 1, 7), (3, 1, 9), (4, .5, 8), (4.5, .5, 7), (5, .5, 6), (5.5, .5, 5), (6, 2, 7)),
         ((0, .5, 8), (.5, .5, 7), (1, .5, 6), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 3), (3, 1, 2), (4, 1, 1), (5, 1, 4), (6, 1.5, 0))),
        (((0, 1, 7), (1, .25, 6), (1.25, .25, 7), (1.5, .5, 8), (2, 1, 7), (3, 1, 4), (4, 1, 5), (5, .5, 4), (5.5, .5, 3), (6, 1.5, 2)),
         ((0, 1, 6), (1, .25, 5), (1.25, .25, 6), (1.5, .5, 7), (2, 1, 6), (3, 1, 3), (4, 1, 4), (5, .5, 3), (5.5, .5, 2), (6, 1.5, 1)),
         ((0, 1, 7), (1, .25, 6), (1.25, .25, 7), (1.5, .5, 8), (2, 1, 9), (3, 1, 7), (4, 1, 8), (5, .5, 7), (5.5, .5, 6), (6, 1.5, 5)),
         ((0, .5, 4), (.5, .5, 5), (1, .5, 6), (1.5, .5, 7), (2, 1, 8), (3, 1, 6), (4, 2, 7), (6, 1.5, 7))),
    ),
    "epico": (
        (((0, 3, 0), (3, 1, 4), (4, 3, 3), (7, 1, 2)), ((0, 2, 2), (2, 1, 3), (3, 1, 4), (4, 3.5, 1)),
         ((0, 3, 0), (3, 1, 4), (4, 2, 7), (6, 1, 6), (7, 1, 5)), ((0, 2, 4), (2, 1, 3), (3, 1, 1), (4, 3.5, 0))),
        (((0, 1.5, 4), (1.5, .5, 4), (2, 1, 5), (3, 1, 4), (4, 2.5, 2), (6.5, .5, 2), (7, 1, 3)), ((0, 1.5, 4), (1.5, .5, 4), (2, 1, 3), (3, 1, 2), (4, 3.5, 1)),
         ((0, 1.5, 4), (1.5, .5, 4), (2, 1, 5), (3, 1, 7), (4, 2.5, 8), (6.5, .5, 7), (7, 1, 6)), ((0, 1.5, 7), (1.5, .5, 5), (2, 1, 4), (3, 1, 6), (4, 3.5, 7))),
        (((0, .75, 0), (.75, .25, 0), (1, 2, 2), (3, 1, 1), (4, 1, 0), (5, 2.5, 4)), ((0, .75, 3), (.75, .25, 3), (1, 2, 5), (3, 1, 4), (4, 1, 3), (5, 2.5, 2)),
         ((0, .75, 4), (.75, .25, 4), (1, 2, 7), (3, 1, 6), (4, 1, 5), (5, 2.5, 8)), ((0, .75, 7), (.75, .25, 6), (1, 2, 5), (3, 1, 4), (4, 1, 1), (5, 2.5, 0))),
    ),
}
SECOND = (
    (((0, 3, 7), (3, 1, 9), (4, 2, 8), (6, 2, 6)), ((0, 3, 5), (3, 1, 7), (4, 3.5, 6)), ((0, 3, 7), (3, 1, 9), (4, 2, 11), (6, 2, 9)),
     ((0, 2, 8), (2, 1, 7), (3, 1, 6), (4, 3.5, 7))),
    (((0, 1.5, 9), (1.5, .5, 8), (2, 2, 7), (4, 1.5, 8), (5.5, .5, 7), (6, 2, 6)), ((0, 1.5, 7), (1.5, .5, 6), (2, 2, 5), (4, 1, 4), (5, 1, 6), (6, 2, 8)),
     ((0, 1.5, 9), (1.5, .5, 10), (2, 2, 11), (4, 1.5, 10), (5.5, .5, 9), (6, 2, 8)), ((0, 1, 9), (1, 1, 8), (2, 1, 6), (3, 1, 8), (4, 3.5, 7))),
    (((0, 1, 4), (1, 1, 7), (2, 2, 9), (4, 1, 8), (5, .5, 7), (5.5, .5, 8), (6, 2, 7)), ((0, 1, 4), (1, 1, 6), (2, 2, 8), (4, 1, 7), (5, .5, 6), (5.5, .5, 5), (6, 2, 4)),
     ((0, 1, 5), (1, 1, 7), (2, 2, 10), (4, 1, 9), (5, 1, 8), (6, 2, 7)), ((0, 1, 8), (1, 1, 7), (2, 2, 6), (4, 3.5, 7))),
)
# il richiamo dei corni nell'introduzione, e la testa dell'accompagnamento epico
CALLS = (((0, 1.5, 0), (1.5, .5, 4), (2, 2, 4), (4, 1.5, 4), (5.5, .5, 5), (6, 2, 4)), ((0, 2, 4), (2, 1, 2), (3, 1, 4), (4, 4, 7)), ((0, .75, 0), (.75, .25, 0), (1, 1, 4), (2, 2, 7), (4, 1, 6), (5, 3, 4)))
OSTINATI = ((0, 0, 2, 0, 1, 0, 2, 1), (0, 1, 2, 1, 3, 1, 2, 1), (0, 0, 1, 0, 0, 2, 1, 0))


def kind_of(c: dict) -> str:
    return scene_of(c) or KINDS.get(c["mood"], "lirico")


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: i due temi, lo sviluppo (il ruolo del ponte), la ripresa."""
    first, second, growth = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["growth"], "bridge", 8)
    body = {24: [first, second], 40: [first, second, growth, second], 48: [first, second, growth, first, second],
            56: [first, first, second, growth, first, second], 80: [first, first, second, second, growth, growth, first, second, second],
            112: [first, first, second, second, growth, first, second, growth, growth, first, first, second, second]}
    return [(names["intro"], "intro", 4), *body[min(body, key=lambda n: abs(n - target))], (names["end"], "end", 4)]


def concert_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                  comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': il ruolo e la famiglia ("verse/epico"). 'seed': il seme del tema per otto, piu' la ripresa."""
    role, _sep, kind = role.partition("/")
    theme, turn = divmod(int(seed), 8)
    cells = max(1, int(round(total / CELL)))
    first = random.Random(f"{theme}/orchestrale/{kind}").choice(SCENES[kind][1] if kind in SCENES else FIRST[kind or "lirico"])
    if kind in SCENES:
        first = kindred(first, f"{theme}/{kind}")
    if role == "bridge":                                     # la testa del primo tema, ogni volta un grado piu' su; in mezzo tocca agli archi
        head = tuple(n for n in first[0] if n[0] < 4)
        plan = [tuple((s, min(d, 4 - s), g + k) for s, d, g in head) for k in range(cells - 1)] + [tuple((s, d, g) for s, d, g in ((0, 1, 4), (1, 1, 5), (2, 1, 6), (3, 1, 7), (4, 4, 8)))]
    else:
        tune = first if role == "verse" else random.Random(f"{theme}/orchestrale/secondo").choice(SECOND)
        plan = [tune[-1] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    made, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                       total - 4.0 if role == "end" else total, lift, turn if role == "verse" else 0, role == "end")
    return (flow(made, _seven(scale_pcs, tonic), min(range_high, comfort_high or range_high), True), *rest)


# ------------------------------------------------------------ l'orchestra

def timpani(chords, total: float, role: str, kind: str, tonic: int, velocity: int) -> list:
    """Due soli suoni, tonica e dominante, quando stanno nell'accordo; nello sviluppo rullano sulle ultime due battute, crescendo."""
    low, fifth = _at(tonic, 41), _at(tonic + 7, 41)
    out: List[Tuple[float, float, List[int], int]] = []
    bars = int(round(total / 4.0))

    def tuned(t):
        pcs = _pcs(_span_at(chords, t))
        return low if tonic % 12 in pcs else fifth if (tonic + 7) % 12 in pcs else None

    for bar in range(bars):
        t0 = 4.0 * bar
        if role == "bridge" and bar >= bars - 2 or role == "intro" and bar == bars - 1:
            note = tuned(t0) or fifth
            span = 8.0 if role == "bridge" else 4.0
            out += [(t0 + k / 4.0, 0.25, [note], int(velocity - 46 + 50 * (t0 + k / 4.0 - (total - span)) / span)) for k in range(16)]
            continue
        if role == "bridge" and bar % 2 or role == "verse" and (kind != "epico" or bar % 4) or role == "intro":
            continue
        beats = ((0.0, 1.0), (2.0, 1.0)) if kind != "epico" or role != "chorus" else ((0.0, 1.0), (1.5, 0.5), (2.0, 1.0), (3.5, 0.5))
        for n, (b, d) in enumerate(beats if role in ("chorus", "end", "loop") else beats[:1]):
            note = tuned(t0 + b)
            if note is not None:
                out.append((t0 + b, d, [note], velocity - (0 if b == 0 else 10)))
    return out


def tutti(chords, sung, total: float, scale, velocity: int, low: int) -> list:
    """Gli archi raddoppiano il tema all'ottava sotto, in accordi: ogni nota lunga porta con se' le voci sotto."""
    out = []
    for t, d, p, _v in sung:
        span = _span_at(chords, t)
        top = p - 12 if p - 12 >= low + 7 else p
        under = [m for m in range(top - 3, max(low, top - 15), -1) if m % 12 in _pcs(span)][:3] if d >= 1.0 else []
        out.append((t, d, sorted({top, *under}), velocity - (0 if t % 4 < 1e-6 else 4)))
    return out


def strings(role: str, kind: str, chords, sung, total: float, scale, tonic: int, seed, turn: int, velocity: int) -> list:
    """Gli archi: accordi tenuti che crescono, colpi leggeri in levare o l'ostinato; nel secondo tema il raddoppio."""
    bars = int(round(total / 4.0))
    if role in ("chorus", "end", "loop") and sung:
        return tutti(chords, sung, total, scale, velocity, 48)
    out: list = []
    if role == "bridge":                                     # risponde al solista: la testa del tema una terza sotto, poi il tremolo che sale
        for k in range(0, bars, 2):
            ask = [(t, d, p) for t, d, p, _v in sung if 4.0 * k <= t < 4.0 * k + 4.0]
            if k >= bars - 2:
                for n in range(16):
                    t = 4.0 * k + n / 2.0
                    out.append((t, 0.5, _grip(_span_at(chords, t), scale, 55 + (5 if n >= 8 else 0)), velocity - 14 + 2 * n))
                continue
            t0 = 4.0 * k
            out.append((t0, 4.0, _grip(_span_at(chords, t0), scale, 52), velocity - 12 + k))
            for t, d, p in ask:
                span = _span_at(chords, t + 4.0)
                note = _settle(p - 2, _pcs(span), scale, 55, 84, d >= 1)
                under = [m for m in range(note - 3, note - 13, -1) if m % 12 in _pcs(span)][:2]
                out.append((t + 4.0, d, sorted([note, *under]), velocity - 4 + k))
        return out
    if role == "intro":
        return [(4.0 * b, 4.0, _grip(_span_at(chords, 4.0 * b), scale, 55), velocity - 10 + 5 * b) for b in range(bars)]
    if kind == "epico":
        figure = random.Random(f"{seed}/orchestrale").choice(OSTINATI)
        for k in range(int(round(2 * total))):
            grip = _grip(_span_at(chords, k / 2.0), scale, 48)
            ladder = [*grip, grip[0] + 12]
            out.append((k / 2.0, 0.25, [ladder[figure[k % 8] % len(ladder)]], velocity - (0 if k % 4 == 0 else 8)))
        return out
    if kind == "danza":
        for bar in range(bars):
            for b in ((1.0, 3.0) if not turn else (0.5, 1.0, 2.5, 3.0)):
                out.append((4.0 * bar + b, 0.25 if turn else 0.5, _grip(_span_at(chords, 4.0 * bar + b), scale, 53), velocity - 4))
        return out
    for bar in range(bars):                                  # la voce di sopra si muove a meta' battuta, le altre tengono
        span = _span_at(chords, 4.0 * bar)
        grip = _grip(span, scale, 52)
        late = _grip(_span_at(chords, 4.0 * bar + 2.0), scale, 52)
        moved = [*late[:-1], _settle(late[-1] + 2, _pcs(span), scale, 52, 76, True)] if bar % 2 else late
        out += [(4.0 * bar, 2.0, grip, velocity - 6 + 2 * (bar % 4)), (4.0 * bar + 2.0, 2.0, sorted(set(moved)), velocity - 6 + 2 * (bar % 4))]
    return out


def harp(role: str, kind: str, chords, total: float, scale, velocity: int, again: bool = False) -> list:
    """L'arpa (o i pizzicati): l'arpeggio che sale e scende, la volata sotto il secondo tema, i tocchi nella danza."""
    out = []
    for bar in range(int(round(total / 4.0))):
        t0 = 4.0 * bar
        if kind == "danza" and role == "verse":
            out += [(t0 + b, 0.5, [_grip(_span_at(chords, t0 + b), scale, 60)[k]], velocity - 4) for b, k in ((0.5, 0), (1.5, 1), (2.5, 2), (3.5, 1))]
            continue
        quick = role in ("chorus", "end", "loop") and (again or bar % 2 == 0)
        for k in range(16 if quick else 8):
            t = t0 + k * (0.25 if quick else 0.5)
            grip = _grip(_span_at(chords, t), scale, 48)
            ladder = [p + 12 * o for o in range(3) for p in grip]
            n = k if k < (9 if quick else 6) else (16 - k if quick else 10 - k)
            out.append((t, 0.25 if quick else 0.5, [ladder[min(n, len(ladder) - 1)]], velocity - (0 if k == 0 else 7)))
    return out


def horns(role: str, chords, sung, total: float, scale, tonic: int, seed, velocity: int, again: bool) -> list:
    """I corni: il richiamo dell'introduzione, il controcanto della ripresa, gli accordi sotto il secondo tema, i colpi dello sviluppo."""
    if role == "intro":
        call, home = random.Random(f"{seed}/orchestrale").choice(CALLS), _at(tonic, 53)
        return [(8.0 * k + s, d, [_settle(home + _degree(scale, tonic, g), _pcs(_span_at(chords, 8.0 * k + s)), scale, 53, 74, d >= 1 or s % 4 == 0)], velocity + 4 * k)
                for k in range(int(round(total / CELL))) for s, d, g in call]
    if role == "verse":
        return counter(chords, sung, total, scale, 53, 68, velocity - 8, True) if again else []
    if role == "chorus" and again:                           # la ripresa del secondo tema: il controcanto al posto degli accordi
        return counter(chords, sung, total, scale, 55, 72, velocity + 2, True)
    if role == "bridge":
        return [(t0 + b, d, _grip(_span_at(chords, t0 + b), scale, 53), velocity - 12 + int(16 * t0 / total)) for t0 in range(4, int(total), 8) for b, d in ((2.0, 0.5), (2.5, 0.5), (3.0, 1.0))]
    return [(4.0 * b + s, d, _grip(_span_at(chords, 4.0 * b + s), scale, 53), velocity - 2 * (s > 0)) for b in range(int(round(total / 4.0))) for s, d in ((0.0, 2.0), (2.0, 2.0))]


def answers(chords, sung, total: float, scale, low: int, high: int, velocity: int) -> list:
    """L'altro legno: quando il tema tiene la nota in fondo alla figura, ripete piu' in basso le sue ultime note."""
    out = []
    for t, d, p, _v in sung:
        if d >= 1.5 and t % 8 >= 4 - 1e-6 and t + d >= (t // 8 + 1) * 8 - 1.0:
            start = (t // 8 + 1) * 8 - 1.5
            pool = [q for q in range(low, high + 1) if q % 12 in scale]
            goal = _settle(p - 5, _pcs(_span_at(chords, start + 1)), scale, low, high, True)
            i = min(range(len(pool)), key=lambda k: abs(pool[k] - goal))
            out += [(start + k / 2.0, 0.5, [pool[max(0, i + j)]], velocity) for k, j in enumerate((-2, -1, 0)) if start + k / 2.0 < total - 1e-6]
    return out


def cymbals(bars: int, role: str, kind: str, seed: int, down: int, ring: bool) -> dict:
    """Grancassa e piatti: il colpo che apre il secondo tema e quello finale; nell'epico anche il passo della grancassa."""
    cells: Dict[int, Tuple[int, str, int]] = {}
    if ring:
        return {16 * (bars - 1): (16, "[crash kick]", 108 - down)}
    for bar in range(bars):
        if role in ("chorus", "end", "loop") and bar % 4 == 0:
            cells[16 * bar] = (4, "[crash kick]", (100 if bar == 0 else 84) - down)
        elif role in ("chorus", "end") or kind == "epico" and role in ("bridge", "verse") and bar % 2 == 0:
            cells[16 * bar] = (4, "kick", (84 if role != "verse" else 66) - down)
        if kind == "epico" and role == "chorus":
            cells[16 * bar + 6], cells[16 * bar + 8] = (2, "kick", 70 - down), (4, "kick", 84 - down)
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    kind, scale, bars = kind_of(c), _seven(scale_pcs, tonic), int(round(total / 4.0))
    scene, kind = (kind, SCENES[kind][0]) if kind in SCENES else ("", kind)
    sung = _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "end", "loop")
    down = {"light": 6, "normal": 3}.get(level, 0) + (0 if loud else 2 if role == "bridge" else 10) - (4 if role == "verse" and turn else 0)
    stop, out = total - 4.0 if ring else total, {}

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6] + [(stop, 4.0, final(_span_at(chords, stop)), 98)]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, 16) if events else ""

    grip = lambda low: lambda span: _grip(span, scale, low)
    if free("bass"):                                         # i violoncelli: il pedale, il passo, l'ottava nel forte
        events = []
        for t in range(0, int(round(total)), 2):
            span = _span_at(chords, t)
            root, long = _at(span.root_pc, 36), kind != "danza" or loud
            fifth = _at((span.root_pc + 7) % 12 if (span.root_pc + 7) % 12 in _pcs(span) else span.root_pc, 36)
            if role == "intro" or kind == "lirico" and role == "verse" and not turn and _span_at(chords, t // 4 * 4).root_pc == _span_at(chords, t // 4 * 4 + 2).root_pc:
                if t % 4 == 0:
                    events.append((float(t), 4.0, [root], 92 - down))
            elif kind == "epico" and (loud or role == "bridge"):
                events += [(t + b, 0.5, [root + (12 if b == 1.5 and loud else 0)], 100 - down - (0 if b == 0 else 8)) for b in (0.0, 0.5, 1.0, 1.5)]
            else:
                events.append((float(t), 2.0 if long else 0.5, [root if t % 4 == 0 else fifth], 96 - down - (0 if t % 4 == 0 else 6)))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 36)])
    if free("comp"):
        out["comp"] = line("comp", _clear(backdrop(scene, chords, total, scale, 90 - down) if scene and role == "verse"
                                          else strings(role, kind, chords, sung, total, scale, tonic, c["seeds"]["comp"], turn, 92 - down), sung), grip(52))
    if free("comp2"):
        out["comp2"] = line("comp2", _clear(harp(role, kind, chords, total, scale, 86 - down // 2, role == "chorus" and turn > 0), sung), grip(60))
    if free("horn"):
        out["horn"] = line("horn", _clear(horns(role, chords, sung, total, scale, tonic, c["seeds"]["horn"], 88 - down // 2, turn > 0), sung), grip(53))
    if free("pad") and c["instruments"]["pad"] == "Timpani":
        events = timpani(chords, total, role, kind, tonic, 100 - down // 2)
        out["pad"] = line("pad", events, lambda span: [_at(tonic, 41) if tonic % 12 in _pcs(span) else _at(span.root_pc, 41)]) if events or ring else ""
    if "harm" in c["instruments"] and role == "verse" and sung:
        events = _clear(answers(chords, sung, total, scale, 57, 84, 78 - down // 2), sung)
        out["harm"] = line("harm", events, lambda span: [])
    if free("drums"):
        cells = cymbals(bars, role, kind, c["seeds"]["drums"], down // 2, ring)
        out["drums"] = _write_cells(cells, bars) if cells else ""
    return out
