"""L'etnico 6/8 dei brani rapidi: la campana, la chiamata e il coro che risponde.

- la campana ha il disegno di sette colpi su due battute che regge tutto il resto; cassa e conga le girano intorno e il tamburo
  solista entra in fondo alle frasi;
- la marimba e la chitarra hanno due figure di due battute che si incastrano: dove una tace suona l'altra;
- il solista chiama con una frase che cambia, il coro risponde sempre con la stessa, a terze; nel ritornello cantano insieme;
- a meta' restano le percussioni e la marimba, e le voci rientrano una alla volta.

Prima la campana batteva i tempi, la batteria era quasi sempre uguale e la strofa aveva una nota per battuta.
"""

import random
from typing import Dict, List, Optional, Tuple

from .balcanico import _grip
from .marcia import within
from .newwave import _at, _degree, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

BAR, CELL = 3.0, 6.0
BELL = (0, 2, 4, 5, 7, 9, 11)                                # in ottavi, su due battute

# le chiamate del solista e le risposte del coro: (inizio, durata, grado) in quarti; la risposta sta nella seconda meta' della cellula di quattro battute
CALLS = (
    (((0, 1, 4), (1, .5, 5), (1.5, .5, 6), (2, .5, 7), (2.5, .5, 6), (3, 1, 5), (4, .5, 4), (4.5, 1, 3)),
     ((0, 1, 7), (1, .5, 8), (1.5, 1, 9), (2.5, .5, 8), (3, .5, 7), (3.5, .5, 6), (4, .5, 5), (4.5, 1, 4))),
    (((0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, 1, 6), (2.5, .5, 5), (3, 1, 4), (4, .5, 3), (4.5, 1, 4)),
     ((0, .5, 7), (.5, .5, 7), (1, .5, 8), (1.5, 1, 9), (2.5, .5, 8), (3, 1, 7), (4, .5, 6), (4.5, .5, 5), (5, .5, 4))),
    (((0, .5, 7), (.5, .5, 6), (1, .5, 5), (1.5, 1, 4), (2.5, .5, 5), (3, .5, 6), (3.5, .5, 5), (4, 1.5, 4)),
     ((0, .5, 9), (.5, .5, 8), (1, .5, 7), (1.5, 1, 6), (2.5, .5, 7), (3, .5, 8), (3.5, .5, 9), (4, 1.5, 8))),
    (((0, 1, 2), (1, .5, 3), (1.5, 1, 4), (2.5, .5, 5), (3, 1, 4), (4, .5, 5), (4.5, 1, 7)),
     ((0, 1, 4), (1, .5, 5), (1.5, 1, 7), (2.5, .5, 8), (3, .5, 9), (3.5, .5, 8), (4, .5, 7), (4.5, 1, 6))),
)
REPLIES = (
    ((0, .5, 2), (.5, .5, 3), (1, .5, 4), (1.5, 1, 5), (2.5, .5, 4), (3, .5, 3), (3.5, 1.5, 2)),
    ((0, 1, 4), (1, .5, 4), (1.5, 1, 3), (2.5, .5, 2), (3, 1, 1), (4, 1.5, 0)),
    ((0, 1, 4), (1, .5, 5), (1.5, 1, 4), (2.5, .5, 3), (3, 1, 2), (4, .5, 3), (4.5, 1, 4)),
    ((0, 1.5, 4), (1.5, 1, 5), (2.5, .5, 4), (3, 1, 3), (4, 1.5, 2)),
)
HOOKS = (
    ((0, 1, 7), (1, .5, 8), (1.5, 1, 9), (2.5, .5, 8), (3, 1, 7), (4, .5, 6), (4.5, 1, 7)),
    ((0, .5, 9), (.5, 1, 9), (1.5, .5, 8), (2, .5, 7), (2.5, .5, 6), (3, 1, 7), (4, .5, 8), (4.5, 1, 7)),
    ((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, 1, 10), (2.5, .5, 9), (3, 1, 8), (4, .5, 9), (4.5, 1, 8)),
)
# le figure che si incastrano, in ottavi su due battute: (marimba, chitarra)
WEAVES = (((0, 2, 3, 5, 6, 8, 10), (1, 4, 7, 9, 11)), ((0, 1, 3, 4, 7, 9, 10), (2, 5, 6, 8, 11)), ((0, 3, 4, 6, 8, 9, 11), (1, 2, 5, 7, 10)))
LADDER = ((0, 2, 1, 3, 2, 1, 2), (2, 1, 0, 1, 3, 2, 1), (0, 1, 2, 3, 1, 2, 0), (3, 2, 3, 1, 2, 0, 1))
# il basso, in ottavi su due battute: (ottavo, durata, passo); tre contro due, e lascia libero l'uno della seconda battuta
BASS = (((0, 3, 0), (4, 2, 7), (8, 2, 0), (10, 2, 7)), ((0, 2, 0), (3, 2, 0), (5, 3, 7), (9, 3, 0)), ((0, 3, 0), (3, 2, 7), (7, 2, 7), (9, 2, 0), (11, 1, 0)))
# conga e tamburo: (ottavo, suono, peso) su due battute
CONGAS = (((2, "conga_open", 76), (3, "conga_mute", 56), (5, "conga_open", 82), (8, "conga_open", 76), (10, "conga_mute", 56), (11, "conga_open", 84)),
          ((1, "conga_mute", 54), (2, "conga_open", 80), (4, "conga_mute", 56), (7, "conga_open", 78), (8, "conga_open", 72), (11, "conga_open", 84)),
          ((2, "conga_mute", 58), (4, "conga_open", 80), (5, "conga_open", 74), (9, "conga_mute", 56), (10, "conga_open", 82), (11, "conga_open", 76)))
LEADS = (((6, "timbale_hi", 92), (7, "timbale_hi", 80), (8, "timbale_low", 92), (10, "timbale_hi", 96), (11, "timbale_low", 88)),
         ((5, "timbale_low", 84), (6, "timbale_hi", 94), (8, "timbale_hi", 84), (9, "timbale_low", 92), (11, "timbale_hi", 98)),
         ((6, "tom1", 90), (7, "tom1", 78), (8, "tom2", 90), (9, "tom2", 80), (10, "floor", 96), (11, "floor", 88)))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: strofa (chiamata e risposta), ritornello (tutti), il giro di percussioni."""
    verse, chorus, drum = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["drum"], "solo", 8)
    body = ([verse, chorus], [verse, chorus, chorus], [verse, chorus, verse, drum, chorus], [verse, chorus, verse, chorus, drum, chorus],
            [verse, verse, chorus, verse, chorus, drum, chorus, chorus], [verse, verse, chorus, verse, chorus, drum, verse, chorus, drum, verse, chorus, chorus])
    return [(names["intro"], "intro", 8 if target >= 40 else 4), *min(body, key=lambda b: abs(sum(n for *_names, n in b) + (16 if target >= 40 else 8) - target)), (names["end"], "end", 4)]


def reply_of(seed) -> tuple:
    """La risposta del coro, la stessa per tutto il brano."""
    return random.Random(f"{seed}/etnico/risposta").choice(REPLIES)


def call_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] del solista su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    cells, rng = max(1, int(round(total / CELL))), random.Random(f"{theme}/etnico/{'verse' if role in ('verse', 'solo') else 'chorus'}")
    if role in ("verse", "solo"):
        first, second = rng.choice(CALLS)
        if turn % 2:                                         # la ripresa: la stessa chiamata, la seconda finisce in alto
            second = (*second[:-2], *((s, d, g + 2) for s, d, g in second[-2:]))
        order = (first, second)
        plan = [order[k // 2 % 2] if k % 2 == 0 else () for k in range(cells)]
    else:
        hook, reply = rng.choice(HOOKS), reply_of(theme)
        plan = [hook if k % 2 == 0 else tuple((s, d, g + 5 if g + 5 <= 9 else g) for s, d, g in reply) for k in range(cells)]
    return sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                total - BAR if role == "end" else total, lift, 0, role == "end", cell=CELL, bar=BAR)


# ------------------------------------------------------------ il gruppo

def weave(chords, total: float, slots, ladder, scale, low: int, velocity: int) -> list:
    out = []
    for cell in range(int(round(total / CELL))):
        for k, slot in enumerate(slots):
            t = CELL * cell + slot / 2.0
            grip = _grip(_span_at(chords, t), scale, low)
            rungs = [*grip, grip[0] + 12]
            out.append((t, 0.5, [rungs[ladder[k % len(ladder)]]], velocity - (0 if slot % 6 == 0 else 7)))
    return out


def choir(chords, total: float, scale, tonic: int, reply, velocity: int, both: bool = False) -> list:
    """Il coro: la risposta a terze nella seconda coppia di battute di ogni quattro; 'both': un accordo tenuto anche sotto la chiamata."""
    out, home = [], 57 + (tonic - 57) % 12
    home -= 12 if home + 5 > 67 else 0
    for cell in range(int(round(total / CELL))):
        t0 = CELL * cell
        if cell % 2 == 0:
            if both:
                out += [(t0 + b, 3.0, _grip(_span_at(chords, t0 + b), scale, 55), velocity - 16) for b in (0.0, 3.0)]
            continue
        for s, d, g in reply:
            t = t0 + s
            pcs = _pcs(_span_at(chords, t))
            top = _settle(home + _degree(scale, tonic, g + 2), pcs, scale, 55, 79, d >= 1.0)
            under = max((p for p in range(top - 5, top - 2) if p % 12 in (pcs if d >= 1.0 else scale)), default=None)
            out.append((t, d, [top] if under is None else [under, top], velocity))
    return out


def drums(bars: int, role: str, seed: int, down: int, crash: bool, turn: int = 0, ring: bool = False) -> dict:
    """La campana, la cassa sulle due pulsazioni, le conga; nell'introduzione entrano una alla volta, nel giro di percussioni parla il tamburo."""
    song, rng = random.Random(f"{seed}/etnico/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/etnico")
    conga, leads = song.choice(CONGAS), song.sample(LEADS, len(LEADS))
    cells: Dict[int, Tuple[int, str, int]] = {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[12 * bar], cells[12 * bar + 6] = (2, "[kick conga_open]", 104), (2, "[kick crash]", 108)
            break
        shown = 3 if role != "intro" else 1 + int(3 * bar / bars)
        lead = bar % 2 and (bar % 4 == 3 if role != "solo" else True)
        talk = {slot: (name, weight) for slot, name, weight in leads[(bar // 2 + turn) % len(leads)]} if lead and shown == 3 else {}
        for i in range(6):
            at, names, velocity = i + 6 * (bar % 2), [], 0
            if at in BELL:
                names, velocity = ["cowbell"], 86 if at in (0, 7) else 74
            if shown >= 2 and i in (0, 3) and not (i == 3 and role == "verse" and bar % 4 == 1):
                names.append("kick")
                velocity = max(velocity, 96 if i == 0 else 84)
            for slot, name, weight in conga if shown >= 3 else ():
                if slot == at and not talk:
                    names.append(name)
                    velocity = max(velocity, weight)
            if at in talk:
                names.append(talk[at][0])
                velocity = max(velocity, talk[at][1])
            if bar == 0 and i == 0 and crash:
                names.append("crash")
            if role in ("chorus", "end", "loop", "fade") and i in (0, 3):
                names.append("clap")
            if not names:
                names, velocity = ["hihat"], 44
            cells[12 * bar + 2 * i] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", max(24, min(120, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi due colpi."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    scale, bars = _seven(scale_pcs, tonic), int(round(total / BAR))
    sung = _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "end", "loop", "fade")
    down = {"light": 6, "normal": 3}.get(level, 0) + (0 if loud else 5)
    stop, out = total - BAR if ring else total, {}
    high, low = random.Random(f"{c['seeds']['comp']}/etnico").choice(WEAVES)
    crng = random.Random(f"{c['seeds']['comp']}/{c['seeds'].get('comp2')}/etnico")
    ladders = crng.sample(LADDER, 2)

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6]
            events += [(stop, 0.5, final(_span_at(chords, stop)), 96), (stop + 1.5, 1.5, final(_span_at(chords, stop)), 100)]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, 8) if events else ""

    if free("comp"):
        events = weave(chords, total, high, ladders[0], scale, 55, 92 - down)
        if role == "intro" and bars >= 8:                    # prima le percussioni, poi la marimba
            events = [e for e in events if e[0] >= total / 2 - 1e-6]
        out["comp"] = line("comp", _clear(events, sung), lambda span: _grip(span, scale, 55))
    if free("comp2"):
        events = weave(chords, total, low, ladders[1], scale, 50, 88 - down) if loud or role == "verse" and (turn or opened) else []
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _grip(span, scale, 50)) if events else ""
    if free("bass"):
        figure, events = random.Random(f"{c['seeds']['bass']}/etnico").choice(BASS), []
        for cell in range(int(round(total / CELL))) if role not in ("intro", "solo") else ():
            for slot, dur, step in figure:
                t = CELL * cell + slot / 2.0
                span = _span_at(chords, t)
                root = _at(span.root_pc, 31)
                note = root if not step else _at((span.root_pc + 7) % 12, 31) if (span.root_pc + 7) % 12 in _pcs(span) else root
                until = min([s.start_beat for s in chords if s.start_beat > t + 1e-6] or [total])
                events.append((t, min(dur / 2.0, until - t), [note], 100 - down - (0 if slot == 0 else 6)))
        out["bass"] = line("bass", events, lambda span: [_at(span.root_pc, 31)]) if events else ""
    if free("pad"):
        voices: List = [] if role == "intro" else choir(chords, total, scale, tonic, reply_of(c["seeds"]["melody"] % 2 ** 31), 92 - down, loud and turn > 0)
        if role == "solo":                                   # nel giro di percussioni le voci rientrano alla fine
            voices = [e for e in voices if e[0] >= total / 2 - 1e-6]
        out["pad"] = line("pad", _clear(voices, sung), lambda span: _grip(span, scale, 57)) if voices else ""
    if free("drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], down // 2, crash, turn + c.get("_lap", 0), ring), total / 4)
    return out
