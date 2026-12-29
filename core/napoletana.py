"""La canzone napoletana dei brani rapidi: la strofa in minore, il ritornello che si apre in maggiore, il mandolino e la chitarra.

Le proporzioni vengono da canzoni napoletane dell'Ottocento e del primo Novecento, libere da ogni diritto, misurate battuta per battuta:
circa tre note per battuta, sei passi su dieci per gradi e quasi due su dieci ribattuti, un'ottava e poco piu' di ambito; la frase
parte spesso dopo il battere e si posa sul terzo tempo. I temi sono nuovi.

  - la strofa sta bassa e racconta; il ritornello sale all'acuto e ci resta, sulla stessa tonica ma in maggiore;
  - la chitarra tiene l'habanera o l'arpeggio; il mandolino, quando ha il tema, tremola ogni nota tenuta, e quando accompagna tremola
    una terza o una sesta sotto le note lunghe e risponde in fondo ai versi;
  - la nota lunga che sale prende la vicina di sopra, come la voce che si appoggia.

I gradi si contano sulla scala (0 = la tonica, 7 = l'ottava); ogni figura dura due battute.
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, guests, kindred, led, until_change, writer, with_octave
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
VERSE = (
    (((.5, .5, 4), (1, .5, 4), (1.5, .5, 5), (2, 1.5, 4), (3.5, .5, 2), (4, 1, 3), (5, 1, 2), (6, 1.5, 1)),
     ((.5, .5, 1), (1, .5, 1), (1.5, .5, 2), (2, 1.5, 3), (3.5, .5, 1), (4, 1, 2), (5, 1, 1), (6, 1.5, 0)),
     ((.5, .5, 4), (1, .5, 4), (1.5, .5, 5), (2, 1.5, 7), (3.5, .5, 5), (4, 1, 4), (5, 1, 3), (6, 1.5, 2)),
     ((.5, .5, 3), (1, .5, 2), (1.5, .5, 1), (2, 1.5, 4), (3.5, .5, 1), (4, 3, 0))),
    (((0, 1.5, 7), (1.5, .5, 6), (2, 1, 5), (3, 1, 4), (4, 1.5, 5), (5.5, .5, 4), (6, 1.5, 2)),
     ((0, 1.5, 4), (1.5, .5, 3), (2, 1, 2), (3, 1, 1), (4, 1.5, 3), (5.5, .5, 2), (6, 1.5, 1)),
     ((0, 1.5, 7), (1.5, .5, 8), (2, 1, 7), (3, 1, 5), (4, 1.5, 4), (5.5, .5, 5), (6, 1.5, 4)),
     ((0, 1, 3), (1, .5, 3), (1.5, .5, 2), (2, 1, 1), (3, 1, 4), (4, 3, 0))),
    (((1, .5, 2), (1.5, .5, 3), (2, 1, 4), (3, .5, 4), (3.5, .5, 4), (4, 2, 7), (6, .5, 6), (6.5, 1, 5)),
     ((1, .5, 4), (1.5, .5, 5), (2, 1, 4), (3, .5, 3), (3.5, .5, 2), (4, 3, 1)),
     ((1, .5, 2), (1.5, .5, 3), (2, 1, 4), (3, .5, 5), (3.5, .5, 7), (4, 2, 9), (6, .5, 8), (6.5, 1, 7)),
     ((1, .5, 5), (1.5, .5, 4), (2, 1, 3), (3, .5, 2), (3.5, .5, 1), (4, 3, 0))),
)
REFRAIN = (
    (((0, 2, 11), (2, 1, 10), (3, 1, 9), (4, 1.5, 9), (5.5, .5, 8), (6, 1.5, 7)), ((0, 1, 7), (1, .5, 8), (1.5, .5, 9), (2, 1, 10), (3, 1, 8), (4, 3, 9)),
     ((0, 2, 11), (2, 1, 12), (3, 1, 11), (4, 1.5, 10), (5.5, .5, 9), (6, 1.5, 9)), ((0, 1, 9), (1, .5, 8), (1.5, .5, 7), (2, 1, 6), (3, 1, 8), (4, 3, 7))),
    (((0, .5, 7), (.5, .5, 8), (1, 1, 9), (2, 2, 11), (4, 1, 11), (5, .5, 10), (5.5, .5, 9), (6, 1.5, 8)), ((0, .5, 6), (.5, .5, 7), (1, 1, 8), (2, 2, 10), (4, 1, 10), (5, .5, 9), (5.5, .5, 8), (6, 1.5, 9)),
     ((0, .5, 9), (.5, .5, 10), (1, 1, 11), (2, 2, 12), (4, 1, 11), (5, .5, 10), (5.5, .5, 9), (6, 1.5, 11)), ((0, 1, 10), (1, 1, 9), (2, 1, 8), (3, .5, 8), (3.5, .5, 6), (4, 3, 7))),
    (((1, 1, 11), (2, 1.5, 11), (3.5, .5, 9), (4, 1, 10), (5, 1, 9), (6, 1.5, 8)), ((1, 1, 10), (2, 1.5, 10), (3.5, .5, 8), (4, 1, 9), (5, 1, 8), (6, 1.5, 7)),
     ((1, 1, 11), (2, 1.5, 14), (3.5, .5, 12), (4, 1, 12), (5, 1, 11), (6, 1.5, 9)), ((1, .5, 9), (1.5, .5, 8), (2, 1.5, 11), (3.5, .5, 8), (4, 3, 7))),
)
VERSE += (
    (((0, .5, 4), (.5, .5, 5), (1, 1.5, 7), (2.5, .5, 6), (3, .5, 5), (3.5, .5, 4), (4, 1.5, 5), (5.5, .5, 3), (6, 1.5, 4)), ((0, .5, 3), (.5, .5, 4), (1, 1.5, 5), (2.5, .5, 4), (3, .5, 3), (3.5, .5, 2), (4, 3, 1)),
     ((0, .5, 4), (.5, .5, 5), (1, 1.5, 8), (2.5, .5, 7), (3, .5, 6), (3.5, .5, 5), (4, 1.5, 7), (5.5, .5, 5), (6, 1.5, 4)), ((0, .5, 3), (.5, .5, 2), (1, 1.5, 4), (2.5, .5, 2), (3, 1, 1), (4, 3, 0))),
    (((.5, .5, 0), (1, .5, 2), (1.5, .5, 4), (2, 2, 7), (4.5, .5, 7), (5, .5, 6), (5.5, .5, 5), (6, 1.5, 4)), ((.5, .5, 1), (1, .5, 3), (1.5, .5, 5), (2, 2, 4), (4.5, .5, 3), (5, .5, 2), (5.5, .5, 3), (6, 1.5, 1)),
     ((.5, .5, 2), (1, .5, 4), (1.5, .5, 7), (2, 2, 9), (4.5, .5, 8), (5, .5, 7), (5.5, .5, 5), (6, 1.5, 7)), ((.5, .5, 5), (1, .5, 4), (1.5, .5, 3), (2, 1, 4), (3, 1, 1), (4, 3, 0))),
)
REFRAIN += (
    (((0, 3, 9), (3, .5, 8), (3.5, .5, 7), (4, 1, 8), (5, 1, 10), (6, 1.5, 9)), ((0, 3, 8), (3, .5, 7), (3.5, .5, 6), (4, 1, 7), (5, 1, 9), (6, 1.5, 8)),
     ((0, 3, 11), (3, .5, 12), (3.5, .5, 11), (4, 1, 10), (5, 1, 9), (6, 1.5, 11)), ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 8), (4, 3, 7))),
    (((0, 1.5, 7), (1.5, .5, 9), (2, 2, 11), (4, 1.5, 12), (5.5, .5, 11), (6, 1.5, 9)), ((0, 1.5, 8), (1.5, .5, 10), (2, 2, 12), (4, 1.5, 11), (5.5, .5, 10), (6, 1.5, 9)),
     ((0, 1.5, 9), (1.5, .5, 11), (2, 2, 14), (4, 1.5, 12), (5.5, .5, 11), (6, 1.5, 11)), ((0, 1, 10), (1, .5, 9), (1.5, .5, 8), (2, 1, 9), (3, 1, 8), (4, 3, 7))),
)
# la chitarra: (inizio, durata, "b" il basso, "q" la quinta, "a" l'accordo o la sua nota)
GUITAR = (((0, 1.5, "b"), (1.5, .5, "a"), (2, 1, "q"), (3, 1, "a")), ((0, 1, "b"), (1, 1, "a"), (2, 1, "q"), (3, 1, "a")),
          ((0, .5, "b"), (.5, .5, 0), (1, .5, 1), (1.5, .5, 2), (2, .5, "q"), (2.5, .5, 0), (3, .5, 2), (3.5, .5, 1)),
          ((0, 1.5, "b"), (1.5, .5, "a"), (2, .5, "q"), (2.5, .5, "a"), (3, 1, "a")),
          ((0, .5, "b"), (.5, .25, 0), (.75, .25, 1), (1, .5, 2), (1.5, .5, 1), (2, .5, "q"), (2.5, .25, 0), (2.75, .25, 1), (3, .5, 2), (3.5, .5, 1)),
          ((0, 1, "b"), (1, .5, "a"), (1.5, .5, "a"), (2, 1, "q"), (3, .5, "a"), (3.5, .5, "a")))
# la strofa e il ritornello, a coppie: la prima e' il miscuglio di sempre, le altre sono le varianti
PLAYING = (((0, 2), (0, 1)), ((2,), (3,)), ((4,), (0,)), ((0,), (5,)), ((2,), (5,)), ((4,), (3,)))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: l'introduzione del mandolino, le strofe, i ritornelli, l'acuto finale."""
    a, r, s = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["mandolin"], "solo", 8)
    body = {8: [r], 16: [a, r], 24: [a, a, r], 32: [a, r, a, r], 40: [a, a, r, a, r], 56: [a, a, r, a, a, r, r], 72: [a, a, r, r, s, a, a, r, r],
            96: [a, a, r, r, s, a, a, r, s, a, r, r]}
    head, tail = [(names["intro"], "intro", 4)], [(names["end"], "end", 4)]
    if target > 112:
        return [*head, *([a, a, r, r, s] * 40)[:(target - 8) // 8 - 1], r, *tail]
    if 15 <= target <= 21:                                   # un brano corto: senza introduzione, ma la strofa e il ritornello ci sono
        return [a, r, *tail]
    return [*head, *body[min(body, key=lambda n: abs(n + 8 - target))], *tail]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: la stessa tonica, in maggiore nel ritornello, nell'assolo e in fondo."""
    return 0, "major" if minor and sections[idx][1] in ("chorus", "end", "solo") else ""


def neapolitan_notes(name: str, harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                     comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'name' decide il tema; 'seed' per otto e' la strofa."""
    theme, turn = name, int(seed) % 8
    cells, low = max(1, int(round(total / CELL))), role in ("verse", "bridge")
    part = "strofa" if low else "ritornello"
    tune = kindred(random.Random(f"{theme}/napoletana/{part}").choice(VERSE if low else REFRAIN), f"{theme}/napoletana/{part}")
    plan = [tune[2], tune[3]] if role == "end" else [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    scale = _seven(scale_pcs, tonic)
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, turn if role == "verse" else 0, role == "end")
    return (led(made, harmony, scale, pull=0.9, pure=0.5), harmony, *rest)


# ------------------------------------------------------------ la chitarra, il mandolino, il basso

def _fingers(span) -> List[int]:
    return sorted(_at(pc, 53) for pc in _pcs(span)[:3])


def tremolo(chords, sung, total: float, scale, loud: bool, velocity: int, whole: bool) -> list:
    """Il mandolino: sotto le note lunghe del canto tremola a semicrome una terza o una sesta sotto; nei silenzi scende una scaletta."""
    from .bigband import _gaps
    out = []
    for t, d, p, _v in sung:
        if d >= (1.0 if loud else 1.5):
            pcs = _pcs(_span_at(chords, t))
            under = next((p - s for s in (3, 4, 8, 9, 5) if (p - s) % 12 in pcs and p - s >= 55), None)
            if under is not None:
                out.append((t, d, [under], velocity, "$trem"))
    for a, b in ([(0.0, total)] if whole else _gaps([(t, min(d, 2.0), p, v) for t, d, p, v in sung], total, 4.0)):
        n = int((min(b, a + 4.0) - a) * 2) if not whole else 0
        if n >= 3:
            pool = [m for m in range(62, 87) if m % 12 in scale]
            goal = _at(_span_at(chords, min(total - 0.5, a + (n - 1) / 2.0)).root_pc, 69)
            at = min(range(len(pool)), key=lambda k: abs(pool[k] - goal))
            out = [e for e in out if not a - 1e-6 <= e[0] < a + n / 2.0]
            out += [(a + k / 2.0, 0.5, [pool[min(len(pool) - 1, at + n - 1 - k)]], velocity - 2) for k in range(n)]
    return sorted(out, key=lambda e: e[0])


def plucked(sung: list) -> list:
    """Il tema al mandolino: le note tenute col tremolo, le altre pizzicate."""
    return [(t, d, [p], v, "$trem") if d >= 0.75 else (t, d, [p], v) for t, d, p, v in sung]


def leaning(sung: list, scale) -> list:
    """Il tema a chi ha fiato: la nota lunga raggiunta salendo si appoggia un attimo sulla vicina di sopra."""
    out, before = [], None
    for t, d, p, v in sung:
        above = next(p + k for k in (1, 2, 3) if (p + k) % 12 in scale or k == 3)
        if d >= 1.5 - 1e-6 and before is not None and 0 < p - before <= 5 and abs(d * 4 - round(d * 4)) < 1e-6 and above - p < 3:
            out += [(t, 0.25, [p], v), (t + 0.25, 0.25, [above], v - 8), (t + 0.5, d - 0.5, [p], v)]
        else:
            out.append((t, d, [p], v))
        before = p
    return out


def countersong(chords, sung, total: float, velocity: int) -> list:
    """Il violino sotto il mandolino: una nota lunga per accordo, la piu' vicina a quella di prima, sotto il tema."""
    out, t, want = [], 0.0, 67
    while t < total - 1e-6:
        stop = min(until_change(chords, t, total), t + 4.0)
        roof = min([p for a, b, p, _v in sung if a < stop - 1e-6 and t < a + b - 1e-6], default=84)
        pool = [m for m in range(57, 80) if m % 12 in _pcs(_span_at(chords, t)) and m < roof - 2] or [_at(_span_at(chords, t).root_pc, 57)]
        want = min(pool, key=lambda m: (abs(m - want), abs(m - 67)))
        out.append((t, stop - t, [want], velocity))
        t = stop
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Chi accompagna il canto. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _on_grid, _write
    from .marcia import within
    scale, sung, bars = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or [], int(round(total / 4.0))
    loud = role in ("chorus", "end", "loop", "solo")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 5)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((0.0, 4.0, 84),))
    out: Dict[str, str] = {}
    near = with_octave(sung, last_chorus)
    if free_part(c, "comp"):                                 # la chitarra: l'habanera o l'arpeggio nella strofa, piu' piena nel ritornello
        song = random.Random(f"{c['seeds']['comp']}/napoletana")
        soft, full = (GUITAR[song.choice(pair)] for pair in PLAYING[c["variants"][1] % len(PLAYING)])
        events = []
        for bar in range(bars):
            for s, d, what in (full if loud else soft):
                t = 4.0 * bar + s
                span = _span_at(chords, t)
                hand = _fingers(span)
                fifth = (span.root_pc + 7) % 12
                low = _at(fifth, 40) if what == "q" and fifth in _pcs(span) else _at(span.root_pc, 40)
                notes = [low] if what in ("b", "q") else hand if what == "a" else [hand[what]]
                events.append((t, min(d, until_change(chords, t, total) - t), notes, 84 - down - (0 if what in ("b", "q") else 9)))
        out["comp"] = line("comp", _clear(events, near), lambda span: [_at(span.root_pc, 40), *_fingers(span)])
    lead = "Guitar" in c["instruments"].get("melody", "")    # il mandolino ha il tema
    if free_part(c, "melody") and sung and _on_grid(sung, 0.25):
        out["melody"] = _write(within(plucked(sung) if lead else leaning(sung, scale), c["instruments"]["melody"], []), total, 16)
    if free_part(c, "comp2") and lead and role != "intro":   # e il violino canta sotto
        events = countersong(chords, sung, total, 62 - down) if turn or loud else []
        out["comp2"] = line("comp2", _clear(events, near), lambda span: [_at(span.root_pc, 67)]) if events else ""
    elif free_part(c, "comp2"):                              # il mandolino, o chi annuncia il ritornello
        events = tremolo(chords, sung, total, scale, loud, 74 - down, role == "intro") if turn or loud else []
        if role == "intro":                                  # annuncia il ritornello
            theme = f"{c['seeds']['melody']}/{c['variants'][4]}" if c["variants"][4] else f"{c['seeds']['melody'] % 2 ** 27}"
            tune = kindred(random.Random(f"{theme}/napoletana/ritornello").choice(REFRAIN), f"{theme}/napoletana/ritornello")
            home, degrees = _at(tonic, 60), sorted((p - tonic) % 12 for p in scale)
            events = []
            for s, d, g in tune[2] + tuple((8.0 + s, d, g) for s, d, g in tune[3]):
                if s >= total - 1e-6:
                    continue
                pitch = home + 12 * (g // 7) + degrees[g % 7]
                pcs = _pcs(_span_at(chords, s))
                pitch = min((m for m in range(60, 87) if m % 12 in (pcs if d >= 1 or s % 4 == 0 else scale)), key=lambda m: abs(m - pitch))
                shake = ("$trem",) if d >= 1 and "Guitar" in c["instruments"]["comp2"] else ()
                events.append((s, d, [pitch], 80 - down, *shake))
        out["comp2"] = line("comp2", _clear(events, near), lambda span: [_at(span.root_pc, 67)]) if events else ""
    if free_part(c, "bass"):
        events = []
        for t in range(0, int(round(total)), 2):
            span = _span_at(chords, float(t))
            fifth = (span.root_pc + 7) % 12
            half = t % 4 and fifth in _pcs(span) and not any((p - fifth) % 12 == 6 for a, b, p, _v in sung if a < t + 2 and a + b > t)
            events.append((float(t), 2.0, [_at(fifth if half else span.root_pc, 28 if half else 31)], 86 - down - (6 if t % 4 else 0)))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 31)]) if turn or loud else ""
    if free_part(c, "horn"):                                 # la fisarmonica: accordi larghi nel ritornello
        events, t = [], 0.0
        while t < total - 1e-6 and loud:
            stop = min(until_change(chords, t, total), t + 4.0)
            events.append((t, stop - t, sorted(_at(pc, 57) for pc in _pcs(_span_at(chords, t))[:3]), 60 - down))
            t = stop
        out["horn"] = line("horn", _clear(events, near), lambda span: sorted(_at(pc, 57) for pc in _pcs(span)[:3])) if events else ""
    return guests(c, out, line, chords, sung, total, 60 - down)
