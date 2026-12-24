"""Le ritmiche del metal nei brani rapidi: il riff della chitarra, col basso e la cassa che lo seguono.

Prima c'era una sola ritmica (il galoppo) e una sola batteria (la doppia cassa continua), uguali in ogni brano e in ogni sezione.
Qui il seme della chitarra sceglie un riff per la strofa, uno per il ritornello, uno per l'assolo e uno per il ponte, e il seme
della batteria il modo di accompagnarli. Un riff e' una battuta di sedici sedicesimi:

  X  accordo accentato (power chord)      x  nota stoppata col palmo, la fondamentale da sola
  -  la nota tiene                         .  pausa
  3  accordo sul terzo grado sopra la fondamentale, nella scala      7  accordo sul grado sotto
"""

import random
import re
from typing import Dict, List, Optional, Tuple

# (il riff, la coda dell'ultima battuta di ogni frase di quattro)
VERSE_RIFFS = {
    "galoppo": ("X-xxX-xxX-xxX-xx", "X-xxX-xxX-3-7-X-"),
    "galoppo rovesciato": ("xxX-xxX-xxX-xxX-", "xxX-xxX-3---7---"),
    "crome stoppate": ("X-x-x-x-X-x-x-x-", "X-x-x-x-3-3-7-7-"),
    "sedicesimi": ("XxxxxxxxXxxxxxxx", "XxxxxxxxX-3-X-7-"),
    "tre piu' tre": ("X-xxx-X-xxx-X-x-", "X-xxx-X-xxx-3-7-"),
    "a scatti": ("X-xx..X-x-xx..X-", "X-xx..X-3---7---"),
    "thrash": ("X-xxX-x-xxX-x-xx", "X-xxX-x-3-X-7-X-"),
    "lento": ("X-----x-x-x-X---", "X-----x-3---7---"),
}
CHORUS_RIFFS = {
    "accordi larghi": ("X-------X-------", "X-------3---7---"),
    "accordi e spinta": ("X-----X---X-X---", "X-----X---3-7---"),
    "crome aperte": ("X-X-X-X-X-X-X-X-", "X-X-X-X-3-3-7-7-"),
    "galoppo aperto": ("X---X-XXX---X-XX", "X---X-XX3---7---"),
}
BRIDGE_RIFFS = {
    "mezzo tempo": ("X---..x-x-xxX---", "X---..x-3---7---"),
    "a botte": ("X-..X-..xxX-..X-", "X-..X-..3---7---"),
    "pesante": ("X-------x-x-X---", "X-------3---7---"),
}
SOLO_RIFFS = ("galoppo", "crome stoppate", "thrash", "sedicesimi")

GROOVES = {"verse": ("riff", "thrash", "riff", "doppia"), "chorus": ("doppia", "aperta", "crome"), "solo": ("doppia", "thrash", "riff"),
           "bridge": ("meta", "meta riff")}

_FILLS = (
    {8: "snare", 9: "snare", 10: "tom1", 11: "tom1", 12: "tom2", 13: "tom2", 14: "floor", 15: "floor"},
    {8: "snare kick", 10: "snare kick", 12: "snare", 13: "snare", 14: "snare", 15: "snare"},
    {10: "tom1", 11: "tom1", 12: "tom2", 13: "kick", 14: "floor", 15: "kick"},
    {12: "snare", 13: "tom1", 14: "tom2", 15: "floor"},
)


# le note del riff: di quanti semitoni sopra la tonica stanno gli accordi accentati di una battuta (il primo resta quello del giro);
# le note stoppate tornano sempre sulla tonica, la corda bassa. Le ritmiche sopra non cambiano
LINES = {
    "cupo": ((0, 1, 0, 3, 1), (0, 6, 5, 3, 1), (0, 3, 1, 0, 1), (0, 0, 1, 0, 6), (0, 5, 6, 5, 3), (0, 1, 3, 1, 0)),
    "eroico": ((0, 3, 5, 3, 0), (0, 0, 3, 5, 7), (0, 7, 8, 7, 5), (0, 5, 3, 1, 0), (0, 3, 0, 1, 0), (0, 8, 7, 5, 3)),
}


def line_of(c: dict, role: str) -> Tuple[Tuple[int, ...], Tuple[int, ...]]:
    """Le due battute di note del riff, che si alternano: quelle della strofa (e dell'introduzione), dell'assolo o del ponte."""
    kind = "eroico" if c["mood"] in ("epica", "energica", "avventurosa") else "cupo"
    rng = random.Random(f"{c['seeds']['comp']}/metal/note/{part_of(role)}")
    return tuple(rng.sample(LINES[kind], 2))


def plan(comp_seed: int, drum_seed: int) -> Dict[str, dict]:
    """Il riff e il modo della batteria di ogni sezione del brano. La strofa, il ritornello e l'assolo sono sempre diversi."""
    rng, drums = random.Random(f"{comp_seed}/metal"), random.Random(f"{drum_seed}/metal")
    verse = rng.choice(sorted(VERSE_RIFFS))
    chorus = rng.choice(sorted(CHORUS_RIFFS))
    solo = rng.choice([r for r in SOLO_RIFFS if r != verse])
    bridge = rng.choice(sorted(BRIDGE_RIFFS))
    verse_groove = "meta riff" if verse == "lento" else drums.choice(GROOVES["verse"])
    chorus_groove = drums.choice([g for g in GROOVES["chorus"] if g != verse_groove])
    solo_groove = drums.choice([g for g in GROOVES["solo"] if g != verse_groove] or GROOVES["solo"])
    return {"verse": {"riff": VERSE_RIFFS[verse], "name": verse, "groove": verse_groove},
            "chorus": {"riff": CHORUS_RIFFS[chorus], "name": chorus, "groove": chorus_groove},
            "solo": {"riff": VERSE_RIFFS[solo], "name": solo, "groove": solo_groove},
            "bridge": {"riff": BRIDGE_RIFFS[bridge], "name": bridge, "groove": drums.choice(GROOVES["bridge"])}}


def part_of(role: str) -> str:
    return {"chorus": "chorus", "end": "chorus", "loop": "chorus", "solo": "solo", "bridge": "bridge"}.get(role, "verse")


def _attacks(riff: str) -> List[Tuple[int, int, str]]:
    """[(sedicesimo, durata, segno)] degli attacchi di un riff."""
    out = []
    for i, sign in enumerate(riff):
        if sign in "-.":
            continue
        end = i + 1
        while end < len(riff) and riff[end] == "-":
            end += 1
        out.append((i, end - i, sign))
    return out


def _token(midi: int) -> str:
    from .rhythm_generate import _note_token
    return _note_token(midi % 12, midi // 12 - 1)


def _low(pc: int, floor: int) -> int:
    return floor + (pc - floor) % 12


def _moved(root: int, scale: List[int], sign: str) -> int:
    """La fondamentale spostata dei segni 3 e 7, lungo la scala."""
    if sign not in "37":
        return root
    steps = range(1, 5) if sign == "3" else range(-1, -4, -1)
    inside = [k for k in steps if (root + k) % 12 in scale]
    if sign == "3":
        return root + (inside[1] if len(inside) > 1 else 3)
    return root + (inside[0] if inside else -2)


def _bars(chords, bars: int, riff: Tuple[str, str], closing: bool):
    """(battuta, attacco, durata, segno, fondamentale) di ogni attacco; con 'closing' l'ultima battuta e' un accordo tenuto. Un
    accordo che cambia dentro la battuta si sente subito: l'attacco a cavallo si ferma li'."""
    def root_at(t):
        current = chords[0]
        for span in chords:
            if span.start_beat <= t + 1e-6:
                current = span
        return current
    for bar in range(bars):
        last = bar == bars - 1
        text = "X" + "-" * 15 if last and closing else riff[1] if bar % 4 == 3 else riff[0]
        for slot, dur, sign in _attacks(text):
            span = root_at(4 * bar + slot / 4)
            change = next((s.start_beat for s in chords if 4 * bar + slot / 4 + 1e-6 < s.start_beat < 4 * bar + (slot + dur) / 4 - 1e-6), None)
            if change is None:
                yield bar, slot, dur, sign, span
            else:
                cut = int(round((change - 4 * bar) * 4))
                yield bar, slot, cut - slot, sign, span
                yield bar, cut, slot + dur - cut, sign, root_at(change)


def _roots(chords, bars: int, riff, scale, closing: bool, floor: int, tonic: Optional[int], line):
    """(battuta, attacco, durata, segno, fondamentale) con le note del riff: gli accenti seguono 'line', le stoppate la tonica."""
    bar_now, accent = -1, 0
    for bar, slot, dur, sign, span in _bars(chords, bars, riff, closing):
        if bar != bar_now:
            bar_now, accent = bar, 0
        root = _moved(_low(span.root_pc, floor), scale, sign)
        if line is not None and tonic is not None and not (closing and bar == bars - 1):
            home = _low(tonic, floor)
            if sign == "x":
                root = home                                           # il pedale
            elif sign == "X" and span.root_pc % 12 == tonic % 12:
                root = home + line[bar % 2][accent % len(line[0])]
        accent += sign != "x"
        yield bar, slot, dur, sign, root + 12 if root < floor else root


def _write(cells: Dict[int, Tuple[int, str, int]], bars: int) -> str:
    """Il testo a sedicesimi di {sedicesimo: (durata, nota o accordo, velocity)}; i buchi sono pause."""
    tokens, velocity, t, total = ["16:"], None, 0, 16 * bars
    while t < total:
        if t in cells:
            dur, body, vel = cells[t]
            if vel != velocity:
                tokens.append(f"{vel}@")
                velocity = vel
            tokens.append((str(dur) if dur > 1 else "") + body)
            t += dur
        else:
            end = t + 1
            while end < total and end not in cells:
                end += 1
            tokens.append((str(end - t) if end - t > 1 else "") + "r")
            t = end
    return " ".join(tokens)


def guitar(chords, bars: int, riff, scale: List[int], closing: bool = False, soft: bool = False, tonic: Optional[int] = None, line=None) -> str:
    """La chitarra ritmica: fondamentale e quinta dal mi basso in su, con l'ottava negli accordi tenuti. 'line': le note del riff."""
    cells = {}
    for bar, slot, dur, sign, root in _roots(chords, bars, riff, scale, closing, 40, tonic, line):
        notes = [root] if sign == "x" else [root, root + 7] + ([root + 12] if dur >= 4 else [])
        velocity = (80 if sign == "x" else 104) - (12 if soft else 0)
        names = [_token(n) for n in notes]
        cells[16 * bar + slot] = (dur, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", velocity)
    return _write(cells, bars)


def bass(chords, bars: int, riff, scale: List[int], closing: bool = False, soft: bool = False, tonic: Optional[int] = None, line=None) -> str:
    """Il basso: lo stesso riff, sulla sola fondamentale, un'ottava sotto la chitarra."""
    cells = {}
    for bar, slot, dur, sign, root in _roots(chords, bars, riff, scale, closing, 28, tonic, line):
        velocity = (90 if sign == "x" else 104) - (10 if soft else 0)
        cells[16 * bar + slot] = (dur, _token(root), velocity)
    return _write(cells, bars)


def fit_theme(theme: str, riff: str, scale) -> str:
    """Il tema della strofa (una griglia sola) che va d'accordo col riff: gli accordi accentati hanno le loro note, e il tema, scritto
    sul giro, cantava un semitono accanto. La nota che urta da subito va sulla piu' vicina che non urta; quella tenuta finisce dove
    l'accordo arriva. Le note stoppate (il pedale) non contano: la seconda bemolle contro la corda bassa e' il colore del genere."""
    from .bigband import _events
    from .rhythm_generate import pitch_to_midi
    grid = re.match(r"\s*(8|16):", theme)
    if not grid or "|" in theme or "%" in theme:
        return theme
    unit = 4.0 / int(grid.group(1))
    hits = [(float(e.start), float(e.duration), [pitch_to_midi(n["letter"], n["octave"]) for n in e.items])
            for e in _events(riff) or [] if e.kind == "block" and all(n["kind"] == "note" for n in e.items)]
    home = {pc % 12 for pc in scale}
    tokens, out, at, last = theme.split(), [], 0.0, None

    def rub(pitch: int, start: float, end: float) -> Optional[float]:
        """Da che beat la nota urta un accordo; None se non urta."""
        for t, d, notes in hits:
            if min(end, t + d) - max(start, t) > 0.2 and any((pitch - n) % 12 in (1, 11) for n in notes):
                return max(start, t)
        return None

    for k, token in enumerate(tokens):
        size = _units(token)
        if size is None:
            return theme
        plain = re.fullmatch(r"(\d*)([a-g][#b]?)\*(\d)", token)
        if plain and size * unit >= 0.5 - 1e-6:              # le volate a sedicesimi passano: conta il loro disegno
            pitch, end = pitch_to_midi(plain.group(2), int(plain.group(3))), at + size * unit
            where = rub(pitch, at, end)
            if where is not None and where - at >= 0.5 - 1e-6 and size * unit >= 1.0 - 1e-6:
                keep = int((where - at) / unit + 1e-6)
                token = f"{keep if keep > 1 else ''}{_token(pitch)} {size - keep if size - keep > 1 else ''}r"
            elif where is not None:
                after = next((pitch_to_midi(m.group(2), int(m.group(3))) for m in (re.fullmatch(r"(\d*)([a-g][#b]?)\*(\d)", x)
                                                                                 for x in tokens[k + 1:k + 3]) if m), None)
                free = [p for p in range(pitch - 4, pitch + 5) if rub(p, at, end) is None and (p % 12 in home or any(
                    (p - n) % 12 == 0 for t, d, notes in hits if t < end and t + d > at for n in notes))]
                if free:
                    pitch = min(free, key=lambda p: (abs(p - pitch) + (p in (last, after)), p))
                    token = plain.group(1) + _token(pitch)
            last = pitch
        rest = re.fullmatch(r"(\d*)r", token)
        if rest and out and (before := re.fullmatch(r"(.* )?(\d*)r", out[-1])):         # la pausa della nota accorciata e quella dopo: una sola
            token = f"{before.group(1) or ''}{int(before.group(2) or 1) + int(rest.group(1) or 1)}r"
            out.pop()
        out.append(token)
        at += size * unit
    return " ".join(out)


def _units(token: str) -> Optional[int]:
    """Quante unita' della griglia dura un token del tema; None se non si sa."""
    if re.fullmatch(r"\d+@|\d+:", token) or re.search(r"'[gG]$", token) or "=" in token:
        return 0
    if token[0] in "[({" or re.match(r"\d+[\[({]", token):
        return None
    points = token.split(">")
    return max(1, sum(int(re.match(r"\d*", p).group() or (i == len(points) - 1)) for i, p in enumerate(points)))


def drums(bars: int, riff, groove: str, seed: int, closing: bool = False, soft: bool = False, fill_last: bool = True) -> str:
    """La batteria. 'groove': "riff" (la cassa sugli attacchi della chitarra), "doppia" (sedicesimi di cassa), "thrash" (cassa e
    rullante alternati a crome), "aperta" (i quarti sul piatto aperto), "crome" (cassa a crome), "meta" e "meta riff" (il rullante
    sul terzo tempo)."""
    rng, cells = random.Random(seed), {}
    hand = {"riff": "hihat", "doppia": "ride", "thrash": "hihat", "aperta": "crash", "crome": "ride", "meta": "hihat_open",
            "meta riff": "ride"}[groove]
    for bar in range(bars):
        last = bar == bars - 1
        if last and closing:
            cells[16 * bar] = (16, "[crash kick]", 116)
            continue
        fill = rng.choice(_FILLS) if (last and fill_last) or bar % 8 == 7 else {}
        first_fill = min(fill, default=16)
        hits = {slot for slot, _d, _s in _attacks(riff[1] if bar % 4 == 3 else riff[0])}
        for i in range(16):
            names, velocity = [], 0
            if i >= first_fill:
                names = fill.get(i, "").split()
                velocity = 108
            else:
                kick = {"doppia": True, "thrash": i % 4 == 0, "aperta": i in (0, 6, 8, 14), "crome": i % 2 == 0, "meta": i in (0, 3, 10)}.get(
                    groove, i in hits)
                snare = i % 4 == 2 if groove == "thrash" else i == 8 if groove.startswith("meta") else i in (4, 12)
                if kick and not (snare and groove in ("riff", "meta riff")):
                    names.append("kick")
                    velocity = 92 if groove == "doppia" and i % 4 else 102
                if snare:
                    names.append("snare")
                    velocity = 114
                if i % (2 if groove in ("riff", "thrash") else 4) == 0:
                    names.append("crash" if i == 0 and bar % 8 == 0 and hand != "crash" else hand)
                    velocity = max(velocity, 88)
            if names:
                velocity += rng.randint(-3, 3) - (14 if soft else 0)
                cells[16 * bar + i] = (1, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", velocity)
    return _write(cells, bars)


def rhythm_section(c: dict, chords, bars: int, role: str, scale: List[int], key: Tuple[int, str], closing: bool, fill_last: bool,
                   turn: int = 0, last_chorus: bool = False) -> Dict[str, Optional[str]]:
    """{parte: testo} di chitarra ritmica, basso e batteria della sezione: solo le parti di cui non e' stato scelto lo stile."""
    section = plan(c["seeds"]["comp"], c["seeds"]["drums"])[part_of(role)]
    riff, soft, groove = section["riff"], role == "intro", section["groove"]
    if turn and role in ("verse", "chorus"):               # le riprese: la coda di un altro riff, la batteria che spinge di piu'
        tails = sorted({r[1] for r in (VERSE_RIFFS if role == "verse" else CHORUS_RIFFS).values()} - {riff[1]})
        riff = (riff[0], tails[(c["seeds"]["comp"] + turn) % len(tails)])
        choices = [g for g in GROOVES[role] if g != groove] or [groove]
        groove = "doppia" if last_chorus else choices[(c["seeds"]["drums"] + turn) % len(choices)] if role == "chorus" or turn % 2 else groove
    free = lambda part: not (c["parts"].get(part) or {}).get("style")
    # nel ritornello il riff segue il giro; altrove, in minore, ha le sue note sopra la corda bassa
    tonic, line = (key[0], line_of(c, role)) if key[1] == "minor" and part_of(role) != "chorus" else (None, None)
    if line and turn % 2 and role == "verse":
        line = line[::-1]                                  # la seconda strofa comincia dall'altra meta' del riff
    out = {}
    if free("comp"):
        out["comp"] = guitar(chords, bars, riff, scale, closing, soft, tonic, line)
    if free("bass"):
        out["bass"] = bass(chords, bars, riff, scale, closing, soft, tonic, line)
    if free("drums"):
        out["drums"] = drums(bars, riff, groove, c["seeds"]["drums"], closing, soft, fill_last)
    return out
