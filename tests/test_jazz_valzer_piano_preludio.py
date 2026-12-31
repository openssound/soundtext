"""I gruppi di jazz, valzer, pianoforte solo e preludio (core.swing, core.valzer, core.pianosolo, core.preludio) dei brani rapidi."""

import pytest

from core import harmony_check, preludio
from core import quicksong as q
from core.project_io import parse_project_text
from st_language.midi import resolve_event_notes, sounding_events

GENRES = ("jazz", "valzer", "pianosolo")


def _song(genre, mood, seed, **options):
    song = q.quick_song({"genre": genre, "mood": mood, "seed": seed, "duration": 120, **options})
    return song, parse_project_text(song["text"], genre)


def _section(song, project, track_name, index):
    """Le note di una traccia nella sezione numero 'index': [(inizio dalla sezione, durata, note)]."""
    beats, found = 3.0 if song["choices"]["meter"] == "3/4" else 4.0, song["sections"][index]
    start, track = beats * found["start_bar"], next(t for t in project.tracks if t.name == track_name)
    events = [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]
    return [(round(e.start - start, 3), e.duration, resolve_event_notes(e, track.instrument)[0])
            for e in events if resolve_event_notes(e, track.instrument)[0] and start - 1e-6 <= e.start < start + beats * found["bars"] - 1e-6]


def _named(song, name):
    return [i for i, s in enumerate(song["sections"]) if s["name"] == name]


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("seed", [1, 2])
def test_the_songs_do_not_clash_and_stay_in_range(genre, seed):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][seed], seed)
    melody = ["ManoDestra" if genre == "pianosolo" else song["choices"]["instruments"]["melody"]]
    assert len(harmony_check.check_project(project, melody_tracks=melody)) <= 0.08 * harmony_check.weighty_notes(project, melody)
    for track in project.tracks:
        if not track.instrument.is_percussion:
            pitches = [n for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest" for n in resolve_event_notes(e, track.instrument)[0]]
            assert track.instrument.range_low <= min(pitches) and max(pitches) <= track.instrument.range_high, track.name


def test_the_jazz_bass_starts_in_two_and_then_walks():
    song, project = _song("jazz", "allegra", 1)
    first, second = _named(song, "A")[:2]
    bass = song["choices"]["instruments"]["bass"]
    assert len(_section(song, project, bass, first)) == 16 and len(_section(song, project, bass, second)) == 32


def test_the_waltz_bass_keeps_the_one_and_the_second_verse_has_a_countermelody():
    song, project = _song("valzer", "romantica", 1)
    first, second = _named(song, "Strofa")[:2]
    inst = song["choices"]["instruments"]
    assert sum(t % 3 == 0 for t, _d, _n in _section(song, project, inst["bass"], first)) == 8
    assert {t % 3 for t, _d, _n in _section(song, project, inst["comp"], first)} == {1.0, 2.0}
    assert not _section(song, project, inst["comp2"], first) and _section(song, project, inst["comp2"], second)


def test_the_solo_piano_left_hand_never_stops_and_the_right_hand_doubles_in_the_chorus():
    song, project = _song("pianosolo", "romantica", 1)
    verse, chorus = _named(song, "Strofa")[0], _named(song, "Ritornello")[0]
    left = _section(song, project, "ManoSinistra", verse)
    starts = [t for t, _d, _n in left]
    assert max(b - a for a, b in zip(starts, starts[1:])) <= 2                    # non si ferma mai...
    shapes = [tuple(t % 4 for t in starts if 4 * k <= t < 4 * k + 4) for k in range(8)]
    assert len(set(shapes)) >= 2                                                  # ...ma il disegno cambia: prima erano 64 crome uguali
    assert all(len(n) == 1 for _t, _d, n in _section(song, project, "ManoDestra", verse))
    assert any(len(n) == 2 for _t, _d, n in _section(song, project, "ManoDestra", chorus))


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_the_prelude_climbs_in_the_development_and_closes_on_the_pedal(seed):
    song, project = _song("preludio", "serena", seed)
    assert [s["name"] for s in song["sections"]][-1] == "Finale"
    name = project.tracks[0].name
    peak = lambda index: max(max(n) for _t, _d, n in _section(song, project, name, index))
    assert peak(_named(song, "Sviluppo")[0]) > peak(0)
    end = _section(song, project, name, len(song["sections"]) - 1)
    assert len({min(n) % 12 for t, _d, n in end if t % 2 == 0}) <= 3 and len(end[-1][2]) >= 4 and end[-1][1] >= 3.9


def test_the_prelude_layouts_stay_near_the_length_asked():
    names = {"a": "A", "growth": "Sviluppo", "end": "Finale"}
    for target in (12, 20, 24, 32, 40, 56, 64):
        assert abs(sum(b for _n, _r, b in preludio.layout(target, names)) - target) <= 8


@pytest.mark.parametrize("figure", range(5))
def test_the_prelude_waits_on_the_dominant_and_changes_the_pedal_with_the_bass(figure):
    song = q.quick_song({"genre": "preludio", "mood": "serena", "seed": 350644837, "bars": 32, "key": "Bb", "variants": [0, figure, 0, 0, 0]})
    project = parse_project_text(song["text"], "x")
    track = project.tracks[0]
    growth = next(s for s in song["sections"] if s["name"] == "Sviluppo")
    end = 4.0 * (growth["start_bar"] + growth["bars"])
    events = [(e.start, sorted(resolve_event_notes(e, track.instrument)[0])) for e in sounding_events(track.parsed_events(project.patterns, meter=project.meter()))
              if e.kind in ("note", "block", "chord")]
    last = [n for t, n in events if end - 4.0 <= t < end]
    assert last[0][0] % 12 == 5 and {p % 12 for n in last for p in n} <= {5, 9, 0, 3}                     # fa settima, prima del ritorno in si bemolle
    assert not any(b - a == 1 for _t, n in events for a, b in zip(n, n[1:]))
    piano = song["choices"]["instruments"]["comp"] == "Piano"
    assert bool(song["text"].count("SON ")) == piano and song["text"].count("SON ") == song["text"].count("SOFF")


def test_the_pedal_goes_before_the_velocity_and_is_up_before_a_pattern():
    assert preludio.pedalled("16: 75@ 8c*2 70@ 8[e*3 g*3] | %Figura |") == "16: SON 75@ 8c*2 SOFF SON 70@ 8[e*3 g*3] | SOFF %Figura |"
