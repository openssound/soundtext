"""Il rock psichedelico dei brani rapidi: il riff ipnotico, il bordone, le melodie modali e il viaggio.

  - un riff di basso, uno per brano: nella strofa e nel viaggio resta fermo sulla tonica mentre gli accordi gli si muovono
    sopra, nel ritornello segue gli accordi; la chitarra distorta lo raddoppia e nel ritornello apre gli accordi;
  - il bordone, tonica e quinta tenute dall'organo, che nei buchi del canto risponde con una frase sua; dove c'e' la chitarra
    pulita (o il sitar) il bordone e' un arpeggio che torna sempre sulla tonica;
  - la melodia e' modale (misolidia, dorica, frigia o eolia, secondo gli accordi), a note lunghe;
  - il viaggio: tutto si svuota sul bordone, poi l'assolo sale fino al culmine e la batteria cresce con lui.

I riff sono in semitoni sopra la fondamentale; le figure della melodia sono in gradi della scala modale (0 la tonica, 7 l'ottava).
"""

import random
from typing import Dict, List, Optional, Tuple

CELL = 8.0                    # beat: due battute

MODES = {"misolidia": (0, 2, 4, 5, 7, 9, 10), "misolidia b6": (0, 2, 4, 5, 7, 8, 10), "dorica": (0, 2, 3, 5, 7, 9, 10),
         "eolia": (0, 2, 3, 5, 7, 8, 10), "frigia": (0, 1, 3, 5, 7, 8, 10)}

RIFFS = (
    ((0.0, 1.0, 0), (1.5, 0.5, 0), (2.0, 0.5, 10), (2.5, 0.5, 12), (3.0, 0.5, 7), (3.5, 0.5, 10)),
    ((0.0, 0.5, 0), (0.5, 0.5, 0), (1.0, 0.5, 7), (1.5, 1.0, 10), (2.5, 0.5, 7), (3.0, 0.5, 5), (3.5, 0.5, 7)),
    ((0.0, 1.5, 0), (1.5, 0.5, -2), (2.0, 0.5, 0), (2.5, 0.5, 5), (3.0, 0.5, 7), (3.5, 0.5, 5)),
    ((0.0, 0.5, 0), (0.5, 0.5, 12), (1.5, 0.5, 10), (2.0, 0.5, 7), (2.5, 0.5, 10), (3.0, 1.0, 5)),
    ((0.0, 1.0, 0), (1.0, 0.5, 0), (1.5, 0.5, 7), (2.0, 1.0, 10), (3.0, 0.5, 7), (3.5, 0.5, 5), (4.0, 1.0, 0), (5.0, 0.5, 0), (5.5, 0.5, 7),
     (6.0, 0.5, 12), (6.5, 0.5, 10), (7.0, 0.5, 7), (7.5, 0.5, -2)),
    ((0.0, 1.0, 0), (1.5, 0.5, 7), (2.0, 0.5, 0), (3.0, 0.5, 10), (3.5, 0.5, 12)),
)
# la chitarra del ritornello: gli accordi aperti
OPEN = (
    ((0.0, 1.5), (1.5, 0.5), (2.0, 1.5), (3.5, 0.5)),
    ((0.0, 1.0), (1.0, 0.5), (1.5, 1.0), (2.5, 1.5)),
    ((0.0, 2.0), (2.5, 0.5), (3.0, 1.0)),
)

VERSE = (
    ((0.0, 1.5, 4), (1.5, 0.5, 5), (2.0, 1.0, 4), (3.0, 0.5, 3), (3.5, 1.5, 2)),
    ((0.5, 0.5, 1), (1.0, 0.5, 2), (1.5, 1.5, 4), (3.0, 0.5, 3), (3.5, 0.5, 2), (4.0, 1.5, 1)),
    ((0.0, 0.5, 4), (0.5, 0.5, 6), (1.0, 2.0, 7), (3.0, 0.5, 6), (3.5, 0.5, 5), (4.0, 1.5, 4)),
    ((0.0, 1.0, 2), (1.0, 0.5, 3), (1.5, 1.5, 4), (3.0, 0.5, 3), (3.5, 0.5, 2), (4.0, 1.5, 0)),
)
VERSE_CLOSE = (
    ((0.0, 1.0, 4), (1.0, 0.5, 3), (1.5, 0.5, 2), (2.0, 1.0, 3), (3.0, 0.5, 2), (3.5, 0.5, 1), (4.0, 2.5, 0)),
    ((0.0, 0.5, 2), (0.5, 0.5, 3), (1.0, 1.0, 4), (2.0, 0.5, 3), (2.5, 0.5, 2), (3.0, 1.0, 1), (4.0, 2.5, 0)),
)
CHORUS = (
    ((0.0, 2.0, 7), (2.0, 0.5, 6), (2.5, 0.5, 7), (3.0, 1.0, 8), (4.0, 2.0, 7)),
    ((0.0, 1.0, 4), (1.0, 1.0, 5), (2.0, 1.5, 6), (3.5, 0.5, 5), (4.0, 0.5, 6), (4.5, 2.0, 7)),
    ((0.0, 0.5, 7), (0.5, 0.5, 7), (1.0, 1.0, 8), (2.0, 1.0, 9), (3.0, 0.5, 8), (3.5, 2.0, 7)),
)
CHORUS_CLOSE = (
    ((0.0, 1.5, 9), (1.5, 0.5, 8), (2.0, 1.0, 7), (3.0, 0.5, 6), (3.5, 0.5, 5), (4.0, 0.5, 6), (4.5, 2.0, 7)),
    ((0.0, 1.0, 8), (1.0, 0.5, 9), (1.5, 1.5, 8), (3.0, 0.5, 7), (3.5, 0.5, 6), (4.0, 2.5, 7)),
)
# il viaggio
DRIFT = (
    ((0.0, 3.0, 0), (3.0, 0.5, 1), (3.5, 0.5, 2), (4.0, 2.5, 1)),
    ((0.0, 1.0, 0), (1.0, 0.5, -1), (1.5, 2.0, 0), (4.0, 0.5, 2), (4.5, 2.0, 3)),
    ((0.5, 0.5, 2), (1.0, 2.0, 4), (3.5, 0.5, 3), (4.0, 0.5, 2), (4.5, 2.0, 1)),
)
RISE = (
    ((0.0, 0.5, 4), (0.5, 0.5, 3), (1.0, 0.5, 4), (1.5, 1.0, 5), (2.5, 0.5, 4), (3.5, 0.5, 3), (4.0, 0.5, 4), (4.5, 0.5, 5), (5.0, 0.5, 6),
     (5.5, 1.5, 4)),
    ((0.0, 1.0, 4), (1.0, 0.5, 5), (1.5, 0.5, 6), (2.0, 1.5, 7), (4.0, 0.5, 6), (4.5, 0.5, 5), (5.0, 0.5, 6), (5.5, 1.5, 5)),
)
# gruppi di tre crome che girano e salgono: l'accento si sposta a ogni giro
SPIRAL = (
    tuple((0.5 * n, 0.5, d) for n, d in enumerate((4, 5, 6, 4, 5, 6, 5, 6, 7, 5, 6, 7, 6, 7, 8, 9))),
    tuple((0.5 * n, 0.5, d) for n, d in enumerate((7, 6, 5, 7, 6, 5, 8, 7, 6, 8, 7, 6, 9, 8, 7, 8))),
)
PEAK = (
    ((0.0, 2.0, 11), (2.0, 0.5, 10), (2.5, 0.5, 9), (3.0, 1.0, 10), (4.0, 2.5, 9)),
    ((0.0, 0.5, 9), (0.5, 0.5, 10), (1.0, 2.0, 11), (3.0, 0.5, 10), (3.5, 0.5, 11), (4.0, 1.0, 10), (5.0, 1.5, 9)),
)
FALL = (
    ((0.0, 0.5, 9), (0.5, 0.5, 8), (1.0, 0.5, 7), (1.5, 0.5, 8), (2.0, 0.5, 7), (2.5, 0.5, 6), (3.0, 0.5, 5), (3.5, 0.5, 6), (4.0, 0.5, 5),
     (4.5, 2.5, 4)),
)
# le risposte dell'organo nei buchi del canto, in gradi sopra la tonica del bordone
ORGAN = (
    ((0.0, 0.5, 7), (0.5, 0.5, 6), (1.0, 0.5, 5), (1.5, 1.0, 4)),
    ((0.5, 0.5, 4), (1.0, 0.5, 5), (1.5, 0.5, 6), (2.0, 1.0, 7)),
    ((0.0, 0.5, 4), (0.5, 0.5, 6), (1.0, 0.5, 7), (1.5, 0.5, 6), (2.0, 1.0, 4)),
)
ARPEGGIO = (0, 1, 2, 0, 1, 2, 3, 2)          # il bordone pizzicato: la tonica, e le note dell'accordo a gruppi di tre, tre e due


def mode_of(chords, tonic: int, minor: bool) -> List[int]:
    """Le classi di altezza della scala modale che contiene gli accordi della sezione."""
    from .melody_generate import _chord_pcs
    used = {(pc - tonic) % 12 for span in chords for pc in _chord_pcs(span)}
    if minor:
        name = "frigia" if 1 in used else "eolia" if 8 in used else "dorica"
    else:
        name = "misolidia b6" if 8 in used and 9 not in used else "misolidia"
    return [(tonic + s) % 12 for s in MODES[name]]


def _degree(mode: List[int], tonic: int, degree: int) -> int:
    """I semitoni sopra la tonica del grado 'degree' (anche sotto lo zero o sopra l'ottava)."""
    octave, step = divmod(degree, 7)
    return 12 * octave + (mode[step] - tonic) % 12


def psychedelic_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                      comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end", "solo" (il viaggio) o la strofa. 'seed': il seme del tema per otto,
    piu' quante volte la strofa e' gia' passata."""
    from .melody_generate import _chord_pcs
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end") else "solo" if role == "solo" else "verse"
    rng = random.Random(f"{theme}/psichedelia/{part}")
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    mode = mode_of(chords, tonic, minor)
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home, top = 60 + tonic, 17 if part == "solo" else 14
    while home + top > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, mode, max(range_low, home - 5), reach)
    cells = max(1, int(round(total / CELL)))
    if part == "chorus":
        hook, close = rng.choice(CHORUS), rng.choice(CHORUS_CLOSE)
        other = CHORUS[(CHORUS.index(hook) + turn) % len(CHORUS)]       # quando torna, la terza frase e' un'altra
        plan = [close if k % 4 == 3 or (k == cells - 1 and cells > 1) else other if k % 4 == 2 else hook for k in range(cells)]
    elif part == "solo":
        drift, spiral = rng.sample(DRIFT, 2), rng.choice(SPIRAL)
        rise, peak = rng.sample(RISE, 2), rng.choice(PEAK)
        other = SPIRAL[1 - SPIRAL.index(spiral)]
        plan = {1: [FALL[0]], 2: [rise[0], FALL[0]], 3: [drift[0], spiral, FALL[0]], 4: [drift[0], rise[0], spiral, FALL[0]]}.get(cells) or (
            [drift[k % 2] for k in range(max(1, cells - 6))] + [rise[0], rise[1], spiral, other, peak, FALL[0]])[-cells:]
    else:
        order = rng.sample(range(len(VERSE)), len(VERSE))
        first, second, closing = VERSE[order[0]], VERSE[order[1]], rng.choice(VERSE_CLOSE)
        if turn % 2:                                       # la seconda strofa comincia uguale e poi cambia strada
            second, closing = VERSE[order[2]], VERSE_CLOSE[1 - VERSE_CLOSE.index(closing)]
        plan = [closing if k == cells - 1 and cells > 1 else (first, second)[k % 2] for k in range(cells)]

    def settle(pitch: int, t: float, dur: float) -> int:
        """Sul primo tempo e nelle note tenute una nota dell'accordo (la piu' vicina); le altre restano nel modo."""
        tones = {pc % 12 for pc in _chord_pcs(harmony.chord_at(t))}
        if t % 4 < 1e-6 or dur >= 1.5:
            pool = [m for m in range(harmony.low, harmony.high + 1) if m % 12 in tones]
        elif harmony.low <= pitch <= harmony.high:
            return pitch
        else:
            pool = [m for m in range(harmony.low, harmony.high + 1) if m % 12 in mode]
        return min(pool, key=lambda m: (abs(m - pitch), m)) if pool else pitch

    notes: List[Tuple[float, float, int, bool]] = []
    for k, figure in enumerate(plan):
        for start, dur, degree in figure:
            t = k * CELL + start
            if t >= total - 1e-6:
                break
            dur = min(dur, total - t)
            pitch = settle(home + _degree(mode, tonic, degree), t, dur)
            for span in harmony.chords:                    # una nota tenuta si ferma dove l'accordo nuovo non ce l'ha
                if t + 1e-6 < span.start_beat < t + dur - 1e-6 and pitch % 12 not in {pc % 12 for pc in _chord_pcs(span)}:
                    dur = span.start_beat - t
                    break
            notes.append((t, dur, pitch, False))
    from .insieme import soften
    return soften(notes, harmony), harmony, [0.0], CELL


# ------------------------------------------------------------ la band

def _at(pc: int, low: int) -> int:
    return low + (pc - low) % 12


def riff_events(chords, total: float, riff, low: int, velocity: int, tonic: Optional[int]) -> list:
    """Il riff dalla nota 'low' in su: fermo su 'tonic', o sulla fondamentale di ogni accordo se e' None."""
    from .bigband import _chord_at
    length = 8.0 if riff[-1][0] >= 4 else 4.0
    out, t0 = [], 0.0
    while t0 < total - 1e-6:
        for start, dur, k in riff:
            t = t0 + start
            if t >= total - 1e-6:
                break
            span = _chord_at(chords, t)
            root = _at(span.root_pc if tonic is None else tonic, low + 2)
            out.append((t, min(dur, total - t), [root + k], velocity - (0 if start % 4 == 0 else 8)))
        t0 += length
    return out


def _guitar(chords, total: float, role: str, riff, strum, tonic: int, velocity: int) -> list:
    """La chitarra distorta: raddoppia il riff, apre gli accordi nel ritornello, ronza nella prima meta' del viaggio."""
    from .bigband import _chord_at
    if role in ("chorus", "end", "loop"):
        out = []
        for bar in range(int(round(total / 4.0))):
            for start, dur in strum:
                t = 4.0 * bar + start
                span = _chord_at(chords, t)
                root = _at(span.root_pc, 43)
                out.append((t, dur, [root, root + 7, root + 12, root + 12 + (span.third or 4)], velocity if start == 0 else velocity - 8))
        return out
    if role == "solo":
        half = 8.0 * round(total / 16.0)
        low = _at(tonic, 42)
        drone = [(4.0 * b, 4.0, [low, low + 7], velocity - 22) for b in range(int(half / 4))]
        return drone + [e for e in riff_events(chords, total, riff, 40, velocity - 6, tonic) if e[0] >= half - 1e-6]
    return riff_events(chords, total, riff, 40, velocity - 6, tonic)


def _organ(chords, total: float, role: str, melody, mode: List[int], tonic: int, velocity: int, figures, every: int) -> list:
    """L'organo: il bordone (nel ritornello gli accordi) e, nei buchi del canto, la sua frase sopra la tonica tenuta."""
    from .bigband import _chord_at, _gaps
    from .melody_generate import _chord_pcs
    low = _at(tonic, 48)
    answers = []
    gaps = [g for g in _gaps(melody, total, 4.0) if g[1] - g[0] >= 2.0 - 1e-6] if melody else []
    if role == "intro":
        gaps = [(total - 4.0, total)]
    for n, (a, _b) in enumerate(gaps):
        if role == "solo" or (len(gaps) - 1 - n) % every:
            continue
        for start, dur, degree in figures[n % 2]:
            if a + start < total - 1e-6:
                answers.append((a + start, min(dur, total - a - start), [low, low + 12 + _degree(mode, tonic, degree)], velocity + 12))
    out, t = list(answers), 0.0
    changes = sorted({0.0, total, *(4.0 * b for b in range(int(total / 4))), *(s.start_beat for s in chords if 0 < s.start_beat < total)})
    for a, b in zip(changes, changes[1:]):
        busy = [e for e in answers if a - 1e-6 <= e[0] < b - 1e-6]
        before = [e for e in answers if e[0] < a < e[0] + e[1] - 1e-6]
        start = max([a] + [e[0] + e[1] for e in before])
        t = min([b] + [e[0] for e in busy])
        # le pause dentro la risposta restano pause: si tiene solo cio' che viene prima e, se avanza, dopo
        after = max([e[0] + e[1] for e in busy], default=b)
        span = _chord_at(chords, a)
        if role in ("chorus", "end", "loop") or role == "solo" and a >= total / 2:
            pcs = {pc % 12 for pc in _chord_pcs(span)}
            notes = [m for m in range(55, 68) if m % 12 in pcs][:3]
        else:
            notes = [low, low + 7]
        if t - start >= 0.5 - 1e-6:
            out.append((start, t - start, notes, velocity))
        if b - after >= 0.5 - 1e-6:
            out.append((after, b - after, notes, velocity))
    return out


def _plucked(chords, total: float, tonic: int, velocity: int, sparse: bool) -> list:
    """Il bordone pizzicato della chitarra pulita o del sitar: la tonica torna sempre, sopra cambiano le note dell'accordo."""
    from .bigband import _chord_at
    from .melody_generate import _chord_pcs
    low, out = _at(tonic, 48), []
    for k in range(int(total * 2)):
        step = ARPEGGIO[k % 8]
        if sparse and step != 0 and k % 8 not in (2, 6):
            continue
        t = 0.5 * k
        pcs = {pc % 12 for pc in _chord_pcs(_chord_at(chords, t))}
        upper = [m for m in range(low + 5, low + 20) if m % 12 in pcs and m % 12 != tonic % 12]
        note = low if step == 0 else upper[min(step, len(upper)) - 1]
        out.append((t, 0.5, [note], velocity + (6 if step == 0 else 0)))
    return out


# la batteria: {sedicesimo: pezzi}; le mani e la cassa di una battuta
_GROOVES = {
    "tribale": {0: "kick floor", 3: "floor", 4: "tom2", 6: "floor", 8: "kick floor", 10: "tom2", 12: "snare", 14: "tom1"},
    "pellegrina": {0: "kick hihat", 2: "hihat", 4: "snare hihat", 6: "kick hihat", 8: "hihat", 9: "kick", 10: "hihat", 12: "snare hihat", 14: "tom2"},
    "circolare": {0: "kick ride", 3: "floor", 4: "snare ride", 6: "tom2", 8: "kick ride", 10: "kick", 11: "floor", 12: "snare ride", 14: "ride"},
    "mezzo tempo": {0: "kick hihat", 2: "hihat", 4: "hihat", 6: "floor hihat", 8: "snare hihat", 10: "hihat", 12: "hihat", 13: "kick", 14: "tom2 hihat"},
    "aperta": {0: "kick ride", 2: "hihat_open", 4: "snare ride", 6: "kick hihat_open", 8: "kick ride", 10: "hihat_open", 12: "snare ride",
               14: "kick hihat_open"},
    "aperta mezzo": {0: "kick ride", 2: "hihat_open", 4: "ride", 6: "kick hihat_open", 8: "snare ride", 10: "hihat_open", 12: "ride", 14: "kick hihat_open"},
    "soffio": {0: "kick ride", 4: "ride", 8: "ride", 12: "ride", 14: "floor"},
    "risveglio": {0: "kick ride", 4: "ride", 6: "floor", 8: "kick ride", 11: "floor", 12: "ride", 14: "tom2"},
    "culmine": {0: "kick crash", 2: "ride", 3: "kick", 4: "snare ride", 6: "kick ride", 7: "snare", 8: "kick ride", 10: "ride kick", 12: "snare ride",
                14: "kick tom1", 15: "floor"},
}
_VERSE_GROOVES = ("tribale", "pellegrina", "circolare")
_FILLS = (
    {8: "snare", 9: "snare", 10: "tom1", 11: "tom1", 12: "tom2", 13: "tom2", 14: "floor", 15: "floor"},
    {8: "tom1", 10: "tom1", 11: "tom2", 12: "tom2", 14: "floor", 15: "floor"},
    {10: "tom1", 11: "tom1", 12: "tom2", 13: "floor", 14: "snare", 15: "snare"},
)


def drums(bars: int, role: str, seed: int, half: bool, soft: int, fill_last: bool, last_chorus: bool, crash: bool, turn: int = 0) -> str:
    """La batteria della sezione: essenziale nell'introduzione, coi tom nella strofa, aperta nel ritornello; nel viaggio parte da
    un soffio di piatti e cresce a ogni quarto. 'soft': quanto togliere alla forza."""
    from .metal import _write
    song, rng = random.Random(f"{seed}/psichedelia"), random.Random(f"{seed}/{role}/{bars}/psichedelia")
    verse = "mezzo tempo" if half else song.sample(_VERSE_GROOVES, 3)[turn % 3 if role == "verse" else 0]                  # la strofa che torna ha un altro passo
    full = "aperta mezzo" if half else "aperta"
    cells = {}
    for bar in range(bars):
        stage = 4 * bar // bars
        if role == "solo":
            groove, push = (("soffio", -26), ("risveglio", -16), (verse, -4), ("culmine", 4))[stage]
        elif role in ("chorus", "end", "loop"):
            groove, push = full, 5 if last_chorus else 0
        elif role == "intro":
            groove, push = ("soffio", -18) if bar < bars // 2 else (verse, -10)
        else:
            groove, push = verse, -8
        hits = dict(_GROOVES[groove])
        last = bar == bars - 1
        fill = rng.choice(_FILLS) if last and fill_last or role == "solo" and bar == bars // 2 - 1 or bar % 8 == 7 and not last else {}
        if fill:
            first = min(fill)
            hits = {**{i: h for i, h in hits.items() if i < first}, **fill}
        if bar == 0 and crash or last_chorus and bar % 2 == 0 or role == "chorus" and bar % 4 == 0:
            hits[0] = "kick crash"
        for i, names in hits.items():
            parts = names.split()
            velocity = 112 if "snare" in parts and i % 4 == 0 else 104 if "kick" in parts or "crash" in parts else 88 if parts[0] in ("tom1", "tom2", "floor") else 74
            if i in fill:
                velocity = 94 + i
            velocity = max(24, min(124, velocity + push - soft + rng.randint(-3, 3)))
            cells[16 * bar + i] = (1, parts[0] if len(parts) == 1 else "[" + " ".join(parts) + "]", velocity)
    return _write(cells, bars)


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione: il riff del basso, la chitarra, l'organo o il bordone pizzicato, la batteria."""
    from .bigband import _melody_notes, _write
    from .ska import steady_bass
    from .soul import _clear
    free = lambda part: bodies.get(part) and not (c["parts"].get(part) or {}).get("style")
    song = random.Random(f"{c['seeds']['bass']}/psichedelia/riff")          # il riff e' del brano
    riff, strum = song.choice(RIFFS), song.choice(OPEN)
    figures = random.Random(f"{c['seeds']['comp2']}/psichedelia").sample(ORGAN, 2)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    mode = mode_of(chords, tonic, minor)
    down = {"light": 14, "normal": 6}.get(level, 0) + (7 if role == "verse" and not turn else 3 if role == "verse" else 0)       # la strofa sotto, il ritornello si apre
    sung = _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "end", "loop")
    made: Dict[str, str] = {}
    if free("bass"):
        made["bass"] = _write(riff_events(chords, total, riff, 28, 106 - down, None if loud else tonic), total, 8)
        if role != "verse":                                  # nella strofa il riff non si tocca: e' lui il brano
            made["bass"] = steady_bass(made["bass"], bodies.get("melody"), chords)
    if free("comp") and "Guitar" in c["instruments"]["comp"] and c["styles"].get("comp") == "block_chords":
        made["comp"] = _write(_clear(_guitar(chords, total, role, riff, strum, tonic, 98 - down), sung), total, 8)
    elif free("comp") and role == "solo" and "Organ" in c["instruments"]["comp"]:
        # l'organo che fa l'ostinato: nella prima meta' del viaggio tiene il bordone, poi riprende
        from .blues import _keep
        half = int(8 * round(total / 16.0))
        low = _at(tonic, 48)
        text = _keep(bodies["comp"], [(4.0 * b, 4.0, [low, low + 7], 62) for b in range(half // 4)], [(0, half)])
        if text:
            made["comp"] = text
    elif free("comp") and sung and "Organ" in c["instruments"]["comp"] and role in ("verse", "chorus", "end"):
        # nei buchi del canto l'ostinato si ferma e l'organo risponde
        from .bigband import _gaps
        from .blues import _keep
        low, spans, out = _at(tonic, 48), [], []
        gaps = [g for g in _gaps(sung, total, 4.0) if g[1] - g[0] >= 2.0 - 1e-6]
        for n, (a, b) in enumerate(gaps):
            if (n + turn) % 2 == 0 and abs(a * 2 - round(a * 2)) < 1e-6:
                end = min(total, a + 3.0)
                spans.append((a, end))
                out += [(a + s, min(d, end - a - s), [low + 12 + _degree(mode, tonic, k)], 88 - down) for s, d, k in figures[n % 2] if a + s < end]
        text = _keep(bodies["comp"], out, spans) if spans else None
        if text:
            made["comp"] = text
    if free("comp2"):
        if "Organ" in c["instruments"]["comp2"]:
            made["comp2"] = _write(_clear(_organ(chords, total, role, sung, mode, tonic, 80 - down, figures, 2 if role == "verse" and turn == 0 else 1), sung),
                                   total, 8)
        else:
            made["comp2"] = _write(_clear(_plucked(chords, total, tonic, 86 - down, role in ("intro", "solo")), sung), total, 8)
    if free("drums"):
        made["drums"] = drums(int(round(total / 4.0)), role, c["seeds"]["drums"], c["styles"].get("drums") == "halftime", down // 2, fill_last,
                              last_chorus, crash, turn)
    return made
