"""Il quinto numero del codice (core.varianti): lo stesso brano con un altro tema.

Ogni genere scrive il suo tema con le figure del suo modulo; qui la linea finita si racconta in un altro modo, con una o due scelte di
profilo (l'attacco da un'altra nota, la testa rovesciata, girata o spostata, una nota piegata) e una o due di ritmo (puntare, dividere,
unire, fiorire). Le scelte sono le stesse in tutte le figure di due battute e in tutte le sezioni: il motivo che tornava torna ancora,
e la risposta resta la risposta di quella domanda. Le note forti restano dell'accordo, la chiusa del tema non si tocca.
"""

import copy
import random
from typing import List, Tuple

THEMES = 9                    # quante varianti del tema ha ogni genere con una melodia
# oltre i nove, i temi composti da capo (core.brasile, core.antichi)
MORE_THEMES = dict.fromkeys(("bossa", "samba", "polka", "valzer", "mazurka", "tarantella", "marcia", "minuetto", "balcanico78", "country",
                             "ragtime", "klezmer", "gospel", "flamenco", "rumba", "salsa", "bluesacustico"), 27)
SHAPES = ("attacco", "rovescio", "giro", "gradino", "piega", "arco")
RHYTHMS = ("puntato", "pari", "doppio", "fiorito", "unito", "stretto")

Note = Tuple[float, float, int, bool]


def _ops(rng: random.Random) -> dict:
    return {"shapes": rng.sample(SHAPES, rng.choice((1, 2, 2))), "rhythms": rng.sample(RHYTHMS, rng.choice((1, 1, 2))),
            "by": rng.choice((1, 2, 2, 3, -1, -2, -2, -3)), "lean": rng.choice((1, -1)), "spot": rng.choice((.2, .35, .5, .65)),
            "from": rng.choice((0, 1))}


def _reshape(steps: List[int], ops: dict) -> List[int]:
    """Il profilo di una figura, in gradi: cambia la prima parte, le ultime due note restano."""
    out, head = list(steps), max(1, min(len(steps) - 2, (len(steps) + 1) // 2 + 1))
    if len(steps) < 3:
        return out
    for how in ops["shapes"]:
        if how == "attacco":
            out[0] += ops["by"]
        elif how == "rovescio":
            out[:head] = [2 * out[0] - g for g in out[:head]]
        elif how == "giro":
            out[:head] = out[1:head] + out[:1] if ops["lean"] > 0 else out[head - 1:head] + out[:head - 1]
        elif how == "gradino":
            out[:head] = [g + max(-2, min(2, ops["by"])) for g in out[:head]]
        elif how == "piega":
            at = max(0, min(len(out) - 3, int(round(ops["spot"] * len(out)))))
            out[at] += ops["by"]
        elif how == "arco" and head > 2:
            out[1:head] = [g + ops["lean"] * (1 if k in (0, head - 2) else 2) for k, g in enumerate(out[1:head])]
    return out


def _retime(notes: list, how: str, lean: int, first: int, joined) -> list:
    """Un gesto di ritmo sul primo posto della figura dove ci sta: [[inizio, durata, grado, indice della nota di partenza]]."""
    for k in range(min(first, max(0, len(notes) - 2)), len(notes) - 1):
        (s, d, g, i), (s2, d2, g2, i2) = notes[k], notes[k + 1]
        near, last = abs(s + d - s2) < 1e-6 and joined(s, s2), k + 1 == len(notes) - 1
        on = abs(s % 1) < 1e-6
        whole, half = abs(d - 1.0) < 1e-6, abs(d - .5) < 1e-6
        if how == "puntato" and near and not last and on and whole and abs(d2 - 1.0) < 1e-6:
            new = [[s, 1.5, g, i], [s + 1.5, .5, g2, i2]]
        elif how == "pari" and near and not last and on and abs(d - 1.5) < 1e-6 and abs(d2 - .5) < 1e-6:
            new = [[s, 1.0, g, i], [s + 1.0, 1.0, g2, i2]]
        elif how == "doppio" and on and whole:
            new = [[s, .5, g, i], [s + .5, .5, g if lean > 0 else g + (1 if g2 >= g else -1), i]]
        elif how == "fiorito" and on and d >= 1.5 - 1e-6:
            new = [[s, d - .5, g, i], [s + d - .5, .5, g + lean, i]]
        elif how == "unito" and near and not last and on and half and abs(d2 - .5) < 1e-6:
            new = [[s, 1.0, g, i]]
        elif how == "stretto" and near and on and half and abs(d2 - .5) < 1e-6 and not last:       # due crome diventano nota e risposta
            new = [[s, .5, g2, i2], [s2, .5, g, i]]
        else:
            continue
        old = 1 if how in ("doppio", "fiorito") else 2
        return notes[:k] + new + notes[k + old:]
    return notes


def retold(notes: List[Note], harmony, scale, theme: str, cell: float) -> List[Note]:
    """Le note [(inizio, durata, MIDI, frase-B?)] del tema raccontate nel modo 'theme' ("" = come sono). 'cell': i beat di una figura."""
    if not theme or len(notes) < 4:
        return notes
    from .insieme import led
    from .newwave import _pcs, _scale_on
    notes = sorted(notes, key=lambda n: n[0])
    harmony = copy.copy(harmony)                             # il registro della sezione: al piu' una terza oltre il tema di prima
    harmony.low, harmony.high = max(harmony.low, min(n[2] for n in notes) - 4), min(harmony.high, max(n[2] for n in notes) + 4)
    pool = [m for m in range(harmony.low - 5, harmony.high + 6) if m % 12 in {pc % 12 for pc in scale}]
    grade = lambda p: min(range(len(pool)), key=lambda k: (abs(pool[k] - p), k))

    def split(size: float) -> dict:
        out = {}
        for n in notes:
            out.setdefault(int((n[0] + 1e-6) // size), []).append(n)
        return out

    bar = cell / 2
    single = [tuple((round(t % bar, 3), round(d, 3)) for t, d, _p, _m in g) for _k, g in sorted(split(bar).items())]
    if sum(a == b for a, b in zip(single, single[1:])) >= 0.4 * len(single):       # un riff di una battuta: si cambia battuta per battuta
        cell = bar
    cells = split(cell)
    sign = lambda group, size: tuple((round(t % size, 3), round(d, 3), p) for t, d, p, _m in group)
    twins = {}                                               # dove torna la stessa figura: le note nuove vanno bene su tutti quegli accordi
    for k, group in cells.items():
        twins.setdefault(sign(group, cell), []).append(k * cell)

    def fitting(t: float, d: float, group: list, i: int) -> set:
        """Le classi di altezza per una nota nuova: dell'accordo se pesa, della scala se passa; in ogni ritorno della figura, se si puo'."""
        def here(at: float) -> set:
            span = harmony.chord_at(at)
            pcs = set(_pcs(span))
            if d >= 1.0 - 1e-6 or at % bar < 1e-6 or i == 0:
                return pcs
            return set(_scale_on(sorted(pcs), scale)) - ({(span.root_pc + 6) % 12} - pcs)
        every = [here(t0 + t % cell) for t0 in twins[sign(group, cell)]]
        return set.intersection(*every) or here(t)

    joined = lambda a, b: harmony.chord_at(a) is harmony.chord_at(b)
    final, free = notes[-1], {}

    def tell(group: list, ops: dict) -> List[Note]:
        t0 = cell * int((group[0][0] + 1e-6) // cell)
        steps = [grade(p) for _t, _d, p, _m in group]
        roof, floor = grade(harmony.high), grade(harmony.low)
        moved = [max(floor, 2 * roof - g) if g > roof else min(roof, 2 * floor - g) if g < floor else g for g in _reshape(steps, ops)]      # oltre l'estensione si torna indietro
        line = [[t - t0, d, g, i] for i, ((t, d, _p, _m), g) in enumerate(zip(group, moved))]
        for how in ops["rhythms"]:
            line = _retime(line, how, ops["lean"], ops["from"], joined)
        out: List[Note] = []
        for s, d, g, i in line:
            t, (_t, _d, pitch, mark) = t0 + s, group[i]
            if g != steps[i] or abs(t - _t) > 1e-6:          # una nota nuova: si posa sull'accordo se pesa, sulla scala se passa
                want = pool[max(0, min(len(pool) - 1, g))]
                allowed = fitting(t, d, group, i)
                before = out[-1][2] if out else want
                near = [m for m in range(harmony.low, harmony.high + 1) if m % 12 in allowed]
                if near:                                     # vicino a dove andrebbe, senza saltare piu' di una quinta
                    pitch = min(near, key=lambda m: (abs(m - want) + 2 * max(0, abs(m - before) - 7), m))
                free[round(t, 4)] = allowed
            out.append((t, d, pitch, mark))
        return out
    shape = lambda group: [(round(t % cell, 3), p) for t, _d, p, _m in group]
    first = next((g for g in cells.values() if len(g) >= 3), None)
    if first is None:
        return notes
    for attempt in range(12):                                # la prima figura deve sentirsi diversa: se il gesto non trova posto, un altro
        ops = _ops(random.Random(f"{theme}/tema/{attempt}"))
        if shape(tell(first, ops)) != shape(first):
            break
    out: List[Note] = []
    for group in cells.values():
        out += tell(group, ops) if len(group) >= 3 else group
    if abs(out[-1][0] - final[0]) < 1e-6:                    # l'ultima nota della sezione e' quella di prima
        out[-1] = final
    ways = [free.get(round(n[0], 4)) for n in out]           # le note di prima restano com'erano, le nuove cercano la strada per gradi
    out = led(out, harmony, scale, False, bar, {k for k, way in enumerate(ways) if way is None}, 0.35, 0.25, [way or set() for way in ways])
    seen, said = {}, {}
    for n in out:
        said.setdefault(int((n[0] + 1e-6) // cell), []).append(n)
    for k, group in cells.items():                           # la figura che torna canta le note della prima volta, dove l'accordo le regge
        name, now = sign(group, cell), said[k]
        model = seen.setdefault(name, now)
        if model is not now and k != max(cells) and len(model) == len(now) and all(
                abs(a[0] % cell - b[0] % cell) < 1e-6 and (a[2] == b[2] or a[2] % 12 in (free.get(round(b[0], 4)) or ())) for a, b in zip(model, now)):
            said[k] = [(b[0], b[1], a[2], b[3]) for a, b in zip(model, now)]
    return [n for k in sorted(said) for n in said[k]]
