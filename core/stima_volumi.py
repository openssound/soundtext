"""
I volumi di partenza di un brano generato, senza suonarlo: quanto si sente ogni traccia si stima dalle sue note e dalla forza di
ogni strumento (core/forza_strumenti.py, misurata su MuseScore General), e core.auto_balance ne ricava i volumi. Cosi' il brano
e' equilibrato dal primo istante, anche sul telefono; il bilanciamento col suono vero (auto_balance.balance_project, o
mobile/app/balance.js) arriva dopo e ritocca.
"""

import bisect
import math
from typing import Dict, List, Optional, Tuple

from .auto_balance import set_volumes_in_text, target_volumes, track_roles
from .forza_strumenti import DRUM_STRENGTH, LENGTHS, PITCHES, STRENGTH, VELOCITY
from .instruments import sound_bank

VELOCITY_SLOPE_DB = 40.0          # dB per decade di velocity (FluidSynth: il quadrato)
ONLY_FROM = 3                     # sotto questi punti di volume non si tocca niente


def _between(x: float, points, values) -> float:
    """Il valore a x fra i punti misurati, in linea retta; fuori dai punti il piu' vicino."""
    if x <= points[0]:
        return values[0]
    if x >= points[-1]:
        return values[-1]
    k = bisect.bisect_right(points, x)
    a, b = points[k - 1], points[k]
    return values[k - 1] + (values[k] - values[k - 1]) * (x - a) / (b - a)


def note_strength(program: Tuple[int, int], pitch: int, seconds: float) -> Optional[Tuple[float, float]]:
    """(energia, secondi in cui si sente) di una nota a velocity VELOCITY. None per uno strumento non misurato."""
    table = STRENGTH.get(program)
    if table is None:
        return None
    n = len(LENGTHS)
    energies, heard = [], []
    for k in range(n):
        cells = [table[p * n + k] for p in range(len(PITCHES))]
        energies.append(10 ** (_between(pitch, PITCHES, [c[0] for c in cells]) / 10))
        heard.append(_between(pitch, PITCHES, [c[1] for c in cells]))
    energy, time = _between(seconds, LENGTHS, energies), _between(seconds, LENGTHS, heard)
    if seconds < LENGTHS[0]:                                     # una nota brevissima: energia in proporzione
        energy *= max(0.25, seconds / LENGTHS[0])
    elif seconds > LENGTHS[-1]:                                  # una nota lunga continua com'era alla fine
        extra, span = seconds - LENGTHS[-1], LENGTHS[-1] - LENGTHS[-2]
        energy += extra * max(0.0, energies[-1] - energies[-2]) / span
        time += extra * max(0.0, min(1.0, (heard[-1] - heard[-2]) / span))
    return energy, time


def _track_level(project, track) -> Optional[float]:
    from st_language.midi import apply_articulation, decorated_velocity, effective_articulation, ornament_spans, resolve_event_notes, sounding_events
    from .chords import pitch_to_midi
    instrument = track.instrument
    beat = 60.0 / max(1.0, float(project.tempo_bpm))
    program = (sound_bank(instrument), instrument.gm_program)
    energy, spans = 0.0, []
    for ev in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
        if ev.kind in ("control", "sustain", "tempo_marker"):
            continue
        if ev.kind == "slide":
            notes, velocity = [pitch_to_midi(ev.letter, ev.octave)], ev.velocity
        else:
            notes, velocity = resolve_event_notes(ev, instrument)
            velocity = decorated_velocity(ev, velocity)
        velocity = max(1, min(127, velocity))
        start, ticks = ev.start * beat, max(1, round(ev.duration * 480))
        stop = apply_articulation(0, ticks, effective_articulation(ev)) if ev.kind != "slide" else ticks
        for note in notes:
            if not 0 <= note <= 127:
                continue
            for a, b, pitch in ornament_spans(ev, note, 0, stop, project.key, notes):
                if instrument.is_percussion:
                    cell = DRUM_STRENGTH.get(instrument.gm_program, DRUM_STRENGTH[0]).get(pitch)
                    found = None if cell is None else (10 ** (cell[0] / 10), cell[1])
                else:
                    found = note_strength(program, pitch, (b - a) / 480 * beat)
                if found is None:
                    if instrument.is_percussion:
                        continue
                    return None
                energy += found[0] * 10 ** (VELOCITY_SLOPE_DB / 10 * math.log10(velocity / VELOCITY))
                begin = start + a / 480 * beat
                spans.append((begin, begin + found[1]))
    if not spans or energy <= 0:
        return None
    heard, end = 0.0, -1.0
    for a, b in sorted(spans):
        heard += max(0.0, b - max(a, end))
        end = max(end, b)
    return 10 * math.log10(energy / max(0.1, heard))


def estimate_levels(project, names: List[str]) -> Dict[str, Optional[float]]:
    """Quanto si sente ogni traccia (dB, come auto_balance.level_db), stimato dalle note. None se non si puo' dire."""
    out: Dict[str, Optional[float]] = {}
    for name in names:
        track = project.find_track(name)
        if track is None or track.is_audio or getattr(track, "synth", "") or track.volume != 100:
            out[name] = None
            continue
        out[name] = _track_level(project, track)
    return out


def with_starting_volumes(text: str) -> str:
    """Il testo di un brano generato coi volumi di partenza stimati (blocchi «Mixer»). Se qualcosa non torna il testo resta com'e'."""
    from .project_io import parse_project_text
    try:
        project = parse_project_text(text, "x")
        roles = track_roles(project, text)
        volumes = target_volumes(project, estimate_levels(project, list(roles)), roles)
        return set_volumes_in_text(text, {n: v for n, v in volumes.items() if abs(v - 100) >= ONLY_FROM})
    except (ValueError, KeyError):
        return text
