"""I gruppi di swing, big band, bossa e minuetto (core.swing, core.bossa_gruppo, core.minuetto) dei brani rapidi."""

import pytest

from core import harmony_check, minuetto
from core import quicksong as q
from core.project_io import parse_project_text
from st_language.midi import resolve_event_notes

GENRES = ("swing", "bigband", "bossa", "minuetto")


def _song(genre, mood, seed, **options):
    song = q.quick_song({"genre": genre, "mood": mood, "seed": seed, "duration": 120, **options})
    return song, parse_project_text(song["text"], genre)


def _section(song, project, part, index):
    """Le note di una parte nella sezione numero 'index': [(inizio dalla sezione, durata, note)]."""
    beats, found = project.bar_beats() if hasattr(project, "bar_beats") else (3.0 if song["choices"]["meter"] == "3/4" else 4.0), song["sections"][index]
    start, track = beats * found["start_bar"], next(t for t in project.tracks if t.name == song["choices"]["instruments"][part])
    events = [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]
    return [(round(e.start - start, 3), e.duration, resolve_event_notes(e, track.instrument)[0])
            for e in events if start - 1e-6 <= e.start < start + beats * found["bars"] - 1e-6]


def _named(song, name):
    return [i for i, s in enumerate(song["sections"]) if s["name"] == name]


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("seed", [1, 2])
def test_the_songs_do_not_clash_and_stay_in_range(genre, seed):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][seed], seed)
    melody = [song["choices"]["instruments"]["melody"]]
    assert len(harmony_check.check_project(project, melody_tracks=melody)) <= 0.08 * harmony_check.weighty_notes(project, melody)
    for track in project.tracks:
        if not track.instrument.is_percussion:
            pitches = [n for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest" for n in resolve_event_notes(e, track.instrument)[0]]
            assert track.instrument.range_low <= min(pitches) and max(pitches) <= track.instrument.range_high, track.name


@pytest.mark.parametrize("genre,name", [("swing", "A"), ("bigband", "A"), ("bossa", "Strofa"), ("bossa", "Ritornello"), ("minuetto", "A")])
def test_a_section_that_returns_is_not_a_copy(genre, name):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][0], 1)
    first, second = _named(song, name)[:2]
    parts = [p for p in song["choices"]["instruments"] if p not in ("harm", "horn", "drums")]
    assert any(_section(song, project, p, first) != _section(song, project, p, second) for p in parts)


def test_the_swing_bass_starts_in_two_and_then_walks():
    song, project = _song("swing", "allegra", 1)
    first, second = _named(song, "A")[:2]
    assert len(_section(song, project, "bass", first)) == 16 and len(_section(song, project, "bass", second)) == 32


def test_the_big_band_guitar_plays_four_to_the_bar():
    song, project = _song("bigband", "allegra", 1)
    guitar = _section(song, project, "comp", _named(song, "A")[0])
    assert len(guitar) == 32 and all(t % 1 == 0 and d <= 0.5 for t, d, _n in guitar)


def test_the_bossa_thumb_keeps_one_and_three_and_the_fingers_are_syncopated():
    song, project = _song("bossa", "calma", 1)
    for index in _named(song, "Strofa")[:1] + _named(song, "Intro"):
        guitar = _section(song, project, "comp", index)
        bars = song["sections"][index]["bars"]
        assert {round(t % 4, 2) for t, _d, _n in guitar} >= {0.0, 2.0} and sum(t % 1 != 0 for t, _d, _n in guitar) >= bars


def test_the_minuet_has_a_trio_and_an_ornamented_repeat():
    song, project = _song("minuetto", "serena", 1)
    names = [s["name"] for s in song["sections"]]
    assert names == ["A", "A", "B", "B", "Trio", "Trio", "A", "B"]
    notes = [_section(song, project, "melody", i) for i in range(8)]
    assert len(notes[1]) > len(notes[0]) and len(notes[4]) < len(notes[0])
    mean = [sum(n[0] for _t, _d, n in part) / len(part) for part in notes]
    assert mean[4] < mean[2]                                                   # il Trio canta piu' in basso della B


def test_the_minuet_layouts_stay_near_the_length_asked():
    names = {"a": "A", "b": "B", "trio": "Trio"}
    for target in (16, 32, 48, 64, 80, 96, 120):
        sections = minuetto.layout(target, names)
        assert abs(sum(b for _n, _r, b in sections) - target) <= 8 and sections[-1][1] == "end"
