"""Il quartetto d'archi dei brani rapidi: due violini, viola e violoncello che conversano.

Le proporzioni vengono da quartetti di fine Settecento, liberi da ogni diritto, misurati battuta per battuta: suonano quasi sempre in
quattro; il primo violino conduce sette volte su dieci, poi il secondo, la viola e di rado il violoncello; le voci di mezzo si muovono
quanto la prima, spesso ribattendo; una battuta su quattro circa e' tutta insieme. I temi sono scritti qui.

  - la forma: il primo tema, il secondo in un'altra tonalita', la conversazione in minore, il ritorno, la coda;
  - ogni frase di quattro battute ha il suo modo di accompagnare: le crome ribattute, le sincopi, le note tenute, tutti insieme;
  - nella conversazione la testa del tema passa di voce in voce, e chi non parla tiene l'accordo.

I gradi si contano sulla scala (0 = la tonica, 7 = l'ottava); ogni figura dura due battute.
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, guests, kindred, led, until_change, writer
from .notturno import flowers
from .newwave import _at, _pcs, _scale_on
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0

# il primo tema: (domanda, risposta, domanda, chiusa)
FIRST = (
    (((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, .5, 6), (2.5, .5, 7), (3, 1, 9), (4, 1, 8), (5, 1, 7), (6, 1, 6)),
     ((0, 1, 8), (1, .5, 8), (1.5, .5, 7), (2, .5, 6), (2.5, .5, 5), (3, 1, 4), (4, 1.5, 6), (5.5, .5, 5), (6, 1, 4)),
     ((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, .5, 6), (2.5, .5, 7), (3, 1, 11), (4, 1, 10), (5, 1, 9), (6, .5, 8), (6.5, .5, 7)),
     ((0, .5, 8), (.5, .5, 9), (1, .5, 8), (1.5, .5, 7), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
    (((0, .5, 7), (.5, .5, 7), (1, .5, 7), (1.5, .5, 8), (2, 1.5, 9), (3.5, .5, 8), (4, .5, 7), (4.5, .5, 6), (5, .5, 7), (5.5, .5, 5), (6, 1, 4)),
     ((0, .5, 8), (.5, .5, 8), (1, .5, 8), (1.5, .5, 9), (2, 1.5, 10), (3.5, .5, 9), (4, .5, 8), (4.5, .5, 7), (5, .5, 8), (5.5, .5, 6), (6, 1, 4)),
     ((0, .5, 9), (.5, .5, 9), (1, .5, 9), (1.5, .5, 10), (2, 1.5, 11), (3.5, .5, 9), (4, 1, 7), (5, 1, 5), (6, 1, 8)),
     ((0, 1, 9), (1, .5, 8), (1.5, .5, 7), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
    (((0, 2, 7), (2, .5, 8), (2.5, .5, 7), (3, .5, 6), (3.5, .5, 7), (4, 1, 9), (5, 1, 9), (6, 1, 9)),
     ((0, 2, 8), (2, .5, 9), (2.5, .5, 8), (3, .5, 7), (3.5, .5, 8), (4, 1, 6), (5, 1, 6), (6, 1, 4)),
     ((0, 2, 9), (2, .5, 10), (2.5, .5, 9), (3, .5, 8), (3.5, .5, 9), (4, 1, 11), (5, .5, 10), (5.5, .5, 9), (6, .5, 8), (6.5, .5, 7)),
     ((0, 1, 5), (1, .5, 7), (1.5, .5, 9), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
    (((.5, .5, 4), (1, .5, 7), (1.5, .5, 9), (2, 1, 11), (3, 1, 9), (4, 1, 7), (5, .5, 8), (5.5, .5, 7), (6, 1, 6)),
     ((.5, .5, 4), (1, .5, 6), (1.5, .5, 8), (2, 1, 10), (3, 1, 8), (4, 1, 6), (5, .5, 7), (5.5, .5, 8), (6, 1, 9)),
     ((.5, .5, 7), (1, .5, 9), (1.5, .5, 11), (2, 1, 12), (3, 1, 11), (4, .5, 10), (4.5, .5, 9), (5, .5, 8), (5.5, .5, 7), (6, 1, 5)),
     ((.5, .5, 4), (1, .5, 7), (1.5, .5, 9), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
)
# il secondo tema: canta
SECOND = (
    (((0, 1.5, 9), (1.5, .5, 8), (2, 1, 7), (3, .5, 6), (3.5, .5, 7), (4, 2, 8), (6, 1, 4)), ((0, 1.5, 8), (1.5, .5, 7), (2, 1, 6), (3, .5, 5), (3.5, .5, 6), (4, 2, 7), (6, 1, 4)),
     ((0, 1.5, 9), (1.5, .5, 10), (2, 1, 11), (3, .5, 10), (3.5, .5, 9), (4, 1.5, 9), (5.5, .5, 8), (6, 1, 7)), ((0, 1, 8), (1, .5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 6), (4, 3, 7))),
    (((0, 1, 4), (1, .5, 7), (1.5, 1, 9), (2.5, .5, 8), (3, 1, 7), (4, 1, 8), (5, .5, 9), (5.5, 1.5, 8)), ((0, 1, 4), (1, .5, 6), (1.5, 1, 8), (2.5, .5, 7), (3, 1, 6), (4, 1, 7), (5, .5, 8), (5.5, 1.5, 7)),
     ((0, 1, 7), (1, .5, 9), (1.5, 1, 11), (2.5, .5, 10), (3, 1, 9), (4, 1, 8), (5, .5, 7), (5.5, 1.5, 5)), ((0, 1, 4), (1, .5, 7), (1.5, .5, 9), (2, 1, 8), (3, 1, 6), (4, 3, 7))),
    (((0, .5, 7), (.5, .5, 8), (1, 1, 9), (2, .5, 9), (2.5, .5, 8), (3, 1, 7), (4, .5, 6), (4.5, .5, 7), (5, 2, 8)), ((0, .5, 6), (.5, .5, 7), (1, 1, 8), (2, .5, 8), (2.5, .5, 7), (3, 1, 6), (4, .5, 5), (4.5, .5, 6), (5, 2, 7)),
     ((0, .5, 9), (.5, .5, 10), (1, 1, 11), (2, .5, 11), (2.5, .5, 10), (3, 1, 9), (4, .5, 8), (4.5, .5, 9), (5, 2, 7)), ((0, 1, 5), (1, .5, 8), (1.5, .5, 7), (2, 1, 8), (3, 1, 6), (4, 3, 7))),
)
CODA = (((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, .5, 7), (2, 1, 8), (3, 1, 6), (4, 1, 7), (5, 1, 4), (6, 1, 7)),
        ((0, 1, 9), (1, .5, 8), (1.5, .5, 7), (2, .5, 6), (2.5, .5, 7), (3, 1, 8), (4, 1, 7), (5, 1, 9), (6, 1, 7)))
# come accompagnano una frase di quattro battute (le crome contano di piu'), e chi parla nella conversazione, figura per figura
WAYS = ("crome", "cammino", "terze", "cammino", "sincope", "insieme", "terze")
TALK = (("melody", "comp", "comp2", "melody"), ("melody", "comp2", "comp", "melody"), ("melody", "bass", "comp", "melody"), ("melody", "comp", "bass", "melody"))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: i due temi, la conversazione (il ruolo del ponte), il ritorno, la coda."""
    a, b, g = (names["first"], "verse", 8), (names["second"], "chorus", 8), (names["talk"], "bridge", 8)
    body = {16: [a, b], 24: [a, b, a], 32: [a, b, g, a], 40: [a, b, g, a, b], 56: [a, a, b, g, a, a, b], 72: [a, a, b, b, g, g, a, b, b],
            104: [a, a, b, b, g, g, a, b, g, a, a, b, b]}
    return [*body[min(body, key=lambda n: abs(n + 4 - target))], (names["coda"], "end", 4)]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: (semitoni sopra quella del brano, il modo o "" se e' quello del brano). La coda resta nel modo da cui si
    viene: in maggiore dopo il secondo tema."""
    from .sinfonica import journey as symphonic
    return (0, "major" if ends_bright(sections, minor) else "") if sections[idx][1] == "end" else symphonic(sections, idx, minor)


def ends_bright(sections: list, minor: bool) -> bool:
    """La coda e' in maggiore?"""
    last = next((k for k, s in enumerate(sections) if s[1] == "end"), len(sections))
    return not minor or last > 0 and sections[last - 1][1] == "chorus"


def turn_figures(theme: int) -> bool:
    return random.Random(f"{theme}/quartetto/corsa").random() < 0.7


def running(figure) -> list:
    """La figura con le note di un battito o piu' sciolte in crome, un gradino sotto e poi su."""
    out = []
    for s, d, g in figure:
        parts = int(round(d / 0.5)) if abs(s * 2 - round(s * 2)) < 1e-6 and d >= 1.0 else 0
        out += [(s + j / 2.0, 0.5, g + (0, -1, 0, 1)[j % 4]) for j in range(parts)] if parts else [(s, d, g)]
    return out


def quartet_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                  comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' la ripresa."""
    theme, turn = divmod(int(seed), 8)
    cells = max(1, int(round(total / CELL)))
    first = kindred(random.Random(f"{theme}/quartetto/primo").choice(FIRST), f"{theme}/quartetto/primo")
    if role == "bridge":                                     # la testa del tema, un gradino diverso ogni volta: chi la dice lo decide 'band'
        head = tuple(n for n in first[0] if n[0] < 6)
        plan = [tuple((s, d, g + (0, 1, 2, 1)[k % 4]) for s, d, g in head) for k in range(cells - 1)] + [first[1]]
    elif role == "end" and cells < 4:
        plan = [random.Random(f"{theme}/quartetto/coda").choice(CODA)] * cells
    else:
        tune = kindred(random.Random(f"{theme}/quartetto/secondo").choice(SECOND), f"{theme}/quartetto/secondo") if role in ("chorus", "loop", "end") else first
        plan = [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    if role != "end" and turn_figures(theme):                # la terza figura diventa una corsa di crome
        plan = [tuple(running(f)) if (k % 4 == 2 or turn and k % 4 == 1) and k < cells - 1 else f for k, f in enumerate(plan)]
    scale = _seven(scale_pcs, tonic)
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, turn if role == "verse" else 0, role == "end")
    made = led(made, harmony, scale, pull=1.4, pure=0.5)
    return (flowers(made, harmony, scale, harmony.high, f"{theme}/quartetto/{role}/{turn}", 0.6 if turn else 0.4), harmony, *rest)


# ------------------------------------------------------------ le quattro voci

def seats(span, top: int, plain: bool = False) -> List[int]:
    """Le note del secondo violino e della viola: due note diverse dell'accordo sotto 'top', la terza sempre in una delle due.
    'plain': la chiusa, senza la settima."""
    pcs = _pcs(span)[:3] if plain or len(_pcs(span)) < 4 else [_pcs(span)[1], _pcs(span)[3], _pcs(span)[0]]
    second = min((m for m in range(55, 77) if m % 12 in pcs and m < top), key=lambda m: abs(m - 67), default=_at(pcs[0], 55))
    others = [pc for pc in pcs if pc != second % 12] or pcs
    if len(_pcs(span)) > 1 and second % 12 != _pcs(span)[1]:
        others = [_pcs(span)[1]]
    viola = min((m for m in range(48, 70) if m % 12 in others and m < second), key=lambda m: abs(m - 61), default=_at(others[0], 48))
    return [second, viola]


def path(span, start: int, goal: int, t: float, stop: float, step: float, scale, tune) -> list:
    """Una voce di mezzo che cammina: parte da 'start' e per gradi va e torna verso 'goal'; sul battito note dell'accordo."""
    out, at, n = [], start, int(round((stop - t) / step))
    inside, whole = set(_pcs(span)), set(_scale_on(_pcs(span), scale))
    way = 1 if goal >= start else -1
    for k in range(n):
        a = t + k * step
        if k:
            pool = inside if (step >= 1.0 and k % 2 == 0) or (step < 1.0 and k % 2 == 0) else whole
            near = [m for m in range(max(48, start - 6), start + 7) if m % 12 in pool and m != at
                    and not any(abs(p - m) in (1, 2, 11, 13) or p <= m for b, e, p, _v in tune if b < a + step - 1e-6 and a < b + e - 1e-6)]
            if near:
                at = min(near, key=lambda m: (abs(m - at - way), m))
                if abs(at - start) >= 4:
                    way = -1 if at > start else 1
        out.append((a, step, at))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le tre voci sotto il primo violino (e il tema, quando passa a un'altra). 'ring': il brano finisce qui."""
    from .bigband import _melody_notes, _write
    sung = _melody_notes(bodies.get("melody") or "") or []
    scale = _seven(scale_pcs, tonic)
    down = {"light": 6, "normal": 3}.get(level, 0)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((0.0, 1.0, 88), (1.0, 1.0, 84), (2.0, 2.0, 90)))
    rng = random.Random(f"{c['seeds']['comp']}/quartetto/{role}/{turn}")
    ways = [rng.choice(WAYS) for _k in range(int(total // 16) + 1)]
    if role == "end":
        ways = ["insieme"] * len(ways)
    voices = [p for p in ("comp", "comp2", "bass") if free_part(c, p)]
    even = all(abs(4 * t - round(4 * t)) < 1e-6 and abs(4 * d - round(4 * d)) < 1e-6 for t, d, _p, _v in sung)
    spoken: Dict[int, str] = {}                              # la figura di due battute -> chi la canta al posto del primo violino
    if sung and even and free_part(c, "melody"):
        if role == "bridge":
            order = random.Random(f"{c['seeds']['comp']}/quartetto/voci").choice(TALK)
            spoken = {k: order[k % 4] for k in range(int(total // CELL))}
        elif role == "chorus" and turn == 0 and not last_chorus and total >= 32:       # il secondo tema: comincia l'altro violino
            spoken = {0: "comp", 1: "comp"}
        spoken = {k: who for k, who in spoken.items() if who in voices}
    parts: Dict[str, list] = {p: [] for p in ("comp", "comp2", "bass")}
    lead: list = []
    lowered = {"comp": 0, "comp2": 12, "bass": 12}
    tune = []                                                # il tema dove suona davvero, per non urtarlo
    for t, d, p, v in sung:
        who = spoken.get(int(t // CELL))
        if who:
            tune.append((t, d, p - lowered[who], v))
            parts[who].append((t, d, [p - lowered[who]], 92 - down))
        else:
            tune.append((t, d, p, v))
            lead.append((t, d, [p], v))

    def silent(part: str, t: float) -> bool:
        return spoken.get(int(t // CELL)) == part
    top = lambda t: min([p for a, b, p, _v in tune if a < t + 1 and t < a + b] or [79])
    t = 0.0
    while t < total - 1e-6:
        span, stop = _span_at(chords, t), min(until_change(chords, t, total), (t // 4 + 1) * 4)
        way = "tenute" if int(t // CELL) in spoken and role == "bridge" else ways[int(t // 16)]
        second, viola = seats(span, max(60, top(t)))
        v = 74 - down - (0 if way != "tenute" else 6)
        root, third = _at(span.root_pc, 41), _at(span.root_pc + (span.third or 7), 45)
        together = sorted({a for a, _b, _p, _v in tune if t - 1e-6 <= a < stop - 1e-6 and abs(2 * a - round(2 * a)) < 1e-6} | {t})
        steps = int(round(2 * (stop - t)))
        if way == "insieme":
            inner = [(a, min(b, a + 2.0) - a) for a, b in zip(together, together[1:] + [stop])]
            cello = [(a, d) for a, d in inner if abs(a - round(a)) < 1e-6]
        elif way == "tenute":
            inner, cello = [(t, stop - t)], [(t, stop - t)]
        elif way in ("cammino", "terze"):
            inner, cello = [], [(t + k, 1.0) for k in range(int(stop - t))]
            goal = seats(_span_at(chords, min(stop, total - 0.5)), 79)
            if way == "terze":                               # il secondo violino segue il canto una terza o una sesta sotto, la viola cammina
                shadow = [(a, min(b, stop - a), next((p - s for s in (3, 4, 8, 9, 5) if (p - s) % 12 in (set(_pcs(span)) if b >= 1.0 or a % 1 < 1e-6 else set(scale)) and p - s >= 55), None), p) for a, b, p, _v in tune if t - 1e-6 <= a < stop - 1e-6 and b >= 0.5]
                parts["comp"] += [(a, d, [m], v - 2) for a, d, m, _p in shadow if m is not None and not silent("comp", a)]
            else:
                parts["comp"] += [(a, d, [m], v - (3 if a % 1 else 0)) for a, d, m in path(span, second, goal[0], t, stop, 0.5, scale, tune) if not silent("comp", a)]
            parts["comp2"] += [(a, d, [m], v - 3) for a, d, m in path(span, viola, goal[1], t, stop, 1.0 if way == "cammino" else 0.5, scale, tune) if not silent("comp2", a)]
        elif way == "sincope":
            inner = [(t, 0.5)] + [(t + 0.5 + k, min(1.0, stop - t - 0.5 - k)) for k in range(int(stop - t))]
            cello = [(t + k, 1.0) for k in range(0, int(stop - t), 1) if k % 4 != 3]
        else:
            inner = [(t + k / 2.0, 0.5) for k in range(steps)]
            cello = [(t + k, 1.0) for k in range(int(stop - t)) if k % 4 != 1]
        for k, (a, d) in enumerate(inner):
            weight = 0 if abs(a % 4) < 1e-6 else 5 if abs(a - round(a)) < 1e-6 else 9
            if not silent("comp", a):                        # nelle crome il secondo violino oscilla fra due note, la viola ribatte
                sway = [second, viola if second - viola <= 9 else second][k % 2] if way == "crome" else second
                parts["comp"].append((a, d, [sway], v - weight))
            if not silent("comp2", a) and not (way == "crome" and abs(a % 4) < 1e-6):
                parts["comp2"].append((a, d, [viola if way != "crome" or k % 4 < 2 else next((m for m in range(viola + 1, second) if m % 12 in _pcs(span)), viola)], v - weight))
        for k, (a, d) in enumerate(cello):
            if not silent("bass", a):
                fifth = (span.root_pc + 7) % 12
                low = root if k == 0 or way in ("insieme", "tenute") else third if k == 1 else _at(fifth, 41) if fifth in _pcs(span) else root
                if any((p - low) % 12 == 6 for b, e, p, _v in tune if b < a + d and a < b + e):
                    low = root
                parts["bass"].append((a, d, [low], v + 6 - (0 if k == 0 else 5)))
        if lead is not None and int(t // CELL) in spoken and free_part(c, "melody"):       # chi ha ceduto il tema tiene una nota sopra
            high = min((m for m in range(67, 85) if m % 12 in _pcs(span)[:3]), key=lambda m: abs(m - 76))
            if all(abs(high - p) not in (1, 6, 11, 13) for b, e, p, _v in tune if b < stop and t < b + e):
                lead.append((t, stop - t, [high], 64 - down))
        t = stop
    out: Dict[str, str] = {}
    ends = {"comp": lambda span: [seats(span, 79, True)[0]], "comp2": lambda span: [seats(span, 79, True)[1]], "bass": lambda span: [_at(span.root_pc, 36)]}      # la chiusa scende fino in fondo
    hush = max([a + d for a, d, _p, _v in sung] or [total])
    hush = hush if not ring and role in ("verse", "bridge") and hush <= total - 1.0 + 1e-6 else total       # il respiro di tutti prima della sezione nuova
    for part in voices:
        events = [(a, min(d, hush - a), n, v) for a, d, n, v in sorted(parts[part], key=lambda e: e[0]) if a < hush - 1e-6]
        own = [e for e in events if silent(part, e[0])]
        out[part] = line(part, sorted(own + _clear([e for e in events if not silent(part, e[0])], tune), key=lambda e: e[0]), ends[part])
    if spoken:
        out["melody"] = _write(sorted(lead, key=lambda e: e[0]), total, 16)
    return guests(c, out, line, chords, sung, total, 60 - down)
