"""La salsa dei brani rapidi: il canto e il coro, il pianoforte che gira, il basso che anticipa, gli ottoni, le percussioni.

I ritmi sono quelli della clave, su due battute. I temi nascono qui, dal vocabolario del pregone: la nota ribattuta sul levare, la
frase che finisce prima del battere, il coro sempre uguale e il solista che ogni volta gli risponde in un altro modo.

  - la prima parte canta strofe e coro; poi il montuno, un giro corto che si ripete mentre il solista improvvisa, e il mambo degli ottoni;
  - il basso salta il primo tempo: suona sul levare del due e sul quattro, gia' sull'accordo che arriva;
  - il pianoforte non smette mai il montuno: una figura di due battute, a ottave, che prende l'accordo nuovo sull'ultimo levare;
  - la clave due-tre tiene insieme tutto; nella strofa la bacchetta sul fianco dei timbales, nel coro la campana.
"""

import random
from typing import Dict, List, Optional

from .insieme import cell_text, free_part, guests, kindred, led, tale, thirds, turned, writer, with_octave
from .newwave import _at, _pcs, _settle
from .reggae import sing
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
# il montuno del pianoforte, due battute sulla clave due-tre: "o" l'ottava, "i" le due note in mezzo, "n" l'ottava sulla nota accanto
MONTUNO = (
    ((0.0, "o"), (1.0, "i"), (1.5, "o"), (2.5, "i"), (3.5, "n"), (4.5, "i"), (5.5, "o"), (6.5, "i"), (7.5, "n")),
    ((0.0, "o"), (1.0, "o"), (1.5, "i"), (2.5, "n"), (3.5, "i"), (4.5, "o"), (5.5, "i"), (6.5, "n"), (7.5, "o")),
    ((0.0, "o"), (0.5, "i"), (1.0, "n"), (1.5, "i"), (2.5, "o"), (3.0, "i"), (3.5, "n"), (4.5, "i"), (5.0, "o"), (5.5, "i"), (6.5, "n"), (7.0, "i"), (7.5, "o")),
    ((0.0, "i"), (1.0, "i"), (1.5, "o"), (2.0, "i"), (2.5, "n"), (3.5, "o"), (4.5, "i"), (5.0, "o"), (5.5, "n"), (6.5, "i"), (7.5, "o")),
)
# i temi, due battute per figura, i gradi contati sulla scala (0 = la tonica), mai oltre il nono: piu' su la tromba finisce e la frase si
# schiaccia. Ogni figura ha un salto o un arpeggio e una nota lunga che entra prima del battere. La strofa che racconta...
PREGONE = {"a": (
    ((1, .5, 4), (1.5, .5, 5), (2, .5, 6), (2.5, 1, 7), (3.5, 1.5, 4), (5.5, .5, 3), (6, .5, 2), (6.5, 1, 3)),
    ((0.5, .5, 0), (1, .5, 2), (1.5, 1, 4), (2.5, 1, 7), (3.5, 1.5, 5), (5.5, .5, 4), (6, 1.5, 3)),
    ((0.5, .5, 7), (1, .5, 7), (1.5, 1, 9), (2.5, .5, 8), (3, .5, 7), (3.5, 2, 5), (6, .5, 4), (6.5, 1, 3)),
    ((1, .5, 2), (1.5, .5, 4), (2, .5, 7), (2.5, .5, 6), (3, .5, 5), (3.5, 1.5, 7), (5.5, .5, 6), (6, 1.5, 5)),
    ((0, 1.5, 7), (1.5, .5, 5), (2, .5, 4), (2.5, 1, 5), (3.5, 1.5, 3), (5.5, .5, 2), (6, 1.5, 4)),
), "b": (
    ((1, .5, 5), (1.5, .5, 6), (2, .5, 7), (2.5, 1, 5), (3.5, 1.5, 3), (5.5, .5, 2), (6, 1.5, 1)),
    ((0.5, .5, 3), (1, .5, 5), (1.5, 1, 8), (2.5, 1, 7), (3.5, 1.5, 6), (5.5, .5, 5), (6, 1.5, 4)),
    ((0, 1, 8), (1.5, .5, 7), (2, .5, 6), (2.5, 1, 7), (3.5, 1, 4), (5, .5, 5), (5.5, 2, 4)),
), "z": (
    ((1, .5, 4), (1.5, .5, 5), (2, .5, 4), (2.5, 1, 2), (3.5, .5, 1), (4.5, .5, 2), (5, .5, 1), (5.5, 2, 0)),
    ((0.5, .5, 7), (1, .5, 7), (1.5, 1, 5), (2.5, .5, 4), (3, .5, 3), (3.5, 1, 1), (4.5, .5, 2), (5.5, 2, 0)),
    ((0.5, .5, 2), (1, .5, 4), (1.5, 1.5, 7), (3.5, .5, 5), (4, .5, 4), (4.5, .5, 2), (5, .5, 1), (5.5, 2, 0)),
)}
# ...il coro, due battute sempre uguali...
CORO = (
    ((0, 1, 4), (1.5, .5, 4), (2, .5, 5), (2.5, 1, 7), (4.5, .5, 7), (5, .5, 5), (5.5, 2, 4)),
    ((0.5, .5, 2), (1, .5, 4), (1.5, 1.5, 7), (3.5, 1, 8), (5, .5, 7), (5.5, 2, 6)),
    ((0, .5, 7), (0.5, 1, 7), (1.5, .5, 5), (2.5, .5, 4), (3.5, 1.5, 9), (5.5, .5, 8), (6, 1.5, 7)),
    ((1, .5, 4), (1.5, .5, 7), (2, .5, 8), (2.5, 1, 9), (3.5, 1, 7), (5, .5, 6), (5.5, .5, 5), (6, 1.5, 4)),
    ((0, 1.5, 9), (1.5, 1, 7), (2.5, 1, 8), (3.5, 1.5, 5), (5.5, .5, 6), (6, 1.5, 7)),
)
# ...e chi gli risponde, che nel montuno resta solo
SONEO = (
    ((0.5, .5, 4), (1, .5, 5), (1.5, .5, 7), (2, .5, 8), (2.5, 1, 9), (3.5, 1, 7), (5, .5, 5), (5.5, 1.5, 4)),
    ((0, .5, 9), (0.5, .5, 7), (1, .5, 4), (1.5, 1, 7), (2.5, .5, 6), (3, .5, 5), (3.5, 1.5, 3), (5.5, .5, 4), (6, 1.5, 5)),
    ((0.5, .5, 0), (1, .5, 2), (1.5, .5, 4), (2, .5, 7), (2.5, .5, 9), (3, .5, 8), (3.5, 1.5, 7), (5.5, .5, 6), (6, .5, 5), (6.5, 1, 4)),
    ((0.5, .5, 9), (1.5, .5, 9), (2.5, .5, 9), (3.5, 1.5, 7), (5.5, .5, 6), (6, .5, 5), (6.5, 1, 4)),
    ((0, 1.5, 9), (1.5, .5, 8), (2, .5, 7), (2.5, .5, 5), (3, .5, 4), (3.5, .5, 2), (4.5, .5, 3), (5, .5, 4), (5.5, 2, 7)),
    ((1, .5, 2), (1.5, .5, 2), (2, .5, 4), (2.5, 1, 7), (3.5, 1, 6), (5, .5, 7), (5.5, .5, 8), (6, 1.5, 9)),
)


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


def salsa_notes(name: str, harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Il tema: la strofa in quattro figure; nel coro la stessa frase torna e il solista le risponde; nel montuno il solista da solo."""
    role, cells = role.partition("/")[0], max(1, int(round(total / 8.0)))
    rng, turn = random.Random(f"{name}/salsa/coro"), int(seed) % 8                 # il coro torna uguale, il montuno no
    if role in ("chorus", "loop", "end", "bridge"):
        coro, *calls = kindred([rng.choice(CORO), *rng.sample(SONEO, 3)], f"{name}/salsa/coro")
        plan = [coro if k % 2 == 0 else calls[(k // 2) % 3] for k in range(cells)]
    elif role == "solo":
        calls = kindred(rng.sample(SONEO, 5), f"{name}/salsa/{turn}")
        plan = [calls[(k + turn) % 5] for k in range(cells)]
    else:
        tune = tale(f"{name}/salsa/strofa", PREGONE)
        plan = [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    plan = [tuple((s, d, g - max(0, max(n[2] for n in figure) - 9)) for s, d, g in figure) for figure in plan]
    scale = _seven(scale_pcs, tonic)
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, 0, role == "end", ahead=True)
    return (led(made, harmony, scale, pull=2.0, pure=0.5), harmony, *rest)


# chi tiene il tempo: la bacchetta sui timbales e la campana; il son, col bongo che martella; la campana dall'inizio; il guiro
BEATS = ("timbales", "son", "campana", "guiro")


def percussion(bars: int, role: str, seed: str, velocity: int, full: bool, fill: bool, crash: bool, ring: bool, how: str = "timbales") -> dict:
    """La clave, le conga, la bacchetta o la campana, i timbales in fondo alle sezioni. 'how': uno di BEATS."""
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
            bell = full or how == "campana"
            if how == "son" and not full:                    # il bongo: tutti gli ottavi, l'accento sull'uno e sul tre
                names, weight = [*names, "bongo_low" if k == 6 else "bongo_hi"], max(weight, velocity - (10 if k % 4 == 0 else 14 if k == 6 else 28))
            elif at in (BELL if bell else SHELL) and role != "intro" or role == "intro" and bar >= bars // 2 and at in BELL:
                names, weight = [*names, "cowbell" if bell or role == "intro" else "rimshot"], max(weight, velocity - (8 if k % 2 == 0 else 18))
            if how == "guiro" and role != "intro":
                names, weight = [*names, "guiro_long" if k % 4 == 0 else "guiro_short"] if k % 4 != 1 else names, max(weight, velocity - 20)
            if k in (6, 7):
                names, weight = [*names, "conga_open"], max(weight, velocity - 4)
            elif k == 2:
                names, weight = [*names, "conga_mute"], max(weight, velocity - 10)
            elif k == 5 and bar % 2:
                names, weight = [*names, "conga_low"], max(weight, velocity - 12)
            elif not names:                                  # il palmo che tiene il tempo sulla pelle
                names, weight = ["conga_mute"], velocity - 30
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


def tumbao(chords, total: float, sung, velocity: int, starts: bool = True) -> list:
    """Il basso: il levare del due e il quattro, che e' gia' la fondamentale dell'accordo dopo e scavalca la battuta. L'uno suona solo
    dove il brano comincia ('starts')."""
    out = [(0.0, 1.5, [_at(_span_at(chords, 0.0).root_pc, 31)], velocity)] if starts else []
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
            now = _span_at(chords, t0 + 3.0)
            tones = [_at(pc, 31) for pc in _pcs(now)[:3]]
            here = next((m for m in tones if not any((p - m) % 12 in (1, 6, 11) for p in late)), tones[0])
            out.append((t0 + 3.0, 1.0, [here], velocity - 4))
            if t0 + 4.0 < total - 1e-6:
                out.append((t0 + 4.0, 1.5, [goal], velocity - 2))
        else:
            out.append((t0 + 3.0, min(2.5, total - t0 - 3.0), [goal], velocity))
    return out


def montuno(chords, total: float, figure, velocity: int) -> list:
    """Il pianoforte: l'ottava sulla nota dell'accordo piu' vicina a quella di prima, le due note in mezzo; l'ultimo levare della battuta
    e' gia' dell'accordo che arriva."""
    out, lead = [], 69
    for pair in range(int(round(total / 8.0)) or 1):
        for s, what in figure:
            t = 8.0 * pair + s
            if t >= total - 1e-6:
                break
            pcs = _pcs(_span_at(chords, min(total - 0.25, t + 0.5 if s % 4 == 3.5 else t)))
            lead = min((m for m in range(64, 77) if m % 12 in pcs), key=lambda m: (abs(m - lead), abs(m - 69)))
            if what == "i":
                notes = [m for m in range(lead - 1, lead - 12, -1) if m % 12 in pcs][:2]
            else:
                below = next((m for m in range(lead - 1, 61, -1) if m % 12 in pcs), lead) if what == "n" else lead
                top = below if lead - below <= 4 else lead
                notes = [top - 12, top]
            out.append((t, 0.5, notes, velocity - (0 if what != "i" else 10) - (0 if s % 8 in (0.0, 5.5) else 4)))
    return out


def _block(chords, t: float, scale, top: int) -> List[int]:
    pcs = _pcs(_span_at(chords, t))
    lead = _settle(top, pcs, scale, 60, 79, True)
    return sorted({lead, *[m for m in range(lead - 1, lead - 12, -1) if m % 12 in pcs][:2]})


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """L'orchestra di una sezione. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _gaps, _melody_notes, _on_grid
    from .metal import _write as _write_cells
    scale, sung, bars = _seven(scale_pcs, tonic), _melody_notes(bodies.get("melody") or "") or [], int(round(total / 4.0))
    loud = role in ("chorus", "end", "loop", "solo", "bridge")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 4)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, HITS)
    # il fiato: pesa la nota che entra prima del battere e resta, le altre passano
    sung = [(t, d, p, min(120, v + (12 if d >= 1.0 and t % 1 else 6 if d >= 1.0 else -4))) for t, d, p, v in sung]
    out: Dict[str, str] = {}
    near = with_octave(sung, last_chorus)
    coro = []
    if free_part(c, "melody") and role == "chorus" and not bodies.get("harm") and _on_grid(sung, 0.5):      # il coro canta a due voci, il solista da solo
        both = [(t, d, notes if t % 16.0 < 8.0 - 1e-6 else notes[-1:], v) for t, d, notes, v in thirds(sung, chords, scale, 57)]
        out["melody"] = writer(c, [], chords, total, total, 8, ())("melody", both, None)
        coro = [e for e in both if e[0] % 16.0 < 8.0 - 1e-6]
        sung = [(t, d, p, v) for t, d, notes, v in both for p in reversed(notes)]
        near = with_octave(sung, last_chorus)
    elif free_part(c, "melody") and sung and _on_grid(sung, 0.5) and not ring:
        out["melody"] = writer(c, [], chords, total, total, 8, ())("melody", [(t, d, [p], v) for t, d, p, v in sung], None)
    if free_part(c, "comp"):
        events = montuno(chords, total, turned(f"{c['seeds']['comp']}/salsa", c["variants"][1], MONTUNO), 94 - down)
        out["comp"] = line("comp", _clear(events, near), lambda span: [_at(span.root_pc, 57), *sorted(_at(pc, 62) for pc in _pcs(span)[:3])])
    if free_part(c, "bass"):
        out["bass"] = line("bass", tumbao(chords, total, sung, 96 - down, not crash and role != "solo"), lambda span: [_at(span.root_pc, 31)])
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
            if turn or last_chorus:                          # quando il coro torna, gli ottoni lo raddoppiano un'ottava sotto
                events += [(t, d, [p - 12 for p in notes], 84 - down) for t, d, notes, _v in coro if notes[0] - 12 >= 48]
            taken = {e[0] for e in events}
            for a, b in _gaps(sung, total, 4.0):
                events += [(a + s, min(d, b - a - s), _block(chords, a + s, scale, 71), 86 - down) for s, d in ((0.0, .5), (0.5, .5), (1.5, .5)) if a + s < b - 0.25 and a + s not in taken]
        out["horn"] = line("horn", _clear(events, near), lambda span: sorted(_at(pc, 62) for pc in _pcs(span)[:3])) if events else ""
    if free_part(c, "drums"):
        out["drums"] = _write_cells(percussion(bars, role, f"{c['seeds']['drums']}/{role}/{turn + c.get('_lap', 0)}/salsa", 90 - down, loud, fill_last and bars >= 8, crash, ring,
                                              BEATS[c["variants"][2] % len(BEATS)]), bars)
    return guests(c, out, line, chords, sung, total, 58 - down)
