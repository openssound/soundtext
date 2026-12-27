"""Le terzine nelle melodie dei brani rapidi (core.terzine)."""

import re

import pytest

from core.notation import parse_track_text
from core.rhythm_generate import pitch_to_midi
from core.terzine import flourish, middle, with_triplets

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


def test_straight_genres_keep_their_sixteenths():
    text = "16: c*4 d*4 2c*4 e*4 f*4 2e*4 8r |"
    assert all(with_triplets(text, C_MAJOR, seed, turns=False) == text for seed in range(20))


def test_in_three_four_each_bar_counts_three_beats():
    text = "8: " + "g*4 e*4 g*4 e*4 g*4 e*4 " * 8                # senza barre: una nota aggiunta per battuta, non di piu'
    out = with_triplets(text.strip(), C_MAJOR, 3, beats=3, often=9)
    assert [t for t, d, _n in _events(out) if abs(d - 0.333) < 0.01][::3] == [3.0 * k for k in range(8)]


@pytest.mark.parametrize("note, after, expected", [
    (60, 65, [60, 62, 64]), (67, 62, [67, 65, 64]), (64, 62, [64, 65, 64]), (60, 62, None), (60, 60, None), (60, 72, None), (61, 60, None)])
def test_a_quarter_walks_to_the_next_note_or_turns(note, after, expected):
    assert flourish(note, after, C_MAJOR) == expected


def test_only_a_quarter_that_moves_on_is_flourished():
    assert "8T: 90@ c*4 d*4 e*4 8: 2f*4" in _always("8: 90@ 2c*4 2f*4 4r |", quarters=True)
    for text in ("8: 2c*4 2r 4r |", "8: 3c*4 f*4 4r |", "8: 2c*4~ | 2c*4 6r |"):
        assert all(with_triplets(text, C_MAJOR, seed, quarters=True) == text for seed in range(30))


@pytest.mark.parametrize("genre", ["marcia", "mazurka", "polka"])
def test_the_theme_stays_straight_where_the_second_voice_sings(genre):
    from core import quicksong as q
    from core.harmony_check import _sounding
    from core.project_io import parse_project_text
    song = q.quick_song({"genre": genre, "seed": 11, "duration": 90})
    project = parse_project_text(song["text"], "x")
    notes = {p: [(float(t), float(d)) for x in project.tracks if x.name == q.part_track(song["choices"], p) for t, d, _n in _sounding(project, x)]
             for p in ("melody", "harm") if p in song["choices"]["instruments"]}
    halves = {round(t, 2) for t, _d in notes.get("harm", ())}
    assert not [t for t, d in notes["melody"] if abs(d - 1 / 3) < 0.01 and round(t // 1 + 0.5, 2) in halves]


@pytest.mark.parametrize("genre", ["rock", "punk", "disco", "bossa", "samba", "ballata68", "minuetto"])
def test_the_other_genres_have_no_triplets(genre):
    from core import quicksong as q
    melody = q.quick_song({"genre": genre, "seed": 11, "duration": 30})["text"]
    assert "8T: " not in melody


@pytest.mark.parametrize("genre, least", [("blues", 6), ("jazz", 6), ("swing", 6), ("rocknroll", 6), ("ballata", 2), ("soul", 6), ("valzer", 3),
                                          ("mazurka", 3), ("polka", 3), ("marcia", 2)])
def test_songs_have_even_triplets_and_keep_every_other_note(genre, least, monkeypatch):
    from core import quicksong as q
    from core.harmony_check import _sounding
    from core.project_io import parse_project_text
    found = 0
    songs = [(23769, "calma"), (11, "allegra"), (15849, "energica")]
    if genre == "soul":                                        # ne ha un paio a brano, e tre brani dicono poco: se ne contano sei
        songs += [(977, "calma"), (1954, "allegra"), (2931, "energica")]
    for seed, mood in songs:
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
    assert found >= least


def test_the_score_does_not_say_straight_for_a_triplet():
    from core.musicxml_export import project_to_musicxml
    from core.project_io import parse_project_text
    head = "ST: 2.13\nTempo: 120 BPM\nMetrica: 4/4\nTonalita: C\n\nFlute:\n\nBox Flute \"A\" |0:\n  "
    xml = project_to_musicxml(parse_project_text(head + "swing=62 8: c*4 e*4 swing=50 8T: g*4 f*4 e*4 swing=62 8: 4c*4\n", "x"))
    assert xml.count("Swing") == 1 and "Straight" not in xml and "<tuplet " in xml
    xml = project_to_musicxml(parse_project_text(head + "swing=62 8: c*4 e*4 swing=50 8: g*4 e*4 swing=62 8: 4c*4\n", "x"))
    assert "Straight" in xml                                   # gli ottavi dritti voluti si vedono ancora


@pytest.mark.parametrize("genre", ["bigband", "marcia", "mazurka", "polka"])
def test_a_theme_keeps_its_rhythm_when_the_second_voice_joins_at_the_return(genre):
    from core import quicksong as q
    from core.harmony_check import _sounding
    from core.project_io import parse_project_text
    for seed in (2, 5):
        song = q.quick_song({"genre": genre, "seed": seed, "duration": 120})
        project, bar = parse_project_text(song["text"], "x"), 3 if genre == "mazurka" else 4
        notes = [(float(t), float(d)) for x in project.tracks if x.name == q.part_track(song["choices"], "melody") for t, d, _n in _sounding(project, x)]
        heads = {}
        for s in song["sections"]:
            if s["role"] in ("verse", "chorus", "bridge"):
                a = bar * s["start_bar"]
                heads.setdefault(s["name"], []).append([round(t - a, 2) for t, d in notes if a <= t < a + bar and abs(d - 1 / 3) < 0.01])
        assert all(h == passes[0] for passes in heads.values() for h in passes), heads


def test_a_theme_in_another_key_has_the_same_triplets():
    pitches = (67, 64, 65, 62, 64, 60, 62, 59)
    from core.rhythm_generate import _note_token
    write = lambda up: "8: " + " ".join(_note_token((p + up) % 12, (p + up) // 12 - 1) for p in pitches) + " |"
    for seed in range(20):
        for up in (2, 5):
            here, there = (with_triplets(write(k), [(pc + k) % 12 for pc in C_MAJOR], seed, tonic=k, often=2) for k in (0, up))
            assert [(t, d, n + up) for t, d, n in _events(here.replace("|", ""))] == _events(there.replace("|", ""))
