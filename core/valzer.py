"""Il valzer dei brani rapidi: il canto a campate larghe, il basso sull'uno e gli accordi sul due e sul tre.

- la strofa dondola su una nota puntata e sale; il ritornello prende lo slancio e tiene la nota in alto;
- il basso alterna fondamentale e quinta e sale per gradi in fondo alle frasi; gli accordi restano corti;
- alla seconda strofa entra un controcanto, e nei ritornelli la chitarra arpeggia con una figura che cambia a ogni ripresa.

Prima il canto ribatteva la stessa cellula di una battuta e le riprese erano copie; poi, posato sugli accordi, girava ancora su poche note.
"""

import random
from typing import Dict, Optional

from .danze import bass_line, counter
from .insieme import free_part, kindred, led
from .marcia import flow, within
from .newwave import _at, _pcs
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

BAR, CELL = 3.0, 6.0
VERSE = (
    (((0, 1.5, 4), (1.5, .5, 5), (2, 1, 4), (3, 2, 3), (5, 1, 3)), ((0, 1.5, 4), (1.5, .5, 5), (2, 1, 6), (3, 3, 5)),
     ((0, 1.5, 5), (1.5, .5, 6), (2, 1, 5), (3, 2, 3), (5, 1, 4)), ((0, 1, 3), (1, 1, 2), (2, 1, 1), (3, 2.5, 2))),
    (((0, 1, 2), (1, 1, 3), (2, 1, 5), (3, 2, 6), (5, 1, 6)), ((0, 1, 5), (1, 1, 4), (2, 1, 3), (3, 2.5, 4)),
     ((0, 1, 1), (1, 1, 2), (2, 1, 4), (3, 2, 5), (5, 1, 5)), ((0, 1, 4), (1, 1, 3), (2, 1, 1), (3, 2.5, 2))),
    (((0, 2, 7), (2, 1, 6), (3, 2, 5), (5, 1, 4)), ((0, 1, 3), (1, 1, 4), (2, 1, 5), (3, 2.5, 4)),
     ((0, 2, 6), (2, 1, 5), (3, 2, 4), (5, 1, 3)), ((0, 1, 2), (1, 1, 3), (2, 1, 1), (3, 2.5, 2))),
)
CHORUS = (
    (((0, 2, 9), (2, 1, 8), (3, 2, 7), (5, 1, 8)), ((0, 1, 9), (1, 1, 10), (2, 1, 9), (3, 2.5, 9)),
     ((0, 2, 10), (2, 1, 9), (3, 2, 8), (5, 1, 9)), ((0, 1, 10), (1, 1, 9), (2, 1, 8), (3, 2.5, 7))),
    (((0, 1, 7), (1, .5, 8), (1.5, .5, 9), (2, 1, 10), (3, 3, 11)), ((0, 1, 10), (1, 1, 9), (2, 1, 9), (3, 2.5, 8)),
     ((0, 1, 7), (1, .5, 8), (1.5, .5, 9), (2, 1, 10), (3, 2, 11), (5, 1, 10)), ((0, 1, 9), (1, 1, 8), (2, 1, 6), (3, 2.5, 7))),
    (((0, 1.5, 11), (1.5, .5, 10), (2, 1, 9), (3, 2, 10), (5, 1, 9)), ((0, 1.5, 10), (1.5, .5, 9), (2, 1, 8), (3, 2.5, 9)),
     ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 9), (3, 2, 10), (5, 1, 9)), ((0, 1, 8), (1, 1, 9), (2, 1, 8), (3, 2.5, 7))),
)
ARPEGGI = ((0, 1, 2, 3, 2, 1), (0, 2, 1, 3, 1, 2), (0, 1, 3, 2, 1, 2))


def waltz_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    low = role in ("verse", "bridge")
    tune = kindred(random.Random(f"{theme}/valzer/{low}").choice(VERSE if low else CHORUS), f"{theme}/valzer/{low}", bar=BAR)
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    plan = [tune[-1] if k == cells - 1 else tune[(k + (2 if role == "bridge" else 0)) % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - BAR if role == "end" else total, lift, 0, role == "end", cell=CELL, bar=BAR)
    made = led(_near(made, scale, harmony), harmony, scale, bar=BAR, pull=0.7, pure=0.5, flowing=True)
    made = flow(made, scale, min(range_high, comfort_high or range_high), bool(low and turn % 2))         # per gradi; la ripresa e' fiorita
    return made, harmony, *rest


def _near(notes: list, scale, harmony) -> list:
    """Il valzer canta vicino: una nota leggera (sul due o sul tre) che salterebbe di quarta o piu' va alla nota dell'accordo, o della
    scala, piu' vicina fra quella di prima e quella dopo."""
    out = list(notes)
    for k in range(1, len(out) - 1):
        t, d, p, mark = out[k]
        before, after = out[k - 1][2], out[k + 1][2]
        if t % BAR > 1e-6 and d <= 1.0 and max(abs(p - before), abs(p - after)) >= 5:
            pcs = _pcs(harmony.chord_at(t))
            pool = [q for q in range(min(before, after) - 2, max(before, after) + 3) if q % 12 in scale or q % 12 in pcs]
            p = min(pool, key=lambda q: (max(abs(q - before), abs(q - after)), q % 12 not in pcs, q == before, q))
        out[k] = (t, d, p, mark)
    return out


def _hand(span, low: int) -> list:
    """Tre o quattro suoni salendo da 'low', e l'ottava del primo se sono tre."""
    grip = sorted(_at(pc, low) for pc in _pcs(span)[:4])
    return (grip + [grip[0] + 12])[:4]


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto. La batteria resta la sua."""
    from .bigband import _melody_notes, _write
    scale, sung, bars = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or [], int(round(total / BAR))
    loud = role in ("chorus", "end", "loop", "fade", "solo")
    down, stop = {"light": 5, "normal": 2}.get(level, 0) + (0 if loud else 5), total - BAR if ring else total
    out: Dict[str, str] = {}

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6] + [(stop, BAR, final(_span_at(chords, stop)), 80)]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, 8) if events else ""

    if free_part(c, "bass"):
        out["bass"] = line("bass", bass_line(chords, total, "valzer", scale, role, 98 - down, turn), lambda span: [_at(span.root_pc, 31)])
    if free_part(c, "comp"):                                 # il due e il tre, corti; in fondo alla frase il tre tace
        events = [(BAR * b + s, 0.5, _hand(_span_at(chords, BAR * b + s), 50)[:3], 84 - down - (0 if s == 1 else 6))
                  for b in range(bars) for s in (1.0, 2.0) if s == 1.0 or b % 4 != 3 or loud]
        out["comp"] = line("comp", _clear(events, sung), lambda span: _hand(span, 50)[:3])
    if free_part(c, "comp2"):
        events = []
        if loud:
            shape = ARPEGGI[(random.Random(f"{c['seeds']['comp2']}/valzer").randrange(3) + turn) % 3]
            events = [(BAR * b + k / 2.0, 0.5, [_hand(_span_at(chords, BAR * b + k / 2.0), 52)[rung]], 76 - down - (0 if k == 0 else 6)) for b in range(bars) for k, rung in enumerate(shape)]
        elif turn or role == "bridge":
            events = counter(chords, sung, total, scale, 82 - down)
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _hand(span, 52)) if events else ""
    for part in ("pad", "horn"):
        if free_part(c, part):
            events = [(BAR * b, BAR, _hand(_span_at(chords, BAR * b), 60)[:3], 62 - down) for b in range(bars)] if loud else []
            out[part] = line(part, _clear(events, sung), lambda span: _hand(span, 60)[:3]) if events else ""
    return out
