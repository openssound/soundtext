"""Il grunge dei brani rapidi: il riff, la voce, il basso che guida la strofa, la batteria pesante e il salto fra piano e forte.

Prima la chitarra distorta ribatteva l'accordo a crome, la melodia era una chitarra solista acuta e il ritornello suonava piu'
piano della strofa. Qui il seme della chitarra sceglie un riff di due battute, uguale in tutto il brano: apre da solo, torna a
tutta forza nei ritornelli (raddoppiato da una seconda chitarra) e il basso e la cassa lo seguono. La strofa e' del basso e
della voce, quasi parlata su tre note; la chitarra pulita entra a meta'. Il riff e' scritto a sedicesimi:

  X  power chord     x  corda stoppata     -  tiene     .  pausa
  3  power chord un grado di accordo sopra     7  un grado sotto
  u  un semitono sopra (il riff che striscia)     n  un semitono sotto l'accordo che arriva
"""

import random
from typing import Dict, List, Optional, Tuple

from .metal import _attacks, _low, _moved, _write as _write_cells
from .newwave import _at, _degree, _make_room, _pcs, _settle

CELL = 8.0                                                 # due battute: la misura del riff e delle frasi della voce

RIFFS = {
    "saltellante": ("X--xX-xxX-X-x-X-", "X--xX-xxX-X-3-n-"),
    "strisciante": ("X---x-x-u---X-x-", "X---x-x-7---n---"),
    "zoppo": ("X-xX--X-x-X-X---", "X-xX--X-3---7-n-"),
    "pesante": ("X-----X-x-x-3---", "X-----X-x-x-n---"),
    "spinta": ("X-X--X-X--X-xxX-", "X-X--X-X--3-7-n-"),
    "a scatti": ("X-xx..X-X-xx..3-", "X-xx..X-7---n---"),
    "cadente": ("X-----3-X-x-7---", "X-----3-X-x-n---"),
    "rovesciato": ("x-X-x-X--xX-X---", "x-X-x-X--x3-n---"),
}
# la coda di ogni giro di quattro battute (nei riff che ripetono il ritmo) e il ponte a meta' tempo
TAIL = "X-xX-xn-"
BRIDGE = ("X-------x-x-u---", "X-------x-x-n---")

# la voce: (inizio, durata, grado), in quarti, su due battute. La strofa sta su tre note, quasi parlata
VERSE = (
    ((0.0, 0.5, 2), (0.5, 0.5, 2), (1.0, 1.0, 1), (2.0, 1.5, 2), (4.0, 0.5, 2), (4.5, 0.5, 1), (5.0, 2.0, 0)),
    ((0.0, 1.0, 0), (1.0, 0.5, 0), (1.5, 0.5, 2), (2.0, 1.5, 1), (4.0, 1.0, 0), (5.0, 0.5, 2), (5.5, 1.5, 1)),
    ((0.0, 1.5, 2), (1.5, 0.5, 1), (2.0, 1.0, 0), (4.0, 0.5, 2), (4.5, 0.5, 2), (5.0, 0.5, 1), (5.5, 1.5, 0)),
    ((0.0, 0.5, 4), (0.5, 0.5, 4), (1.0, 0.5, 2), (1.5, 1.5, 2), (4.0, 0.5, 4), (4.5, 0.5, 2), (5.0, 2.0, 1)),
    ((0.0, 2.0, 2), (2.0, 0.5, 1), (2.5, 1.0, 0), (4.0, 1.5, 2), (5.5, 0.5, 1), (6.0, 1.5, 2)),
)
VERSE_CLOSE = (
    ((0.0, 1.0, 2), (1.0, 0.5, 2), (1.5, 0.5, 3), (2.0, 2.0, 4), (4.0, 1.0, 3), (5.0, 1.0, 2)),          # sale: lancia il ritornello
    ((0.0, 0.5, 2), (0.5, 0.5, 2), (1.0, 1.0, 1), (2.0, 1.5, 0), (4.0, 2.0, 4)),
)
# il ritornello: un gancio di una battuta, ripetuto; la risposta cambia solo la coda
CHORUS = (
    (((0.0, 1.5, 7), (1.5, 0.5, 6), (2.0, 1.5, 4), (4.0, 1.5, 7), (5.5, 0.5, 6), (6.0, 1.5, 4)),
     ((0.0, 1.5, 7), (1.5, 0.5, 6), (2.0, 1.5, 4), (4.0, 1.0, 4), (5.0, 2.5, 2))),
    (((0.0, 1.0, 4), (1.0, 1.0, 4), (2.0, 1.5, 6), (4.0, 1.0, 4), (5.0, 1.0, 4), (6.0, 1.5, 2)),
     ((0.0, 1.0, 4), (1.0, 1.0, 4), (2.0, 1.5, 6), (4.0, 1.5, 7), (5.5, 2.0, 4))),
    (((0.0, 2.5, 7), (2.5, 0.5, 6), (3.0, 0.5, 4), (4.0, 2.5, 6), (6.5, 0.5, 4), (7.0, 0.5, 2)),
     ((0.0, 2.5, 7), (2.5, 0.5, 6), (3.0, 0.5, 4), (4.0, 3.0, 4))),
    (((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 2.5, 4), (4.0, 0.5, 4), (4.5, 0.5, 5), (5.0, 2.5, 2)),
     ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 2.5, 7), (4.0, 1.0, 6), (5.0, 2.5, 4))),
)
CHORUS_CLOSE = (
    ((0.0, 1.5, 7), (1.5, 0.5, 6), (2.0, 1.5, 4), (4.0, 1.0, 2), (5.0, 2.5, 0)),
    ((0.0, 1.0, 4), (1.0, 1.0, 4), (2.0, 1.5, 2), (3.5, 0.5, 1), (4.0, 3.0, 0)),
)

# l'assolo, dopo le prime due battute della strofa storpiata: la nota ribattuta che si piega, la corsa a sedicesimi sulla pentatonica,
# la salita alla nota tenuta. I gradi sono quelli della pentatonica minore (0 = la tonica, 5 = l'ottava)
SOLO_STUTTER = (
    ((0.0, 0.5, 7), (0.5, 0.25, 7), (0.75, 0.25, 6), (1.0, 0.5, 7), (1.5, 0.25, 7), (1.75, 0.25, 6), (2.0, 1.5, 8), (3.5, 0.5, 7), (4.0, 0.5, 6), (4.5, 0.5, 7), (5.0, 2.0, 5)),
    ((0.0, 0.75, 8), (0.75, 0.25, 7), (1.0, 0.75, 8), (1.75, 0.25, 7), (2.0, 0.5, 8), (2.5, 0.5, 9), (3.0, 1.0, 8), (4.0, 0.5, 7), (4.5, 0.25, 6), (4.75, 0.25, 5), (5.0, 2.0, 6)),
    ((0.0, 0.25, 5), (0.25, 0.25, 7), (0.5, 1.0, 8), (1.5, 0.5, 7), (2.0, 0.25, 5), (2.25, 0.25, 7), (2.5, 1.0, 8), (3.5, 0.5, 9), (4.0, 1.0, 8), (5.0, 0.5, 7), (5.5, 1.5, 6)),
)
SOLO_RUN = (
    (*((k / 4.0, 0.25, g) for k, g in enumerate((9, 8, 7, 6, 8, 7, 6, 5, 7, 6, 5, 4, 5, 6, 7, 8))), (4.0, 1.5, 9), (5.5, 0.5, 8), (6.0, 1.5, 7)),
    (*((k / 4.0, 0.25, g) for k, g in enumerate((5, 6, 7, 5, 6, 7, 8, 6, 7, 8, 9, 7))), (3.0, 1.0, 9), (4.0, 0.5, 8), (4.5, 0.25, 7), (4.75, 0.25, 6), (5.0, 2.0, 7)),
    (*((k / 4.0, 0.25, g) for k, g in enumerate((8, 7, 5, 7, 8, 7, 5, 7, 8, 7, 5, 7))), (3.0, 1.0, 8), (4.0, 0.5, 9), (4.5, 0.5, 8), (5.0, 2.0, 7)),
)
SOLO_TOP = (
    ((0.0, 0.5, 7), (0.5, 0.5, 8), (1.0, 0.5, 9), (1.5, 0.5, 8), (2.0, 2.0, 10), (4.0, 0.5, 10), (4.5, 0.5, 9), (5.0, 2.5, 10)),
    ((0.0, 0.25, 7), (0.25, 0.25, 8), (0.5, 0.5, 9), (1.0, 0.25, 7), (1.25, 0.25, 8), (1.5, 0.5, 9), (2.0, 1.5, 10), (3.5, 0.5, 9), (4.0, 3.0, 10)),
)

# il basso della strofa: crome, la fondamentale che batte e una coda che si muove ("3": la terza; 2 e 10 passano per la scala)
BASS = {"martello": (0, 0, 0, 0, 0, 0, "3", 2), "ottava": (0, 0, 12, 0, 0, 0, 10, 7), "discesa": (12, 12, 10, 10, 7, 7, "3", 2),
        "giro": (0, 0, "3", 0, 7, 0, 10, 7)}

# la chitarra pulita della strofa: (croma, quale nota dell'accordo) su una battuta; due o tre note che suonano insieme
PICKS = ((0, 2, 1, 2, 0, 2, 1, 2), (0, 1, 2, 1, 0, 1, 2, 1), (0, 0, 2, 2, 1, 1, 2, 2), (0, 2, 2, 1, 2, 2, 1, 2))

_VERSE_KICKS = ((0, 7, 10), (0, 3, 10), (0, 6, 7, 10), (0, 10, 11))
_FILLS = (
    {8: "snare floor", 9: "snare", 10: "snare floor", 12: "snare floor", 13: "snare", 14: "snare floor", 15: "snare"},
    {8: "snare", 9: "snare", 10: "tom1", 11: "tom1", 12: "tom2", 13: "tom2", 14: "floor kick", 15: "floor"},
    {6: "snare kick", 8: "snare kick", 10: "snare kick", 12: "snare", 13: "snare", 14: "snare", 15: "snare"},
    {4: "snare floor", 7: "snare floor", 8: "kick", 10: "snare floor", 12: "kick", 13: "snare floor", 14: "floor", 15: "floor"},
)


def riff_of(comp_seed: int, number: int = 0) -> Tuple[str, Tuple[str, str]]:
    """Il nome e le due battute del riff del brano: lo stesso dall'introduzione alla fine. 'number': la variante, un altro riff."""
    names = sorted(RIFFS)
    name = random.Random(f"{comp_seed}/grunge").choice(names)
    name = names[(names.index(name) + 3 * number) % len(names)]
    return name, RIFFS[name]


def _other(seed: str, pool, number: int):
    """La scelta del seme, spostata dalla variante."""
    return pool[(random.Random(seed).randrange(len(pool)) + number) % len(pool)] if number else random.Random(seed).choice(pool)


# ------------------------------------------------------------ la voce

def grunge_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                 comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end", "solo" (la melodia della strofa, storpiata all'ottava sopra) o la
    strofa. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end", "loop") else "solo" if role == "solo" else "verse"
    rng = random.Random(f"{theme}/grunge/{'chorus' if part == 'chorus' else 'verse'}")
    scale = sorted({pc % 12 for pc in scale_pcs})
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 52 + (tonic - 52) % 12                          # una voce da baritono, anche in maggiore
    while home + 14 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    up = 12 if part == "solo" and home + 20 <= reach else 0
    harmony = harmony_cls(chords, scale, max(range_low, home - 4), reach)
    cells = max(1, int(round(total / CELL)))
    if part == "chorus":
        (hook, answer), close = rng.choice(CHORUS), rng.choice(CHORUS_CLOSE)
        plan = [close if k % 4 == 3 or (k == cells - 1 and cells > 1) else (hook, answer)[k % 2] for k in range(cells)]
    else:
        order = rng.sample(range(len(VERSE)), len(VERSE))
        first, second, closing = VERSE[order[0]], VERSE[order[1]], rng.choice(VERSE_CLOSE)
        if part == "verse" and turn % 2:                   # la seconda strofa comincia uguale e poi cambia strada
            second = VERSE[order[2]]
        plan = [closing if k == cells - 1 and cells > 1 else (first, second)[k % 2] for k in range(cells)]
        if part == "solo" and cells > 1:
            wild = random.Random(f"{theme}/grunge/solo/{turn}")
            order = [wild.choice(SOLO_STUTTER), wild.choice(SOLO_RUN), wild.choice(SOLO_TOP)]
            hot = {cells - 1 - k: order[2 - k % 3] for k in range(cells - 1)}      # l'ultima cella e' sempre la cima
            plan = [first, *(hot[k] for k in range(1, cells))]
    notes: List[Tuple[float, float, int, bool]] = []
    stop = total - 4.0 if role == "end" else total
    five = [pc for pc in ((tonic + s) % 12 for s in (0, 3, 5, 7, 10)) if pc in scale] if (tonic + 3) % 12 in scale else [(tonic + s) % 12 for s in (0, 2, 4, 7, 9)]
    base = home + up
    for k, figure in enumerate(plan):
        if part == "solo" and k and cells > 1:
            ladder = [m for m in range(base - 12, min(harmony.high, base + 17) + 1) if m % 12 in five]
            origin = next(i for i, m in enumerate(ladder) if m >= base) - 5
            for start, dur, degree in figure:
                t = k * CELL + start
                pitch = ladder[max(0, min(len(ladder) - 1, origin + degree))]
                if dur >= 1.0:
                    pitch = _settle(pitch, _pcs(harmony.chord_at(t)), scale, harmony.low, harmony.high, True)
                    dur = min([dur, *(s.start_beat - t for s in harmony.chords if t + 1e-6 < s.start_beat < t + dur - 1e-6 and pitch % 12 not in _pcs(s))])
                notes.append((t, dur, pitch, False))
            continue
        for n, (start, dur, degree) in enumerate(figure):
            t = k * CELL + start
            if t >= stop - 1e-6:
                break
            dur = min(dur, stop - t)
            pcs = _pcs(harmony.chord_at(t))
            pitch = _settle(home + up + _degree(scale, tonic, degree), pcs, scale, harmony.low, harmony.high, t % 4 < 1e-6 or dur >= 1.5)
            for span in harmony.chords:                    # una nota tenuta si ferma dove l'accordo nuovo non ce l'ha
                if t + 1e-6 < span.start_beat < t + dur - 1e-6 and pitch % 12 not in _pcs(span):
                    dur = span.start_beat - t
                    break
            if up and dur >= 1.5:                          # l'assolo: la nota tenuta si spezza sulla sua vicina, sporca
                near = _settle(pitch + (2 if n % 2 else -2), pcs, scale, harmony.low, harmony.high, False)
                notes += [(t, dur - 1.0, pitch, False), (t + dur - 1.0, 0.5, near, False), (t + dur - 0.5, 0.5, pitch, False)]
            else:
                notes.append((t, dur, pitch, False))
    if role == "end":                                      # l'ultima nota cade con l'accordo che resta a suonare
        pcs = _pcs(harmony.chord_at(stop))
        pitch = _settle(home, [tonic % 12] if tonic % 12 in pcs else pcs, scale, harmony.low, harmony.high, True)
        notes.append((stop, 3.0, pitch, False))
    return notes, harmony, [0.0], CELL


# ------------------------------------------------------------ la band

def _span_at(chords, t: float):
    current = chords[0]
    for span in chords:
        if span.start_beat <= t + 1e-6:
            current = span
    return current


def riff_attacks(chords, bars: int, riff, scale: List[int], first: int = 0, ring: bool = False):
    """[(sedicesimo, durata, segno, fondamentale sopra il mi basso)] del riff dalla battuta 'first'; con 'ring' l'ultima battuta
    e' un accordo lasciato suonare. Un accordo che cambia dentro un attacco lo divide."""
    out = []
    for bar in range(first, bars):
        text = "X" + "-" * 15 if ring and bar == bars - 1 else riff[bar % len(riff)]
        for slot, dur, sign in _attacks(text):
            a, b = 16 * bar + slot, 16 * bar + slot + dur
            cuts = [a, *(int(round(4 * s.start_beat)) for s in chords if a < 4 * s.start_beat - 1e-6 and 4 * s.start_beat < b - 1e-6), b]
            for x, y in zip(cuts, cuts[1:]):
                root = _low(_span_at(chords, x / 4.0).root_pc, 40)
                if sign == "u":
                    root += 1
                elif sign == "n":                          # un semitono sotto l'accordo della battuta dopo (o sopra, se e' gia' li')
                    goal = _low(_span_at(chords, 4.0 * (bar + 1)).root_pc, 40)
                    root = goal - 1 if goal > 40 else goal + 1
                else:
                    root = _moved(root, scale, sign)
                out.append((x, y - x, sign, root + 12 if root < 40 else root))
    return out


def _guitars(attacks, sung, down: int, octave: bool) -> Tuple[dict, dict]:
    """La chitarra del riff e il suo raddoppio (la quinta e l'ottava sopra, senza le corde stoppate): {sedicesimo: cella}."""
    from .metal import _token
    main, double = {}, {}
    chord = lambda notes: "[" + " ".join(_token(n) for n in notes) + "]"
    for at, dur, sign, root in attacks:
        if sign == "x":
            main[at] = (dur, _token(root), 84 - down)
            continue
        t, end = at / 4.0, (at + dur) / 4.0
        voice = {n[2] for n in sung if n[0] < end - 1e-6 and t < n[0] + n[1] - 1e-6}
        clear = lambda m: not any(abs(m - v) == 1 for v in voice)      # la voce e' bassa: niente semitoni contro di lei
        accent = 108 if at % 16 == 0 else 102
        main[at] = (dur, chord([root] + [m for m in (root + 7, root + 12) if clear(m)]) if clear(root + 7) or clear(root + 12) else _token(root), accent - down)
        high = [m for m in (root + 12, root + 19) + ((root + 24,) if octave else ()) if clear(m)]
        if high:
            double[at] = (dur, chord(high) if len(high) > 1 else _token(high[0]), accent - 6 - down)
    return main, double


def _riff_bass(attacks, down: int) -> dict:
    """Il basso sotto il riff: gli stessi attacchi, un'ottava sotto; le corde stoppate sono note vere."""
    from .metal import _token
    return {at: (dur, _token(root - 12), (94 if sign == "x" else 106) - down) for at, dur, sign, root in attacks}


def _verse_bass(chords, total: float, pattern, velocity: int, scale) -> list:
    """Il basso che guida la strofa: crome, e l'ultima prima di un accordo nuovo ci scivola da un semitono."""
    out = []
    for k in range(int(round(total * 2))):
        t = 0.5 * k
        span, after = _span_at(chords, t), _span_at(chords, t + 0.5)
        root, step = _at(span.root_pc, 28), pattern[k % 8]
        note = root + ((span.third or 4) if step == "3" else step)
        if step in (2, 10):
            note = _settle(note, _pcs(span), scale, 28, 55, False)
        if after.root_pc != span.root_pc and k % 2 and t + 0.5 < total:
            goal = _at(after.root_pc, 28)
            note = goal - 1 if goal > 28 and (goal - 1) % 12 != span.root_pc % 12 else goal + 1 if goal == 28 else goal - 2 if goal > 29 else goal + 2
        out.append((t, 0.5, [note], velocity - (0 if k % 2 == 0 else 6)))
    return out


def _clean(chords, total: float, pick, velocity: int) -> list:
    """La chitarra pulita: due o tre note dell'accordo a crome, con la quinta vuota sotto."""
    out = []
    for k in range(int(round(total * 2))):
        span = _span_at(chords, 0.5 * k)
        tones = [m for m in range(52, 76) if m % 12 in _pcs(span)]
        base = next(i for i, m in enumerate(tones) if m % 12 == span.root_pc % 12)
        out.append((0.5 * k, 0.5, [tones[min(len(tones) - 1, base + pick[k % 8])]], velocity - (0 if k % 4 == 0 else 7)))
    return out


def drums(bars: int, role: str, seed: int, attacks, down: int, fill_last: bool, last_chorus: bool, first: int = 0, ring: bool = False,
          turn: int = 0) -> dict:
    """La batteria: nella strofa una cassa sola e pesante col charleston chiuso, nel ritornello i piatti aperti e la cassa sugli
    attacchi del riff. Prima di ogni ritornello la rullata; nell'introduzione entra con la rullata a meta'."""
    song, rng = random.Random(f"{seed}/grunge"), random.Random(f"{seed}/{role}/{bars}/{turn}/grunge")
    kicks, loud = song.choice(_VERSE_KICKS), role in ("chorus", "end", "loop", "intro", "solo")
    first_fill = song.randrange(len(_FILLS))               # la rullata del brano apre l'introduzione; poi ogni sezione ha la sua
    launch = _FILLS[(first_fill + {"intro": 0, "verse": 1 + turn, "solo": 3}.get(role, 2 + 2 * turn)) % len(_FILLS)]
    hits = {at for at, _d, sign, _r in attacks if sign != "x"}
    cells: dict = {}
    for bar in range(bars):
        if bar < first - 1:
            continue
        if ring and bar == bars - 1:
            cells[16 * bar] = (16, "[crash kick]", 120)
            break
        fill = _FILLS[(first_fill + 3) % len(_FILLS)] if role == "intro" and bar == bars - 1 and first and fill_last else launch if bar == first - 1 or bar == bars - 1 and fill_last else rng.choice(_FILLS) if loud and bar % 8 == 7 else {}
        start = min(fill, default=16)
        for i in range(16):
            at, names = 16 * bar + i, []
            if i >= start or bar < first:
                names, velocity = fill.get(i, "").split() if i >= start else [], 112
            else:
                velocity = 72
                snare = i == 8 if role == "bridge" else i in (4, 12)
                kick = not snare and (at in hits or i == 0) if loud or role == "bridge" else i in kicks
                if kick:
                    names.append("kick")
                    velocity = 106
                if snare:
                    names.append("snare")
                    velocity = 114
                if i == 0 and loud and (bar % 4 == 0 or last_chorus and bar % 2 == 0) or i == 0 and bar == 0:
                    names.append("crash")
                elif i % (2 if not loud or last_chorus else 4) == 0:
                    names.append("crash" if last_chorus and i % 4 == 0 else "hihat_open" if loud or role == "bridge" else "hihat")
            if names:
                velocity = max(24, min(124, velocity + rng.randint(-3, 3) - down))
                cells[at] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", velocity)
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, ring: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, con l'accordo lasciato suonare."""
    from .bigband import _melody_notes, _write
    free = lambda part: bodies.get(part) and not (c["parts"].get(part) or {}).get("style")
    scale, bars = sorted(pc % 12 for pc in scale_pcs), int(round(total / 4.0))
    loud = role not in ("verse", "fade", "bridge")
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 6, "normal": 3}.get(level, 0) if loud else 10
    first = bars // 2 if role == "intro" and bars >= 2 else 0           # l'introduzione: il riff da solo, poi tutti
    number = (c.get("variants") or (0, 0))[1]                          # la variante: un altro riff, un altro basso, un altro pizzico
    _name, riff = riff_of(c["seeds"]["comp"], number)
    if [k for k, s in enumerate(riff[0]) if s not in "-."] == [k for k, s in enumerate(riff[1]) if s not in "-."]:
        riff = (*riff, riff[0], riff[1][:8] + TAIL)                      # due battute con lo stesso ritmo: la quarta ha la coda
    played = BRIDGE if role == "bridge" else riff
    attacks = riff_attacks(chords, bars, played, scale, 0, ring)
    joined = [a for a in attacks if a[0] >= 16 * first]
    out: Dict[str, str] = {}
    if role not in ("verse", "fade"):
        main, double = _guitars(attacks, sung, down, last_chorus)
        if free("comp"):
            out["comp"] = _write_cells(main, bars)
        if free("pad"):
            heard = {at: cell for at, cell in double.items() if at >= 16 * first}
            out["pad"] = _write_cells(heard, bars) if heard and role != "bridge" else ""
    if free("bass"):
        if role in ("verse", "fade"):
            pattern = BASS[_other(f"{c['seeds']['bass']}/grunge", sorted(BASS), number)]
            out["bass"] = _write(_verse_bass(chords, total, pattern, 85, scale), total, 8)
        else:
            out["bass"] = _write_cells(_riff_bass(joined, down), bars)
    if free("comp2"):
        pick = _other(f"{c['seeds']['comp2']}/grunge", PICKS, number)
        events = _clean(chords, total, pick, 88)
        if role == "verse" and not turn and bars >= 8:     # la prima strofa comincia con basso, batteria e voce
            events = [e for e in events if e[0] >= total / 2.0 - 1e-6]
        out["comp2"] = _write(_make_room(events, sung, chords), total, 8)
    if free("drums"):
        out["drums"] = _write_cells(drums(bars, role, c["seeds"]["drums"], joined, down if loud else 22, fill_last, last_chorus, first, ring,
                                          turn), bars)
    return out
