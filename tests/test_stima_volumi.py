"""I volumi di partenza dei brani generati (core.stima_volumi): stimati dalle note, senza suonare niente."""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import re
import shutil

import pytest

from core import auto_balance as ab, quicksong as q, stima_volumi as sv
from core.forza_strumenti import DRUM_STRENGTH, LENGTHS, PITCHES, STRENGTH
from core.instruments import DEFAULT_INSTRUMENTS, sound_bank
from core.project_io import parse_project_text
from core.sfz_coverage import track_notes


def _song(genre, melody=None, **more):
    parts = {"parts": {"melody": {"instrument": melody}}} if melody else {}
    return q.quick_song({"genre": genre, "seed": 11, "duration": 30, **parts, **more})


def test_every_instrument_of_the_library_is_in_the_table():
    for name, profile in DEFAULT_INSTRUMENTS.items():
        if not profile.is_percussion:
            assert len(STRENGTH[(sound_bank(profile), profile.gm_program)]) == len(PITCHES) * len(LENGTHS), name
    assert {0, 8, 16, 24, 32, 40, 48} <= set(DRUM_STRENGTH) and all(36 in kit and 38 in kit for kit in DRUM_STRENGTH.values())


def test_the_volumes_are_written_and_the_notes_do_not_change():
    song = _song("jazz", "Trumpet")
    text = sv.with_starting_volumes(song["text"])
    assert "Mixer " in text and text == sv.with_starting_volumes(song["text"])
    before, after = parse_project_text(song["text"], "x"), parse_project_text(text, "x")
    assert [t.text for t in before.tracks] == [t.text for t in after.tracks]
    assert after.find_track("Trumpet").volume < 97
    assert re.search(r"^// quick: ", text, re.M) and ab.track_roles(after, text) == ab.track_roles(before, song["text"])


def test_a_louder_instrument_starts_lower():
    level = {name: sv.estimate_levels(p := parse_project_text(f"ST: 2.6\n\nTraccia T [{name}]:\n4: c*5 d*5 e*5 f*5 |\n", "x"), ["T"])["T"]
             for name in ("Trumpet", "Flute", "Acoustic_Guitar_Nylon", "Mandolin")}
    assert level["Trumpet"] > level["Mandolin"] and all(-60 < v < -5 for v in level.values()) and p


@pytest.mark.parametrize("genre", sorted(q.GENRES))
def test_every_genre_gets_its_volumes(genre):
    song = _song(genre)
    text = sv.with_starting_volumes(song["text"])
    project = parse_project_text(text, "x")
    roles = ab.track_roles(project, text)
    levels = sv.estimate_levels(parse_project_text(song["text"], "x"), list(roles))
    plain = parse_project_text(song["text"], "x")
    for name in roles:                                  # una traccia che in questo brano non suona mai non ha un livello
        assert levels[name] is not None or not plain.find_track(name).text.strip() or not track_notes(plain, plain.find_track(name)), name
    assert all(50 <= project.find_track(name).volume <= 170 for name in roles), {n: project.find_track(n).volume for n in roles}


@pytest.mark.parametrize("genre,melody", [("jazz", "Trumpet"), ("bossa", "Flute")])
def test_the_estimate_is_close_to_the_real_sound(genre, melody, monkeypatch):
    """Una melodia di tromba o di flauto non copre il brano gia' al primo ascolto."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "soundfonts", "MuseScore_General.sf3")
    if not os.path.exists(path) or not shutil.which("fluidsynth"):
        pytest.skip("la tabella e' misurata su MuseScore General")
    monkeypatch.setattr("core.playback._find_soundfont", lambda: path)
    text = sv.with_starting_volumes(_song(genre, melody, duration=15)["text"])
    project = parse_project_text(text, "x")
    roles = ab.track_roles(project, text)
    real = {n: v - ab.ROLE_OFFSETS[roles[n]] for n, v in ab.measure_levels(project, list(roles)).items() if v is not None}
    mean = sum(real.values()) / len(real)
    assert all(abs(v - mean) < 3.5 for v in real.values()), {n: round(v - mean, 1) for n, v in real.items()}
