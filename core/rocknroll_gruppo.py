"""Il gruppo del rock'n'roll dei brani rapidi: il basso boogie, la chitarra a due corde, il pianoforte a martello.

- il basso cammina sul boogie (fondamentale, terza, quinta, sesta, settima e ritorno), e nell'ultimo ritornello raddoppia le crome;
- la chitarra fa la figura a due corde, fondamentale e quinta poi sesta; l'organo tiene la terza e la settima;
- il pianoforte nella strofa segna i levare, nel ritornello martella gli accordi a crome in alto, e riempie i vuoti della voce.

Prima il pianoforte e il basso battevano i quarti da capo a fondo, con qualche colpo tolto a caso, e la settima dell'accordo urtava
a un semitono la sesta del canto.
"""

import random
from typing import Dict, List

from .insieme import free_part, until_change, writer
from .newwave import _at
from .rock import _span_at
from .soul import _clear

BAR = 4.0
VERSE_HITS = (
    ((0.0, 0.5, 78), (1.0, 0.5, 92), (2.5, 0.5, 84), (3.0, 0.5, 92)),
    ((0.0, 0.5, 80), (1.0, 0.5, 92), (1.5, 0.5, 82), (3.0, 0.5, 92)),
    ((0.0, 0.5, 80), (1.5, 0.5, 90), (3.0, 0.5, 90), (3.5, 0.5, 82)),
)
# le risposte del pianoforte nei vuoti: terze che scendono, in semitoni sopra la fondamentale ("b" la terza che scivola)
LICKS = (
    ((0.0, (12, 16)), (0.5, (12, 16)), (1.0, (9, 12)), (1.5, (7, 10)), (2.0, (4, 7))),
    ((0.0, (7, 12)), (0.5, (9, 12)), (1.0, (7, 12)), (1.5, (9, 12)), (2.0, (7, 12))),
    ((0.0, (3, 7)), (0.5, (4, 7)), (1.0, (7, 12)), (1.5, (4, 7)), (2.0, (7, 12))),
)


def _third(span) -> int:
    return span.third or 4


def _hand(span, low: int) -> List[int]:
    """La triade stretta da 'low' in su."""
    return sorted(_at(span.root_pc + s, low) for s in (0, _third(span), 7))


def bass_line(chords, total: float, velocity: int, double: bool) -> list:
    """Il boogie: su e giu' per l'accordo finche' dura; nell'ultimo quarto prima del cambio un passo verso la fondamentale dopo."""
    out, t, since = [], 0.0, 0.0
    while t < total - 1e-6:
        span = _span_at(chords, t)
        low, third = _at(span.root_pc, 31), _third(span)
        since = t - span.start_beat if span.start_beat <= t else 0.0
        walk = (0, third, 7, 9, 10 if third == 4 else 12, 9, 7, third)
        pitch = low + walk[int(round(since)) % 8]
        change = until_change(chords, t, total)
        if since >= 1 and abs(change - t - 1.0) < 1e-6 and change < total - 1e-6:
            goal = _at(_span_at(chords, change).root_pc, 31)
            pitch = min((goal - 2, goal + 2), key=lambda p: (abs(p - low - walk[int(round(since)) - 1 & 7]), p))
            pitch = pitch if pitch >= 28 else goal + 2
        accent = velocity - (0 if t % BAR < 1e-6 else 5)
        out += [(t, 0.5, [pitch], accent), (t + 0.5, 0.5, [pitch], accent - 12)] if double else [(t, 1.0, [pitch], accent)]
        t += 1.0
    return out


def boogie(chords, total: float, velocity: int, full: bool) -> list:
    """La chitarra a due corde: quinta, quinta, sesta, sesta; col ritornello anche la settima."""
    out = []
    for bar in range(int(round(total / BAR))):
        for k in range(8):
            t = BAR * bar + k / 2.0
            span = _span_at(chords, t)
            low, major = _at(span.root_pc, 40), _third(span) == 4
            top = (7, 7, 9, 9, 10, 10, 9, 9)[k] if full and bar % 2 else (7, 7, 9, 9)[k % 4]
            out.append((t, 0.5, [low, low + (top if major else 7)], velocity - (0 if k % 2 == 0 else 9)))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, ring: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione. La batteria resta quella del genere; 'ring': il brano finisce qui."""
    from .bigband import _gaps, _melody_notes
    sung, bars = _melody_notes(bodies.get("melody") or "") or [], int(round(total / BAR))
    song = random.Random(f"{c['seeds']['comp']}/rocknroll/gruppo")
    hits, lick = song.choice(VERSE_HITS), song.sample(LICKS, 2)
    loud, down = role in ("chorus", "end", "loop"), {"light": 5, "normal": 2}.get(level, 0)
    line = writer(c, sung, chords, total, total - BAR if ring else total, 8, ((0.0, 0.5, 104), (0.5, 0.5, 106), (1.0, 3.0, 114)))
    out: Dict[str, str] = {}
    if free_part(c, "bass") and bodies.get("bass"):
        out["bass"] = line("bass", bass_line(chords, total, 102 - down, last_chorus), lambda span: [_at(span.root_pc, 31)])
    if free_part(c, "comp2") and bodies.get("comp2"):
        if "Guitar" in c["instruments"]["comp2"]:
            events = boogie(chords, total, 88 - down, loud)
        else:                                                # l'organo: la terza e la settima, tenute
            events, t = [], 0.0
            while t < total - 1e-6:
                span, end = _span_at(chords, t), until_change(chords, t, total)
                stop = min(end, t + BAR)
                events.append((t, stop - t, [_at(span.root_pc + _third(span), 52), _at(span.root_pc + 10, 52)], 80 - down))
                t = stop
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _hand(span, 52))
    if free_part(c, "comp") and bodies.get("comp"):
        events, busy = [], []
        if role in ("verse", "chorus", "end") and (turn or loud):      # la risposta nei vuoti, dalla seconda strofa
            for n, (a, b) in enumerate(g for g in _gaps(sung, total, BAR) if g[1] - g[0] >= 2.5 - 1e-6):
                if loud and n % 2:
                    continue
                root = _at(_span_at(chords, a).root_pc, 60)
                for start, steps in lick[n // (2 if loud else 1) % 2]:
                    minor = _third(_span_at(chords, a)) == 3
                    notes = [root + (3 if minor and s == 4 else 15 if minor and s == 16 else s) for s in steps]
                    if _span_at(chords, a + start) is _span_at(chords, a):
                        events.append((a + start, 0.5, notes, 92 - down))
                busy.append((a, a + 2.5))
        for bar in range(bars):
            t0 = BAR * bar
            figure = [(k / 2.0, 0.5, 92 if k % 4 == 2 else 80 if k % 2 == 0 else 72) for k in range(8)] if loud else hits
            for start, dur, velocity in figure:
                t = t0 + start
                if not any(a <= t < b for a, b in busy):
                    events.append((t, dur, _hand(_span_at(chords, t), 64 if loud else 57), velocity - down))
        out["comp"] = line("comp", _clear(events, sung), lambda span: _hand(span, 60))
    return out
