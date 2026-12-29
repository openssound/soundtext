"""Il tango dei brani rapidi: il bandoneon e il violino, il pianoforte che marca, il contrabbasso.

Le proporzioni vengono dai tanghi di inizio Novecento, liberi da ogni diritto, misurati battuta per battuta: sei note su otto crome per
battuta, sei passi su dieci per gradi e uno su sei di salto, quasi mai note ribattute, un ambito di una dodicesima; il basso batte i
quattro quarti e ogni tanto l'habanera o la sincope. I temi nascono qui.

  - la forma: la prima parte in minore, la seconda che canta, il trio in maggiore, il ritorno;
  - il marcato (quattro colpi secchi), la sincope (il levare che pesa) e l'habanera si alternano a frasi; ogni tanto tutti tacciono e
    il tema resta solo; in fondo i due colpi, il secondo piano;
  - l'arrastre: il basso e la mano sinistra scivolano da un semitono sotto dentro il battere che pesa;
  - il fraseo del bandoneon: secco e puntato nella prima parte, legato nella seconda, due o tre semitoni di rincorsa prima di una nota
    lunga, il mordente quando la nota resta.

I gradi si contano sulla scala (0 = la tonica, 7 = l'ottava); ogni figura dura due battute.
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, guests, kindred, led, writer, with_octave
from .marcia import within
from .newwave import _at, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
# la prima parte, ritmica: attacca dopo il battere, si ferma, riparte
FIRST = (
    (((.5, .5, 4), (1, .5, 5), (1.5, .5, 4), (2, .5, 7), (2.5, .5, 6), (3, .5, 5), (3.5, .5, 4), (4, .5, 9), (4.5, .5, 8), (5, .5, 7), (5.5, .5, 5), (6, 1.5, 4)),
     ((.5, .5, 4), (1, .5, 5), (1.5, .5, 4), (2, .5, 8), (2.5, .5, 7), (3, .5, 6), (3.5, .5, 5), (4, .5, 10), (4.5, .5, 9), (5, .5, 8), (5.5, .5, 6), (6, 1.5, 4)),
     ((.5, .5, 7), (1, .5, 8), (1.5, .5, 9), (2, .5, 11), (2.5, .5, 10), (3, .5, 9), (3.5, .5, 7), (4, .5, 10), (4.5, .5, 9), (5, .5, 8), (5.5, .5, 7), (6, 1.5, 5)),
     ((.5, .5, 5), (1, .5, 7), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 7), (3, .5, 6), (3.5, .5, 8), (4, 1, 7), (5, .5, 4), (5.5, .5, 6), (6, 1, 7))),
    (((0, 1.5, 7), (1.5, .5, 6), (2, .5, 7), (2.5, .5, 9), (3, 1, 8), (4, 1.5, 7), (5.5, .5, 5), (6, .5, 4), (6.5, .5, 5), (7, .5, 4)),
     ((0, 1.5, 8), (1.5, .5, 7), (2, .5, 8), (2.5, .5, 10), (3, 1, 9), (4, 1.5, 8), (5.5, .5, 6), (6, .5, 4), (6.5, .5, 6), (7, .5, 8)),
     ((0, 1.5, 9), (1.5, .5, 8), (2, .5, 9), (2.5, .5, 11), (3, 1, 10), (4, .5, 9), (4.5, .5, 8), (5, .5, 7), (5.5, .5, 5), (6, 1.5, 7)),
     ((0, .5, 5), (.5, .5, 7), (1, .5, 9), (1.5, .5, 8), (2, .5, 4), (2.5, .5, 6), (3, .5, 8), (3.5, .5, 6), (4, 1.5, 7), (6, 1, 7))),
    (((0, .5, 4), (.5, 1, 7), (1.5, .5, 7), (2, .5, 8), (2.5, .5, 7), (3, .5, 5), (3.5, .5, 7), (4, .5, 4), (4.5, 1, 9), (5.5, .5, 8), (6, 1.5, 7)),
     ((0, .5, 4), (.5, 1, 8), (1.5, .5, 8), (2, .5, 9), (2.5, .5, 8), (3, .5, 6), (3.5, .5, 8), (4, .5, 4), (4.5, 1, 10), (5.5, .5, 9), (6, 1.5, 8)),
     ((0, .5, 7), (.5, 1, 11), (1.5, .5, 11), (2, .5, 12), (2.5, .5, 11), (3, .5, 9), (3.5, .5, 10), (4, .5, 9), (4.5, .5, 8), (5, .5, 7), (5.5, .5, 5), (6, 1.5, 7)),
     ((0, .5, 5), (.5, .5, 4), (1, .5, 5), (1.5, .5, 7), (2, .5, 9), (2.5, .5, 8), (3, .5, 7), (3.5, .5, 6), (4, 1.5, 7), (6, 1, 7))),
)
# la seconda parte e il trio: cantano
SONG = (
    (((0, 1, 9), (1, .5, 8), (1.5, .5, 9), (2, 1, 11), (3, .5, 9), (3.5, .5, 8), (4, 1.5, 7), (5.5, .5, 4), (6, .5, 5), (6.5, .5, 7), (7, .5, 8)),
     ((0, 1, 8), (1, .5, 7), (1.5, .5, 8), (2, 1, 10), (3, .5, 8), (3.5, .5, 6), (4, 2, 7), (6.5, .5, 4), (7, .5, 7), (7.5, .5, 8)),
     ((0, 1, 9), (1, .5, 11), (1.5, .5, 12), (2, 1, 14), (3, .5, 12), (3.5, .5, 11), (4, 1.5, 9), (5.5, .5, 11), (6, .5, 9), (6.5, .5, 8), (7, .5, 7)),
     ((0, .5, 5), (.5, .5, 7), (1, .5, 9), (1.5, .5, 8), (2, 1, 8), (3, .5, 4), (3.5, .5, 6), (4, 2, 7), (6, 1, 7))),
    (((0, 1.5, 11), (1.5, .5, 10), (2, .5, 9), (2.5, .5, 8), (3, .5, 7), (3.5, .5, 9), (4, 1.5, 8), (5.5, .5, 7), (6, .5, 5), (6.5, .5, 6), (7, .5, 4)),
     ((0, 1.5, 10), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 7), (3, .5, 6), (3.5, .5, 8), (4, 2, 7), (6.5, .5, 7), (7, .5, 9)),
     ((0, 1.5, 11), (1.5, .5, 12), (2, .5, 11), (2.5, .5, 10), (3, .5, 9), (3.5, .5, 11), (4, 1, 10), (5, .5, 9), (5.5, .5, 8), (6, .5, 9), (6.5, .5, 7), (7, .5, 5)),
     ((0, 1, 4), (1, .5, 7), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 7), (3, .5, 8), (3.5, .5, 6), (4, 2, 7), (6, 1, 7))),
    (((.5, .5, 7), (1, .5, 9), (1.5, .5, 11), (2, 1.5, 11), (3.5, .5, 9), (4, 1, 8), (5, .5, 7), (5.5, .5, 8), (6, 1.5, 9)),
     ((.5, .5, 6), (1, .5, 8), (1.5, .5, 10), (2, 1.5, 10), (3.5, .5, 8), (4, 1, 7), (5, .5, 6), (5.5, .5, 7), (6, 1.5, 8)),
     ((.5, .5, 9), (1, .5, 11), (1.5, .5, 12), (2, 1.5, 14), (3.5, .5, 11), (4, 1, 12), (5, .5, 11), (5.5, .5, 9), (6, .5, 8), (6.5, 1, 7)),
     ((.5, .5, 5), (1, .5, 7), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 9), (3, .5, 8), (3.5, .5, 6), (4, 2, 7), (6, 1, 7))),
)
FIRST += (
    (((.5, .5, 0), (1, .5, 2), (1.5, .5, 4), (2, 1, 7), (3, .5, 6), (3.5, .5, 7), (4, 1.5, 5), (5.5, .5, 4), (6, 1.5, 2)),
     ((.5, .5, 1), (1, .5, 3), (1.5, .5, 4), (2, 1, 8), (3, .5, 7), (3.5, .5, 8), (4, 1.5, 6), (5.5, .5, 5), (6, 1.5, 4)),
     ((.5, .5, 2), (1, .5, 4), (1.5, .5, 7), (2, 1, 9), (3, .5, 8), (3.5, .5, 9), (4, 1.5, 7), (5.5, .5, 6), (6, 1.5, 5)),
     ((0, .5, 5), (.5, .5, 4), (1, .5, 3), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 3), (3, .5, 1), (3.5, .5, 4), (4, 1, 0), (5, .5, 4), (5.5, .5, 4), (6, 1, 7))),
    (((0, .5, 7), (.5, .5, 7), (1, .5, 7), (1.5, .5, 8), (2, 1, 7), (3, 1, 4), (4, .5, 5), (4.5, .5, 5), (5, .5, 5), (5.5, .5, 6), (6, 1.5, 4)),
     ((0, .5, 6), (.5, .5, 6), (1, .5, 6), (1.5, .5, 7), (2, 1, 6), (3, 1, 3), (4, .5, 4), (4.5, .5, 4), (5, .5, 4), (5.5, .5, 5), (6, 1.5, 2)),
     ((0, .5, 7), (.5, .5, 7), (1, .5, 7), (1.5, .5, 8), (2, 1, 9), (3, 1, 7), (4, .5, 10), (4.5, .5, 9), (5, .5, 8), (5.5, .5, 7), (6, 1.5, 5)),
     ((0, 1, 4), (1, .5, 5), (1.5, .5, 4), (2, .5, 3), (2.5, 1, 4), (3.5, .5, 6), (4, 1.5, 7), (6, 1, 7))),
    (((0, .5, 9), (.5, 1, 8), (1.5, .5, 7), (2, .5, 5), (2.5, 1, 7), (3.5, .5, 4), (4, .25, 5), (4.25, .25, 6), (4.5, .5, 5), (5, .5, 4), (5.5, .5, 2), (6, 1.5, 4)),
     ((0, .5, 8), (.5, 1, 7), (1.5, .5, 6), (2, .5, 4), (2.5, 1, 6), (3.5, .5, 3), (4, .25, 4), (4.25, .25, 5), (4.5, .5, 4), (5, .5, 3), (5.5, .5, 1), (6, 1.5, 2)),
     ((0, .5, 9), (.5, 1, 11), (1.5, .5, 10), (2, .5, 9), (2.5, 1, 8), (3.5, .5, 7), (4, .25, 8), (4.25, .25, 9), (4.5, .5, 8), (5, .5, 7), (5.5, .5, 5), (6, 1.5, 7)),
     ((0, .5, 5), (.5, 1, 4), (1.5, .5, 3), (2, .5, 4), (2.5, 1, 1), (3.5, .5, 4), (4, 1, 0), (5, .5, 4), (5.5, .5, 6), (6, 1, 7))),
)
SONG += (
    (((0, 2.5, 11), (2.5, .5, 10), (3, .5, 9), (3.5, .5, 8), (4, 2.5, 9), (6.5, .5, 8), (7, .5, 7)), ((0, 2.5, 8), (2.5, .5, 7), (3, .5, 6), (3.5, .5, 8), (4, 3, 7), (7, .5, 9), (7.5, .5, 10)),
     ((0, 2.5, 12), (2.5, .5, 11), (3, .5, 10), (3.5, .5, 9), (4, 2, 11), (6, .5, 9), (6.5, .5, 8), (7, .5, 7)), ((0, 1.5, 5), (1.5, .5, 7), (2, .5, 9), (2.5, .5, 8), (3, .5, 4), (3.5, .5, 6), (4, 2, 7), (6, 1, 7))),
    (((1, .5, 4), (1.5, .5, 7), (2, 1.5, 9), (3.5, .5, 8), (4, 1, 8), (5, .5, 7), (5.5, .5, 5), (6, 1.5, 7)), ((1, .5, 4), (1.5, .5, 6), (2, 1.5, 8), (3.5, .5, 7), (4, 1, 7), (5, .5, 6), (5.5, .5, 4), (6, 1.5, 5)),
     ((1, .5, 7), (1.5, .5, 9), (2, 1.5, 12), (3.5, .5, 11), (4, 1, 11), (5, .5, 10), (5.5, .5, 9), (6, 1.5, 8)), ((0, 1, 5), (1, .5, 9), (1.5, .5, 8), (2, 1.5, 7), (3.5, .5, 6), (4, 2, 7), (6, 1, 7))),
)
WAYS = {"yumba": ((0, 1.0, -5), (1, .5, 24), (2, 1.0, -2), (3, .5, 24)), "tre": ((0, 1.5, -3), (1.5, 1.5, -3), (3, 1.0, 0)), "marcato": ((0, 1.0, 0), (1, 1.0, 8), (2, 1.0, 2), (3, 1.0, 8)), "sincope": ((0, .5, 2), (.5, 1.0, -4), (1.5, .5, 8), (2, 1.0, 2), (3, 1.0, 8)),
        "habanera": ((0, 1.5, 0), (1.5, .5, 8), (2, 1.0, 2), (3, 1.0, 6))}
# come marca l'orchestra: il miscuglio, e le varianti (il battere pesante, tutta sincope, il tre-tre-due, la guardia vecchia, il basso che cammina)
MARKING = (("marcato", "marcato", "sincope", "habanera"), ("yumba", "yumba", "marcato"), ("sincope", "sincope", "marcato"), ("tre", "tre", "marcato"),
           ("habanera", "habanera", "marcato"), ("marcato",))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: le due parti, il trio (il ruolo del ponte), il ritorno, i due colpi."""
    a, b, t = (names["first"], "verse", 8), (names["second"], "chorus", 8), (names["trio"], "bridge", 8)
    body = {16: [a, b], 24: [a, b, a], 32: [a, b, t, a], 40: [a, a, b, t, a], 56: [a, a, b, b, t, a, b], 72: [a, a, b, b, t, t, a, b, b],
            104: [a, a, b, b, t, t, a, a, b, b, t, a, b], 144: [a, a, b, b, t, t, a, a, b, b, t, t, a, a, b, b, a, b]}
    if target > 180:
        turns = [a, a, b, b, t, t]
        return [*(turns * 30)[:(target - 4) // 8 - 1], b, (names["end"], "end", 4)]
    return [*body[min(body, key=lambda n: abs(n + 4 - target))], (names["end"], "end", 4)]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: il trio passa in maggiore sulla stessa tonica, o alla quarta se il brano e' gia' in maggiore."""
    return ((0, "major") if minor else (5, "")) if sections[idx][1] == "bridge" else (0, "")


def tango_notes(name: str, harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'name' decide il tema; 'seed' per otto e' la ripresa."""
    theme, turn = name, int(seed) % 8
    cells = max(1, int(round(total / CELL)))
    part, pool = ("primo", FIRST) if role in ("verse", "end", "solo") else ("trio" if role == "bridge" else "secondo", SONG)
    rng = random.Random(f"{theme}/tango/{'canto' if pool is SONG else part}")
    tune = rng.sample(pool, 2)[1 if part == "trio" else 0]
    tune = kindred(tune, f"{theme}/tango/{part}")
    plan = [tune[2], tune[3]] if role == "end" else [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    scale = _seven(scale_pcs, tonic)
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, turn if role == "verse" else 0)
    return (led(made, harmony, scale, pull=0.9, pure=0.5), harmony, *rest)


# ------------------------------------------------------------ l'orchestra

def _hand(span, low: int) -> List[int]:
    return sorted(_at(pc, low) for pc in (_pcs(span)[1:4] if len(_pcs(span)) > 3 else _pcs(span)[:3]))


def phrased(sung: list, chords, dry: bool, low: int) -> list:
    """Il fraseo: 'dry' accorcia gli ottavi, che restano puntati; prima di una nota lunga dopo un silenzio, due semitoni di rincorsa;
    il mordente dove la nota resta. Le note del tema non si spostano."""
    out, before = [], 0.0
    for k, (t, d, p, v) in enumerate(sung):
        if t - before >= 0.5 - 1e-6 and d >= 1.0 and p - 2 >= low:
            out += [(t - 0.5, 0.25, [p - 2], v - 14), (t - 0.25, 0.25, [p - 1], v - 8)]
        if d <= 0.5 + 1e-6 and d > 0.25 and dry:
            out.append((t, 0.25, [p], v + (6 if t % 2 < 1e-6 else 0)))
        elif d >= 1.5 - 1e-6 and k % 2 == 0:
            out.append((t, d, [p], v, "$mordent"))
        else:
            out.append((t, d, [p], v))
        before = t + d
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Il pianoforte, il contrabbasso e il controcanto di una sezione. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _gaps, _melody_notes, _on_grid, _write
    scale, sung = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or []
    soft = role == "bridge"
    down, bars = {"light": 5, "normal": 2}.get(level, 0) + (6 if soft else 0), int(round(total / 4.0))
    rng = random.Random(f"{c['seeds']['comp']}/tango/{role}/{turn}")
    number = c["variants"][1] % len(MARKING)
    ways = [rng.choice(MARKING[number] if not soft or number else ("habanera", "habanera", "marcato")) for _k in range(bars // 2 + 1)]
    pause = bars - 2 if role in ("verse", "chorus") and bars >= 8 and rng.random() < 0.6 else -1       # la battuta in cui il tema resta solo
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((1.0, 0.5, 104), (2.0, 0.5, 66)))
    out: Dict[str, str] = {}
    near = with_octave(sung, last_chorus)

    def beats():
        for bar in range(bars):
            figure = WAYS[ways[bar // 2]]
            for s, d, less in figure:
                if bar == pause and s > 0:
                    continue
                yield 4.0 * bar + s, 0.5 if ways[bar // 2] == "marcato" and not soft else d, less

    def dragged(events: list, low: int) -> list:             # l'arrastre: il sedicesimo prima del battere, un semitono sotto
        out = []
        for k, (t, d, notes, v) in enumerate(events):
            if t % 8 < 1e-6 and t > 0 and not soft and 0 <= notes[0] - 1 - low and not any(abs(p - notes[0] + 1) % 12 in (1, 6, 11) for a, b, p, _v in sung if a < t - 1e-6 and t - 0.25 < a + b - 1e-6):
                if out:
                    a, b, *more = out[-1]
                    out[-1] = (a, min(b, t - 0.25 - a), *more)
                out.append((t - 0.25, 0.25, [notes[0] - 1], v - 12))
            out.append((t, d, notes, v))
        return [e for e in out if e[1] > 1e-6]
    if free_part(c, "comp"):                                 # il pianoforte: l'ottava bassa sul battere e l'accordo secco
        events = []
        for t, d, less in beats():
            span = _span_at(chords, t)
            root = _at(span.root_pc, 40)
            events.append((t, d, [root, *_hand(span, 54)] if t % 2 == 0 else _hand(span, 54), 86 - down - less))
        for bar in range(3, bars, 4):                        # in fondo alla frase una scaletta porta all'accordo nuovo
            if bar != pause and not ring:
                goal = _at(_span_at(chords, min(total - 0.5, 4.0 * bar + 4.0)).root_pc, 52)
                steps = [m for m in range(goal - 8, goal) if m % 12 in scale][-2:]
                events = [e for e in events if not (4.0 * bar + 3.0 - 1e-6 <= e[0] < 4.0 * bar + 4.0)] + [(4.0 * bar + 3.0 + k / 2.0, 0.5, [m, m + 12], 80 - down) for k, m in enumerate(steps)]
        out["comp"] = line("comp", sorted(_clear(dragged(sorted(events, key=lambda e: e[0]), 28), near), key=lambda e: e[0]), lambda span: [_at(span.root_pc, 40), *_hand(span, 54)])
    if free_part(c, "bass"):
        events = []
        for t, d, less in beats():
            span = _span_at(chords, t)
            fifth = (span.root_pc + 7) % 12
            low = _at(fifth, 28) if t % 4 in (2, 1.5) and fifth in _pcs(span) else _at(span.root_pc, 31)
            if any((p - low) % 12 == 6 for a, b, p, _v in sung if a < t + d and t < a + b):
                low = _at(span.root_pc, 31)
            if number == 5 and t % 4 in (1, 3):              # il basso che cammina: la terza, poi il passo verso il battere che arriva
                goal = _at(_span_at(chords, min(total - 0.25, t + 1.0)).root_pc, 31)
                walk = _at((span.root_pc + span.third) % 12, 31) if t % 4 == 1 else min((m for m in range(goal - 2, goal + 3) if m != goal and m % 12 in scale), key=lambda m: (abs(m - low), m))
                low = walk if not any((p - walk) % 12 in (1, 6, 11) for a, b, p, _v in sung if a < t + d and t < a + b) else low
            events.append((t, d, [low], 94 - down - less))
        out["bass"] = line("bass", dragged(events, 28), lambda span: [_at(span.root_pc, 31)])
    if free_part(c, "comp2"):                                # il violino: tiene una nota lunga sotto il tema, e risponde nei silenzi
        events = []
        if role != "verse" or turn:
            for half in range(0, bars, 1):
                t = 4.0 * half
                span = _span_at(chords, t)
                stop = min([s.start_beat for s in chords if s.start_beat > t + 1e-6] + [t + 4.0, total])
                want = 69 if not events else events[-1][2][0]
                pool = [m for m in range(60, 80) if m % 12 in _pcs(span)]
                events.append((t, stop - t, [min(pool, key=lambda m: (abs(m - want), m))], 64 - down))
        for a, b in _gaps([(t, d, p, v) for t, d, p, v in sung], total, 4.0):
            if b - a >= 1.0 and a % 8 >= 4 and not events:
                top = _settle(74, _pcs(_span_at(chords, a)), scale, 62, 84, True)
                events.append((a, min(1.0, b - a), [top], 70 - down))
        out["comp2"] = line("comp2", _clear(events, near), lambda span: [_at(span.root_pc, 67)]) if events else ""
    if free_part(c, "melody") and sung and ring and _on_grid(sung, 0.25):
        stop = total - 4.0                                   # il tema chiude coi due colpi
        top = lambda low: _at(_span_at(chords, stop).root_pc, low)
        notes = [(t, min(d, stop - t), *more) for t, d, *more in phrased(sung, chords, True, 48) if t < stop - 1e-6]
        high = notes[-1][2][0] if notes else 72
        last = min((top(k) for k in (48, 60, 72)), key=lambda m: abs(m - high))
        notes += [(stop + 1.0, 0.5, [last], 104), (stop + 2.0, 0.5, [last], 70)]
        out["melody"] = _write(within(notes, c["instruments"]["melody"], []), total, 16)
    elif free_part(c, "melody") and sung and _on_grid(sung, 0.25):
        out["melody"] = _write(within(phrased(sung, chords, role == "verse", 48), c["instruments"]["melody"], []), total, 16)
    return guests(c, out, line, chords, sung, total, 60 - down)
