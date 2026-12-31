"""Il pianoforte solo dei brani rapidi: la destra canta, la sinistra apre gli accordi in un arpeggio largo.

- la sinistra cambia passo a ogni sezione (l'onda di crome, la barcarola, il basso e l'accordo, gli accordi in levare) e dentro la
  sezione alterna due battute sorelle; ogni quattro si allarga, dove il canto respira;
- il canto va per gradi, con temi parenti da un brano all'altro; il ponte sta piu' in basso e piu' fermo;
- la strofa canta a mezza voce; alla ripresa e' fiorita e la sinistra si muove di piu'; nel ritornello la destra raddoppia le note
  lunghe alla sesta o alla terza sotto e la sinistra parte dall'ottava bassa; l'ultimo e' il piu' pieno.

Prima la sinistra ripeteva le stesse otto crome in ogni battuta del brano, e il canto si posava piu' volte sulla stessa nota.
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, kindred, led, soften, until_change, writer
from .marcia import flow
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
VERSE = (
    (((0, 1.5, 4), (1.5, .5, 3), (2, 1, 4), (3, 1, 5), (4, 2, 4), (6, 1, 2)), ((0, 1.5, 3), (1.5, .5, 2), (2, 1, 3), (3, 1, 4), (4, 3, 3)),
     ((0, 1.5, 4), (1.5, .5, 5), (2, 1, 6), (3, 1, 7), (4, 2, 6), (6, 1, 5)), ((0, 1.5, 4), (1.5, .5, 3), (2, 1, 2), (3, 1, 3), (4, 3, 4))),
    (((0, 1, 2), (1, 1, 4), (2, 2, 5), (4, 1, 4), (5, 1, 3), (6, 1.5, 2)), ((0, 1, 1), (1, 1, 3), (2, 2, 4), (4, 1, 3), (5, 1, 2), (6, 1.5, 1)),
     ((0, 1, 2), (1, 1, 4), (2, 2, 7), (4, 1, 6), (5, 1, 5), (6, 1.5, 4)), ((0, 1, 5), (1, 1, 4), (2, 1, 3), (3, 1, 2), (4, 3, 4))),
    (((0, 2, 7), (2, 1, 6), (3, 1, 5), (4, 1, 6), (5, 2, 4)), ((0, 2, 5), (2, 1, 4), (3, 1, 3), (4, 1, 4), (5, 2, 2)),
     ((0, 2, 4), (2, 1, 5), (3, 1, 6), (4, 1, 7), (5, 2, 8)), ((0, 1, 7), (1, 1, 6), (2, 1, 5), (3, 1, 3), (4, 3, 4))),
)
CHORUS = (
    (((0, 2, 9), (2, 1, 10), (3, 1, 9), (4, 2, 8), (6, 1, 7), (7, 1, 8)), ((0, 2, 9), (2, 1, 8), (3, 1, 7), (4, 3, 6)),
     ((0, 2, 9), (2, 1, 10), (3, 1, 11), (4, 2, 10), (6, 1, 9), (7, 1, 8)), ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 6), (4, 3, 7))),
    (((0, 1, 7), (1, 1, 8), (2, 2, 11), (4, 1, 10), (5, 1, 9), (6, 1.5, 8)), ((0, 1, 7), (1, 1, 8), (2, 2, 10), (4, 1, 9), (5, 1, 8), (6, 1.5, 7)),
     ((0, 1, 7), (1, 1, 8), (2, 2, 11), (4, 1, 12), (5, 1, 11), (6, 1.5, 10)), ((0, 1, 9), (1, 1, 8), (2, 1, 7), (3, 1, 8), (4, 3, 7))),
    (((0, 1.5, 9), (1.5, .5, 11), (2, 1, 10), (3, 1, 9), (4, 1.5, 8), (5.5, .5, 7), (6, 1.5, 6)), ((0, 1.5, 8), (1.5, .5, 10), (2, 1, 9), (3, 1, 8), (4, 1.5, 7), (5.5, .5, 6), (6, 1.5, 5)),
     ((0, 1.5, 9), (1.5, .5, 11), (2, 1, 12), (3, 1, 11), (4, 1.5, 10), (5.5, .5, 9), (6, 1.5, 8)), ((0, 1, 9), (1, 1, 7), (2, 1.5, 8), (3.5, .5, 6), (4, 3, 7))),
    (((0, .5, 4), (.5, .5, 7), (1, 2, 9), (3, .5, 8), (3.5, .5, 7), (4, 2.5, 8)), ((0, .5, 4), (.5, .5, 6), (1, 2, 8), (3, .5, 7), (3.5, .5, 6), (4, 2.5, 7)),
     ((0, .5, 7), (.5, .5, 9), (1, 2, 11), (3, .5, 10), (3.5, .5, 9), (4, 2, 10), (6, 1, 9)), ((0, 1.5, 8), (1.5, .5, 9), (2, 1, 8), (3, 1, 6), (4, 3, 7))),
)
# il ponte: piu' in basso, note larghe
BRIDGE = (
    (((0, 3, 5), (3, 1, 4), (4, 2, 3), (6, 2, 2)), ((0, 3, 4), (3, 1, 3), (4, 3, 2)), ((0, 2, 3), (2, 2, 4), (4, 2, 5), (6, 2, 6)), ((0, 2, 7), (2, 1, 6), (3, 1, 5), (4, 3, 4))),
    (((1, 1, 2), (2, 2, 5), (4, 1, 4), (5, 2.5, 3)), ((1, 1, 1), (2, 2, 4), (4, 1, 3), (5, 2.5, 2)), ((1, 1, 2), (2, 2, 5), (4, 1, 6), (5, 2.5, 7)), ((0, 1, 8), (1, 1, 7), (2, 1, 6), (3, 1, 5), (4, 3, 4))),
)
# la sinistra: ogni passo ha due battute sorelle; (inizio, durata, gradini dell'accordo disteso: 0 il basso, 1 la quinta, 2 l'ottava...)
_run = lambda *rungs: tuple((k / 2.0, 0.5, (g,)) for k, g in enumerate(rungs))
STEPS = {
    "onda": (_run(0, 1, 2, 3, 2, 1, 2, 1), _run(0, 1, 3, 2, 1, 2, 3, 2)),
    "culla": (_run(0, 2, 1, 2, 3, 2, 1, 2), _run(0, 1, 2, 3, 1, 3, 2, 1)),
    "barcarola": (((0, 1, (0,)), (1, .5, (2,)), (1.5, .5, (3,)), (2, 1, (1,)), (3, .5, (3,)), (3.5, .5, (2,))), ((0, 1, (0,)), (1, .5, (1,)), (1.5, .5, (2,)), (2, .5, (3,)), (2.5, .5, (2,)), (3, 1, (1,)))),
    "passo": (((0, 1, (0,)), (1, 1, (2, 3)), (2, 1, (1,)), (3, 1, (2, 3))), ((0, 1, (0,)), (1, 1, (2, 3)), (2, .5, (1,)), (2.5, .5, (2,)), (3, 1, (3,)))),
    "levare": (((0, .5, (0,)), (.5, 1, (1, 2, 3)), (1.5, .5, (1, 2, 3)), (2, .5, (0,)), (2.5, 1.5, (1, 2, 3))), ((0, .5, (0,)), (.5, 1, (1, 2, 3)), (1.5, 1, (1, 2, 3)), (2.5, .5, (1, 2, 3)), (3, 1, (0,)))),
    "piena": (_run(0, 1, 2, 3, 4, 3, 2, 1), _run(0, 2, 3, 4, 1, 3, 4, 2)),
    "marea": (_run(0, 1, 2, 4, 3, 2, 1, 2), ((0, .5, (0,)), (.5, .5, (1,)), (1, .5, (2,)), (1.5, .5, (3,)), (2, 1, (2, 4)), (3, .5, (3,)), (3.5, .5, (2,)))),
}
# la battuta che si allarga, in fondo alle frasi
WIDE = (((0, .5, (0,)), (.5, .5, (1,)), (1, .5, (2,)), (1.5, 2.5, (3,))), ((0, 1, (0,)), (1, 1, (1,)), (2, 2, (2, 3))), ((0, .5, (0,)), (.5, .5, (1,)), (1, 1, (3,)), (2, 1, (2,)), (3, 1, (1,))))
MANNERS = {"soft": ("onda", "culla", "barcarola"), "again": ("barcarola", "passo", "onda", "culla"), "bridge": ("levare", "passo"), "full": ("piena", "marea")}


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: anche nei brani corti il canto, un ponte che cambia aria e il ritornello."""
    verse, chorus, bridge, wide = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["bridge"], "bridge", 4), (names["bridge"], "bridge", 8)
    body = ([verse, chorus], [verse, bridge, chorus], [verse, chorus, bridge, chorus], [verse, chorus, verse, bridge, chorus], [verse, chorus, verse, chorus, bridge, chorus],
            [verse, verse, chorus, verse, chorus, wide, chorus], [verse, verse, chorus, verse, chorus, wide, verse, chorus, chorus])
    edge = 2 if target < 36 else 4
    return [(names["intro"], "intro", edge), *min(body, key=lambda b: (abs(sum(n for *_names, n in b) + 2 * edge - target), -len(b))), (names["end"], "end", edge)]


def solo_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    low = role in ("verse", "bridge")
    part, pool = ("ponte", BRIDGE) if role == "bridge" else ("True", VERSE) if low else ("False", CHORUS)
    tune = kindred(random.Random(f"{theme}/pianosolo/{part}").choice(pool), f"{theme}/pianosolo/{part}")
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    plan = [tune[-1] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, 0, role == "end")
    made = led(made, harmony, scale, pull=0.7, pure=0.5, flowing=True)
    if low and turn % 2:
        made = flow(made, scale, min(range_high, comfort_high or range_high), True)
    return (soften(made, harmony), harmony, *rest)


def spread(span, low: int = 36) -> List[int]:
    """L'accordo disteso: il basso, la quinta, l'ottava, la decima, la dodicesima."""
    root, pcs = _at(span.root_pc, low), _pcs(span)
    above = [p for p in range(root + 5, root + 31) if p % 12 in pcs]
    fifth = next((p for p in above if p % 12 == (root + 7) % 12), above[0])
    return ([root, fifth] + [p for p in above if p > fifth])[:5]


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le due mani di una sezione. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    sung = _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "end", "loop", "fade")
    down, out = {"light": 4, "normal": 2}.get(level, 0) + (0 if loud else 6), {}
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 66),))
    if free_part(c, "comp"):
        song = random.Random(f"{c['seeds']['comp']}/pianosolo")
        order = {name: song.sample(pool, len(pool)) for name, pool in MANNERS.items()}
        wide = song.sample(WIDE, len(WIDE))
        kind = "bridge" if role == "bridge" else "full" if loud else "again" if turn else "soft"
        manner = order[kind][turn % len(order[kind])]
        if kind == "again" and manner == order["soft"][0]:                                       # la ripresa ha un altro passo
            manner = order[kind][(turn + 1) % len(order[kind])]
        events, bars = [], int(round(total / 4.0))
        for bar in range(bars):
            last = bar % 4 == 3 and role != "intro"
            shape = wide[(bar // 4 + turn) % len(wide)] if last and (not loud or bar % 8 == 7) else STEPS[manner][(0, 1, 0, 1)[bar % 4]]
            swell = 4 if bar % 4 == 2 else 0
            for s, d, rungs in shape:
                t = 4.0 * bar + s
                while d > 1e-6:                                                                  # l'accordo nuovo riparte dal basso
                    span, until = _span_at(chords, t), min(d, until_change(chords, t, total) - t)
                    tones = spread(span)
                    fresh = t % 4 < 1e-6 or any(abs(x.start_beat - t) < 1e-6 for x in chords)
                    notes = [tones[0]] if fresh else sorted({tones[min(g, len(tones) - 1)] for g in rungs})
                    if t % 4 < 1e-6 and loud and notes[0] - 12 >= 24:
                        notes = [notes[0] - 12, notes[0]]
                    events.append((t, until, notes, 78 - down + swell - (0 if fresh else 10 if len(notes) == 1 else 14)))
                    t, d = t + until, d - until
        out["comp"] = line("comp", _clear(events, sung), lambda span: spread(span)[:4])
    if free_part(c, "melody") and sung and loud:             # la destra raddoppia le note lunghe, sotto
        events = []
        for t, d, p, v in sung:
            pcs = _pcs(_span_at(chords, t))
            under = [q for q in range(p - 9, p - 2) if q % 12 in pcs and q >= 58 and (p - q) in (3, 4, 8, 9)]
            events.append((t, d, [under[0] if turn else under[-1], p] if under and d >= (1.0 if turn else 2.0) else [p], v))
        if _on_eighths(sung):
            out["melody"] = _write(events, total, 8)
    return out


def _on_eighths(notes) -> bool:
    return all(abs(t * 2 - round(t * 2)) < 1e-6 and abs(d * 2 - round(d * 2)) < 1e-6 for t, d, _p, _v in notes)
