"""La salsa dei brani rapidi: il canto e il coro, il pianoforte che gira, il basso che anticipa, gli ottoni, le percussioni.

I ritmi sono quelli della clave, su due battute; i passi dei temi sono contati su una ventina di brani cubani liberi (core.antichi).
I temi nascono qui.

  - la prima parte canta strofe e coro; poi il montuno, un giro corto che si ripete mentre il solista improvvisa, e il mambo degli ottoni;
  - il basso salta il primo tempo: suona sul levare del due e sul quattro, gia' sull'accordo che arriva;
  - la prima strofa puo' avere il basso del son, coi tre colpi della habanera, contato su una ventina di danze e canzoni cubane antiche;
  - la clave due-tre tiene insieme tutto; nella strofa la bacchetta sul fianco dei timbales, nel coro la campana.
"""

import random
from typing import Dict, List

from .chacha import MONTUNO, MONTUNO_LIGHT, montuno
from .insieme import cell_text, free_part, guests, writer
from .newwave import _at, _pcs, _settle
from .rock import _span_at
from .soul import _clear, _seven

CLAVE = (2, 4, 8, 11, 14)                                    # due-tre, in ottavi dentro due battute
SHELL = (0, 2, 4, 5, 7, 8, 10, 11, 13, 15)                   # la bacchetta sul fianco
BELL = (0, 2, 4, 5, 6, 8, 10, 12, 13, 14)                    # la campana
# il mambo degli ottoni, due battute sempre uguali: (inizio, durata)
MAMBO = (((0.0, .5), (0.5, .5), (1.5, .5), (2.5, .5), (3.0, 1.0), (5.0, .5), (5.5, .5), (6.5, 1.0)),
         ((0.5, .5), (1.0, .5), (2.0, .5), (2.5, 1.0), (4.0, .5), (5.5, .5), (6.0, .5), (7.0, .5)),
         ((0.0, 1.0), (1.5, .5), (2.0, .5), (3.0, .5), (4.5, .5), (5.0, .5), (5.5, 1.0), (7.0, .5)))
HITS = ((0.0, 0.5, 106), (1.5, 0.5, 112))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: gli ottoni, la strofa, il coro, il montuno (il ruolo dell'assolo), il mambo (quello del ponte)."""
    a, r, s, m = (names["verse"], "verse", 8), (names["coro"], "chorus", 8), ("Montuno", "solo", 8), ("Mambo", "bridge", 8)
    head, tail = (names["intro"], "intro", 8), (names["end"], "end", 4)
    body = {8: [r], 16: [a, r], 24: [a, r, s], 32: [a, a, r, s], 40: [a, a, r, s, r], 48: [a, a, r, s, m, r], 64: [a, a, r, a, r, s, m, r],
            80: [a, a, r, a, r, s, r, m, s, r], 96: [a, a, r, a, a, r, s, r, m, s, m, r]}
    if target > 116:
        opened = [a, a, r, a, a, r]
        return [head, *[*opened, *([s, r, m, s, r] * 60)][:max(1, (target - 12 + 4) // 8 - 1)], r, tail]
    if target < 20:
        return [*body[8 if target < 14 else 16], tail]
    return [head, *body[min(body, key=lambda n: abs(n + 12 - target))], tail]


def percussion(bars: int, role: str, seed: str, velocity: int, full: bool, fill: bool, crash: bool, ring: bool) -> dict:
    """La clave, le conga, la bacchetta o la campana, i timbales in fondo alle sezioni."""
    rng, cells = random.Random(seed), {}
    calls = rng.sample(((8, 10, 11, 12, 14), (8, 9, 10, 12, 13, 14, 15), (10, 12, 13, 14, 15)), 3)
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar], cells[16 * bar + 6] = (2, "[timbale_hi kick]", velocity + 8), (2, "[timbale_low kick crash]", velocity + 14)
            break
        last = fill and bar == bars - 1
        for k in range(8):
            at, names, weight = k + 8 * (bar % 2), [], 0
            if last and k >= 4:
                break
            if at in CLAVE:
                names, weight = ["claves"], velocity - 6
            if at in (BELL if full else SHELL) and role != "intro" or role == "intro" and bar >= bars // 2 and at in BELL:
                names, weight = [*names, "cowbell" if full or role == "intro" else "rimshot"], max(weight, velocity - (8 if k % 2 == 0 else 18))
            if k in (6, 7):
                names, weight = [*names, "conga_open"], max(weight, velocity - 4)
            elif k == 2:
                names, weight = [*names, "conga_mute"], max(weight, velocity - 10)
            elif k == 5 and bar % 2:
                names, weight = [*names, "conga_low"], max(weight, velocity - 12)
            if full and k in (3, 6):
                names, weight = [*names, "kick"], max(weight, velocity - 10)
            if not names:
                names, weight = ["maracas"], velocity - 26
            if crash and bar == 0 and k == 0:
                names = [*names, "crash"]
            cells[16 * bar + 2 * k] = (2, cell_text(names[:4]), max(24, min(118, weight + rng.randint(-3, 3))))
        if last:
            for i in calls[bar % 3]:
                cells[16 * bar + i] = (1, "timbale_hi" if i % 4 else "timbale_low", max(24, min(118, velocity - 8 + 2 * (i - 8))))
    return cells


def tumbao(chords, total: float, sung, velocity: int) -> list:
    """Il basso: il levare del due e il quattro, che e' gia' la fondamentale dell'accordo dopo e scavalca la battuta."""
    first = _at(_span_at(chords, 0.0).root_pc, 31)
    out = [(0.0, 1.5, [first], velocity)]
    for bar in range(int(round(total / 4.0))):
        t0 = 4.0 * bar
        span, after = _span_at(chords, t0 + 1.5), _span_at(chords, min(total - 0.25, t0 + 4.0))
        fifth = (span.root_pc + 7) % 12
        mid = _at(fifth, 33) if fifth in _pcs(span) else _at(span.root_pc, 31)
        if any((p - mid) % 12 == 6 for a, b, p, _v in sung if a < t0 + 3.0 and t0 + 1.5 < a + b):
            mid = _at(span.root_pc, 31)
        goal = _at(after.root_pc, 31)
        late = [p for a, b, p, _v in sung if a < t0 + 4.0 - 1e-6 and t0 + 3.0 < a + b - 1e-6]
        out.append((t0 + 1.5, 1.5, [mid], velocity - 6))
        if any((p - goal) % 12 in (1, 6, 11) for p in late):     # il canto e' ancora sull'accordo di prima: il basso aspetta la battuta
            here = _at(_span_at(chords, t0 + 3.0).root_pc, 31)
            out.append((t0 + 3.0, 1.0, [here], velocity - 4))
            if t0 + 4.0 < total - 1e-6:
                out.append((t0 + 4.0, 1.5, [goal], velocity - 2))
        else:
            out.append((t0 + 3.0, min(2.5, total - t0 - 3.0), [goal], velocity))
    return out


def tresillo(chords, total: float, sung, velocity: int) -> list:
    """Il basso del son, piu' antico: tre colpi per battuta, la fondamentale sull'uno, la quinta sul levare del due, il quattro che torna."""
    out = []
    for bar in range(int(round(total / 4.0))):
        for s, d, fifth in ((0.0, 1.5, False), (1.5, 1.5, True), (3.0, 1.0, False)):
            t = 4.0 * bar + s
            span = _span_at(chords, t)
            low, high = _at(span.root_pc, 31), (span.root_pc + 7) % 12
            if fifth and high in _pcs(span) and not any((p - high) % 12 == 6 for a, b, p, _v in sung if a < t + d and t < a + b):
                low = min((m for m in range(28, 46) if m % 12 == high), key=lambda m: (abs(m - low), m))
            out.append((t, d, [low], velocity - (0 if s == 0 else 6)))
    return out


def _block(chords, t: float, scale, top: int) -> List[int]:
    pcs = _pcs(_span_at(chords, t))
    lead = _settle(top, pcs, scale, 60, 79, True)
    return sorted({lead, *[m for m in range(lead - 1, lead - 12, -1) if m % 12 in pcs][:2]})


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """L'orchestra di una sezione. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _gaps, _melody_notes
    from .metal import _write as _write_cells
    scale, sung, bars = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or [], int(round(total / 4.0))
    loud = role in ("chorus", "end", "loop", "solo", "bridge")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 4)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, HITS)
    out: Dict[str, str] = {}
    song = random.Random(f"{c['seeds']['comp']}/salsa")
    full, light = song.choice(MONTUNO), song.choice(MONTUNO_LIGHT)
    if free_part(c, "comp"):
        events = montuno(chords, total, full if loud or turn else light, (92 - down) / 100.0)
        out["comp"] = line("comp", _clear(events, sung), lambda span: [_at(span.root_pc, 57), *sorted(_at(pc, 62) for pc in _pcs(span)[:3])])
    if free_part(c, "bass"):
        old = random.Random(f"{c['seeds']['bass']}/salsa/son").random() < 0.5      # la prima strofa come nel son
        out["bass"] = line("bass", (tresillo if old and role == "verse" and not turn else tumbao)(chords, total, sung, 96 - down), lambda span: [_at(span.root_pc, 31)])
    if free_part(c, "horn"):                                 # gli ottoni: il mambo, e le risposte nei buchi del canto
        rng, events = random.Random(f"{c['seeds']['horn']}/salsa"), []
        riff, shape = rng.choice(MAMBO), [rng.choice((67, 70, 72, 74)) for _k in range(8)]
        if role in ("intro", "bridge") or role == "solo" and turn:
            for pair in range((bars + 1) // 2):
                for (s, d), top in zip(riff, shape):
                    t = 8.0 * pair + s
                    if t < total - 1e-6 and not (role == "solo" and pair % 2 == 0):
                        d = min(d, 4.0 - t % 4.0)
                        events.append((t, d, _block(chords, t, scale, top + (2 if pair % 4 == 3 else 0)), 90 - down - (0 if d >= 1 else 5)))
        elif role != "verse" or turn:
            for a, b in _gaps(sung, total, 4.0):
                events += [(a + s, min(d, b - a - s), _block(chords, a + s, scale, 71), 86 - down) for s, d in ((0.0, .5), (0.5, .5), (1.5, .5)) if a + s < b - 0.25]
        out["horn"] = line("horn", _clear(events, sung), lambda span: sorted(_at(pc, 62) for pc in _pcs(span)[:3])) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(percussion(bars, role, f"{c['seeds']['drums']}/{role}/{turn + c.get('_lap', 0)}/salsa", 90 - down, loud, fill_last and bars >= 8, crash, ring), bars)
    return guests(c, out, line, chords, sung, total, 58 - down)
