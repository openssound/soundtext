"""Il lo-fi dei brani rapidi: il giro di quattro battute al pianoforte elettrico, la batteria pigra e poche note sopra.

- gli accordi (con settime e none) arrivano sul battere e si ripetono appena in ritardo, mai due volte uguali di fila;
- la batteria ha cassa e rullante molli, il colpo in piu' prima del terzo tempo, i fantasmi piano; ogni tanto si ferma mezza battuta;
- il basso sta con la cassa, tiene la nota e sale all'ottava in fondo al giro;
- la melodia dice una frase di due battute e tace per due; la seconda parte ne ha un'altra, piu' alta; a meta' la batteria esce e
  restano gli accordi e la melodia.

Prima la melodia suonava senza respiri, coperta dal basso, e il giro tornava identico dall'inizio alla fine.
"""

import random
from typing import Dict, Optional, Tuple

from .insieme import kindred, led
from .marcia import within
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven, _voicing

CELL = 8.0
# le frasi: (la domanda, la sua variazione), su due battute; le altre due tacciono
FIRST = (
    (((0, 1, 4), (1, .5, 5), (1.5, 1.5, 7), (3.5, .5, 6), (4, 1, 5), (5, .5, 4), (5.5, 1.5, 3)), ((0, 1, 4), (1, .5, 5), (1.5, 1.5, 7), (3.5, .5, 8), (4, .5, 7), (4.5, .5, 6), (5, 1.5, 5))),
    (((0, 1.5, 2), (1.5, .5, 3), (2, .5, 4), (2.5, 2, 5), (5, .5, 4), (5.5, 1.5, 3)), ((0, 1.5, 2), (1.5, .5, 3), (2, .5, 4), (2.5, 2, 7), (4.5, .5, 6), (5, .5, 5), (5.5, 1.5, 4))),
    (((0, 1.5, 7), (1.5, .5, 6), (2, 1, 5), (3.5, .5, 4), (4, 1, 3), (5, 1.5, 2)), ((0, 1.5, 7), (1.5, .5, 8), (2, 1, 7), (3.5, .5, 6), (4, 1, 5), (5, 1.5, 4))),
    (((.5, 1, 4), (1.5, .25, 5), (1.75, .25, 4), (2, 1.5, 3), (4, .5, 2), (4.5, .5, 1), (5, 1.5, 2)), ((.5, 1, 4), (1.5, .25, 5), (1.75, .25, 6), (2, 1.5, 7), (4, .5, 7), (4.5, .5, 6), (5, 1.5, 5))),
)
SECOND = (
    (((0, .5, 7), (.5, 1, 9), (1.5, .5, 8), (2, 1.5, 7), (4, .5, 6), (4.5, .5, 7), (5, 2, 8)), ((0, .5, 7), (.5, 1, 9), (1.5, .5, 10), (2, 1.5, 9), (4, 1, 8), (5, 1.5, 7))),
    (((0, 1, 9), (1, .5, 8), (1.5, 1, 7), (3, .5, 6), (3.5, .5, 5), (4, 2, 6)), ((0, 1, 9), (1, .5, 10), (1.5, 1, 11), (3, .5, 10), (3.5, .5, 9), (4, .5, 8), (4.5, 2, 7))),
    (((0, 1.5, 7), (1.5, .5, 7), (2, .5, 8), (2.5, 1.5, 9), (4.5, .5, 8), (5, .5, 7), (5.5, 1.5, 6)), ((0, 1.5, 7), (1.5, .5, 8), (2, .5, 9), (2.5, 1.5, 10), (4, .5, 9), (4.5, .5, 8), (5, 2, 7))),
)
# gli accordi: (sedicesimo, durata, "t" tutto l'accordo, "a" le note alte, "b" la piu' bassa); una figura per le battute dispari e una per le pari
CHOPS = ((((0, 6, "t"), (7, 5, "a"), (14, 2, "b")), ((0, 4, "t"), (6, 8, "t"))), (((0, 10, "t"), (11, 3, "a")), ((0, 3, "b"), (3, 7, "t"), (12, 4, "a"))),
         (((2, 8, "t"), (11, 5, "a")), ((0, 6, "t"), (6, 2, "b"), (10, 5, "t"))))
# la cassa di due battute (il basso la segue) e i fantasmi del rullante
KICKS = (((0, 7, 10), (0, 6, 10)), ((0, 10), (0, 3, 10)), ((0, 5, 10), (0, 7, 11)), ((0, 8, 11), (2, 10)))
GHOSTS = ((7, 15), (9, 14), (6, 15), (11,))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: le due parti, la pausa senza batteria e la ripresa."""
    first, second, rest = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["pause"], "bridge", 4)
    body = ([first], [first, second], [first, second, rest, second], [first, second, rest, first, second], [first, second, first, rest, second, first, second],
            [first, second, first, rest, second, first, rest, second, first, second])
    return [(names["intro"], "intro", 4), *min(body, key=lambda b: abs(sum(n for *_names, n in b) + 8 - target)), (names["end"], "end", 4)]


def lazy_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la parte e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    cells, part = max(1, int(round(total / CELL))), "prima" if role in ("verse", "bridge") else "seconda"
    ask, again = kindred(random.Random(f"{theme}/lofi/{part}").choice(FIRST if part == "prima" else SECOND), f"{theme}/lofi/{part}", ways=("pari", "volta", "unito"))
    tail = tuple(n for n in again if n[0] >= 4)
    plan = [(ask if k % 4 == 0 else again) if k % 2 == 0 else tuple((s, d, g) for s, d, g in tail) if (turn or part == "seconda") and k % 4 == 3 else () for k in range(cells)]
    scale = _seven(scale_pcs, tonic)
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, 0, role == "end")
    return (led(made, harmony, scale, pull=0.9, pure=0.5), harmony, *rest)


# ------------------------------------------------------------ la stanza

def drums(bars: int, role: str, seed: int, down: int, turn: int = 0, ring: bool = False) -> dict:
    """Cassa e rullante molli, i piatti chiusi a crome che respirano; una battuta su otto la batteria si ferma a meta'."""
    song, rng = random.Random(f"{seed}/lofi/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/lofi")
    kicks, ghosts = song.choice(KICKS), song.choice(GHOSTS)
    cells: Dict[int, Tuple[int, str, int]] = {}
    stops = ((15,), (13, 15), (10, 15), (14, 15))[(song.randrange(4) + turn) % 4]             # come si riparte dopo la mezza battuta ferma
    snare = "rimshot" if role == "verse" and not turn else "snare"
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (4, "kick", 70)
            break
        half = bar % 8 == 7 and role in ("verse", "chorus", "loop")
        for i in range(16):
            if half and i >= 8:
                if i in stops:
                    cells[16 * bar + i] = (1, "snare" if i != 10 else "kick", (58 if i == 15 else 46) - down)
                continue
            names, velocity = [], 0
            if i in kicks[bar % 2]:
                names, velocity = ["kick"], 92 if i == 0 else 80
            if i in (4, 12):
                names.append(snare)
                velocity = max(velocity, 84)
            if i in ghosts and bar % 2 and role != "verse":
                names.append("snare")
                velocity = max(velocity, 34)
            if i % 2 == 0 and i not in (14,):
                names.append("hihat")
                velocity = velocity or (58 if i % 4 == 0 else 46)
            if i == 14 and bar % 4 == 1 and role != "verse":
                names.append("hihat_open")
                velocity = velocity or 48
            if names:
                cells[16 * bar + i] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", max(22, velocity + rng.randint(-4, 4) - down))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    bars, sung = int(round(total / 4.0)), _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "end", "loop", "fade")
    down = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 4)
    stop, out = total - 4.0 if ring else total, {}
    chop = random.Random(f"{c['seeds']['comp']}/lofi").choice(CHOPS)
    kicks = random.Random(f"{c['seeds']['drums']}/lofi/batteria").choice(KICKS)
    brng = random.Random(f"{c['seeds']['bass']}/lofi")

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6] + [(stop, 4.0, final(_span_at(chords, stop)), 74)]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, 16) if events else ""

    if free("comp"):
        events = []
        for bar in range(bars):
            figure = chop[bar % 2] if role not in ("bridge", "intro") else ((0, 2, "b"), (2, 2, "m"), (4, 12, "t")) if bar % 2 == 0 else ((0, 6, "t"), (8, 8, "t"))
            if bar % 8 == 7 and loud:                        # in fondo al giro l'accordo si ferma con la batteria
                figure = ((0, 7, "t"),)
            for slot, dur, which in figure:
                t = 4.0 * bar + slot / 4.0
                span = _span_at(chords, t)
                notes = _voicing(span, 52)
                notes = notes if which == "t" else notes[:1] if which == "b" else notes[1:2] if which == "m" else notes[-2:]
                until = min([s.start_beat for s in chords if s.start_beat > t + 1e-6] or [total])
                events.append((t, min(dur / 4.0, until - t), notes, 84 - down - (0 if slot == 0 else 8)))
        out["comp"] = line("comp", _clear(events, sung), lambda span: _voicing(span, 52))
    if free("comp2"):                                        # il tappeto: solo dalla seconda parte, una nota o due
        events = [(4.0 * b, 4.0, _voicing(_span_at(chords, 4.0 * b), 60)[:2], 66 - down) for b in range(bars)] if loud or role == "bridge" or turn else []
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _voicing(span, 60)[:2]) if events else ""
    if free("bass"):
        events, lift_at = [], brng.choice((14, 13, 11))
        for bar in range(bars) if role not in ("intro", "bridge") else ():
            slots = kicks[bar % 2]
            if bar % 8 == 7 and not ring:
                slots = slots[:1]
            for k, slot in enumerate(slots):
                t = 4.0 * bar + slot / 4.0
                span = _span_at(chords, t)
                root = _at(span.root_pc, 31)
                fifth = _at((span.root_pc + 7) % 12, 31) if (span.root_pc + 7) % 12 in _pcs(span) else root
                until = 4.0 * bar + (slots[k + 1] if k + 1 < len(slots) else 12 if bar % 8 != 7 else 7) / 4.0
                events.append((t, max(0.5, until - t - (0.25 if k else 0)), [root if k != 1 or bar % 4 != 2 else fifth], 92 - down - 4 * (k > 0)))
            if bar % 4 == 3 and bar % 8 != 7:
                t = 4.0 * bar + lift_at / 4.0
                events.append((t, 4.0 * (bar + 1) - t, [_at(_span_at(chords, t).root_pc, 31) + 12], 84 - down))
        out["bass"] = line("bass", sorted(events, key=lambda e: e[0]), lambda span: [_at(span.root_pc, 31)]) if events else ""
    for part, low in (("horn", 55), ("pad", 48)):            # lo strato in piu' di certe atmosfere: tenuto e piano
        if free(part):
            events = [(4.0 * b, 4.0, _voicing(_span_at(chords, 4.0 * b), low)[:2], 60 - down) for b in range(bars)] if loud else []
            out[part] = line(part, _clear(events, sung), lambda span, low=low: _voicing(span, low)[:2]) if events else ""
    if free("drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, turn + c.get("_lap", 0), ring), bars) if role not in ("bridge", "intro") else ""
    return out
