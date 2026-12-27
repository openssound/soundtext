"""Un file con una riga sbagliata si apre lo stesso e dice quale: una riga Levare: impossibile o un pattern con una parentesi
non chiusa fermavano tutto il brano, due tracce con lo stesso nome e il mixer di una traccia che non c'e' passavano in
silenzio. E la libreria st-language e' la stessa versione dovunque la si installa.

    python3 -m pytest tests/test_broken_files_open.py -v
"""

import importlib.util
import os
import re

from core.midi_export import export_project_to_midi
from core.project_io import parse_project_text, project_to_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = "ST: 2.12\nTempo: 100 BPM\n"


def _lines(project):
    return [line for line, _message in project.file_warnings]


def test_an_impossible_pickup_is_skipped_and_said():
    project = parse_project_text(HEAD + "Levare: 1/0\n\nPiano:\n  4: c d e f |\n")
    assert _lines(project) == [3] and "1/0" in project.file_warnings[0][1]
    assert project.pickup == 0 and project.tracks[0].text == "4: c d e f |"
    assert project.skipped_lines == [(3, "Levare: 1/0")]                 # Salva chiede conferma prima di perderla
    assert parse_project_text(HEAD + "Levare: 1/2\n\nPiano:\n  4: c |\n").pickup == 0.5


def test_a_pattern_with_an_open_bracket_does_not_stop_the_song():
    project = parse_project_text(HEAD + "\nPattern %A:\n  // commento\n  4: (c d\n  e f |\n\nPattern %B:\n  4: g a |\n\nPiano:\n  4: %B c d |\n")
    assert _lines(project) == [4] and "%A" in project.file_warnings[0][1] and "\n" not in project.file_warnings[0][1]
    assert list(project.patterns) == ["B"] and len(project.tracks) == 1
    assert [line for line, _text in project.skipped_lines] == [4, 6, 7]
    assert parse_project_text(project_to_text(project)).file_warnings == []


def test_a_track_or_a_box_that_plays_the_broken_pattern_still_opens():
    """Anche col pattern subito prima della traccia, e in un file senza la riga ST: (i numeri sono quelli del file)."""
    text = 'Tempo: 100 BPM\n\nPattern %A:\n  4: (c d\nPiano:\n  4: %A c d |\n\nBox Piano "x" |0:\n  4: %A c |\n'
    project = parse_project_text(text)
    assert _lines(project) == [3] and project.tracks[0].clips[0].text == "4: %A c |"


def test_two_tracks_with_one_name_and_a_mixer_without_a_track_are_said():
    project = parse_project_text(HEAD + "\nMixer Flute:\n  volume=50\n\nPiano:\n  4: c |\n\nMixer Piano:\n  volume=60\n\nPiano:\n  4: e |\n")
    assert _lines(project) == [4, 13]
    assert "Flute" in project.file_warnings[0][1] and "Piano" in project.file_warnings[1][1]
    assert len(project.tracks) == 2 and project.skipped_lines == []
    clean = parse_project_text(HEAD + "\nMixer Piano:\n  volume=60\n\nPiano:\n  4: c |\n\nPiano 2:\n  4: e |\n")
    assert clean.file_warnings == []


def test_the_phone_says_a_broken_pattern_once():
    spec = importlib.util.spec_from_file_location("engine_rotti", os.path.join(ROOT, "mobile", "engine.py"))
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    out = engine.check_text(HEAD + "\nPattern %A:\n  4: (c d\n\nPiano:\n  1: c |\n", "x")
    assert out["error"] == "" and [w["kind"] for w in out["warnings"]] == ["file"]


def test_a_song_of_before_2_12_with_a_pattern_plays_as_it_did(tmp_path):
    """Il pattern lasciava la sua griglia a chi veniva dopo. Le note sono quelle che dava la libreria 2.13; con la 2.14.0 questi
    brani non si aprivano piu'."""
    import mido
    project = parse_project_text("Tempo: 100 BPM\n\nPattern %A:\n  8: c*5 d\n\nPattern %B:\n  %A e %A\n\nPiano:\n  4: g*4 a %B f |\n")
    export_project_to_midi(project, str(tmp_path / "vecchio.mid"))
    midi = mido.MidiFile(str(tmp_path / "vecchio.mid"))
    notes = []
    for track in midi.tracks:
        tick = 0
        for message in track:
            tick += message.time
            if message.type == "note_on" and message.velocity:
                notes.append((tick / midi.ticks_per_beat, message.note))
    assert notes == [(0, 67), (1, 69), (2, 72), (2.5, 62), (3, 64), (3.5, 72), (4, 62), (4.5, 65)]


def test_the_library_version_is_the_same_everywhere():
    """requirements.txt, i test online, il Flatpak e l'app: la 2.14.0 non apriva i brani di prima della 2.12."""
    found = {}
    for path in ("requirements.txt", "constraints.txt", "packaging/flatpak/python-deps.json", "mobile/scarica_vendor.sh",
                 ".github/workflows/mobile-pages.yml", ".github/workflows/mobile-pacchetti.yml"):
        with open(os.path.join(ROOT, path), encoding="utf-8") as f:
            found[path] = set(re.findall(r"st[-_]language[->=]+(\d+\.\d+\.\d+)", f.read()))
    assert all(len(versions) == 1 for versions in found.values()), found
    assert len(set().union(*found.values())) == 1, found
    assert tuple(map(int, next(iter(found["requirements.txt"])).split("."))) >= (2, 14, 1)
