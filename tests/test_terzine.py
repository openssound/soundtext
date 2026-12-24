"""Le terzine nelle melodie di blues e jazz (core.terzine)."""

import re

import pytest

from core.notation import parse_track_text
from core.rhythm_generate import pitch_to_midi
from core.terzine import middle, with_triplets

C_MAJOR = (0, 2, 4, 5, 7, 9, 11)


def _events(text):
    return [(round(float(e.start), 3), round(float(e.duration), 3), pitch_to_midi(e.letter, e.octave)) for e in parse_track_text(text, {})
            if e.kind == "note"]


def _always(text, **options):
    """Il testo con ogni coppia possibile arricchita: il primo seme che la sceglie."""
    return next(out for out in (with_triplets(text, C_MAJOR, seed, **options) for seed in range(60)) if "8T:" in out)


def test_the_bebop_turn_becomes_a_triplet_with_the_same_notes():
    text = "16: 90@ c*4 d*4 2c*4 95@ 2a*4 2g*4 8r |"
    out = with_triplets(text, C_MAJOR, 1, swing="swing=62", bpm=300)       # a 300 BPM nessuna nota aggiunta
    assert out == "16: swing=50 8T: 90@ c*4 d*4 c*4 swing=62 16: 95@ 2a*4 2g*4 8r |"
    assert [n for _t, _d, n in _events(out.replace("|", ""))] == [60, 62, 60, 69, 67]


def test_the_triplet_is_even_under_swing():
    from core.notation import swing_time
    events = [e for e in parse_track_text("swing=62 " + with_triplets("16: c*4 d*4 2c*4 2a*4 2g*4", C_MAJOR, 1, swing="swing=62", bpm=300), {})]
    played = [round(float(swing_time(e.start, e.swing)), 2) for e in events]
    assert played == [0, 0.33, 0.67, 1.0, 1.62]


def test_a_pair_of_eighths_gets_the_note_between_and_nothing_else_moves():
    text = "8: 90@ g*4 94@ e*4 2c*4 4r | 100@ 2f*4 6r |"
    out = _always(text)
    assert "8T: 90@ g*4 f*4 94@ e*4 8: 2c*4 4r | 100@ 2f*4 6r |" in out
    before, after = _events(text.replace("|", "")), _events(out.replace("|", ""))
    assert after[3:] == before[2:]


def test_two_triplets_in_a_row_share_the_sign():
    text = "16: c*4 d*4 2c*4 e*4 f*4 2e*4 8r | g*4 a*4 2g*4 12r |"
    assert with_triplets(text, C_MAJOR, 1, swing="swing=62", bpm=300) == (
        "16: swing=50 8T: c*4 d*4 c*4 e*4 f*4 e*4 swing=62 16: 8r | swing=50 8T: g*4 a*4 g*4 swing=62 16: 12r |")
    assert with_triplets("16: 12r c*4 d*4 2c*4 | e*4 f*4 2e*4 12r |", C_MAJOR, 1, bpm=300) == "16: 12r 8T: c*4 d*4 c*4 | e*4 f*4 e*4 16: 12r |"


@pytest.mark.parametrize("first, second, blue, expected", [
    (67, 64, False, 65), (64, 67, False, 65), (65, 62, False, 64), (62, 60, False, 64), (60, 60, False, 62),
    (65, 63, True, 64), (60, 62, False, None), (60, 72, False, None)])
def test_the_added_note_is_between_or_just_above(first, second, blue, expected):
    assert middle(first, second, C_MAJOR, blue) == expected


def test_tied_notes_slides_patterns_and_rests_stay_as_written():
    for text in ("8: 6r g*4 e*4~ | e*4 g*4 6r |",              # la legatura oltre la barra: la nota resta intera
                 "16: 14r 2g*4~ | 2g*4 2e*4 12r |", "8: g*4>e*4 6r |", "%Melodia | %MelodiaB |", "8: r e*4 g*4 r 4r |", "8: 2c*4 r 2e*4 g*4 2r |"):
        for seed in range(20):
            assert with_triplets(text, C_MAJOR, seed, swing="swing=62") == text


@pytest.mark.parametrize("genre", ["blues", "jazz"])
def test_songs_have_even_triplets_and_keep_every_other_note(genre, monkeypatch):
    from core import quicksong as q
    from core.harmony_check import _sounding
    from core.project_io import parse_project_text
    found = 0
    for seed, mood in ((23769, "calma"), (11, "allegra"), (15849, "energica")):
        options = {"genre": genre, "mood": mood, "seed": seed, "duration": 60}
        song = q.quick_song(options)
        assert q.quick_song(options)["text"] == song["text"]
        with monkeypatch.context() as m:
            m.setattr(q, "_TRIPLET_GENRES", ())
            plain = q.quick_song(options)
        name = q.part_track(song["choices"], "melody")
        notes, straight = ([(round(float(t), 3), round(float(d), 3), n) for t, d, n in _sounding(p, next(x for x in p.tracks if x.name == name))]
                           for p in (parse_project_text(s["text"], "x") for s in (song, plain)))
        beats = {t // 1 for t, d, _n in notes if abs(d - 1 / 3) < 0.01}
        for beat in beats:
            assert [round(t - beat, 2) for t, _d, _n in notes if t // 1 == beat] == [0, 0.33, 0.67]
        assert [n for n in notes if n[0] // 1 not in beats] == [n for n in straight if n[0] // 1 not in beats]
        found += len(beats)
        assert not re.search(r"swing=50 8T:[^|]*$", song["text"], re.M)     # lo swing si riaccende sempre
    assert found >= 6


def test_the_score_does_not_say_straight_for_a_triplet():
    from core.musicxml_export import project_to_musicxml
    from core.project_io import parse_project_text
    head = "ST: 2.13\nTempo: 120 BPM\nMetrica: 4/4\nTonalita: C\n\nFlute:\n\nBox Flute \"A\" |0:\n  "
    xml = project_to_musicxml(parse_project_text(head + "swing=62 8: c*4 e*4 swing=50 8T: g*4 f*4 e*4 swing=62 8: 4c*4\n", "x"))
    assert xml.count("Swing") == 1 and "Straight" not in xml and "<tuplet " in xml
    xml = project_to_musicxml(parse_project_text(head + "swing=62 8: c*4 e*4 swing=50 8: g*4 e*4 swing=62 8: 4c*4\n", "x"))
    assert "Straight" in xml                                   # gli ottavi dritti voluti si vedono ancora
