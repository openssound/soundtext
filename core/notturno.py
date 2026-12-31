"""Il notturno dei brani rapidi: il pianoforte solo, la sinistra che si apre e la destra che canta come una voce.

Le proporzioni vengono dai notturni romantici, liberi da ogni diritto, misurati battuta per battuta: la sinistra copre in media quasi
due ottave, dal basso alla decima e oltre; la destra canta quasi due note per battito, con tre o quattro note brevi su dieci; ad ogni ritorno il tema e'
piu' fiorito. I temi sono scritti qui.

  - la forma: il canto, il canto fiorito, il centro in un'altra luce, il ritorno ancora piu' ornato, la coda;
  - le fioriture sono gruppetti, volatine e note di volta in semicrome, solo dove il tema si ferma.

I gradi si contano sulla scala (0 = la tonica, 7 = l'ottava); ogni figura dura due battute.
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, guests, kindred, led, writer
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
# il canto: (domanda, risposta, domanda, chiusa)
SONG = (
    (((0, 1.5, 9), (1.5, .5, 8), (2, .5, 9), (2.5, .5, 11), (3, .5, 10), (3.5, .5, 9), (4, 1.5, 7), (5.5, .5, 4), (6, .5, 5), (6.5, .5, 7), (7, .5, 9), (7.5, .5, 8)),
     ((0, 1.5, 9), (1.5, .5, 8), (2, .5, 7), (2.5, .5, 6), (3, .5, 8), (3.5, .5, 7), (4, 1.5, 6), (5.5, .5, 4), (6, .5, 6), (6.5, .5, 8), (7, 1, 11)),
     ((0, 1, 14), (1, .5, 13), (1.5, .5, 12), (2, 1, 11), (3, .5, 9), (3.5, .5, 11), (4, 1.5, 10), (5.5, .5, 9), (6, .5, 8), (6.5, .5, 9), (7, 1, 5)),
     ((0, 1, 5), (1, .5, 7), (1.5, .5, 9), (2, 1, 8), (3, .5, 4), (3.5, .5, 6), (4, 3, 7))),
    (((0, 1, 4), (1, 1.5, 9), (2.5, .5, 8), (3, .5, 7), (3.5, .5, 9), (4, 1.5, 8), (5.5, .5, 7), (6, .5, 5), (6.5, 1, 4)),
     ((0, 1, 4), (1, 1.5, 10), (2.5, .5, 9), (3, .5, 8), (3.5, .5, 10), (4, 1.5, 9), (5.5, .5, 8), (6, .5, 6), (6.5, 1, 4)),
     ((0, 1, 7), (1, 1.5, 12), (2.5, .5, 11), (3, .5, 9), (3.5, .5, 12), (4, 1.5, 11), (5.5, .5, 10), (6, .5, 9), (6.5, .5, 8), (7, 1, 7)),
     ((0, .5, 9), (.5, .5, 8), (1, .5, 7), (1.5, .5, 5), (2, 1, 9), (3, .5, 8), (3.5, .5, 6), (4, 3, 7))),
    (((.5, .5, 4), (1, .5, 7), (1.5, .5, 9), (2, 1.5, 11), (3.5, .5, 9), (4, 1, 8), (5, .5, 10), (5.5, .5, 8), (6, .5, 7), (6.5, 1, 4)),
     ((.5, .5, 4), (1, .5, 6), (1.5, .5, 8), (2, 1.5, 10), (3.5, .5, 8), (4, 1, 7), (5, .5, 9), (5.5, .5, 7), (6, .5, 6), (6.5, 1, 4)),
     ((.5, .5, 7), (1, .5, 9), (1.5, .5, 11), (2, 1.5, 14), (3.5, .5, 12), (4, 1, 11), (5, .5, 9), (5.5, .5, 10), (6, .5, 9), (6.5, .5, 7), (7, 1, 5)),
     ((0, .5, 4), (.5, .5, 7), (1, .5, 9), (1.5, .5, 8), (2, 1, 8), (3, .5, 4), (3.5, .5, 6), (4, 3, 7))),
    (((0, 2.5, 7), (2.5, .5, 6), (3, .5, 7), (3.5, .5, 9), (4, .5, 11), (4.5, .5, 9), (5, 1, 8), (6, .5, 7), (6.5, 1, 4)),
     ((0, 2.5, 8), (2.5, .5, 7), (3, .5, 8), (3.5, .5, 10), (4, .5, 12), (4.5, .5, 10), (5, 1, 9), (6, .5, 8), (6.5, 1, 6)),
     ((0, 2, 11), (2, .5, 10), (2.5, .5, 9), (3, .5, 12), (3.5, .5, 11), (4, 1.5, 9), (5.5, .5, 8), (6, .5, 7), (6.5, .5, 5), (7, 1, 4)),
     ((0, 1, 5), (1, .5, 4), (1.5, .5, 5), (2, .5, 9), (2.5, .5, 7), (3, .5, 8), (3.5, .5, 6), (4, 3, 7))),
)
# il centro: piu' in basso e piu' mosso, o piu' fermo
CENTER = (
    (((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, .5, 7), (2.5, .5, 9), (3, 1, 7), (4, 1, 4), (5, .5, 2), (5.5, .5, 4), (6, .5, 7), (6.5, 1, 5)),
     ((0, 1, 6), (1, .5, 6), (1.5, .5, 7), (2, .5, 8), (2.5, .5, 10), (3, 1, 8), (4, 1, 7), (5, .5, 5), (5.5, .5, 4), (6, .5, 2), (6.5, 1, 4)),
     ((0, 1, 7), (1, .5, 7), (1.5, .5, 8), (2, .5, 9), (2.5, .5, 11), (3, 1, 12), (4, 1, 11), (5, .5, 9), (5.5, .5, 7), (6, .5, 9), (6.5, 1, 5)),
     ((0, .5, 8), (.5, .5, 7), (1, .5, 5), (1.5, .5, 4), (2, 1, 8), (3, 1, 6), (4, 3, 7))),
    (((0, 2, 4), (2, 1, 7), (3, 1, 5), (4, 2, 4), (6, 1, 2), (7, .5, 4)), ((0, 2, 4), (2, 1, 8), (3, 1, 6), (4, 3, 7), (7, .5, 4)),
     ((0, 2, 9), (2, 1, 11), (3, 1, 8), (4, 2, 7), (6, 1, 5), (7, .5, 7)), ((0, 2, 4), (2, 1, 5), (3, 1, 6), (4, 3, 7))),
)
LAST = (((0, 2, 9), (2, 1, 8), (3, .5, 7), (3.5, .5, 6), (4, 3, 7)), ((0, 1.5, 7), (1.5, .5, 9), (2, 1, 11), (3, 1, 9), (4, 3, 7)))
# la sinistra: i gradini dell'accordo aperto per otto crome
LEFT = ((0, 2, 3, 4, 5, 4, 3, 2), (0, 2, 4, 3, 5, 3, 4, 2), (0, 1, 3, 4, 3, 1, 3, 2), (0, 3, 4, 5, 4, 3, 4, 2))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: il canto, il centro (il ruolo del ponte), il ritorno, la coda."""
    a, b = (names["song"], "verse", 8), (names["center"], "bridge", 8)
    middle = (names["center"], "bridge", 4)
    body = {8: [a], 16: [a, a], 20: [a, middle, a], 24: [a, b, a], 32: [a, a, b, a], 48: [a, a, b, b, a, a], 64: [a, a, b, a, b, b, a, a], 96: [a, a, b, b, a, b, a, a, b, b, a, a]}
    return [*body[min(body, key=lambda n: abs(n + 4 - target))], (names["coda"], "end", 4)]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: (semitoni sopra quella del brano, il modo o "" se e' quello del brano)."""
    return ((8, "major") if minor else (9, "minor")) if sections[idx][1] == "bridge" else (0, "")


def flowers(notes: list, harmony, scale, high: int, seed: str, often: float) -> list:
    """Le fioriture: dove il tema tiene una nota, in fondo un gruppetto, una volatina verso la nota dopo o una nota di volta."""
    rng, out = random.Random(f"{seed}/fiori"), []
    ladder = [m for m in range(harmony.low, high + 1) if m % 12 in scale]
    for k, (t, d, p, mark) in enumerate(notes):
        after = notes[k + 1] if k + 1 < len(notes) else None
        if after and abs(d - 1.0) < 1e-6 and abs(after[0] - t - d) < 1e-6 and p in ladder and after[2] in ladder and rng.random() < 0.6 * often:
            at, goal = ladder.index(p), ladder.index(after[2])       # una nota di un battito: due semicrome di volta prima della prossima
            if goal >= at and rng.random() < 0.6 and p - 1 >= harmony.low and after[2] - 1 != p:                                 # la sensibile di passaggio: un semitono sotto la nota che arriva
                out += [(t, 0.5, p, mark), (t + 0.5, 0.25, ladder[min(len(ladder) - 1, at + 1)], mark), (t + 0.75, 0.25, after[2] - 1, mark)]
                continue
            turn = [at + 1, at] if goal <= at else [at - 1, at] if goal - at < 3 else [goal - 2, goal - 1]
            out += [(t, 0.5, p, mark), *((t + 0.5 + j / 4.0, 0.25, ladder[max(0, min(len(ladder) - 1, m))], mark) for j, m in enumerate(turn))]
            continue
        if not after or d < 1.5 - 1e-6 or abs(after[0] - t - d) > 1e-6 or p not in ladder or rng.random() >= often:
            out.append((t, d, p, mark))
            continue
        at = ladder.index(p)
        step = lambda j: ladder[max(0, min(len(ladder) - 1, at + j))]
        goal = min(range(len(ladder)), key=lambda j: abs(ladder[j] - after[2])) - at
        way = 1 if goal > 0 else -1
        under = p - 1                                        # nel gruppetto la vicina di sotto sta a un semitono, anche fuori scala
        if 3 <= abs(goal) and abs(after[2] - p) <= 9 and rng.random() < 0.5:                                                    # la volatina cromatica
            side = 1 if goal > 0 else -1
            tail = [after[2] - side * j for j in range(4, 0, -1)]
        elif abs(goal) >= 3:                                 # la volatina: per gradi, fin sotto la nota che arriva
            tail = [step(goal - way * j) for j in range(4, 0, -1)]
        elif goal == 0:
            tail = [step(1), step(0), under, step(0)]
        else:
            tail = [step(1), step(0), under, step(0)] if rng.random() < 0.6 else [step(0), step(2), step(1), step(0) if goal != 1 else step(2)]
        out.append((t, d - 1.0, p, mark))
        out += [(t + d - 1.0 + j / 4.0, 0.25, m, mark) for j, m in enumerate(tail)]
    return out


def nocturne_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                   comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte il canto e' gia' passato."""
    theme, turn = divmod(int(seed), 8)
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    if role == "end" and cells < 4:
        plan = [random.Random(f"{theme}/notturno/coda").choice(LAST)] * cells
    else:
        name, pool = ("centro", CENTER) if role == "bridge" else ("canto", SONG)
        tune = kindred(random.Random(f"{theme}/notturno/{name}").choice(pool), f"{theme}/notturno/{name}")
        plan = [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, min(comfort_high or 91, 91), plan,
                                total - 4.0 if role == "end" else total, lift, 0, role == "end")
    made = led(made, harmony, scale, pull=1.4, pure=0.5)
    often = (0.6, 0.9, 1.0)[min(turn, 2)] if role == "verse" else 0.7 if role == "end" else 0.5
    return (flowers(made, harmony, scale, harmony.high, f"{theme}/{role}/{turn}", often), harmony, *rest)


def opened_chord(span, low: int = 34) -> List[int]:
    """L'accordo aperto: il basso, la quinta, l'ottava, la decima e su, fino a due ottave e mezza."""
    root, pcs = _at(span.root_pc, low), _pcs(span)
    above = [m for m in range(root + 6, root + 29) if m % 12 in pcs]
    wide = [m for m in above if not (m < root + 12 and m % 12 != (root + 7) % 12)] or above
    return ([root] + wide)[:6]


def doubled(span, pitch: int, dur: float) -> List[int]:
    """La nota del canto con la sua sesta o terza sotto, dove si posa."""
    under = [m for m in range(pitch - 9, pitch - 2) if m % 12 in _pcs(span) and m >= 60 and pitch - m in (3, 4, 8, 9)]
    return [under[0], pitch] if under and dur >= 0.5 and pitch % 12 in _pcs(span) else [pitch]


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """La mano sinistra di una sezione. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    sung = _melody_notes(bodies.get("melody") or "") or []
    out = {}
    if free_part(c, "melody") and sung and (role == "end" or role == "bridge" and turn % 2 or role == "verse" and turn >= 1):
        out["melody"] = _write([(t, d, doubled(_span_at(chords, t), p, d), v) for t, d, p, v in sung], total, 16)
    down = {"light": 4, "normal": 2}.get(level, 0) + (0 if role == "bridge" else 4)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 58),))
    if not free_part(c, "comp"):
        return out
    rng = random.Random(f"{c['seeds']['comp']}/notturno")
    shapes, calm = rng.sample(LEFT, 2), rng.random() < 0.5
    shape, events = shapes[turn % 2], []
    bars = int(round(total / 4.0))
    for bar in range(bars):
        if role == "bridge" and calm:                        # il centro in accordi: il basso, poi l'accordo ribattuto
            for beat in range(4):
                tones = opened_chord(_span_at(chords, 4.0 * bar + beat))
                fresh = beat == 0 or _span_at(chords, 4.0 * bar + beat - 1) is not _span_at(chords, 4.0 * bar + beat)
                events.append((4.0 * bar + beat, 1.0, [tones[0]] if fresh else tones[2:5], 74 - down - (0 if fresh else 12)))
            continue
        for k, rung in enumerate(shape):
            t = 4.0 * bar + k / 2.0
            span = _span_at(chords, t)
            fresh = k and _span_at(chords, t - 0.5) is not span
            tones = opened_chord(span)
            swell = 4 if bar % 4 == 2 else 0
            low = k == 0 or fresh
            events.append((t, 0.5, [tones[0 if fresh else min(rung, len(tones) - 1)]], 72 - down + swell - (0 if low else 12)))
    out["comp"] = line("comp", _clear(events, sung), lambda span: opened_chord(span)[:4])
    return guests(c, out, line, chords, sung, total, 62 - down)
