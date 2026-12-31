"""Il gospel dei brani rapidi: il solista che chiama e il coro che risponde, il pianoforte, l'organo, le mani.

I passi dei temi sono contati su una sessantina di spiritual tradizionali (core.antichi); i temi nascono qui.

  - il solista lascia il posto in fondo a ogni frase, e li' il coro risponde; nel ritornello il coro sta sotto tutto il canto;
  - gli accordi passano dal quarto grado e dal diminuito; l'ultimo ritornello sale di un semitono; in fondo la cadenza del quarto grado;
  - il coro e l'organo muovono le voci il meno possibile, come negli spiritual a quattro parti; nei ritornelli che tornano il coro puo'
    cantare le parole insieme al solista;
  - le crome sono terzinate: la batteria scrive le terzine, le mani battono sul due e sul quattro.
"""

import random
from typing import Dict, List

from .insieme import cell_text, free_part, guests, led, led_grip, until_change, writer
from .newwave import _at, _pcs
from .rock import _span_at
from .soul import _clear, _seven


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: l'introduzione, le strofe, i ritornelli col coro, il giro di mani, l'amen."""
    a, r, s = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["hands"], "solo", 8)
    head, tail = (names["intro"], "intro", 4), (names["end"], "end", 4)
    body = {8: [r], 16: [a, r], 24: [a, r, r], 32: [a, r, a, r], 40: [a, r, a, r, r], 48: [a, r, a, r, s, r], 64: [a, a, r, a, r, s, r, r],
            80: [a, a, r, a, r, s, a, r, s, r]}
    if target > 96:
        return [head, *([a, a, r, a, r, s] * 40)[:max(1, (target - 8 + 4) // 8 - 1)], r, tail]
    if target < 14:
        return [r, tail]
    return [head, *body[min(body, key=lambda n: abs(n + 8 - target))], tail]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: dall'ultimo ritornello in poi un semitono sopra, se il ritornello era gia' passato due volte."""
    turns = [k for k, s in enumerate(sections) if s[1] == "chorus"]
    return (1, "") if len(turns) >= 3 and idx >= turns[-1] else (0, "")


def clapping(bars: int, role: str, seed: str, velocity: int, full: bool, fill: bool, crash: bool, ring: bool) -> str:
    """La batteria a terzine: la cassa sull'uno e sul tre, il rullante e le mani sul due e sul quattro, il tamburello in terzina."""
    rng, tokens = random.Random(seed), ["12:"]
    push = rng.choice((5, 8, 11, None))
    for bar in range(bars):
        for i in range(12):
            names, weight = [], 0
            if ring and bar == bars - 1:
                names, weight = (["kick", "crash"], velocity + 8) if i == 0 else ([], 0)
            else:
                if i in (0, 6) or i == push and bar % 2:
                    names, weight = ["kick"], velocity if i in (0, 6) else velocity - 12
                if i in (3, 9):
                    names, weight = ["clap"] if role in ("intro", "verse") and not full else ["snare", "clap"], velocity
                if role == "solo" and i in (0, 6):
                    names = ["kick", "clap"]
                if full and i % 3 != 1:
                    names, weight = [*names, "tambourine"], max(weight, velocity - (16 if i % 3 == 0 else 26))
                elif i % 3 == 0:
                    names, weight = [*names, "ride" if role != "intro" else "hihat_pedal"], max(weight, velocity - 22)
                if fill and bar == bars - 1 and i >= 6:
                    names, weight = [("snare", "snare", "tom1", "tom1", "tom2", "floor")[i - 6]], velocity - 12 + 3 * (i - 6)
                if crash and bar == 0 and i == 0:
                    names = [*names, "crash"]
            tokens.append(f"{max(24, min(118, weight + rng.randint(-3, 3)))}@ {cell_text(names)}" if names else "r")
    return " ".join(tokens)


def blue(notes: list, harmony, scale, tonic: int, smooth: bool = True) -> list:
    """Il canto per gradi e con le inflessioni di chiesa: la terza che si abbassa sull'accordo di quarta, la settima minore sulla tonica
    (non quando sale a casa), la terza minore di passaggio in levare quando la frase scende. In minore restano le note della scala.
    'smooth': prima il canto si conduce per gradi. Usata anche da soul e funk."""
    if smooth:
        notes = led(notes, harmony, scale, pull=0.6, pure=0.5)
    if (tonic + 4) % 12 not in scale:
        return notes
    out = []
    for k, (t, d, p, mark) in enumerate(notes):
        step, root = (p - tonic) % 12, (harmony.chord_at(t).root_pc - tonic) % 12
        after = notes[k + 1][2] if k + 1 < len(notes) else p
        inside = p % 12 in _pcs(harmony.chord_at(t))
        if step == 4 and (root == 5 and not inside or root == 0 and d <= 0.5 and t % 1 > 1e-6 and after < p):
            p -= 1
        elif step == 11 and root in (0, 5) and not inside and after <= p:
            p -= 1
        out.append((t, d, p, mark))
    return out


def leaning(chords, t: float, sung, total: float):
    """La settima minore che spinge l'accordo maggiore verso quello una quarta sopra (la tonica che va al quarto grado): la classe di
    altezza, o None se l'accordo non ci va o se il canto e' li' accanto."""
    span = _span_at(chords, t)
    after = next((s for s in chords if s.start_beat > t + 1e-6), None)
    if span.third != 4 or len(_pcs(span)) != 3 or after is None or after.start_beat - t > 2.0 or (after.root_pc - span.root_pc) % 12 != 5:
        return None
    seventh = (span.root_pc + 10) % 12
    near = {p % 12 for a, d, p, _v in sung if a < after.start_beat and t < a + d}
    return None if {(seventh + 1) % 12, (seventh - 1) % 12} & near else seventh


def _hand(span, low: int = 57) -> List[int]:
    return sorted(_at(pc, low) for pc in _pcs(span)[-3:])


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Il coro e il gruppo di una sezione. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _gaps, _melody_notes
    scale, sung, bars = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or [], int(round(total / 4.0))
    loud = role in ("chorus", "end", "loop", "solo")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 5)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 92),))
    out: Dict[str, str] = {}
    rng = random.Random(f"{c['seeds']['comp']}/gospel/{role}")
    if free_part(c, "comp"):                                 # il pianoforte: il basso in ottave e l'accordo che dondola sul quarto grado
        events, figure = [], rng.choice(((0, 1, 1.5, 2, 3, 3.5), (0, 1, 2, 2.5, 3), (0, 0.5, 1, 2, 3, 3.5)))
        for bar in range(bars):
            for s in figure if role != "intro" else (0, 1, 2, 3):
                t = 4.0 * bar + s
                span = _span_at(chords, t)
                root, hand = _at(span.root_pc, 38), _hand(span)
                quiet = {p % 12 for a, b, p, _v in sung if a < t + 0.5 and t < a + b}
                fourth, sixth = (span.root_pc + 5) % 12, (span.root_pc + 9) % 12
                if s in (1.5, 3.5, 2.5) and span.third == 4 and len(_pcs(span)) == 3 and not {(fourth + 1) % 12, (sixth + 1) % 12, (fourth - 1) % 12, (sixth - 1) % 12} & quiet:
                    hand = sorted(_at(pc, 57) for pc in (span.root_pc, fourth, sixth))      # l'accordo di volta, che torna subito
                seventh = leaning(chords, t, sung, total)
                if seventh is not None:
                    hand = sorted({_at(seventh, 57), *(m for m in _hand(span) if m % 12 != span.root_pc)})
                events.append((t, 0.5 if s % 1 or s + 0.5 in figure else 1.0, [root, *hand] if s in (0, 2) else hand, 84 - down - (0 if s % 2 else 4)))
        out["comp"] = line("comp", _clear(events, sung), lambda span: [_at(span.root_pc, 38), *_hand(span)])
    if free_part(c, "comp2"):                                # l'organo: tiene, e nel ritornello sale di un'ottava
        events, t, grip, high = [], 0.0, None, 64 if loud and turn else 53
        while t < total - 1e-6:
            stop = min(until_change(chords, t, total), t + 4.0)
            grip = led_grip(_span_at(chords, t), grip, high, high + 17)
            seventh = leaning(chords, max(t, stop - 1.0), sung, total) if stop - t >= 2.0 else None
            if seventh is None:
                events.append((t, stop - t, grip, 62 - down))
            else:                                            # la voce di sopra scende alla settima e tira verso l'accordo che arriva
                pull = [m - 2 if m % 12 == _span_at(chords, t).root_pc else m for m in grip]
                events += [(t, stop - t - 1.0, grip, 62 - down), (stop - 1.0, 1.0, sorted(pull), 64 - down)]
            t = stop
        out["comp2"] = line("comp2", _clear(events, sung), _hand) if role != "verse" or turn else ""
    if free_part(c, "pad"):                                  # il coro: risponde dove il solista tace; nel ritornello canta sotto
        events = []
        answer = rng.choice((((0.0, 0.5), (0.5, 1.0)), ((0.0, 1.0), (1.0, 1.0)), ((0.5, 0.5), (1.0, 1.0))))
        for a, b in _gaps(sung, total, 4.0) if role != "intro" and sung else []:
            for s, d in answer:
                if a + s < b - 0.25:
                    events.append((a + s, min(d, b - a - s), _hand(_span_at(chords, a + s), 60), 88 - down))
        together = role == "chorus" and turn and random.Random(f"{c['seeds']['comp']}/gospel/insieme").random() < 0.6
        if together and sung:                                # tutti insieme: il coro dice le parole col solista, sui tempi
            starts = sorted({t for t, *_x in sung if t % 1 < 1e-6} | {s.start_beat for s in chords if s.start_beat < total - 1e-6} | {0.0})
            events = [(t, min(after - t, 2.0), _hand(_span_at(chords, t), 60), 80 - down) for t, after in zip(starts, [*starts[1:], total])]
        elif loud:
            busy = [(t, t + d) for t, d, _n, _v in events]
            for half in range(2 * bars):
                t = 2.0 * half
                if not any(a < t + 2.0 - 1e-6 and t < b - 1e-6 for a, b in busy):
                    same = events and events[-1][0] + events[-1][1] == t and _span_at(chords, t) is _span_at(chords, t - 0.5) and t % 4
                    if same and events[-1][2] == _hand(_span_at(chords, t), 60) and events[-1][1] == 2.0:
                        events[-1] = (events[-1][0], 4.0, *events[-1][2:])
                    else:
                        events.append((t, 2.0, _hand(_span_at(chords, t), 60), 74 - down))
        events.sort(key=lambda e: e[0])
        grip, voiced = None, []
        for t, d, _notes, v in events:                       # ogni voce resta dov'e' o fa un passo
            grip = led_grip(_span_at(chords, t), grip, 57, 76)
            voiced.append((t, d, grip, v))
        events = voiced
        out["pad"] = line("pad", _clear(events, sung), lambda span: _hand(span, 60)) if events else ""
    if free_part(c, "bass"):
        events = []
        for bar in range(bars):
            for s in (0, 2):
                t = 4.0 * bar + s
                span = _span_at(chords, t)
                low = _at(span.root_pc, 28)
                if s and span is _span_at(chords, t - 2.0) and rng.random() < 0.45:      # l'accordo resta: il basso va alla terza o alla quinta
                    other = rng.choice(_pcs(span)[1:3])
                    if not any((p - other) % 12 == 6 for a, b, p, _v in sung if a < t + 1.0 and t < a + b):
                        low = min((m for m in range(28, 46) if m % 12 == other), key=lambda m: (abs(m - low), m))
                events.append((t, 1.5 if s == 0 else 1.0, [low], 94 - down))
            after = _at(_span_at(chords, min(total - 0.25, 4.0 * bar + 4.0)).root_pc, 28)
            here = _at(_span_at(chords, 4.0 * bar + 3.0).root_pc, 28)
            if after != here and bar < bars - 1:             # sale (o scende) per gradi verso l'accordo che arriva
                way = [m for m in (range(after - 5, after) if after > here else range(after + 5, after, -1)) if m % 12 in scale and m >= 28][-2:]
                if any((p - m) % 12 == 6 for a, b, p, _v in sung for k, m in enumerate(way) if a < 4.0 * bar + 3.5 + k / 2.0 and 4.0 * bar + 3.0 + k / 2.0 < a + b):
                    way = []
                events += [(4.0 * bar + 3.0 + k / 2.0, 0.5, [m], 88 - down) for k, m in enumerate(way)] if len(way) == 2 else []
        out["bass"] = line("bass", _clear(events, sung), lambda span: [_at(span.root_pc, 28)]) if role != "intro" else ""
    if free_part(c, "drums"):
        out["drums"] = clapping(bars, role, f"{c['seeds']['drums']}/{role}/{turn + c.get('_lap', 0)}/gospel", 92 - down, loud and (turn > 0 or role != "chorus"), fill_last and bars >= 8, crash, ring)
    return guests(c, out, line, chords, sung, total, 60 - down)
