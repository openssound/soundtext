"""
Una traccia intera da «Genera riff/melodia» (e «Genera accompagnamento»): una parte per ogni sezione del brano (i box
della traccia degli accordi, riconosciute come in «Arrangia il brano»), con lo stesso nome e nella stessa posizione.
Il ritornello suona pieno e, se c'e' anche una strofa, piu' in alto; l'intro leggera; una sezione che torna con gli
stessi accordi torna uguale.
"""

import re
import zlib
from typing import Callable, List, NamedTuple

from .arrange import PAUSES, all_sections
from .rhythm_generate import extract_chords_from_track

CHORUS_LIFT = 3            # semitoni del centro delle frasi: il ritornello sopra la strofa
BUILD_LIFT = 2             # pre-ritornello e ponte


class Part(NamedTuple):
    name: str
    start_beat: float
    length_beats: float
    text: str              # "" = una pausa (preambolo, stacco, sezione senza accordi)


def sections_of(project, source_name: str) -> list:
    """Le sezioni che hanno degli accordi e suonano; [] se ce n'e' meno di due (si genera un pezzo solo, come prima)."""
    track = project.find_track(source_name)
    if track is None or track.is_audio or not track.clips:
        return []
    out = [s for s in all_sections(project, track)
           if s.intensity not in PAUSES and extract_chords_from_track(s.text, project.patterns)]
    return out if len(out) >= 2 else []


def _name_key(name: str) -> str:
    name = re.sub(r"\s*\((?:copia|\d+)\)\s*$", "", name.strip().lower())
    return re.sub(r"\s*\d+$", "", name)


def _rest(beats: float) -> str:
    steps = int(round(beats * 4))
    return f"16: {steps}r" if steps > 0 else ""


def build(project, sections: list, make: Callable, seed: int, recognizable: bool = True) -> List[Part]:
    """Le parti in ordine, pause comprese (cosi' accodate tengono i tempi). make(accordi, sezione, ruolo, lift, seme)
    scrive il testo di una sezione."""
    verses = any(s.intensity == "light" for s in sections)
    done, parts, beat = {}, [], 0.0
    for index, section in enumerate(sections):
        if section.start_beat > beat + 1e-6:
            parts.append(Part("", beat, section.start_beat - beat, ""))
        level = section.intensity
        role = "chorus" if level == "full" else "verse" if level == "light" else ""
        lift = (CHORUS_LIFT if level == "full" else BUILD_LIFT if level == "build" else 0) if verses else 0
        chords = extract_chords_from_track(section.text, project.patterns)
        key = (_name_key(section.name), tuple(chords), round(section.length_beats, 6))
        if recognizable and key in done:
            text = done[key]
        else:
            # stesso nome, stesso seme: anche con accordi un po' diversi (l'ultima A) il motivo resta riconoscibile
            own = zlib.crc32(key[0].encode("utf-8")) if recognizable else index + 1
            text = done[key] = make(chords, section, role, lift, (seed + own) % (2 ** 31))
        parts.append(Part(section.name, section.start_beat, section.length_beats, text))
        beat = section.start_beat + section.length_beats
    return parts


def preview_text(parts: List[Part]) -> str:
    """Una riga per parte (le pause sono righe di «r»): si ascolta e si corregge come un testo solo."""
    return "\n".join(" ".join(p.text.split()) if p.text else _rest(p.length_beats) for p in parts)


def split_preview(text: str, parts: List[Part]):
    """[(nome, inizio, testo)] delle sezioni dall'anteprima, anche corretta a mano; None se le righe non
    corrispondono piu' alle parti."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if len(lines) != len(parts):
        return None
    return [(p.name, p.start_beat, line) for p, line in zip(parts, lines) if p.text]
