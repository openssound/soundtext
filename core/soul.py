"""Il soul dei brani rapidi: la voce che chiede, i fiati che rispondono, il basso che canta. Due modi, secondo l'atmosfera:

- il lento (malinconica, romantica, nostalgica, calma, solenne, sensuale, serena, intima): comincia con poco (basso, piano elettrico
  e voce), poi entrano l'organo, la batteria piena, i fiati tenuti; l'ultimo ritornello e' il piu' pieno;
- il mosso (allegra, festosa, grintosa, elegante): il riff dei fiati apre e torna, la chitarra (o il piano) batte in levare, il
  basso a sincopi sui gradi dell'accordo.

Prima i fiati si sentivano solo nel break, il basso della strofa faceva due note a battuta e le strofe erano uguali.
"""

import random
from typing import Dict, List, Optional, Tuple

from .newwave import _at, _degree, _pcs, _settle
from .rock import _held, _span_at

CELL = 8.0

# la voce: (inizio, durata, grado), in quarti, su due battute. La strofa: la domanda (sul battere o in levare), la nota tenuta, la discesa; poi tace
VERSE = (
    ((0.5, 0.5, 4), (1.0, 1.5, 4), (2.5, 0.5, 3), (3.0, 0.5, 2), (3.5, 1.5, 1), (5.0, 1.0, 0)),
    ((0.0, 1.0, 2), (1.0, 0.5, 3), (1.5, 2.0, 4), (3.5, 0.5, 5), (4.0, 0.5, 4), (4.5, 0.5, 3), (5.0, 1.0, 2)),
    ((0.0, 0.5, 4), (0.5, 1.5, 6), (2.0, 0.5, 5), (2.5, 1.5, 4), (4.5, 0.5, 3), (5.0, 1.0, 2)),
    ((1.0, 0.5, 0), (1.5, 0.5, 2), (2.0, 0.5, 3), (2.5, 2.0, 4), (4.5, 0.5, 3), (5.0, 0.5, 2), (5.5, 0.5, 0)),
    ((0.0, 1.5, 2), (1.5, 0.5, 1), (2.0, 1.0, 2), (3.5, 1.5, 4), (5.0, 0.5, 3), (5.5, 1.0, 2)),
)
VERSE_CLOSE = (
    ((0.0, 1.0, 4), (1.0, 1.0, 5), (2.0, 0.5, 4), (2.5, 1.5, 6), (4.5, 0.5, 5), (5.0, 2.0, 4)),
    ((0.0, 0.5, 2), (0.5, 0.5, 3), (1.0, 1.5, 4), (2.5, 0.5, 5), (3.0, 1.5, 6), (4.5, 0.5, 7), (5.0, 2.0, 6)),
)
# il ritornello: il titolo (la frase corta che torna uguale) e il grido
CHORUS = (
    (((0.0, 1.5, 7), (1.5, 1.0, 7), (2.5, 0.5, 6), (3.0, 1.0, 4), (4.0, 1.0, 5), (5.0, 1.5, 6)),
     ((0.0, 1.5, 7), (1.5, 1.0, 7), (2.5, 0.5, 6), (3.0, 1.0, 4), (4.5, 0.5, 3), (5.0, 1.5, 2))),
    (((0.0, 0.5, 4), (0.5, 0.5, 6), (1.0, 2.0, 7), (3.5, 0.5, 8), (4.0, 1.0, 7), (5.0, 1.5, 6)),
     ((0.0, 0.5, 4), (0.5, 0.5, 6), (1.0, 2.0, 7), (3.5, 0.5, 8), (4.0, 1.0, 9), (5.0, 1.5, 7))),
    (((0.0, 2.0, 9), (2.0, 0.5, 8), (2.5, 1.5, 7), (4.0, 1.0, 6), (5.0, 0.5, 7), (5.5, 1.5, 4)),
     ((0.0, 2.0, 9), (2.0, 0.5, 8), (2.5, 1.5, 7), (4.5, 0.5, 8), (5.0, 2.0, 7))),
)
CHORUS_CLOSE = (
    ((0.0, 1.5, 9), (1.5, 0.5, 8), (2.0, 1.5, 7), (3.5, 0.5, 6), (4.0, 1.0, 4), (5.0, 2.0, 7)),
    ((0.0, 1.0, 7), (1.0, 0.5, 6), (1.5, 1.5, 4), (3.5, 0.5, 2), (4.0, 1.0, 1), (5.0, 2.0, 0)),
)

# il basso: (sedicesimo, durata, passo) su una battuta; "3" la terza, 2 e 9 passano per la scala, "a" l'approccio all'accordo dopo
BASS_SLOW = {"puntato": ((0, 6, 0), (6, 2, 0), (8, 4, 7), (12, 2, "3"), (14, 2, "a")), "salita": ((0, 6, 0), (8, 2, "3"), (10, 4, 7), (14, 2, "a")),
             "ottava": ((0, 5, 0), (6, 2, 7), (8, 4, 12), (12, 2, 7), (14, 2, "a")), "largo": ((0, 8, 0), (8, 3, 0), (11, 3, 7), (14, 2, "a"))}
BASS_FAST = {"cantato": ((0, 3, 0), (3, 1, 0), (4, 2, "3"), (6, 2, 7), (8, 2, 12), (11, 1, 9), (12, 2, 7), (14, 2, "a")),
             "sincope": ((0, 2, 0), (3, 3, 0), (6, 2, 7), (10, 2, 7), (12, 2, 9), (14, 2, "a")),
             "spinta": ((0, 2, 0), (2, 2, 0), (6, 2, 7), (8, 2, 0), (10, 2, "3"), (12, 2, 7), (15, 1, "a")),
             "salto": ((0, 3, 0), (4, 2, 12), (7, 1, 7), (8, 2, 0), (10, 2, 0), (12, 2, "3"), (14, 2, "a"))}

# il piano elettrico (o la chitarra): (sedicesimo, durata, quali note: t tutte, b la piu' bassa, a le due alte)
COMP_SLOW = {"terzine larghe": ((0, 3, "b"), (4, 2, "a"), (6, 2, "a"), (8, 3, "b"), (12, 2, "a"), (14, 2, "a")),
             "crome": ((0, 2, "t"), (2, 2, "a"), (4, 2, "t"), (6, 2, "a"), (8, 2, "t"), (10, 2, "a"), (12, 2, "t"), (14, 2, "a")),
             "gospel": ((0, 4, "t"), (6, 2, "a"), (8, 4, "t"), (12, 2, "a"), (14, 2, "t"))}
COMP_FAST = {"due e quattro": ((4, 2, "t"), (12, 2, "t")), "levare": ((2, 1, "t"), (4, 2, "t"), (10, 1, "t"), (12, 2, "t")),
             "spinta": ((4, 2, "t"), (7, 1, "a"), (10, 2, "t"), (12, 2, "t"))}
# il riff dei fiati: (sedicesimo, durata, grado della scala) su due battute
HORN_RIFFS = (
    ((0, 2, 4), (3, 3, 4), (6, 2, 6), (8, 4, 7), (16, 2, 4), (19, 3, 4), (22, 2, 3), (24, 4, 2)),
    ((0, 2, 7), (2, 2, 6), (4, 4, 4), (10, 2, 4), (12, 2, 6), (14, 4, 7), (24, 2, 6), (26, 2, 4)),
    ((2, 2, 4), (4, 2, 6), (6, 4, 7), (12, 2, 9), (14, 4, 7), (20, 2, 6), (22, 2, 4), (24, 4, 2)),
    ((0, 4, 7), (6, 2, 7), (8, 2, 6), (10, 4, 4), (16, 4, 7), (22, 2, 7), (24, 2, 8), (26, 4, 9)),
)
# le risposte: (croma, durata) dall'inizio del buco
ANSWERS = (((0, 1), (1, 3)), ((1, 1), (2, 2)), ((0, 1), (1, 1), (2, 2)), ((0, 4),))

_FILLS = (
    {12: "snare", 13: "snare", 14: "tom1", 15: "floor"},
    {10: "snare", 12: "tom1", 13: "tom1", 14: "tom2", 15: "floor"},
    {8: "snare", 10: "snare", 11: "snare", 13: "snare", 14: "snare", 15: "snare"},
)
_KICKS = {"lento": ((0, 10), (0, 7, 10), (0, 6, 8)), "mosso": ((0, 6, 10), (0, 3, 8, 11), (0, 7, 8, 10))}


def kind_of(c: dict) -> str:
    return "mosso" if c["mood"] in ("allegra", "festosa", "grintosa", "elegante", "energica") else "lento"


def _seven(scale_pcs, tonic: int) -> List[int]:
    steps = (0, 2, 3, 5, 7, 8, 10) if (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs} else (0, 2, 4, 5, 7, 9, 11)
    return sorted((tonic + s) % 12 for s in steps)


def soul_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
               comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end", "solo" (la strofa, ornata e piu' alta) o la strofa. 'seed': il seme
    del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end", "loop", "fade") else "verse"
    rng = random.Random(f"{theme}/soul/{part}")
    scale = _seven(scale_pcs, tonic)
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 55 + (tonic - 55) % 12
    while home + 15 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, scale, max(range_low, home - 4), reach)
    cells = max(1, int(round(total / CELL)))
    stop = total - 4.0 if role == "end" else total
    if part == "chorus":
        (hook, answer), close = rng.choice(CHORUS), rng.choice(CHORUS_CLOSE)
        plan = [close if k % 4 == 3 or (k == cells - 1 and cells > 1) else (hook, answer)[k % 2] for k in range(cells)]
    else:
        order, closing = rng.sample(range(len(VERSE)), len(VERSE)), rng.choice(VERSE_CLOSE)
        first, second = VERSE[order[0]], VERSE[order[1 + turn % 3]]
        plan = [closing if k == cells - 1 and cells > 1 else (first, second)[k % 2] for k in range(cells)]
    up = 2 if role == "solo" else 0
    notes: List[Tuple[float, float, int, bool]] = []
    for k, figure in enumerate(plan):
        for n, (start, dur, degree) in enumerate(figure):
            t = k * CELL + start
            if t >= stop - 1e-6:
                break
            dur = min(dur, stop - t)
            pcs = _pcs(harmony.chord_at(t))
            # l'anticipo: la nota tenuta arriva mezzo quarto prima del battere, sull'accordo che sta per entrare
            push = 0.5 if n and t % 1 < 1e-6 and dur >= 1.0 and notes and notes[-1][1] >= 1.0 and abs(sum(notes[-1][:2]) - t) < 1e-6 else 0.0
            if push:
                last = notes[-1]
                notes[-1] = (last[0], last[1] - push, last[2], last[3])
            pitch = _settle(home + _degree(scale, tonic, degree + up), pcs, scale, harmony.low, harmony.high, t % 4 < 1e-6 or dur >= 1.0)
            for span in harmony.chords:
                if t + 1e-6 < span.start_beat < t + dur - 1e-6 and pitch % 12 not in _pcs(span):
                    dur = span.start_beat - t
                    break
            t, dur = t - push, dur + push
            # il melisma: la nota tenuta gira sulla vicina di sopra e torna (nell'assolo e dalla seconda strofa), mai con la vicina sul battere
            if dur >= 1.5 and n and (t + dur - 1.0) % 4 > 1e-6 and (role == "solo" or part == "verse" and turn and k % 2 or part == "chorus" and k % 4 == 1):
                above = _settle(pitch + 2, pcs, scale, harmony.low, harmony.high, False)
                if above != pitch:
                    notes += [(t, dur - 1.0, pitch, False), (t + dur - 1.0, 0.5, above, False), (t + dur - 0.5, 0.5, pitch, False)]
                    continue
            notes.append((t, dur, pitch, False))
    if role == "end":
        pcs = _pcs(harmony.chord_at(stop))
        pitch = _settle(home + 7, [tonic % 12] if tonic % 12 in pcs else pcs, scale, harmony.low, harmony.high, True)
        notes.append((stop, 3.0, pitch, False))
    from .gospel import blue
    return blue(notes, harmony, scale, tonic, False), harmony, [0.0], CELL


# ------------------------------------------------------------ la band

def _voicing(span, low: int) -> List[int]:
    """L'accordo con la sua settima, senza la fondamentale se le note sono quattro: la suona il basso."""
    pcs = _pcs(span)
    return sorted(_at(pc, low) for pc in (pcs[1:] if len(pcs) >= 4 else pcs))


def _bass(chords, total: float, figure, velocity: int, scale) -> list:
    out = []
    for bar in range(int(round(total / 4.0))):
        for slot, dur, step in figure:
            t = 4.0 * bar + slot / 4.0
            span, after = _span_at(chords, t), _span_at(chords, min(total - 0.01, 4.0 * (bar + 1)))
            root = _at(span.root_pc, 28)
            if step == "a":                                # un semitono o un tono sotto la fondamentale che arriva
                goal = _at(after.root_pc, 28)
                note = root + 7 if goal == root else goal - 1 if goal > 28 else goal + 2
            else:
                note = root + ((span.third or 4) if step == "3" else step)
                if step in (2, 9):
                    note = _settle(note, _pcs(span), scale, 28, 55, False)
            out.append((t, dur / 4.0, [note], velocity - (0 if slot % 8 == 0 else 6)))
    return out


def _comp(chords, total: float, figure, velocity: int, low: int) -> list:
    out = []
    for bar in range(int(round(total / 4.0))):
        for slot, dur, which in figure:
            t = 4.0 * bar + slot / 4.0
            notes = _voicing(_span_at(chords, t), low)
            notes = notes if which == "t" else notes[:1] if which == "b" else notes[-2:]
            out.append((t, dur / 4.0, notes, velocity - (0 if slot % 8 == 0 or which == "t" else 7)))
    return out


def _clear(events: list, sung) -> list:
    """Una nota dell'accompagnamento a un semitono dalla voce scende d'ottava, o tace se urta anche li'."""
    out = []
    for t, dur, notes, velocity, *marks in events:
        voice = {n[2] for n in sung if n[0] < t + dur - 1e-6 and t < n[0] + n[1] - 1e-6}
        free = lambda m: not any(abs(m - v) == 1 for v in voice)
        kept = sorted({m if free(m) else m - 12 for m in notes if free(m) or free(m - 12)})
        if kept:
            out.append((t, dur, kept, velocity, *marks))
    return out


def _bare(events: list, sung) -> list:
    """Toglie dagli accordi la nota che sta una nona minore sotto la voce, se ne restano altre. Usata anche dal klezmer."""
    return [(t, d, [m for m in notes if not any(p - m == 13 and a < t + d - 1e-6 and t < a + b - 1e-6 for a, b, p, *_v in sung)] or notes, *more)
            for t, d, notes, *more in events]


def _section(top: int, span, scale) -> List[int]:
    from .ska import _block
    return [top, *_block(top, span, scale)]


def horns(role: str, kind: str, chords, sung, total: float, scale, tonic: int, seed, turn: int, last_chorus: bool, down: int) -> list:
    """I fiati: il riff (l'introduzione, il ritornello del mosso e l'ultimo del lento), le risposte nei buchi della voce, gli
    accordi tenuti che crescono sotto il ritornello del lento."""
    from .bigband import _gaps
    rng = random.Random(f"{seed}/soul")
    riff, answers = rng.choice(HORN_RIFFS), rng.sample(ANSWERS, len(ANSWERS))
    home = _at(tonic, 58)
    low, high = 62, 79

    def lead(t: float, want: int, strong: bool) -> int:
        return _settle(want, _pcs(_span_at(chords, t)), scale, low, high, strong)
    out = []
    if role == "intro" and kind == "mosso" or role in ("chorus", "loop", "fade") and (kind == "mosso" or last_chorus):
        for at0 in range(0, int(4 * total), 32):
            for slot, dur, degree in riff:
                t = (at0 + slot) / 4.0
                if t >= total - 1e-6:
                    break
                top = lead(t, home + _degree(scale, tonic, degree), slot % 16 == 0 or dur >= 4)
                out.append((t, min(dur / 4.0, total - t), _section(top, _span_at(chords, t), scale), (104 if dur >= 3 else 98) - down))
    elif role in ("verse", "solo"):
        gaps = [g for g in _gaps(sung, total, 4.0) if g[1] - g[0] >= 1.5 - 1e-6]
        for n, (a, b) in enumerate(gaps):
            if role == "verse" and not turn and kind == "lento" and a < total / 2.0 - 1e-6:
                continue                                   # la prima strofa del lento: i fiati aspettano la seconda frase
            want = home + _degree(scale, tonic, 4 if n % 2 == 0 else 6)
            for k, (croma, long) in enumerate(answers[(n + turn) % 2 if kind == "mosso" else (n + turn) % 4]):
                t = a + 0.5 * croma
                if t < b - 1e-6:
                    top = lead(t, want - 2 * k, True)
                    out.append((t, min(0.5 * long, b - t), _section(top, _span_at(chords, t), scale), 96 - down))
    elif role in ("chorus", "bridge", "end"):
        prev = home + 7
        for a, d, _n, _v in _held(chords, total, 60, 0):
            prev = lead(a, prev + (2 if prev < 72 else -2), True)
            out.append((a, d - 0.5 if d >= 2 else d, _section(prev, _span_at(chords, a), scale), 90 - down))
    return out


def drums(bars: int, role: str, kind: str, seed: int, stage: str, down: int, fill_last: bool, crash: bool, last_chorus: bool,
          first: int = 0, ring: bool = False, turn: int = 0) -> dict:
    """La batteria. 'stage': "piano" (il bordo del rullante) o "pieno". Nel mosso un brano su tre ha il rullante su ogni quarto."""
    song, rng = random.Random(f"{seed}/soul"), random.Random(f"{seed}/{role}/{bars}/{turn}/soul")
    kicks, four = song.choice(_KICKS[kind]), kind == "mosso" and song.random() < 0.34
    launch = song.choice(_FILLS)
    loud, cells = role in ("chorus", "end", "loop", "solo", "fade"), {}
    for bar in range(first, bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (16, "[crash kick]", 100)
            break
        fill = launch if bar == bars - 1 and fill_last and stage != "piano" or bar == bars - 1 and fill_last and role == "verse" else {}
        start = min(fill, default=16)
        for i in range(16):
            names, velocity = [], 62
            if i >= start:
                names, velocity = fill.get(i, "").split(), 98
            else:
                snare = i % 4 == 0 if four and loud else i in (4, 12)
                if i in (kicks if stage != "piano" else (0, 10)):
                    names.append("kick")
                    velocity = 92
                if snare:
                    names.append("rimshot" if stage == "piano" else "snare")
                    velocity = 84 if stage == "piano" else 102
                elif stage != "piano" and i in (7, 9) and i not in kicks:
                    names, velocity = ["snare"], 38        # il colpo fantasma
                if i == 0 and (crash and bar == first or last_chorus and bar % 4 == 0):
                    names.append("crash")
                elif i % 2 == 0:
                    names.append("hihat")
                    if loud and (kind == "mosso" or i % 4 == 0):
                        names.append("tambourine")
            if names:
                cells[16 * bar + i] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]",
                                       max(22, min(120, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'opened': un ritornello c'e' gia' stato; 'ring': il brano finisce
    qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    if "Electric_Piano" not in c["instruments"].get("comp", "") and c["instruments"].get("comp") not in ("Clean_Guitar", "Piano"):
        return {}                                          # un altro organico: restano le parti scritte dagli stili
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    kind, scale, bars = kind_of(c), _seven(scale_pcs, tonic), int(round(total / 4.0))
    loud = role in ("chorus", "end", "loop", "fade")
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 6, "normal": 3}.get(level, 0) if loud or role == "solo" else 9
    pick = lambda part, pool: pool[random.Random(f"{c['seeds'][part]}/soul/{kind}").choice(sorted(pool))]
    stage = "piano" if kind == "lento" and not opened and role in ("intro", "verse") else "pieno"
    out: Dict[str, str] = {}

    def line(events: list, grid: int, low: Optional[int] = None) -> str:
        if ring:
            span = _span_at(chords, total - 4.0)
            final = [_at(span.root_pc, 28)] if low is None else _voicing(span, low)
            events = [(t, min(d, total - 4.0 - t), n, v) for t, d, n, v in events if t < total - 4.0 - 1e-6] + [(total - 4.0, 4.0, final, 88)]
        return _write(events, total, grid) if events else ""

    slow = kind == "lento"
    if free("bass"):
        events = _bass(chords, total, pick("bass", BASS_SLOW if slow else BASS_FAST), 100 - down, scale)
        if role == "intro" and slow:
            events = [e for e in events if e[0] >= total / 2.0 - 1e-6]
        from .riprese import run_up                        # quando la sezione torna, il basso corre verso l'accordo dopo
        events = run_up(events, chords, scale, turn, total, sung)
        out["bass"] = line(events, 16)
    if free("comp"):
        out["comp"] = line(_bare(_clear(_comp(chords, total, pick("comp", COMP_SLOW if slow else COMP_FAST), 96 - down, 57), sung), sung), 16, 57)
    if free("comp2"):                                      # l'organo: nel lento entra alla seconda meta' della prima strofa
        events = _clear(_held(chords, total, 53, 84 - down), sung) if role != "intro" or not slow else []
        if stage == "piano":
            events = [e for e in events if e[0] >= total / 2.0 - 1e-6]
        out["comp2"] = line(_bare(events, sung), 8, 53) if events else ""
    if free("pad"):
        out["pad"] = line(_clear([(a, d, [n + 12 for n in notes], v) for a, d, notes, v in _held(chords, total, 55, 82 - down)], sung), 8, 67) \
            if last_chorus or role == "end" or role == "bridge" else ""
    if free("horn"):
        events = horns(role, kind, chords, sung, total, scale, tonic, c["seeds"]["horn"], turn, last_chorus, down)
        out["horn"] = line(_bare(_clear(events, sung), sung), 16, 62) if events else ""
    if free("drums"):
        start = 0 if not slow else bars if role == "intro" else bars // 2 if stage == "piano" else 0
        hits = drums(bars, role, kind, c["seeds"]["drums"], stage, down // 2, fill_last, crash, last_chorus, start, ring, turn)
        out["drums"] = _write_cells(hits, bars) if hits else ""
    return out
