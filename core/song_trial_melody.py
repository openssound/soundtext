"""
«Prova sul brano», la melodia: quella del materiale al posto di quella del brano, nelle sezioni scelte (core.song_trial).

Va nella tonalita' del brano (o nella sua relativa) e nell'estensione dello strumento, tutta con lo stesso spostamento. Il ritmo non
cambia mai e la linea sale e scende dove saliva e scendeva. Cambiano solo le note che pesano e urtano l'accordo:
- fedele (FAITHFUL): le note lunghe a un semitono da una nota dell'accordo;
- adattata (ADAPTED): anche quelle sui tempi forti e quelle fuori dalla scala; le piu' lunghe e quelle che chiudono una frase vanno
  su una nota dell'accordo.
Una melodia piu' corta della sezione si ripete; una piu' lunga si ferma alla fine di una frase.
"""

import copy
from dataclasses import replace
from typing import Dict, List, Sequence

from .instruments import InstrumentProfile
from .model import Project
from .song_trial import (
    ADAPTED, BAR, EPS, Chord, Material, Note, Section, Structure, Trial, _into_key, _melody_level, _overlap,
    add_track, chorus_or_first, replace_sections, scale_pcs,
)

LONG = 1.0                        # una nota lunga (in quarti)
VERY_LONG = 2.0
PHRASE_REST = 0.5                 # una pausa cosi' chiude una frase
PHRASE_NOTE = 1.5                 # e anche una nota cosi', se e' piu' lunga di quella dopo
REACH = 5                         # di quanti semitoni si sposta al massimo una nota
MOVED, WRONG, TURNED, CLASHING = 3.0, 100.0, 40.0, 45.0        # i costi: spostarla, lasciarla stonata, girare la linea, urtare una parte


def phrase_ends(notes: Sequence[Note]) -> List[int]:
    """Gli indici delle note che chiudono una frase."""
    out = []
    for i, n in enumerate(notes):
        if i + 1 == len(notes):
            out.append(i)
            continue
        after = notes[i + 1]
        if after.start - n.end >= PHRASE_REST - EPS or (n.duration >= PHRASE_NOTE - EPS and n.duration > after.duration + EPS):
            out.append(i)
    return out


def fill_section(material: Material, section: Section) -> List[Note]:
    """La melodia ripetuta fino in fondo alla sezione; l'ultima volta, se non ci sta tutta, si ferma alla fine di una frase."""
    length, out = material.bars * BAR, []
    start, ends = section.start, phrase_ends(material.notes)
    while start < section.end - EPS:
        room = section.end - start
        if length <= room + EPS:
            taken = list(material.notes)
        else:
            last = max((i for i in ends if material.notes[i].end <= room + EPS), default=None)
            taken = [n for n in material.notes if n.start < room - EPS]
            if last is not None and material.notes[last].end >= room / 2 - EPS:
                taken = material.notes[:last + 1]
            elif taken:                                    # nessuna frase finisce in tempo: l'ultima nota si tiene
                taken[-1] = replace(taken[-1], duration=room - taken[-1].start)
        out += [replace(n, start=n.start + start, duration=min(n.duration, room - n.start)) for n in taken]
        start += length
    return out


def _octave(material: Material, move: int, structure: Structure, low: int, high: int) -> int:
    """Lo spostamento, a ottave, che tiene la linea nell'estensione e la porta all'altezza della melodia del brano."""
    own = [n.pitch + move for n in material.notes]
    heard = structure.melody or structure.filler
    weight = sum(n.duration for n in heard)
    target = sum(n.pitch * n.duration for n in heard) / weight if weight else sum(own) / len(own) - move

    def cost(shift):
        return sum(p + shift < low or p + shift > high for p in own), abs(sum(own) / len(own) + shift - target), abs(shift)
    return move + min(range(-48, 49, 12), key=cost)


def _fold(pitch: int, low: int, high: int) -> int:
    while pitch < low:
        pitch += 12
    while pitch > high and pitch - 12 >= low:
        pitch -= 12
    return pitch


def _wrong(pitch: int, n: Note, chord: Chord, scale: set, adaptation: str, closes: bool) -> bool:
    """Questa altezza, in questo punto, urta l'accordo."""
    pcs = set(chord.pcs)
    if pitch % 12 in pcs:
        return False
    close = (pitch - 1) % 12 in pcs or (pitch + 1) % 12 in pcs
    if adaptation != ADAPTED:
        return n.duration >= LONG - EPS and close
    if n.duration >= VERY_LONG - EPS or closes:
        return True
    strong = abs(n.start / 2 - round(n.start / 2)) < EPS
    return (n.duration >= LONG - EPS or strong) and (close or pitch % 12 not in scale)


def fit_line(notes: List[Note], structure: Structure, chords: Sequence[Chord], others: Sequence[Note], bass: Sequence[Note],
             scale: set, adaptation: str, low: int, high: int, ends: Sequence[float]) -> List[Note]:
    """La linea con le altezze al posto giusto: il percorso che sposta meno note, di meno, senza girare la direzione."""
    if not notes:
        return []
    tables: List[Dict[int, float]] = []
    for n in notes:
        pcs = [c for c in chords if c.start < n.end - EPS and c.end > n.start + EPS]
        chord = max(pcs, key=lambda c: min(c.end, n.end) - max(c.start, n.start)) if pcs else structure.chord_at(n.start, chords)
        closes = round(n.start, 4) in ends
        # le note che pesano non cadono a un semitono da quello che suona un'altra parte (ne' a un tritono dal basso)
        weighs = n.duration >= LONG - EPS or abs(n.start - round(n.start)) < EPS
        sounding, low_notes = ([m.pitch for m in part if weighs and m.start <= n.start + EPS < m.end - EPS] for part in (others, bass))
        table = {}
        for p in range(max(low, n.pitch - REACH), min(high, n.pitch + REACH) + 1):
            moved = p - n.pitch
            if moved and p % 12 not in scale and p % 12 not in chord.pcs:
                continue
            table[p] = (abs(moved) + MOVED * (moved != 0) + 0.01 * (moved > 0) + WRONG * _wrong(p, n, chord, scale, adaptation, closes)
                        + CLASHING * (any(abs(p - q) == 1 for q in sounding) or any((p - q) % 12 == 6 for q in low_notes)))
        tables.append(table or {n.pitch: 0.0})
    costs, links = [tables[0]], []
    for (before, n), table in zip(zip(notes, notes[1:]), tables[1:]):
        way = (n.pitch > before.pitch) - (n.pitch < before.pitch)
        row, link = {}, {}
        for p, own in table.items():
            link[p] = min(costs[-1], key=lambda q: (costs[-1][q] + TURNED * ((p > q) - (p < q) != way), q))
            row[p] = own + costs[-1][link[p]] + TURNED * ((p > link[p]) - (p < link[p]) != way)
        costs.append(row)
        links.append(link)
    pitch = min(costs[-1], key=lambda p: (costs[-1][p], p))
    line = [pitch]
    for link in reversed(links):
        pitch = link[pitch]
        line.append(pitch)
    return [replace(n, pitch=p) for n, p in zip(notes, reversed(line))]


def melody_trial(project: Project, material: Material, structure: Structure, chosen: List[int], adaptation: str,
                 instrument: InstrumentProfile, chords: List[Chord]) -> Trial:
    """La melodia nelle sezioni scelte, su una traccia nuova; li' tace chi suonava quella di prima. 'project' non cambia."""
    new = copy.deepcopy(project)
    trial = Trial(new, chosen, {i: [] for i in chosen})
    low, high = instrument.range_low, max(instrument.range_high, instrument.range_low + 12)
    move = _octave(material, _into_key(material, structure.key), structure, low, high)
    scale = scale_pcs(structure.key)
    plain = {}
    for i in chosen:
        section = structure.sections[i]
        quiet = [name for name, role in structure.roles.items() if (role == "melody" or structure.fillers.get(i) == name)
                 and any(section.start - EPS <= n.start < section.end - EPS for n in structure.notes[name])]
        trial.silenced[i] = quiet
        others = [n for name, own in structure.notes.items() if name not in quiet and structure.roles.get(name) in ("comp", "bass")
                  for n in own if _overlap(n, section.start, section.end) > 0]
        bass = [n for name, own in structure.notes.items() if structure.roles.get(name) == "bass"
                for n in own if _overlap(n, section.start, section.end) > 0]
        source = fill_section(material, section)
        ends = {round(source[k].start, 4) for k in phrase_ends(source)}
        line = [replace(n, pitch=_fold(n.pitch + move, low, high)) for n in source]

        def fit(under):
            return fit_line(line, structure, under, others, bass, scale, adaptation, low, high, ends)
        trial.notes[i] = fit(chords)
        # il volume si decide sugli accordi del brano: correggerne uno non lo cambia
        plain[i] = trial.notes[i] if chords is structure.chords else fit(structure.chords)
    for track in new.tracks:
        replace_sections(new, track, [(structure.sections[i], []) for i in chosen if track.name in trial.silenced[i]])
    reference = _melody_level(project, structure, chorus_or_first(structure, chosen))
    add_track(new, structure, _track_name(), instrument, trial.notes, plain, chosen, reference, 0.0)
    return trial


def _track_name() -> str:
    from .i18n import tr
    return tr("Melodia")


