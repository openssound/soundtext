"""
Conversione delle tracce a testo libero in box (vista Struttura brano): lo
stesso taglio usato dopo un import (vedi core.arrangement.
split_text_into_box_segments: un box nuovo dove una pausa supera
GAP_SPLIT_THRESHOLD_BEATS, allineato all'inizio della battuta).

convert_project_to_boxes controlla anche, traccia per traccia, che il brano
suoni ESATTAMENTE come prima (stessi messaggi MIDI agli stessi tick): una
traccia che cambierebbe anche di poco resta com'era.
"""

import logging
import os
import tempfile
from dataclasses import replace
from typing import List, Tuple

import mido

from .arrangement import flatten_clips_to_text, split_text_into_box_segments
from .model import Clip, Project, Track


def split_track_into_boxes(project: Project, track: Track) -> None:
    """Racchiude il testo di 'track' in uno o piu' box (track.clips) e
    rigenera track.text dai box. Una traccia vuota resta senza box."""
    if not track.text.strip():
        return
    meter = project.meter()
    octave = track.instrument.default_octave
    segments = split_text_into_box_segments(track.text, project.patterns, octave, meter=meter)
    if len(segments) <= 1:
        # Il segmento non ha le pause iniziali: il box comincia dove
        # comincia lui, non a 0 (altrimenti una parte che entra a meta'
        # brano suonerebbe dall'inizio).
        track.clips = [Clip(name=track.name, text=(segments[0][1] if segments else track.text),
                            start_beat=(segments[0][0] if segments else 0.0))]
    else:
        track.clips = [Clip(name=f"{track.name} {i + 1}", text=seg_text, start_beat=start_beat)
                       for i, (start_beat, seg_text) in enumerate(segments)]
    track.text = flatten_clips_to_text(track.clips, project.patterns, octave, meter=meter)


def _midi_signature(project: Project, track: Track):
    """I messaggi MIDI (tick assoluto, messaggio) della sola traccia, senza
    ordine fra quelli allo stesso tick: cio' che si sente."""
    from .midi_export import export_project_to_midi
    fd, path = tempfile.mkstemp(suffix=".mid", prefix="soundtext_boxes_")
    os.close(fd)
    try:
        export_project_to_midi(project, path, only_audible=False, tracks=[track])
        events = []
        for i, mtrack in enumerate(mido.MidiFile(path).tracks):
            tick = 0
            for msg in mtrack:
                tick += msg.time
                if msg.type != "end_of_track":
                    events.append((i, tick, str(msg.copy(time=0))))
        return sorted(events)
    finally:
        os.remove(path)


def split_imported_tracks(project: Project) -> None:
    """Mette in box le tracce di una partitura appena importata, che hanno
    ritornelli, salti e levare: divise dove tacciono a lungo se si leggono
    le stesse note, se no in un box solo, se no a testo libero. Confronta le
    note e non il MIDI (come convert_project_to_boxes): un'importazione non
    scrive automazioni, e su un brano lungo e' molto piu' svelto."""
    for track in convertible_tracks(project):
        text = track.text
        before = _heard(project, track)
        for convert in (split_track_into_boxes, _single_box):
            try:
                convert(project, track)
                if _heard(project, track) == before:
                    break
            except Exception:
                logging.getLogger(__name__).info("Divisione in box non riuscita per %s", track.name, exc_info=True)
            track.text, track.clips = text, []


def _heard(project: Project, track: Track):
    """Gli eventi letti da una traccia, senza le pause (che dividendo in box si scrivono in un altro modo)."""
    return sorted(repr(replace(e, start=round(e.start, 6), duration=round(e.duration, 6)))
                  for e in track.parsed_events(project.patterns) if e.kind != "rest")


def convertible_tracks(project: Project) -> List[Track]:
    """Le tracce di notazione con del testo ma ancora senza box."""
    return [t for t in project.tracks if not t.is_audio and not t.clips and t.text.strip()]


def convert_project_to_boxes(project: Project) -> Tuple[List[str], List[str]]:
    """Converte in box ogni traccia di convertible_tracks. Ritorna (tracce
    convertite, tracce lasciate com'erano perche' avrebbero suonato
    diverse o la conversione non e' riuscita)."""
    converted, kept = [], []
    for track in convertible_tracks(project):
        text = track.text
        try:
            before = _midi_signature(project, track)
        except Exception:
            kept.append(track.name)
            continue
        # Prima divisa dove ci sono pause lunghe; se cosi' cambierebbe (es. un
        # vol=/ccN= o una rampa nella pausa fra due box), un box solo con
        # tutto il testo.
        for convert in (split_track_into_boxes, _single_box):
            try:
                convert(project, track)
                if _midi_signature(project, track) == before:
                    converted.append(track.name)
                    break
            except Exception:
                # si prova la conversione successiva; il motivo resta nel log
                logging.getLogger(__name__).info("Conversione in box non riuscita per %s (%s)", track.name,
                                                 getattr(convert, "__name__", convert), exc_info=True)
            track.text, track.clips = text, []
        else:
            kept.append(track.name)
    return converted, kept


def _single_box(project: Project, track: Track) -> None:
    """Tutto il testo della traccia in un box solo, dall'inizio del brano."""
    track.clips = [Clip(name=track.name, text=track.text.strip(), start_beat=0.0)]
    track.text = flatten_clips_to_text(track.clips, project.patterns, track.instrument.default_octave,
                                       meter=project.meter())
