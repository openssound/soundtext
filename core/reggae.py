"""Il reggae dei brani rapidi: il giro di basso («riddim») che si ripete con le sue pause, la chitarra in levare, l'organo che
borbotta fra un levare e l'altro, la batteria sul terzo tempo, la voce che lascia il posto ai fiati e il passaggio dub, dove restano
basso e batteria e gli accordi tornano in eco (gli echi sono scritti nelle note: cosi' il basso resta pulito).

Prima il basso camminava a quarti cambiando disegno a ogni battuta, due pianoforti elettrici facevano chitarra e organo e la
batteria cambiava stile a meta' sezione.
"""

import random
import re
from typing import Dict, List, Optional, Tuple

from .newwave import _at, _degree, _pcs, _scale_on, _settle
from .rock import _span_at
from .soul import _clear, _section, _seven, _voicing

CELL = 8.0

# la voce: (inizio, durata, grado), in quarti, su due battute: parte sempre in levare e lascia la coda ai fiati
VERSE = (
    ((0.5, 0.5, 4), (1.0, 0.5, 4), (1.5, 1.0, 4), (2.5, 0.5, 3), (3.0, 1.5, 2)),
    ((0.5, 0.5, 2), (1.0, 0.5, 3), (1.5, 1.0, 4), (2.5, 0.5, 5), (3.0, 0.5, 4), (3.5, 1.5, 2)),
    ((1.5, 0.5, 4), (2.0, 0.5, 3), (2.5, 0.5, 2), (3.0, 0.5, 1), (3.5, 0.5, 2), (4.5, 1.0, 0)),
    ((0.5, 1.0, 4), (1.5, 0.5, 6), (2.5, 1.0, 4), (3.5, 0.5, 3), (4.5, 1.0, 2)),
    ((0.5, 0.5, 0), (1.0, 0.5, 2), (1.5, 1.0, 4), (3.5, 0.5, 4), (4.5, 0.5, 5), (5.0, 1.0, 4)),
    ((0.0, 1.5, 4), (1.5, 0.5, 5), (2.0, 0.5, 4), (3.0, 0.5, 2), (3.5, 1.5, 0)),                     # sul battere, larga
    ((2.0, 0.5, 2), (2.5, 0.5, 4), (3.0, 0.5, 5), (3.5, 1.0, 6), (4.5, 0.5, 5), (5.0, 1.5, 4)),      # aspetta mezza battuta
    ((0.0, 0.5, 6), (0.5, 0.5, 5), (1.0, 1.0, 4), (2.5, 0.5, 2), (3.0, 0.5, 4), (4.0, 2.0, 2)),
)
VERSE_CLOSE = (
    ((0.5, 0.5, 4), (1.0, 0.5, 5), (1.5, 1.0, 6), (2.5, 0.5, 5), (3.0, 0.5, 4), (3.5, 1.5, 4)),
    ((0.5, 1.0, 2), (1.5, 0.5, 3), (2.5, 0.5, 4), (3.0, 0.5, 5), (3.5, 2.0, 4)),
)
# il ritornello: il titolo (torna uguale) e la sua risposta
CHORUS = (
    (((0.5, 1.0, 7), (1.5, 0.5, 7), (2.5, 0.5, 6), (3.0, 0.5, 4), (3.5, 1.5, 5), (5.5, 0.5, 4), (6.0, 1.0, 2)),
     ((0.5, 1.0, 7), (1.5, 0.5, 7), (2.5, 0.5, 6), (3.0, 0.5, 4), (3.5, 2.0, 4))),
    (((0.5, 0.5, 4), (1.0, 0.5, 4), (1.5, 1.5, 7), (3.5, 0.5, 6), (4.5, 0.5, 5), (5.0, 1.5, 4)),
     ((0.5, 0.5, 4), (1.0, 0.5, 4), (1.5, 1.5, 7), (3.5, 0.5, 8), (4.5, 0.5, 7), (5.0, 1.5, 7))),
    (((0.5, 0.5, 9), (1.0, 1.0, 8), (2.5, 0.5, 7), (3.0, 0.5, 6), (3.5, 1.5, 7)),
     ((0.5, 0.5, 9), (1.0, 1.0, 8), (2.5, 0.5, 7), (3.0, 0.5, 6), (3.5, 1.0, 4), (4.5, 0.5, 5), (5.0, 1.5, 4))),
    (((0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 0.5, 4), (2.5, 1.0, 7), (3.5, 1.5, 6), (5.5, 1.0, 4)),
     ((0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 0.5, 4), (2.5, 1.0, 7), (3.5, 0.5, 8), (4.5, 1.5, 7))),
    (((0.0, 1.5, 7), (1.5, 0.5, 8), (2.0, 1.0, 9), (3.5, 0.5, 8), (4.0, 1.0, 7), (5.5, 0.5, 5), (6.0, 1.0, 4)),
     ((0.0, 1.5, 7), (1.5, 0.5, 8), (2.0, 1.0, 9), (3.5, 0.5, 11), (4.0, 2.0, 9))),
    (((0.0, 1.0, 4), (1.5, 0.5, 4), (2.0, 1.5, 9), (4.0, 0.5, 8), (4.5, 0.5, 7), (5.0, 1.5, 6)),
     ((0.0, 1.0, 4), (1.5, 0.5, 4), (2.0, 1.5, 9), (4.0, 0.5, 8), (4.5, 0.5, 6), (5.0, 1.5, 7))),
)
CHORUS_CLOSE = (
    ((0.5, 1.0, 9), (1.5, 0.5, 8), (2.5, 0.5, 7), (3.0, 0.5, 6), (3.5, 0.5, 4), (4.5, 2.0, 7)),
    ((0.5, 1.0, 4), (1.5, 0.5, 3), (2.5, 0.5, 2), (3.0, 0.5, 1), (3.5, 0.5, 2), (4.5, 2.0, 0)),
)

# il riddim: (sedicesimo, durata, passo) su due battute, con le sue pause; "3" la terza, "a" l'approccio all'accordo che arriva
BASS = {
    "radice": ((0, 3, 0), (4, 2, 0), (6, 2, "3"), (8, 4, 7), (18, 2, 0), (20, 2, 7), (22, 2, "3"), (24, 4, 0)),
    "vuoto": ((4, 2, 0), (6, 2, 0), (8, 4, 7), (20, 2, 0), (22, 2, "3"), (24, 3, 7), (28, 2, 0)),
    "scala": ((0, 2, 0), (2, 2, 0), (6, 2, "3"), (8, 4, 7), (14, 2, "a"), (16, 4, 0), (24, 2, 7), (26, 2, "3"), (28, 2, 0)),
    "sospeso": ((0, 2, 0), (3, 3, 0), (8, 2, 7), (10, 2, "3"), (12, 2, 0), (18, 2, 0), (20, 2, 7), (24, 4, 0)),
    "passi": ((0, 3, 0), (4, 2, 7), (6, 2, 12), (8, 3, 7), (16, 2, 0), (19, 2, "3"), (22, 2, 7), (24, 4, 0)),
}
# altri due giri, che escono con le varianti
MORE_BASS = {
    "ottava": ((0, 3, 0), (6, 2, 12), (8, 3, 7), (12, 2, "3"), (18, 2, 0), (20, 2, 7), (22, 2, 12), (24, 3, 7), (30, 2, "a")),
    "attesa": ((2, 2, 0), (4, 2, "3"), (6, 4, 7), (16, 4, 12), (22, 2, 7), (24, 2, "3"), (26, 4, 0)),
}
# la chitarra: i levare secchi, o col colpo doppio
SKANKS = {"levare": ((2, 1), (6, 1), (10, 1), (14, 1)), "doppio": ((2, 1), (6, 1), (7, 1), (10, 1), (14, 1), (15, 1)),
          "due e quattro": ((2, 1), (6, 2), (10, 1), (14, 2))}
# la cassa di ogni modo; il rullante (o il bordo) sta sempre sul terzo tempo
KICKS = {"one drop": (8,), "rockers": (0, 8), "steppers": (0, 4, 8, 12)}
DROP = 8
# il riff dei fiati nell'introduzione e le risposte: (sedicesimo, durata, grado)
RIFFS = (
    ((2, 2, 4), (4, 2, 4), (6, 4, 7), (12, 2, 6), (14, 4, 4)),
    ((2, 2, 2), (4, 2, 3), (6, 4, 4), (14, 2, 5), (18, 4, 4)),
    ((2, 4, 7), (8, 2, 6), (10, 2, 4), (12, 2, 5), (14, 6, 4)),
)
ANSWERS = (((22, 1, 4), (24, 1, 4), (26, 4, 6)), ((22, 2, 7), (24, 2, 6), (26, 4, 4)), ((24, 1, 4), (26, 2, 5), (28, 2, 4)))
# l'eco del dub: il colpo torna ogni tre sedicesimi, sempre piu' piano
ECHO = (0, 3, 6, 9, 12)
# il cenno a meta' sezione, piu' leggero della rullata
_NODS = ({13: "timbale_hi", 14: "timbale_low"}, {13: "snare", 14: "tom1"}, {12: "timbale_hi", 14: "timbale_hi"})
_FILLS = ({12: "snare", 13: "snare", 14: "tom1", 15: "floor"}, {10: "timbale_hi", 12: "timbale_hi", 13: "timbale_low", 15: "timbale_low"},
          {11: "snare", 12: "tom1", 14: "tom2", 15: "floor"})


def sing(harmony_cls, chords, scale, tonic: int, total: float, range_low: int, range_high: int, comfort_high: Optional[int], plan, stop: float,
         lift: int, turn: int = 0, ending: bool = False, late: float = 0.0, cell: float = CELL, bar: float = 4.0, ahead: bool = False):
    """Le figure di 'plan' (una ogni due battute) sulle note dell'accordo e della scala. 'turn': dalla seconda strofa le note tenute
    girano sulla vicina di sopra; 'late': di quanto l'ultima nota entra dopo il colpo finale; 'cell' e 'bar': la figura e la
    battuta in quarti (6 e 3 nei balli in tre); 'ahead': la nota che parte un ottavo prima della battuta e la scavalca canta gia'
    l'accordo che arriva (la sincope del samba). Usata anche dagli altri generi."""
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 55 + (tonic - 55) % 12
    while home + 15 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, scale, max(range_low, home - 4), reach)
    notes: List[Tuple[float, float, int, bool]] = []
    last_degree = None
    for k, figure in enumerate(plan):
        for start, dur, degree in figure:
            t = k * cell + start
            if t >= stop - 1e-6:
                break
            dur = min(dur, stop - t)
            early = ahead and dur > 0.5 and abs((t + 0.5) % bar) < 1e-6
            pcs = _pcs(harmony.chord_at(t + 0.5 if early else t))
            pitch = _settle(home + _degree(scale, tonic, degree), pcs, scale, harmony.low, harmony.high, dur >= 1.0 or t % bar < 1e-6 or early)
            if ahead and notes and last_degree is not None and degree != last_degree and pitch == notes[-1][2]:
                strong = dur >= 1.0 or t % bar < 1e-6 or early
                allowed = set(pcs) if strong else set(_scale_on(pcs, scale))
                way = 1 if degree > last_degree else -1
                moved = next((m for m in range(pitch + way, pitch + 13 * way, way)
                              if harmony.low <= m <= harmony.high and m % 12 in allowed), None)
                pitch = moved if moved is not None else pitch
            last_degree = degree
            rest = None
            for span in harmony.chords:
                if t + 1e-6 < span.start_beat < t + dur - 1e-6 and pitch % 12 not in _pcs(span):
                    if ahead and t + dur - span.start_beat >= 1.0:     # la nota lunga riparte sull'accordo nuovo invece di tacere
                        rest = (span.start_beat, t + dur - span.start_beat,
                                _settle(pitch, _pcs(span), scale, harmony.low, harmony.high, True))
                    dur = span.start_beat - t
                    break
            if rest:
                notes += [(t, dur, pitch, False), (*rest, False)]
                continue
            if dur >= 1.5 and turn and k % 2 and (t + dur - 1.0) % bar > 1e-6:
                above = _settle(pitch + 2, pcs, scale, harmony.low, harmony.high, False)
                if above != pitch:
                    notes += [(t, dur - 1.0, pitch, False), (t + dur - 1.0, 0.5, above, False), (t + dur - 0.5, 0.5, pitch, False)]
                    continue
            notes.append((t, dur, pitch, False))
    if ending and stop < total - 1e-6:
        pcs = _pcs(harmony.chord_at(stop))
        notes.append((stop + late, 3.0, _settle(home + 7, [tonic % 12] if tonic % 12 in pcs else pcs, scale, harmony.low, harmony.high, True), False))
    return notes, harmony, [0.0], cell


def reggae_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] della voce. 'role': "chorus", "end", "solo" (il dub: solo l'inizio del titolo, ogni
    quattro battute) o la strofa. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    cells, scale = max(1, int(round(total / CELL))), _seven(scale_pcs, tonic)
    rng = random.Random(f"{theme}/reggae/{'chorus' if role != 'verse' else 'verse'}")
    if role == "verse":
        order, closing = rng.sample(range(len(VERSE)), len(VERSE)), rng.choice(VERSE_CLOSE)
        first, second = VERSE[order[0]], VERSE[order[1 + turn % 2]]         # la seconda strofa: la stessa domanda, un altro seguito
        plan = [closing if k == cells - 1 and cells > 1 else (first, second)[k % 2] for k in range(cells)]
    else:
        (hook, answer), close = rng.choice(CHORUS), rng.choice(CHORUS_CLOSE)
        if role == "solo":
            plan = [hook[:3] if k % 2 == 0 else () for k in range(cells)]
        else:
            plan = [close if k % 4 == 3 or (k == cells - 1 and cells > 1) else (hook, answer)[k % 2] for k in range(cells)]
    return sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan, total - 4.0 if role == "end" else total,
                lift, turn, role == "end", 0.5)


# ------------------------------------------------------------ la band

def kind_of(c: dict) -> str:
    """Il modo della batteria, uno per brano: i passi (la cassa su ogni quarto) sono delle atmosfere accese."""
    pool = ("rockers", "steppers", "one drop") if c["mood"] in ("festosa", "grintosa", "giocosa") else ("one drop", "one drop", "rockers")
    return random.Random(f"{c['seeds']['drums']}/reggae").choice(pool)


def riddim_of(seed: int, number: int = 0) -> tuple:
    """Il giro di basso del brano; 'number': la variante, un altro giro."""
    names = [*sorted(BASS), *sorted(MORE_BASS)]
    first = random.Random(f"{seed}/reggae").choice(names[:len(BASS)])
    name = names[(names.index(first) + 3 * number) % len(names)]
    return {**BASS, **MORE_BASS}[name]


def with_accents(text: str, wide: float = 2.4, low: int = 48, high: int = 118) -> str:
    """Il canto con gli accenti piu' marcati: le velocity si allontanano dalla loro media."""
    found = [int(v) for v in re.findall(r"(\d+)@", text)]
    if len(found) < 3:
        return text
    middle = sum(found) / len(found)
    return re.sub(r"(\d+)@", lambda m: f"{max(low, min(high, round(middle + wide * (int(m[1]) - middle))))}@", text)


def bass_line(chords, total: float, figure, velocity: int) -> list:
    out = []
    for at0 in range(0, int(round(4 * total)), 32):
        for slot, dur, step in figure:
            t = (at0 + slot) / 4.0
            if t >= total - 1e-6:
                break
            span, after = _span_at(chords, t), _span_at(chords, min(total - 0.01, t + 0.5))
            root = _at(span.root_pc, 28)
            if step == "a":
                goal = _at(after.root_pc, 28)
                note = root + 7 if goal == root else goal - 1 if goal > 28 else goal + 2
            else:
                note = root + ((span.third or 4) if step == "3" else step)
            out.append((t, min(dur / 4.0, total - t), [note], velocity - (0 if slot % 8 == 0 else 5)))
    return out


def skank(chords, total: float, figure, velocity: int, low: int = 60) -> list:
    return [(4.0 * bar + slot / 4.0, dur / 4.0, _voicing(_span_at(chords, 4.0 * bar + slot / 4.0), low), velocity - (14 if slot % 2 else 0))
            for bar in range(int(round(total / 4.0))) for slot, dur in figure]


def bubble(chords, total: float, velocity: int, low: int = 48) -> list:
    """L'organo: la mano sinistra prima e dopo il levare, la destra sul levare."""
    out = []
    for i in range(int(round(4 * total))):
        if i % 4:
            notes = _voicing(_span_at(chords, i / 4.0), low)
            out.append((i / 4.0, 0.25, notes if i % 4 == 2 else notes[:1], velocity if i % 4 == 2 else velocity - 16))
    return out


def echoes(chords, t: float, total: float, notes, velocity: int) -> list:
    """Un colpo e i suoi echi, ogni tre sedicesimi: si fermano dove l'accordo cambia."""
    here = _span_at(chords, t)
    return [(t + e / 4.0, 0.25, notes, max(18, int(velocity * 0.68 ** n))) for n, e in enumerate(ECHO)
            if t + e / 4.0 < total - 1e-6 and (_span_at(chords, t + e / 4.0) is here or set(_pcs(_span_at(chords, t + e / 4.0))) == set(_pcs(here)))]


def horns(role: str, chords, total: float, scale, tonic: int, seed, turn: int, velocity: int) -> list:
    """I fiati: il riff nell'introduzione e nel finale, le risposte in coda alle frasi della voce, un colpo con gli echi nel dub."""
    rng = random.Random(f"{seed}/reggae")
    riff, answers = rng.choice(RIFFS), rng.sample(ANSWERS, 2)
    home, out = _at(tonic, 58), []
    for k, at0 in enumerate(range(0, int(round(4 * total)), 32)):
        if role == "solo":
            if k % 2 == 1:
                span = _span_at(chords, at0 / 4.0 + 0.5)
                out += echoes(chords, at0 / 4.0 + 0.5, total, _section(_settle(home + 7, _pcs(span), scale, 62, 79, True), span, scale), velocity)
            continue
        if role in ("verse", "bridge") and not turn and k % 2 == 0:
            continue                                       # la prima strofa: rispondono ogni quattro battute
        for slot, dur, degree in riff if role == "intro" else answers[k % 2]:
            t = (at0 + slot) / 4.0
            if t < total - 1e-6:
                span = _span_at(chords, t)
                out.append((t, min(dur / 4.0, total - t), _section(_settle(home + _degree(scale, tonic, degree), _pcs(span), scale, 62, 79, True), span, scale),
                            velocity))
    return out


def drums(bars: int, role: str, kind: str, seed: int, down: int, fill_last: bool, crash: bool, turn: int = 0, ring: bool = False) -> dict:
    song, rng = random.Random(f"{seed}/reggae/batteria"), random.Random(f"{seed}/{role}/{bars}/{turn}/reggae")
    launch, nod, loud, cells = song.sample(_FILLS, len(_FILLS))[turn % len(_FILLS)], song.choice(_NODS), role in ("chorus", "end", "loop", "fade"), {}
    for bar in range(bars):
        if ring and bar == bars - 1:
            cells[16 * bar] = (16, "[crash kick]", 98)
            break
        fill = launch if fill_last and bar == bars - 1 else nod if bar % 8 == 3 and bars > 4 and role != "solo" else {}
        start = min(fill, default=16)
        for i in range(16):
            names, velocity = [], 60
            if i >= start:
                names, velocity = fill.get(i, "").split(), 92 if fill is launch else 78
            else:
                if i in KICKS[kind]:
                    names.append("kick")
                    velocity = 96 if i == DROP else 84
                if i == DROP:
                    names.append("snare" if loud and kind != "one drop" else "rimshot")
                    velocity = 102
                if role == "solo" and bar % 2 and i in (DROP + 3, DROP + 6):
                    names, velocity = ["rimshot"], 62 if i == DROP + 3 else 40          # l'eco del bordo
                elif i == 0 and bar == 0 and crash:
                    names.append("crash")
                elif i == 14 and bar % 2 and role != "solo":
                    names.append("hihat_open")
                elif i % 2 == 0 and (role != "solo" or i % 4 == 2):
                    names.append("hihat")
                    velocity = max(velocity, 72 if i % 4 == 2 else 52)
            if names:
                cells[16 * bar + i] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]",
                                       max(20, min(120, velocity + rng.randint(-3, 3) - down)))
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo tenuto."""
    from .bigband import _melody_notes, _write
    from .metal import _write as _write_cells
    free = lambda part: part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")
    scale, bars, kind = _seven(scale_pcs, tonic), int(round(total / 4.0)), kind_of(c)
    sung, dub = _melody_notes(bodies.get("melody") or "") or [], role == "solo"
    down = ({"light": 6, "normal": 3}.get(level, 0) if role in ("chorus", "end", "loop", "fade", "solo") else 8) + (6 if role == "intro" else 0)
    number = (c.get("variants") or (0, 0))[1]              # la variante: un altro giro di basso, un altro levare
    skanks = sorted(SKANKS)
    out: Dict[str, str] = {}

    def line(events: list, low: Optional[int] = None) -> str:
        if ring:
            span = _span_at(chords, total - 4.0)
            final = [_at(span.root_pc, 28)] if low is None else _voicing(span, low)
            events = [(t, min(d, total - 4.0 - t), n, v) for t, d, n, v in events if t < total - 4.0 - 1e-6] + [(total - 4.0, 4.0, final, 84)]
        return _write(events, total, 16) if events else ""

    if free("bass"):
        out["bass"] = line(bass_line(chords, total, riddim_of(c["seeds"]["bass"], number), 104 - down // 2))
    if free("comp"):
        if dub:                                            # un accordo ogni due battute, e i suoi echi
            events = [e for bar in range(0, bars, 2) for e in echoes(chords, 4.0 * bar + 0.5, total, _voicing(_span_at(chords, 4.0 * bar + 0.5), 60), 96)]
        else:
            events = skank(chords, total, SKANKS[skanks[(skanks.index(random.Random(f"{c['seeds']['comp']}/reggae").choice(skanks)) + number) % len(skanks)]], 94 - down)
        out["comp"] = line(_clear(events, sung), 60)
    if free("comp2"):                                      # l'organo: nel dub torna solo alla fine
        events = bubble(chords, total, 84 - down)
        if dub:
            events = [e for e in events if e[0] >= total - 4.0 * max(1, bars // 4) - 1e-6]
        out["comp2"] = line(_clear(events, sung), 48) if role != "intro" else ""
    if bodies.get("melody"):
        out["melody"] = with_accents(bodies["melody"])
    if free("horn"):
        events = horns(role, chords, total, scale, tonic, c["seeds"]["horn"], turn, 92 - down) if role != "fade" else []
        out["horn"] = line(_clear(events, sung), 62) if events else ""
    if free("drums"):
        out["drums"] = _write_cells(drums(bars, role, "steppers" if dub and kind != "one drop" or last_chorus and kind == "rockers" else kind,
                                          c["seeds"]["drums"], down // 2, fill_last, crash, turn, ring), bars)
    return out
