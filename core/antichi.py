"""I temi di balli, marcia, minuetto, banda balcanica e country dal quinto numero 10 in su: le figure le compone il seme, con le
proporzioni della musica antica del genere.

Le proporzioni (che ritmi ha una battuta, che passo c'e' fra una nota e l'altra, quante battute ritornano) sono contate su circa 580
brani tradizionali o di autori ormai di tutti, dalla raccolta PDMX (CC BY 4.0); ragtime, klezmer, gospel, flamenco, rumba e salsa
le usano da sempre, non solo dal numero 10. Qui ci sono solo i conti: le melodie sono nuove.
"""

import random
from typing import Optional

from .reggae import _degree, sing
from .soul import _seven

# genere: (i quarti di una battuta scritta, i ritmi della battuta e quante volte su mille, i passi in gradi e quante volte su mille)
COUNTS = {
    "polka": (2.0, (((0.0, 0.5, 1.0, 1.5), 215), ((0.0, 0.5, 1.0), 125), ((0.0, 0.5, 1.0, 1.75), 64), ((0.0, 1.0), 64), ((0.0, 0.5, 1.0, 1.5, 1.75), 50), ((0.0, 0.75, 1.0, 1.5), 35), ((0.0, 0.5, 1.0, 1.25, 1.5, 1.75), 34), ((0.0, 0.5, 1.0, 1.25, 1.5), 34), ((0.0, 0.25, 0.5, 0.75, 1.0, 1.5), 28), ((0.0, 0.5, 0.75, 1.0, 1.5), 28), ((0.0, 1.0, 1.5), 26), ((0.0, 0.5, 0.75, 1.0, 1.5, 1.75), 24), ((0.0, 0.25, 0.5, 1.0, 1.5), 23), ((0.0,), 19)),
        ((-1, 256), (1, 214), (0, 159), (-2, 115), (2, 97), (3, 45), (-3, 28), (5, 19), (-5, 16), (-4, 16), (4, 13))),
    "valzer": (3.0, (((0.0, 1.0, 2.0), 195), ((0.0,), 182), ((0.0, 2.0), 167), ((0.0, 0.5, 1.0, 1.5, 2.0, 2.5), 88), ((0.0, 1.5, 2.0, 2.5), 71), ((0.0, 1.0, 2.5), 39), ((0.0, 1.0, 1.5, 2.0, 2.5), 36), ((0.0, 1.5, 2.0), 30), ((0.0, 2.0, 2.5), 23), ((0.0, 1.0), 13), ((0.0, 0.5, 1.0, 2.0), 12), ((0.0, 1.0, 2.0, 2.5), 7), ((0.0, 1.0, 1.5, 2.0), 7), ((0.0, 0.75, 1.0, 1.75, 2.0, 2.75), 6)),
        ((-1, 301), (1, 227), (0, 117), (2, 104), (-2, 88), (3, 41), (-3, 33), (4, 16), (-4, 16), (5, 15), (-5, 13))),
    "mazurka": (3.0, (((0.0, 0.5, 1.0, 1.5, 2.0, 2.5), 94), ((0.0, 1.0), 65), ((0.0, 0.75, 1.0, 2.0), 63), ((0.0, 1.0, 2.0), 61), ((0.0, 1.0, 1.5, 2.0, 2.5), 58), ((0.0, 1.5, 2.0, 2.5), 36), ((0.0, 0.5, 1.0, 2.0), 33), ((0.0, 0.75, 1.0), 28), ((0.0, 1.0, 2.0, 2.5), 28), ((0.0, 1.0, 2.5), 28), ((0.0,), 25), ((0.0, 0.75, 1.0, 1.75, 2.0, 2.75), 20), ((0.0, 0.5, 1.0), 19), ((0.0, 0.5, 1.0, 2.5), 19)),
        ((-1, 284), (1, 204), (0, 132), (2, 97), (-2, 82), (3, 42), (-4, 27), (-3, 25), (4, 24), (5, 16), (-5, 15))),
    "minuetto": (3.0, (((0.0, 1.0, 2.0), 176), ((0.0, 0.5, 1.0, 1.5, 2.0, 2.5), 134), ((0.0, 1.0, 1.5, 2.0, 2.5), 125), ((0.0,), 87), ((0.0, 0.5, 1.0, 2.0), 52), ((0.0, 2.0), 49), ((0.0, 1.0, 1.5, 2.0), 38), ((0.0, 1.0), 36), ((0.0, 0.5, 1.0, 1.5, 2.0), 23), ((0.0, 1.5, 2.0, 2.5), 18), ((0.0, 2.0, 2.5), 12), ((0.0, 0.5, 1.0), 11), ((0.0, 1.5, 2.0), 9), ((0.0, 1.0, 2.0, 2.5), 9)),
        ((-1, 326), (1, 269), (0, 99), (-2, 77), (2, 67), (3, 38), (-4, 24), (-3, 21), (5, 17), (4, 15), (-5, 12))),
    "tarantella": (3.0, (((0.0, 0.5, 1.0, 1.5, 2.0, 2.5), 354), ((0.0, 0.5, 1.0, 1.5, 2.5), 160), ((0.0, 1.0, 1.5, 2.0, 2.5), 121), ((0.0, 1.0, 1.5, 2.5), 106), ((0.0, 0.5, 1.0, 1.5), 50), ((0.0, 1.5, 2.0, 2.5), 29), ((0.0, 2.0, 2.5), 27), ((0.0, 1.5, 2.5), 24), ((0.0, 1.0, 2.0, 2.5), 20), ((0.0, 1.5), 20), ((0.0, 1.0, 1.5), 17), ((0.0, 1.0, 2.5), 16), ((0.0, 0.5, 1.0, 2.0, 2.5), 14), ((0.0,), 7)),
        ((-1, 346), (1, 275), (0, 139), (-2, 82), (2, 51), (4, 32), (3, 26), (-3, 20), (-4, 9), (5, 5), (-5, 5))),
    "marcia": (4.0, (((0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5), 60), ((0.0, 1.0, 1.75, 2.0), 39), ((0.0, 1.0, 2.0, 3.0, 3.5), 36), ((0.0, 1.0, 2.0, 3.0), 35), ((0.0, 0.5, 1.0, 1.5, 2.0, 3.0), 34), ((0.0, 0.75, 1.0, 1.75, 2.0, 3.0), 32), ((0.0, 1.0, 1.5, 2.0, 3.0, 3.5), 32), ((0.0, 0.75, 1.0, 1.75, 2.0, 2.75, 3.0, 3.75), 31), ((0.0, 0.5, 1.0, 2.0, 2.5, 3.0), 27), ((0.0, 1.0, 1.75, 2.0, 3.0), 25), ((0.0, 1.0, 1.75, 2.0, 3.0, 3.75), 22), ((0.0, 1.0, 2.0, 2.5, 3.0), 22), ((0.0, 1.0, 2.0), 20), ((0.0, 1.0, 1.5, 2.0, 3.0), 20)),
        ((-1, 298), (1, 228), (0, 176), (-2, 91), (2, 75), (3, 40), (-3, 22), (4, 15), (5, 13), (-4, 12), (-5, 10))),
    "balcanico78": (3.5, (((0.0, 1.0, 1.5, 2.0, 2.5, 3.0), 138), ((0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0), 105), ((0.0, 1.5, 2.5), 70), ((0.0, 1.5), 53), ((0.0, 0.5, 1.5, 2.5), 52), ((0.0, 1.0, 1.5), 49), ((0.0,), 39), ((0.0, 0.5, 1.0, 1.5, 2.0, 3.0), 27), ((0.0, 2.0), 23), ((0.0, 1.0, 2.0, 3.0), 22), ((0.0, 1.5, 2.5, 3.0), 21), ((0.0, 2.0, 2.5, 3.0), 19), ((0.0, 0.5, 1.5, 2.5, 3.0), 19), ((0.0, 1.0, 1.5, 2.5), 18)),
        ((-1, 318), (1, 242), (0, 201), (-2, 48), (2, 37), (3, 26), (-4, 20), (4, 19), (-3, 18), (5, 15), (-5, 14))),
    "country": (4.0, (((0.0, 0.5, 1.0, 1.5, 2.0, 3.0), 123), ((0.0, 1.0, 2.0, 3.0), 98), ((0.0, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5), 87), ((0.0, 2.0), 62), ((0.0, 1.0, 1.5, 2.0, 3.0, 3.5), 54), ((0.0, 1.0, 2.0), 54), ((0.0, 1.0, 2.0, 2.5, 3.0, 3.5), 54), ((0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0), 51), ((0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5), 43), ((0.0, 1.0, 2.0, 3.5), 40), ((0.0, 1.0), 40), ((0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 3.5), 33), ((0.0, 0.5, 1.0, 1.5, 2.0), 29), ((0.0, 1.0, 2.0, 3.0, 3.5), 25)),
        ((-1, 288), (1, 224), (-2, 161), (2, 129), (0, 102), (3, 38), (-3, 14), (4, 11), (-4, 8), (-5, 6), (5, 4))),
    # ragtime e klezmer: le battute vuote, che spesso stanno in un'altra voce, pesano meno
    "ragtime": (2.0, (((0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75), 131), ((0.0,), 25), ((0.0, 0.5, 1.0, 1.5), 50), ((0.0, 0.25, 0.5, 0.75, 1.25, 1.5, 1.75), 80), ((0.0, 1.0), 14), ((0.0, 0.25, 0.5, 0.75, 1.25, 1.5), 26), ((0.25, 0.5, 0.75, 1.0, 1.25, 1.75), 45), ((0.0, 1.5), 19), ((0.0, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75), 17), ((0.0, 1.0, 1.5), 16), ((0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 1.75), 15), ((0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5), 15), ((0.0, 0.25, 0.75, 1.0, 1.5), 40), ((0.0, 0.25, 0.5, 0.75, 1.0, 1.5), 14), ((0.0, 0.5, 0.75, 1.25, 1.5, 1.75), 13)),
        ((-1, 226), (1, 223), (0, 138), (-2, 119), (2, 106), (3, 44), (-3, 40), (-4, 19), (4, 18), (5, 15), (-5, 14))),
    "klezmer": (2.0, (((0.0, 0.5, 1.0, 1.5), 201), ((0.0,), 45), ((0.0, 1.0), 93), ((0.0, 0.5, 1.0), 63), ((0.5, 1.0, 1.5), 59), ((0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75), 44), ((0.0, 1.0, 1.5), 39), ((0.0, 1.5), 36), ((0.0, 0.5, 1.5), 22), ((0.0, 0.5), 21), ((0.0, 0.25, 0.75, 1.0, 1.25, 1.75), 17), ((0.5, 1.5), 11), ((0.0, 0.25, 0.5, 0.75, 1.0), 11), ((0.0, 0.5, 0.75, 1.0, 1.5), 10), ((0.0, 0.25, 0.5, 1.0, 1.5), 10)),
        ((-1, 340), (1, 249), (0, 170), (2, 75), (-2, 62), (3, 39), (-3, 26), (4, 12), (-4, 8), (5, 6), (-5, 5))),
    "flamenco": (3.0, (((0.0, 1.0, 2.0), 163), ((0.0, 0.5, 1.0, 1.5, 2.0, 2.5), 162), ((0.0,), 61), ((0.0, 1.0, 1.5, 2.0, 2.5), 54), ((0.0, 2.0), 42), ((0.0, 0.5, 1.0, 1.5, 2.0), 38), ((1.0, 1.5, 2.0, 2.5), 30), ((0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75), 27), ((1.0, 2.0), 24), ((0.0, 1.5, 2.0), 23), ((0.0, 2.0, 2.75), 20), ((0.0, 0.25, 0.75, 1.0, 1.25, 1.75, 2.0, 2.25, 2.75), 20), ((0.0, 1.0, 1.5, 2.0), 18), ((0.0, 0.5, 0.75, 1.0, 1.5, 1.75, 2.0, 2.5, 2.75), 16), ((0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5), 15), ((0.0, 1.0, 1.25, 1.5, 2.0, 2.5), 12)),
        ((0, 215), (-1, 265), (1, 225), (-2, 83), (2, 75), (3, 41), (-3, 27), (5, 19), (4, 18), (-5, 12), (7, 10))),
    # i passi da sessanta spiritual tradizionali, coi gradi vicini un po' piu' spesso; i ritmi hanno in piu' le sincopi del canto di chiesa
    "gospel": (4.0, (((0.0, 2.0), 150), ((0.0, 1.0, 1.5, 2.5), 130), ((0.0, 0.5, 1.5, 2.0), 110), ((0.5, 1.0, 1.5, 2.5), 100), ((0.0, 1.0, 2.0, 3.0), 67), ((0.0, 1.5, 2.0, 3.0), 90), ((0.0, 2.0, 3.0), 60), ((1.0, 2.0, 3.0), 40), ((1.0, 1.5, 2.0, 3.0), 60), ((0.0, 1.5), 50)),
        ((0, 225), (-1, 300), (1, 240), (2, 90), (-2, 90), (3, 35), (-3, 27), (-4, 19), (4, 17), (5, 9), (-5, 5))),
    # la rumba e la salsa: i ritmi sono quelli della clave e del tresillo, i passi da una ventina di brani liberi
    "rumba": (4.0, (((0.0, 0.5, 1.0, 1.5, 2.5, 3.0), 120), ((0.5, 1.0, 1.5, 2.5, 3.0), 120), ((0.0, 0.75, 1.5, 2.0, 2.75, 3.0), 90), ((0.0, 1.5, 3.0), 90), ((0.0, 0.5, 1.5, 2.0, 3.0), 90), ((0.0, 1.0, 1.5, 2.5), 80), ((0.5, 1.0, 1.5, 2.0), 80), ((0.0, 0.5, 0.75, 1.5, 2.0, 2.5, 3.0), 60), ((0.0, 1.5), 60)),
        ((0, 270), (-1, 260), (1, 190), (-2, 80), (2, 80), (3, 30), (-3, 28), (4, 14), (-4, 10))),
    "salsa": (8.0, (((0.0, 1.0, 1.5, 2.5, 3.0, 4.5, 5.0, 6.0), 110), ((0.5, 1.0, 1.5, 2.5, 3.0, 5.0, 5.5, 6.0), 110), ((0.0, 0.5, 1.5, 2.0, 3.0, 5.0, 6.0), 100), ((1.0, 1.5, 2.5, 3.0, 4.0, 4.5, 5.5, 6.0), 90), ((0.0, 1.5, 3.0, 5.0, 6.0), 90), ((0.0, 1.0, 1.5, 2.5, 4.5, 5.5), 80), ((0.5, 1.5, 2.0, 2.5, 3.0, 5.0, 6.0), 70), ((1.0, 2.0, 2.5, 3.0, 5.0, 5.5), 60)),
        ((0, 290), (-1, 210), (1, 170), (-2, 96), (2, 93), (-3, 36), (3, 30), (4, 20), (-4, 14))),
}
# otto battute: la stessa lettera e' la stessa battuta, "A" e' la "a" un grado sotto, "o" e "z" sono le cadenze aperta e chiusa
FORMS = ("abacabdz", "abacabdz", "ababcdez", "abcoabcz", "abcoabdz", "aabcaabz", "abaoabaz", "aAboaabz", "abcdaAez")
# i generi con una forma loro: nel gospel il solista si ferma e il coro risponde, nella salsa la strofa e il coro stanno in otto battute
OWN_FORMS = {"gospel": ("aobodoaz", "aoaobdcz", "aobcaodz", "abcoabdz"), "salsa": ("aabzaacz", "abazabaz", "aAbzaAcz", "abczabdz"),
             "rumba": ("aabcaabz", "aAboaAbz", "abaoabaz", "abacabdz"), "flamenco": ("abAoabcz", "aAboaAcz", "abcoabdz", "aabcaabz")}
# dove la casa del canto e' il quinto grado della tonalita' minore (il modo frigio di dominante): l'accordo di casa e' quello di dominante
FIFTH_HOME = ("klezmer", "flamenco", "rumba")
# la battuta di cadenza: un colpo o due, poi il respiro
CLOSES = {"polka": ((0.0, 0.5, 1.0), (0.0, 1.0)), "marcia": ((0.0, 1.0, 2.0), (0.0, 2.0)), "country": ((0.0, 1.0, 2.0), (0.0, 1.0)),
          "balcanico78": ((0.0, 1.5), (0.0,)), "tarantella": ((0.0, 1.5), (0.0, 1.0, 1.5)),
          "ragtime": ((0.0, 0.5, 1.0), (0.0, 1.0)), "klezmer": ((0.0, 1.0), (0.0, 0.5, 1.0)), "gospel": ((0.0, 1.0), (0.0, 0.5, 1.5), (0.0, 1.5)), "flamenco": ((0.0,), (0.0, 1.0)),
          "rumba": ((0.0, 0.5, 1.5), (0.0, 1.5)), "salsa": ((0.0, 1.0, 1.5, 2.5, 3.0), (0.5, 1.5, 3.0), (0.0, 1.5, 3.0))}


def _pick(rng: random.Random, table):
    return rng.choices([x for x, _w in table], [w for _x, w in table])[0]


def _walk(rng: random.Random, moves, at: int, n: int, low: int, high: int, land: Optional[int] = None) -> list:
    """'n' gradi a partire da 'at', coi passi contati; con 'land' l'ultimo e' quello."""
    out = [at]
    for k in range(1, n):
        left = n - 1 - k
        tries = (_pick(rng, moves) for _try in range(12))
        step = next((s for s in tries if low <= at + s <= high and (land is None or abs(at + s - land) <= 2 * left)), 0 if land is None else (land > at) - (land < at))
        at += step
        out.append(at)
    if land is not None:
        out[-1] = land
    return out


def tune(kind: str, name: str, upper: bool) -> list:
    """Le sedici battute del tema: [[(inizio, durata, grado)]]; la seconda meta' e' la prima, con la cadenza che chiude."""
    rng = random.Random(name)
    unit, rhythms, moves = COUNTS[kind]
    low, high = (3, 12) if upper else (0, 9)
    seat = rng.choice((7, 9, 7, 11)) if upper else rng.choice((4, 2, 4, 7))
    form, bars, made, at = rng.choice(OWN_FORMS.get(kind, FORMS)), [], {}, seat
    lively = [r for r in rhythms if len(r[0]) > 1] or rhythms
    for k, ch in enumerate(form):
        if ch in "oz":
            times = rng.choice(CLOSES.get(kind, ((0.0,), (0.0, 1.0), (0.0, 2.0))))
            goal = (7 if upper else rng.choice((0, 7))) if ch == "z" else (8 if upper else 4)
            start = max(low, min(high, goal + rng.choice((2, 1, -1))))
            made[ch] = (times, _walk(rng, moves, start if len(times) > 1 else goal, len(times), low, high, goal))
        elif ch not in made and ch != "A":
            times = _pick(rng, lively if ch == "a" else rhythms)
            fresh = max(low, min(high, at + _pick(rng, moves)))
            made[ch] = (times, _walk(rng, moves, seat if ch == "a" else fresh, len(times), low, high))
        times, line = made["a" if ch == "A" else ch]
        line = [g - 1 for g in line] if ch == "A" else line
        at = line[-1]
        cadence = ch in "oz"
        stop = min(unit - (0.5 if cadence else 0.0), times[-1] + 2.0 if kind == "salsa" else unit)
        bars.append([(t, (times[i + 1] if i + 1 < len(times) else stop) - t, g) for i, (t, g) in enumerate(zip(times, line))])
    half = [list(b) for b in bars]
    if "o" not in form:                                      # la prima volta resta sospesa
        t, d, _g = half[-1][-1]
        half[-1][-1] = (t, d, 8 if upper else 4)
    return half + bars


def _fitted(notes: list, plan: dict, harmony, scale, home: int, tonic: int, bar: float, loose: bool = False) -> list:
    """Il canto coi passi scritti: fra le note che stanno bene sull'accordo, la linea che si muove come i gradi di 'plan' {inizio: grado}.
    Sulla battuta note dell'accordo; sugli altri battiti, dove suona l'accompagnamento, mai a un semitono da una di loro
    ('loose': le note brevi si', dove il passo di semitono sopra la casa e' il suono del modo)."""
    from .newwave import _pcs, _scale_on
    rows = []
    for t, d, p, _mark in notes:
        span = harmony.chord_at(t)
        pcs = set(_pcs(span))
        near = set(_scale_on(sorted(pcs), scale)) | pcs
        if t % bar < 1e-6 or d >= 1.5:
            near = pcs
        elif (t % 1 < 1e-6 or int(t + d - 1e-6) > int(t)) and not (loose and d <= 0.5):
            near = {pc for pc in near if pc in pcs or not {(pc + 1) % 12, (pc - 1) % 12} & pcs}
        if d >= 0.5 or t % 1 < 1e-6:
            near = near - ({(span.root_pc + 6) % 12} - pcs)
        goal = home + _degree(scale, tonic, plan[t]) if t in plan else p
        rows.append([p] if t not in plan else [m for m in range(max(harmony.low, goal - 5), min(harmony.high, goal + 5) + 1) if m % 12 in near] or [p])

    def steps(a: int, b: int) -> float:                      # quanti gradi fra due altezze, contati sulla scala
        low, high = min(a, b), max(a, b)
        n = sum(1 for m in range(low + 1, high + 1) if m % 12 in scale)
        return (n if n or a == b else 0.5) * (1 if b >= a else -1)

    best = {m: (0.5 * abs(m - (home + _degree(scale, tonic, plan.get(notes[0][0], 0)))), [m]) for m in rows[0]}
    for k in range(1, len(notes)):
        t0, t = notes[k - 1][0], notes[k][0]
        wish = plan[t] - plan[t0] if t in plan and t0 in plan else None
        goal = home + _degree(scale, tonic, plan[t]) if t in plan else None
        now = {}
        for m in rows[k]:
            here = 0.12 * abs(m - goal) if goal is not None else 0.0
            cost, line = min((c + (abs(steps(a, m) - wish) + (0.8 if a == m and wish else 0.0) if wish is not None else 0.0), way) for a, (c, way) in best.items())
            now[m] = (cost + here, [*line, m])
        best = now
    line = min(best.values())[1]
    return [(t, d, m, mark) for (t, d, _p, mark), m in zip(notes, line)]


def old_notes(kind: str, name: str, harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
              comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'kind': il genere; 'name': il nome del tema, lo stesso in tutto il brano."""
    role = role.partition("/")[0]
    upper = role in ("chorus", "end", "loop", "solo")
    unit, cell = COUNTS[kind][0], 2 * bar_beats
    song = tune(kind, f"{name}/antichi/{kind}/{upper}/{role in ('bridge', 'solo')}", upper)
    ring = role == "end"
    stop = total - bar_beats if ring else total
    n = max(1, int(round(stop / unit)))
    order = [song[k % 16] for k in range(n)]
    if n > 1:
        order[-1] = song[7] if role == "verse" and n % 16 == 8 else song[15]
    per = int(round(cell / unit))
    plan = [[(j * unit + t, d, g) for j, bar in enumerate(order[k:k + per]) for t, d, g in bar] for k in range(0, n, per)]
    scale = _seven(scale_pcs, tonic)
    if kind in FIFTH_HOME and (tonic + 4) % 12 not in scale:
        tonic = (tonic + 7) % 12
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan, stop, lift, 0, ring and kind != "balcanico78",
                                cell=cell, bar=bar_beats)
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 55 + (tonic - 55) % 12                            # la stessa tonica di casa di 'sing'
    while home + 15 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    written = {k * cell + t: g for k, figure in enumerate(plan) for t, _d, g in figure if k * cell + t < stop - 1e-6}
    return (_fitted(made, written, harmony, scale, home, tonic, bar_beats, kind in FIFTH_HOME) if made else made, harmony, *rest)
