"""I gruppi di punk, disco, funk e ballata in 6/8 (core.punk, core.disco, core.funk, core.ballata68) dei brani rapidi."""

import pytest

from core import ballata68, disco, funk, harmony_check, punk
from core import quicksong as q
from core.project_io import parse_project_text
from st_language.midi import resolve_event_notes

GENRES = ("punk", "disco", "funk", "ballata68")


def _song(genre, mood, seed, **options):
    song = q.quick_song({"genre": genre, "mood": mood, "seed": seed, "duration": 120, **options})
    return song, parse_project_text(song["text"], genre)


def _section(song, project, part, role, nth=0):
    """Le note di una parte in una sezione: [(inizio dalla sezione, durata, note)]."""
    bar = 3.0 if song["choices"]["meter"] == "6/8" else 4.0
    found = [s for s in song["sections"] if s["role"] == role][nth]
    start, track = bar * found["start_bar"], next(t for t in project.tracks if t.name == song["choices"]["instruments"][part])
    events = [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]
    return [(round(e.start - start, 3), e.duration, resolve_event_notes(e, track.instrument)[0])
            for e in events if start - 1e-6 <= e.start < start + bar * found["bars"] - 1e-6]


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("seed", [1, 2])
def test_the_songs_do_not_clash_and_stay_in_range(genre, seed):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][seed], seed)
    assert len(harmony_check.check_project(project, melody_tracks=[song["choices"]["instruments"]["melody"]])) <= 3
    for track in project.tracks:
        if not track.instrument.is_percussion:
            pitches = [n for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest" for n in resolve_event_notes(e, track.instrument)[0]]
            assert track.instrument.range_low <= min(pitches) and max(pitches) <= track.instrument.range_high, track.name


@pytest.mark.parametrize("genre", GENRES)
def test_the_second_chorus_is_not_a_copy_of_the_first(genre):
    song, project = _song(genre, "allegra" if genre != "ballata68" else "romantica", 1)
    parts = [p for p in song["choices"]["instruments"] if p not in ("melody", "harm")]
    assert any(_section(song, project, p, "chorus", 0) != _section(song, project, p, "chorus", 1) for p in parts)


# ------------------------------------------------------------ il punk

def test_the_punk_bass_changes_with_the_guitar():
    """Prima il basso teneva le semiminime mentre le chitarre cambiavano accordo."""
    for seed, mood in ((1, "grintosa"), (2, "allegra"), (3, "tesa")):
        song, project = _song("punk", mood, seed)
        guitar = {t: min(n) % 12 for t, _d, n in _section(song, project, "comp", "chorus")}
        bass = {t: min(n) % 12 for t, _d, n in _section(song, project, "bass", "chorus")}
        assert set(bass) == set(guitar)
        assert sum(bass[t] == guitar[t] for t in guitar) >= 0.85 * len(guitar)


def test_the_punk_verse_stops_before_the_chorus():
    cells = punk.drums(8, "verse", 1, 0, False, True, True)
    assert not any(16 * 7 + i in cells for i in range(10, 16)) and 16 * 7 in cells
    song, project = _song("punk", "allegra", 2)
    assert max(t + d for t, d, _n in _section(song, project, "comp", "verse")) <= 31.0


# ------------------------------------------------------------ la disco

def test_the_disco_floor_and_the_octave_bass():
    cells = disco.drums(8, "chorus", 1, 0, True, False)
    assert all("kick" in cells[16 * bar + i][1] for bar in range(8) for i in (0, 4, 8, 12))
    assert sum("hihat_open" in cells[16 * bar + i][1] for bar in range(8) for i in (2, 6, 10, 14)) >= 28
    song, project = _song("disco", "allegra", 1)
    bass = _section(song, project, "bass", "chorus")
    assert len({t for t, _d, _n in bass}) == 64                                                # tutte le crome
    assert sum(abs(a[2][0] - b[2][0]) == 12 for a, b in zip(bass, bass[1:])) >= 30


def test_the_disco_strings_run_and_the_guitar_plays_sixteenths():
    song, project = _song("disco", "allegra", 1)
    assert sum(d <= 0.26 for _t, d, _n in _section(song, project, "pad", "chorus")) >= 8
    chops = _section(song, project, "comp", "verse")
    assert len(chops) >= 50 and any(t % 0.5 for t, _d, _n in chops)


# ------------------------------------------------------------ il funk

def test_the_funk_riff_comes_back_and_weighs_on_the_one():
    for riff in funk.RIFFS:
        assert riff[0][0] == 0 and riff[0][2] == "r" and any(step == "o" for _s, _d, step in riff)
    song, project = _song("funk", "tesa", 2)
    bass = _section(song, project, "bass", "verse")
    first = [t for t, _d, _n in bass if t < 8]
    assert first == [t - 8 for t, _d, _n in bass if 8 <= t < 16] and len(first) >= 10


def test_the_funk_parts_leave_room_and_the_horns_answer():
    song, project = _song("funk", "tesa", 2)
    bass = {t for t, _d, _n in _section(song, project, "bass", "verse")}
    assert not bass & {t for t, _d, _n in _section(song, project, "comp", "verse")}
    horns = _section(song, project, "horn", "verse")
    assert horns and all(t % 8 >= 4 for t, _d, _n in horns)


# ------------------------------------------------------------ la ballata

def test_the_ballad_grows_and_its_chorus_sings():
    song, project = _song("ballata68", "romantica", 1, duration=160)      # la seconda strofa c'e' dai brani di quaranta battute
    assert not _section(song, project, "drums", "verse", 0) and _section(song, project, "bass", "verse", 0)
    assert _section(song, project, "drums", "verse", 1) and _section(song, project, "comp2", "verse", 1)
    sung = [_section(song, project, "melody", role) for role in ("verse", "chorus")]
    assert len(sung[1]) >= 20                                                                  # prima: quattro note tenute
    mean = [sum(n[-1] for _t, _d, n in part) / len(part) for part in sung]
    assert mean[1] > mean[0] + 2


def test_the_ballad_drums_keep_the_two_beats():
    cells = ballata68.drums(8, "chorus", 1, 0, False, False)
    assert all("kick" in cells[12 * bar][1] and "snare" in cells[12 * bar + 6][1] for bar in range(8))
