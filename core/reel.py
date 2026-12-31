"""Il reel irlandese dei brani rapidi: un tema di crome che non si ferma, la chitarra, la fisarmonica e il tamburo a cornice.

Le proporzioni vengono da duecentosettanta reel tradizionali di una raccolta di inizio Novecento, liberi da ogni diritto: due parti di
otto battute, ognuna suonata due volte; quasi due note per quarto; meta' dei passi per gradi, tre su dieci per terza, una nota
ribattuta su dodici; la battuta comincia sulla fondamentale, la terza o la quinta; la terza e la quinta battuta riprendono spesso la
prima; la seconda parte sta tre o quattro gradini piu' in alto; tutte e due finiscono a casa. I temi li inventa il seme.

  - la forma e' quella di chi suona per il ballo: due volte la prima parte, due la seconda, poi un altro reel in un'altra tonalita';
  - alla ripresa entra chi raddoppia il tema, e il tamburo raddoppia.

I gradi si contano sulla scala (0 = la tonica, 7 = l'ottava).
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, guests, soften, until_change, writer
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
# i ritmi di una battuta, in crome, e quante volte su cento
RHYTHMS = (((1,) * 8, 58), ((2, 1, 1, 1, 1, 1, 1), 14), ((1, 1, 1, 1, 2, 1, 1), 12), ((1, 1, 1, 1, 1, 1, 2), 8), ((2, 1, 1, 2, 1, 1), 8))
MOVES = ((-1, 26), (1, 24), (-2, 15), (2, 14), (0, 8), (-3, 4), (3, 4), (-4, 2), (4, 3))
STRUMS = ((0, 1, 2, 3, 4, 5, 6, 7), (0, 2, 3, 4, 6, 7), (0, 2, 3, 5, 6, 7), (0, 1, 2, 4, 5, 6), (0, 2, 3, 4, 5, 6))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: le due parti del primo reel, quelle del secondo (i ruoli del ponte e dell'assolo), la coda."""
    a, b, c, d = (names["first"], "verse", 8), (names["second"], "chorus", 8), (names["other"], "bridge", 8), (names["other_second"], "solo", 8)
    one, two = [a, a, b, b], [c, c, d, d]
    body = [a, b] if target < 28 else one if target < 44 else [a, a, b, b, a, b] if target < 60 else []
    if not body:
        while 8 * len(body) + 4 < target - 16:
            body += two if (len(body) // 4) % 2 else one
    return [*body, (names["end"], "end", 4)]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: il secondo reel sta una quarta sopra (un tono sopra, se il brano e' in minore)."""
    return (2 if minor else 5, "") if sections[idx][1] in ("bridge", "solo") else (0, "")


def _pick(rng: random.Random, table):
    return rng.choices([x for x, _w in table], [w for _x, w in table])[0]


def _bar(rng: random.Random, start: int, low: int, high: int, land: Optional[int] = None) -> list:
    """Una battuta [(inizio, durata, grado)] che parte da 'start'; con 'land' l'ultima nota porta li'."""
    rhythm, out, t, at = _pick(rng, RHYTHMS), [], 0.0, start
    for k, size in enumerate(rhythm):
        if k:
            left = len(rhythm) - k
            for _try in range(8):
                step = _pick(rng, MOVES)
                if low <= at + step <= high and (land is None or abs(at + step - land) <= 2 * left):
                    break
            else:
                step = -1 if at > (land if land is not None else (low + high) / 2) else 1
            at += step
        out.append((t, size / 2.0, at))
        t += size / 2.0
    return out


def part(seed: str, high_part: bool) -> tuple:
    """Le otto battute di una parte, come quattro figure di due."""
    rng = random.Random(seed)
    low, high, home = (2, 11, rng.choice((7, 7, 9, 4))) if high_part else (-2, 7, rng.choice((0, 0, 2, 4)))
    first = _bar(rng, home, low, high)
    second = _bar(rng, rng.choice((4, 2, 1, 0) if not high_part else (8, 6, 4, 9)), low, high)
    third = first if rng.random() < 0.4 else _bar(rng, rng.choice((0, 2, 4) if not high_part else (7, 4, 9)), low, high)
    fourth = _bar(rng, rng.choice((1, 3, 4) if not high_part else (8, 5, 6)), low, high)
    fifth = first if rng.random() < 0.65 else _bar(rng, home, low, high)
    sixth = second if fifth is first and rng.random() < 0.55 else _bar(rng, rng.choice((4, 2, 5)), low, high)
    close = 7 if high_part and rng.random() < 0.6 else 0
    seventh = _bar(rng, close + rng.choice((4, 2, 3)), low, high, close + rng.choice((1, -1)))
    tail = rng.choice((((0, .5, 0), (.5, .5, 2), (1, .5, 1), (1.5, .5, -1), (2, 1, 0), (3, .5, 0)), ((0, .5, 1), (.5, .5, 0), (1, .5, -1), (1.5, .5, 1), (2, 2, 0)),
                       ((0, 1, 0), (1, .5, 2), (1.5, .5, 1), (2, 1, 0), (3, 1, 0))))
    bars = [first, second, third, fourth, fifth, sixth, seventh, [(t, d, g + close) for t, d, g in tail]]
    return tuple(tuple([*bars[k], *((4.0 + t, d, g) for t, d, g in bars[k + 1])]) for k in range(0, 8, 2))


def reel_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' la ripresa."""
    theme, _turn = divmod(int(seed), 8)
    cells = max(1, int(round(total / CELL)))
    upper = role in ("chorus", "solo", "loop")
    tune = part(f"{theme}/reel/{'altro' if role in ('bridge', 'solo') else 'primo'}/{upper}", upper)
    plan = [tune[2], tune[3]] if role == "end" else [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    if (tonic - 55) % 12 < 4:                                # sol, la: il registro del violino, non quello della viola
        lift += 12
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, 0, role == "end")
    return (soften(made, harmony), harmony, *rest)


# ------------------------------------------------------------ il gruppo

def _open(span, low: int = 50) -> List[int]:
    """L'accordo aperto della chitarra: fondamentale, quinta, ottava e, sopra, la terza."""
    pcs = _pcs(span)
    root = _at(span.root_pc, low - 7)
    fifth = root + 7 if (root + 7) % 12 in pcs else root + 12
    return sorted({root, fifth, root + 12, next((m for m in range(root + 13, root + 20) if m % 12 in pcs), root + 12)})


def bodhran(bars: int, seed: str, full: bool, velocity: int, ring: bool) -> dict:
    """Il tamburo a cornice: il colpo grave sull'uno e sul tre, il battente che corre a crome fra l'uno e l'altro."""
    rng, cells = random.Random(seed), {}
    ghosts = rng.choice(((3, 7), (3, 5, 7), (1, 3, 7)))
    for bar in range(bars - (1 if ring else 0)):
        for k in range(8):
            slot = 16 * bar + 2 * k
            if k in (0, 4):
                cells[slot] = (2, "floor", velocity)
            elif k in (2, 6):
                cells[slot] = (2, "tom_lowmid", velocity - 12)
            elif k in ghosts or full:
                cells[slot] = (2, "tom_lowmid" if k in ghosts else "rimshot", velocity - (24 if k in ghosts else 32))
        if full and bar % 8 == 7:
            for k in (12, 13, 14, 15):
                cells[16 * bar + k] = (1, "tom_lowmid" if k % 2 else "floor", velocity - 10)
    if ring:
        cells[16 * (bars - 1)] = (4, "floor", velocity + 6)
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Chi accompagna il tema. 'ring': il brano finisce qui, sull'accordo secco."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    sung, bars = _melody_notes(bodies.get("melody") or "") or [], int(round(total / 4.0))
    again = turn > 0 or role in ("chorus", "solo", "end", "loop")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if again else 5)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 1.0, 96),))
    out: Dict[str, str] = {}
    if free_part(c, "comp"):                                 # la chitarra a plettro: il basso sull'uno e sul tre, il levare piu' forte
        # due pennate sorelle che si alternano, altre alla parte dopo; in fondo alle otto battute la mano si ferma sull'accordo
        order, events = random.Random(f"{c['seeds']['comp']}/reel").sample(STRUMS, len(STRUMS)), []
        shift = turn + {"chorus": 1, "bridge": 2, "solo": 3}.get(role, 0)
        for bar in range(bars):
            for k in (0, 2, 3, 4) if bar % 8 == 7 else order[(shift + bar % 2) % len(order)] if bar % 4 != 3 else order[(shift + 2) % len(order)]:
                t = 4.0 * bar + k / 2.0
                grip = _open(_span_at(chords, t))
                events.append((t, 2.0 if bar % 8 == 7 and k == 4 else 0.5, grip if bar % 8 == 7 and k == 4 else grip[:2] if k in (0, 4) else grip[1:], (86 if k in (0, 4) else 82 if k in (2, 6) else 68) - down))
        out["comp"] = line("comp", _clear(events, sung), _open)
    if free_part(c, "comp2"):                                # la fisarmonica: accordi tenuti, e il levare quando il ballo si scalda
        events, t = [], 0.0
        while t < total - 1e-6 and (again or turn):
            stop = min(until_change(chords, t, total), t + 4.0)
            hand = [_at(pc, 60) for pc in _pcs(_span_at(chords, t))[:3]]
            if role in ("chorus", "solo") and turn:
                events += [(t + k + 0.5, 0.5, sorted(hand), 70 - down) for k in range(int(stop - t))]
            else:
                events.append((t, stop - t, sorted(hand), 62 - down))
            t = stop
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: sorted(_at(pc, 60) for pc in _pcs(span)[:3])) if events else ""
    if free_part(c, "bass"):
        events = []
        for t in range(0, int(round(total)), 2):
            span = _span_at(chords, float(t))
            fifth = (span.root_pc + 7) % 12
            half = t % 4 and fifth in _pcs(span) and not any((p - fifth) % 12 == 6 for a, b, p, _v in sung if a < t + 1.5 and a + b > t)
            events.append((float(t), 1.5, [_at(fifth if half else span.root_pc, 31)], 88 - down - (5 if t % 4 else 0)))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 31)]) if again or turn else ""
    if free_part(c, "horn"):                                 # chi raddoppia il tema, dalla ripresa in poi
        events = [(t, d, [p], v - 14 - down) for t, d, p, v in sung] if turn or role in ("solo", "end") else []
        out["horn"] = line("horn", events, lambda span: [_at(span.root_pc, 67)]) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(bodhran(bars, f"{c['seeds']['drums']}/reel", again, 92 - down, ring), bars) if again or turn else ""
    return guests(c, out, line, chords, sung, total, 60 - down)
