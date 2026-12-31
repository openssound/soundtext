"""Il ragtime dei brani rapidi: il pianoforte da solo, la sinistra che marcia e la destra che sincopa.

Le proporzioni della destra (che ritmi ha una battuta, che passi ci sono fra una nota e l'altra) sono contate su un centinaio di rag
liberi da ogni diritto (core.antichi); i temi nascono qui. Una battuta di 4/4 vale due battute di rag in 2/4.

  - la forma dei rag da salotto: due parti ripetute in casa, poi il trio una quarta sopra e l'ultima parte che resta li';
  - la sinistra alterna il basso e l'accordo; il basso va alla nota vicina piu' spesso che alla fondamentale (contato su ventidue rag con
    la mano sinistra scritta) e in fondo alle frasi cammina in ottave; la destra raddoppia le note che pesano.
"""

import random
from typing import Dict, List

from .insieme import free_part, guests, writer
from .marcia import within
from .newwave import _at, _pcs
from .rock import _span_at
from .soul import _clear, _seven


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: le quattro parti (la terza e' il trio, il ruolo del ponte; la quarta quello dell'assolo) e la chiusa."""
    a, b, t, d = (names["first"], "verse", 8), (names["second"], "chorus", 8), (names["trio"], "bridge", 8), (names["last"], "solo", 8)
    body = {8: [b], 16: [a, b], 24: [a, b, a], 32: [a, a, b, b], 40: [a, a, b, t, d], 48: [a, a, b, b, t, d], 56: [a, a, b, b, a, t, d],
            72: [a, a, b, b, a, t, t, d, d]}
    if target > 84:
        turns = [a, a, b, b, a, t, t, d, d]
        return [*(turns * 20)[:max(1, target // 8)], (names["end"], "end", 4)]
    return [*body[min(body, key=lambda n: abs(n + 4 - target))], (names["end"], "end", 4)]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: il trio e l'ultima parte una quarta sopra (alla relativa maggiore se il brano e' in minore)."""
    role = sections[idx][1]
    away = role in ("bridge", "solo") or role == "end" and idx and sections[idx - 1][1] == "solo"
    return ((3, "major") if minor else (5, "")) if away else (0, "")


def _hand(span) -> List[int]:
    return sorted(_at(pc, 52) for pc in _pcs(span)[-3:])


def _low(span, before: int, fresh: bool, rng) -> int:
    """Il basso di un tempo forte: la fondamentale dove l'accordo arriva (non sempre), poi la nota dell'accordo piu' vicina a quella di prima."""
    tones = [m for m in range(29, 46) if m % 12 in _pcs(span)[:3] and m != before]
    root = min((m for m in range(29, 46) if m % 12 == span.root_pc), key=lambda m: (abs(m - before), m))
    if fresh and (rng.random() < 0.72 or root == before):
        return root
    near = [m for m in tones if abs(m - before) <= 7] or tones
    return min(near, key=lambda m: (abs(m - before), m)) if fresh else rng.choice(sorted(near, key=lambda m: (abs(m - before), m))[:2])


def stride(chords, total: float, scale, seed: str, velocity: int, held: bool, full: bool = True) -> list:
    """La sinistra: il basso e l'accordo a crome. Il basso si muove vicino, sulle note dell'accordo; in fondo alle frasi cammina in
    ottave, o ribatte due ottave verso la frase che arriva. 'held': la parte col passo spezzato, dove ogni due battute la sinistra si
    ferma. 'full': il basso in ottave, se no la nota sola."""
    rng, out, bars = random.Random(seed), [], int(round(total / 4.0))
    walk, knock = rng.choice(((3, 7), (7,), (1, 7), (3, 5))), rng.choice(((3,), (1, 5), (5,), ()))
    low, seen = 36, None
    for bar in range(bars):
        for k in range(8):
            t = 4.0 * bar + k / 2.0
            span = _span_at(chords, t)
            if bar % 8 in walk and k >= 4 and bar < bars - 1:   # la sinistra cammina in ottave verso l'accordo che arriva
                goal = _at(_span_at(chords, 4.0 * bar + 4.0).root_pc, 33)
                path = [m for m in range(goal - 9, goal) if m % 12 in scale][-4:]
                low = path[k - 4]
                out.append((t, 0.5, [low, low + 12], velocity - 4 + k))
                continue
            if held and bar % 2 and k > 2:
                continue
            if bar % 8 in knock and k == 7 and bar < bars - 1:   # la seconda ottava di fila, sotto l'accordo che arriva
                low = _low(span, low, False, rng)
                out.append((t, 0.5, [low, low + 12], velocity - 4))
            elif k % 2:
                out.append((t, 0.5, _hand(span), velocity - 14))
            else:
                low = _at(span.root_pc, 33) if t == 0 else _low(span, low, span is not seen, rng)
                seen = span
                out.append((t, 0.5, [low, low + 12] if full or k == 0 else [low + 12 if low < 34 else low], velocity - (0 if k % 4 == 0 else 4)))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le due mani di una sezione. 'ring': il brano finisce qui, sull'ottava e l'accordo secchi."""
    from .bigband import _melody_notes, _write
    scale, sung = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or []
    # la prima parte a mezza voce, la sua ripresa e la seconda piu' forti, il trio piano, l'ultima a piene mani
    down = {"light": 5, "normal": 2}.get(level, 0) + (7 if role == "bridge" and not turn else 4 if role == "verse" and not turn else -3 if role in ("chorus", "solo", "end") else 0)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 16, ((0.0, 0.5, 100), (1.0, 0.5, 106)))
    out: Dict[str, str] = {}
    if free_part(c, "comp"):
        held = role == "bridge" and random.Random(f"{c['seeds']['comp']}/ragtime/trio").random() < 0.4
        events = stride(chords, total, scale, f"{c['seeds']['comp']}/ragtime/{role}", 88 - down, held, role != "verse" or turn > 0)
        out["comp"] = line("comp", _clear(events, sung), lambda span: [_at(span.root_pc, 33), _at(span.root_pc, 45), *_hand(span)])
    if free_part(c, "melody") and sung and all(abs(4 * x - round(4 * x)) < 1e-6 for n in sung for x in n[:2]):
        stop, notes = total - 4.0 if ring else total, []     # la destra: le note che pesano hanno sotto l'ottava o una nota dell'accordo
        thick = c["instruments"]["melody"] in ("Piano", "Accordion") and role != "verse" or turn and c["instruments"]["melody"] == "Piano"
        for t, d, p, v in sung:
            if t >= stop - 1e-6:
                continue
            under = [m for m in range(p - 9, p - 2) if m % 12 in _pcs(_span_at(chords, t))] if thick and (d >= 0.5 or t % 1 < 1e-6) else []
            notes.append((t, min(d, stop - t), [*under[-1:], p], v))
        if ring:
            top = min((m for m in range(60, 90) if m % 12 == _span_at(chords, stop).root_pc), key=lambda m: abs(m - notes[-1][2][-1])) if notes else 72
            notes += [(stop, 0.5, [top], 98), (stop + 1.0, 0.5, [top], 104)]
        out["melody"] = _write(within(notes, c["instruments"]["melody"], []), total, 16)
    if free_part(c, "bass"):
        events = [(float(t), 1.0, [_at(_span_at(chords, float(t)).root_pc, 28)], 84 - down) for t in range(0, int(round(total)), 2)]
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 28)])
    return guests(c, out, line, chords, sung, total, 60 - down)
