"""I temi di bossa e samba dal quinto numero del codice in su: le figure le compone il seme, con le proporzioni della musica brasiliana.

Le proporzioni (dove cadono gli attacchi dentro il battito, quanto si sale per gradi, quanto si ribatte, quanto e' lunga una frase)
vengono dal MPB Corpus, cinquecento canzoni descritte da numeri (CC BY 4.0, de Lemos Almada e altri), e da choro e maxixe ormai di
tutti. Il corpus non contiene melodie: solo gesti e ritmi; le melodie qui sono nuove.

Una battuta di 4/4 vale una battuta di samba in 2/4: due battiti di samba, ognuno di due quarti.
"""

import random
from typing import Optional

from .insieme import led, soften
from .reggae import sing
from .soul import _seven

CELL = 8.0
# gli attacchi in un battito (due quarti) e quante volte su cento
BEATS = (((0.0,), 20), ((0.5, 1.5), 14), ((0.0, 0.5, 1.0, 1.5), 13), ((0.0, 1.0), 13), ((0.0, 1.0, 1.5), 11), ((0.0, 1.5), 9),
         ((0.0, 0.5, 1.5), 6), ((1.0,), 4), ((1.0, 1.5), 4), ((0.5, 1.0, 1.5), 3), ((), 3))
# i gradini fra una nota e l'altra
MOVES = {"bossa": ((-1, 32), (1, 27), (0, 18), (-2, 9), (2, 9), (4, 3), (-4, 2)), "samba": ((-1, 29), (1, 21), (0, 24), (-2, 11), (2, 10), (4, 3), (-3, 2))}


def _pick(rng: random.Random, table):
    return rng.choices([x for x, _w in table], [w for _x, w in table])[0]


def _figure(rng: random.Random, kind: str, start: int, low: int, high: int, land: Optional[int] = None) -> tuple:
    """Due battute: gli attacchi di quattro battiti di samba, l'ultimo quasi vuoto (il respiro); con 'land' si posa li'."""
    beats = [_pick(rng, BEATS) for _k in range(2 if land is not None else 3)]
    while sum(map(len, beats)) < 4 or not beats[0]:
        beats = [_pick(rng, BEATS) for _k in beats]
    times = [2.0 * k + t for k, beat in enumerate(beats) for t in beat]
    if land is None:
        times += [6.0] if rng.random() < 0.5 else [6.0, 6.5] if rng.random() < 0.5 else []
    else:
        times = [t for t in times if t < 3.5] + [rng.choice((3.5, 4.0))]
    out, at = [], start
    for k, t in enumerate(times):
        if k:
            left = len(times) - k
            step = next((s for s in (_pick(rng, MOVES[kind]) for _try in range(9)) if low <= at + s <= high and (land is None or abs(at + s - land) <= 2 * left - 2)),
                        0 if land is None else (land > at) - (land < at))
            at += step
        if land is not None and k == len(times) - 1:
            at = land
        end = times[k + 1] if k + 1 < len(times) else (7.0 if land is None else 7.5)
        out.append((t, min(end - t, 3.0), at))
    return tuple(out)


def tune(kind: str, name: str, high_part: bool) -> tuple:
    """(proposta, la sua sequenza, la salita, la cadenza aperta, la cadenza chiusa)."""
    rng = random.Random(name)
    low, high, start = (5, 13, rng.choice((9, 9, 11, 7))) if high_part else (1, 9, rng.choice((4, 4, 6, 7, 2)))
    call = _figure(rng, kind, start, low, high)
    by = rng.choice((-1, -1, -2, 1))
    again = tuple((t, d, max(low - 1, min(high + 1, g + by))) for t, d, g in call)
    climb = _figure(rng, kind, min(high - 1, start + rng.choice((2, 3))), low + 1, high + 1)
    close = _figure(rng, kind, rng.choice((8, 9) if high_part else (4, 5)), low, high, 7 if high_part else rng.choice((4, 7)))
    opened = (*close[:-1], (*close[-1][:2], 8 if high_part else rng.choice((4, 1))))
    return call, again, climb, opened, close


def brazilian_notes(kind: str, theme: str, harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                    comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'kind': "bossa" o "samba"; 'theme': il nome del tema, lo stesso in tutto il brano."""
    upper = role in ("chorus", "end", "loop", "solo")
    call, again, climb, opened, close = tune(kind, f"{theme}/brasile/{upper}/{role == 'bridge'}", upper)
    cells = max(1, int(round(total / CELL)))
    if role == "bridge":
        plan = [(climb, again, climb, opened)[k % 4] for k in range(cells)]
    else:
        plan = [(call, again, climb, close if (k // 4) % 2 else opened)[k % 4] for k in range(cells)]
    if cells > 1:
        plan[-1] = opened if role == "verse" else close
    if (tonic % 12 + 21 + 55 - 7) > (comfort_high or range_high) + 12:      # uno strumento basso: tutto il tema scende insieme
        lift = 0
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" and kind == "samba" else total, lift, 0, role == "end" and kind == "samba", ahead=True)
    early = {k for k, (t, d, _p, _m) in enumerate(made) if d > 0.5 and abs((t + 0.5) % 4.0) < 1e-6}      # canta gia' l'accordo che arriva
    return (soften(led(made, harmony, _seven(scale_pcs, tonic), still=early, pull=0.7, pure=0.5), harmony), harmony, *rest)
