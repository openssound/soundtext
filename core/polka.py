"""La chiusa della polka da liscio: l'ultima battuta fa «um-pa» e poi «ta-ta», due colpi di tutta la band a tempo, insieme alle
ultime due note della melodia (la quinta o la terza, e la tonica; vedi core.melody_polka._cadence)."""

import re
from fractions import Fraction


def snap_ending(body: str, part: str, bar_beats: int = 4) -> str:
    """Il testo di una parte ("comp", "bass", "drums") con l'ultima battuta riscritta; se non si legge resta com'e'."""
    from .arrange import _Item, _emit, _parse
    from .rhythm_generate import _note_token, pitch_to_midi
    try:
        grid, unit, items = _parse(body)
        total = items[-1].end
        start = total - bar_beats
        if not any(i.start == start for i in items):
            return body                                    # una nota a cavallo dell'ultima battuta: non si taglia
        last = [i for i in items if i.start >= start and not i.rest]
        if part == "drums":
            hits = [("[kick crash]", 100), ("snare", 92), ("[kick snare]", 108), ("[kick snare crash]", 118)]
        elif not last:
            return body
        elif part == "bass":
            home = last[0].body
            letter, octave = re.fullmatch(r"([a-g][#b]?)\*(\d)", home).groups()
            low = pitch_to_midi(letter, int(octave)) - 5
            fifth = _note_token(low % 12, low // 12 - 1) if low >= 28 else _note_token((low + 12) % 12, (low + 12) // 12 - 1)
            hits = [(home, 98), ("r", None), (fifth, 104), (home, 112)]
        else:
            chord = next((i.body for i in reversed(last) if i.body[0] == "[" or i.body[0].isupper()), last[-1].body)
            hits = [(last[0].body, 88), (chord, 84), (chord, 100), (chord, 110)]
        out = []
        for k, (what, velocity) in enumerate(hits):
            t = start + k
            short = t + max(unit, Fraction(1, 2)) if k == 2 and unit < 1 else t + 1
            if part == "drums":
                short = t + unit
            out.append(_Item(t, short, what, velocity))
            if short < t + 1:
                out.append(_Item(short, t + 1, "r", None))
        return _emit(grid, unit, [i for i in items if i.start < start] + out)
    except Exception:
        return body
