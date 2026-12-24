"""Le terzine nelle melodie dei brani rapidi (i generi di quicksong._TRIPLET_GENRES).

I generatori scrivono a ottavi o a semicrome. Qui, sul testo gia' pronto (con le barre e i pattern), alcuni movimenti
diventano terzine di ottavi:

  - dove si suona swing, due semicrome e un ottavo su un movimento (il giro del bebop) sono le stesse tre note, scritte come si
    suonano; nella polka e nella marcia le semicrome sono semicrome, e restano ('turns');
  - una coppia di ottavi prende in mezzo una nota di passaggio: della scala se fra le due c'e' posto, se no il vicino di
    sopra («re mi do»); nel blues fra due note a un tono anche il semitono, che e' la nota blu;
  - nei lenti e nel valzer, che vanno a quarti ('quarters'), una nota da un quarto cammina per gradi verso la nota dopo («do re mi | fa»)
    o, se la nota dopo e' vicina, gira sul grado di sopra («mi fa mi | re»).

Lo swing sposterebbe anche le note della terzina (0 - 0,42 - 0,75 invece di 0 - 0,33 - 0,67): sulla terzina si sospende.
Al massimo una coppia per battuta, e la scelta dipende solo dalla battuta, contata in gradi dalla tonica, e dal seme del brano: una
battuta che torna uguale, anche in un'altra tonalita', resta uguale, scritta per esteso o in un pattern.
"""

import random
import re
from typing import List, Optional, Sequence

from .rhythm_generate import _note_token, pitch_to_midi

_NOTE = re.compile(r"(\d*)([a-g][#b]?)\*(\d)")
_REST = re.compile(r"(\d*)r")
_GRID = re.compile(r"(8|16):")
_VELOCITY = re.compile(r"\d+@")
WIDEST = 7                    # semitoni fra le due note della coppia: oltre, il salto resta un salto
FASTEST = 210                 # BPM: piu' su la nota aggiunta non si sente, restano le terzine del bebop
CHANCE = {"solo": 0.5, "theme": 0.25}      # quanto spesso una coppia prende la nota in mezzo
BLUER = 0.2                  # il blues ne ha di piu'


def _midi(token: str) -> int:
    _mult, letter, octave = _NOTE.fullmatch(token).groups()
    return pitch_to_midi(letter, int(octave))


def _name(pitch: int) -> str:
    return _note_token(pitch % 12, pitch // 12 - 1)


def middle(first: int, second: int, scale: Sequence[int], blue: bool) -> Optional[int]:
    """La nota in mezzo a una coppia di ottavi; None se la coppia resta com'e'."""
    gap = abs(second - first)
    if gap > WIDEST:
        return None
    pcs = {pc % 12 for pc in scale}
    low, high = min(first, second), max(first, second)
    inside = [p for p in range(low + 1, high) if p % 12 in pcs]
    if inside:
        return min(inside, key=lambda p: (abs(2 * p - low - high), p))
    if blue and gap == 2:
        return low + 1
    above = next((p for p in range(high + 1, high + 4) if p % 12 in pcs), None)
    return above if gap <= 2 and second <= first else None


def flourish(note: int, after: int, scale: Sequence[int]) -> Optional[List[int]]:
    """Le tre note che riempiono un quarto prima della nota 'after'; None se la nota resta com'e'."""
    gap, pcs = abs(after - note), {pc % 12 for pc in scale}
    if gap > WIDEST or note % 12 not in pcs:
        return None
    way = 1 if after > note else -1
    steps = [p for p in range(note + way, after, way) if p % 12 in pcs]
    if len(steps) == 2:
        return [note, *steps]
    above = next((p for p in range(note + 1, note + 3) if p % 12 in pcs), None)
    return [note, above, note] if above is not None and 0 < gap <= 2 and after < note else None


def _next_note(tokens: List[str], at: int) -> Optional[int]:
    """La nota che comincia subito dopo, anche oltre la barra; None se c'e' una pausa, un pattern o altro."""
    for token in tokens[at:]:
        if token != "|" and not _VELOCITY.fullmatch(token):
            return _midi(token) if _NOTE.fullmatch(token) else None
    return None


def _length(token: str) -> Optional[int]:
    """Quante unita' della griglia dura un token; None per cio' che non si conta (il richiamo di un pattern, un gruppo)."""
    if token.startswith("%") or re.match(r"\d*[(\[{%]", token) or "=" in token:
        return None
    if re.search(r"'[gG]$", token):                          # l'acciaccatura non occupa tempo
        return 0
    points = token.split(">")
    return max(1, sum(int(re.match(r"\d*", p).group() or (i < len(points) - 1 or len(points) == 1)) for i, p in enumerate(points)))


def _beat(tokens: List[str], at: int, unit: int):
    """I token (note, con le loro velocity) che riempiono il movimento che comincia da 'at': (note, durate, velocity davanti a
    ognuna, indice dopo l'ultimo); None se non sono sole note semplici."""
    notes, lengths, loud, filled, i, velocity = [], [], [], 0, at, None
    while filled < unit:
        if i >= len(tokens):
            return None
        if _VELOCITY.fullmatch(tokens[i]):
            velocity = tokens[i]
            i += 1
            continue
        found = _NOTE.fullmatch(tokens[i])
        if not found:
            return None
        length = int(found.group(1) or 1)
        notes.append(_midi(tokens[i]))
        lengths.append(length)
        loud.append(velocity)
        velocity = None
        filled += length
        i += 1
    return (notes, lengths, loud, i) if filled == unit else None


def with_triplets(text: str, scale: Sequence[int], seed, kind: str = "theme", swing: str = "", blue: bool = False, bpm: float = 120,
                  low: int = 0, high: int = 127, beats: int = 4, often: float = 1.0, turns: bool = True,
                  quarters: bool = False, tonic: int = 0) -> str:
    """Il testo della melodia (una griglia «8:» o «16:», barre, richiami di pattern) con le terzine; 'swing': la parola in vigore
    (swing=63), che si sospende e si rimette; 'beats': i movimenti della battuta; 'often': quante terzine vuole il genere. Quello che non si riconosce resta com'e'."""
    lines, grid, unit = [], "", 0
    known, pos = True, 0                                     # la posizione nella battuta, in unita' della griglia
    tied = False                                             # la nota che comincia continua quella di prima, anche oltre la barra
    free = True                                              # la battuta non ha ancora una nota aggiunta
    for line in text.split("\n"):
        tokens = line.split()
        out: List[str] = []
        back = ([swing] if swing else []) + [grid]           # cio' che si riscrive dopo una terzina
        resumed = None                                       # dove finisce in 'out' la terzina appena scritta
        i = 0
        while i < len(tokens):
            token = tokens[i]
            head = _GRID.fullmatch(token)
            if head:
                grid, unit = token, int(head.group(1)) // 4
                back = back[:-1] + [grid]
            elif token == "|":
                known, pos, free = True, 0, True
            if known and unit and pos % unit == 0 and not tied and (_NOTE.fullmatch(token) or _VELOCITY.fullmatch(token)):
                beat = _beat(tokens, i, unit)
                three = None
                if beat:
                    notes, lengths, loud, after = beat
                    if turns and lengths == [1, 1, 2]:
                        three = notes
                    elif len(notes) == 2 and lengths[0] == lengths[1] and free and bpm <= FASTEST:
                        added = middle(notes[0], notes[1], scale, blue)
                        dice = random.Random(f"{seed}/terzina/{(notes[0] - tonic) % 12}/{notes[1] - notes[0]}/{pos // unit}")
                        if added is not None and low <= added <= high and dice.random() < CHANCE[kind] * often + (BLUER if blue else 0.0):
                            three, loud, free = [notes[0], added, notes[1]], [loud[0], None, loud[1]], False
                    elif quarters and len(notes) == 1 and free:
                        goal = _next_note(tokens, after)
                        made = flourish(notes[0], goal, scale) if goal is not None else None
                        dice = random.Random(f"{seed}/fioritura/{(notes[0] - tonic) % 12}/{(goal or 0) - notes[0]}/{pos // unit}")
                        if made and low <= min(made) and max(made) <= high and dice.random() < CHANCE[kind] * often:
                            three, loud, free = made, [loud[0], None, None], False
                if three:
                    if resumed is not None and out[resumed:] in (back, back + ["|"]):       # due terzine di fila: un segno solo
                        out[resumed:resumed + len(back)] = []
                    else:
                        out += (["swing=50"] if swing else []) + ["8T:"]
                    for note, velocity in zip(three, loud):
                        out += ([velocity] if velocity else []) + [_name(note)]
                    resumed = len(out)
                    out += back
                    pos += unit
                    i = after
                    if pos >= beats * unit:
                        pos, free = pos - beats * unit, True
                    continue
            if unit and not head and token != "|" and not _VELOCITY.fullmatch(token):
                size = _length(token)
                known = known and size is not None
                pos += size or 0
                tied = token.endswith("~") or size == 0        # dopo un'acciaccatura, che ruba tempo alla nota, niente terzina
                if pos >= beats * unit:                          # senza barre: la battuta nuova si conta
                    pos, free = pos % (beats * unit), True
            out.append(token)
            i += 1
        lines.append(" ".join(out))
    return "\n".join(lines)
