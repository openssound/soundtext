"""I gruppi di samba, country, pop e ballata (core.samba, core.country, core.pop, core.ballata) dei brani rapidi."""

import pytest

from core import ballata, country, harmony_check, pop, samba
from core import quicksong as q
from core.project_io import parse_project_text
from st_language.midi import resolve_event_notes

GENRES = ("samba", "country", "pop", "ballata")


def _song(genre, mood, seed, **options):
    song = q.quick_song({"genre": genre, "mood": mood, "seed": seed, "duration": 120, **options})
    return song, parse_project_text(song["text"], genre)


def _section(song, project, part, role, nth=0):
    """Le note di una parte in una sezione: [(inizio dalla sezione, durata, note)]."""
    found = [s for s in song["sections"] if s["role"] == role][nth]
    start, track = 4.0 * found["start_bar"], next(t for t in project.tracks if t.name == song["choices"]["instruments"][part])
    events = [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]
    return [(round(e.start - start, 3), e.duration, resolve_event_notes(e, track.instrument)[0])
            for e in events if start - 1e-6 <= e.start < start + 4.0 * found["bars"] - 1e-6]


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("seed", [1, 2])
def test_the_songs_do_not_clash_and_stay_in_range(genre, seed):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][seed], seed)
    assert len(harmony_check.check_project(project, melody_tracks=[song["choices"]["instruments"]["melody"]])) <= 2
    for track in project.tracks:
        if not track.instrument.is_percussion:
            pitches = [n for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest" for n in resolve_event_notes(e, track.instrument)[0]]
            assert track.instrument.range_low <= min(pitches) and max(pitches) <= track.instrument.range_high, track.name


@pytest.mark.parametrize("genre", GENRES)
def test_the_second_chorus_is_not_a_copy_of_the_first(genre):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][0], 1)
    parts = [p for p in song["choices"]["instruments"] if p not in ("melody", "harm")]
    assert any(_section(song, project, p, "chorus", 0) != _section(song, project, p, "chorus", 1) for p in parts)


# ------------------------------------------------------------ il samba

def test_the_samba_low_drum_falls_on_two_and_four():
    cells = samba.drums(8, "chorus", 1, 0, False, False)
    assert all("floor" in cells[16 * bar + i][1] for bar in range(8) for i in (4, 12))
    assert not any("floor" in cells[16 * bar + i][1] for bar in range(8) for i in (0, 8))
    intro = samba.drums(4, "intro", 1, 0, False, False)
    assert not any("rimshot" in body for k, (_d, body, _v) in intro.items() if k < 16) and any("rimshot" in body for _d, body, _v in intro.values())


def test_the_samba_guitar_is_syncopated_and_the_bass_leans_on_the_two():
    song, project = _song("samba", "allegra", 1)
    guitar = _section(song, project, "comp", "chorus")
    assert sum(t % 1 > 1e-6 for t, _d, _n in guitar) >= 0.5 * len(guitar)
    assert {round(t % 2, 2) for t, _d, _n in _section(song, project, "bass", "chorus")} >= {0.0, 0.75, 1.0, 1.75}


# ------------------------------------------------------------ il country

def test_the_country_bass_and_guitar_take_turns():
    song, project = _song("country", "allegra", 1)
    bass = _section(song, project, "bass", "verse")
    assert {t % 2 for t, _d, _n in bass} <= {0.0, 1.0} and sum(t % 2 == 0 for t, _d, _n in bass) == 16
    chords = [t for t, _d, n in _section(song, project, "comp", "verse") if len(n) >= 2 and t % 1 == 0]
    assert chords and all(t % 2 == 1 for t in chords)


def test_the_country_snare_runs_like_a_train():
    cells = country.drums(8, "chorus", 1, 0, False, False)
    assert all("snare" in cells[16 * bar + i][1] for bar in range(8) for i in range(1, 16) if i not in (8, 10))
    assert min(cells[16 * bar + 4][2] for bar in range(8)) > 2 * max(cells[16 * bar + 6][2] for bar in range(8)) * 0.8


# ------------------------------------------------------------ il pop

def test_the_pop_hook_opens_the_song_and_comes_back():
    song, project = _song("pop", "allegra", 1)
    intro = [t for t, _d, _n in _section(song, project, "comp2", "intro") if t < 8]
    again = [t for t, _d, _n in _section(song, project, "pad", "chorus", 1) if t < 8]
    assert len(intro) >= 6 and intro == again


def test_the_pop_slow_moods_have_the_snare_on_three():
    slow, quick = pop.drums(4, "chorus", 1, True, 0, False, False), pop.drums(4, "chorus", 1, False, 0, False, False)
    assert all("snare" in slow[16 * b + 8][1] and "snare" not in slow[16 * b + 4][1] for b in range(4))
    assert all("snare" in quick[16 * b + i][1] for b in range(4) for i in (4, 12))


def test_the_pop_drums_follow_the_intensity():
    light, normal, full = (sum(b.count("hihat") for _d, b, _v in pop.drums(8, "verse", 1, False, 0, False, False, level=lv).values()) for lv in ("light", "normal", "full"))
    assert light < normal < full


# ------------------------------------------------------------ la ballata

def test_a_two_minute_ballad_has_two_choruses_and_the_right_length():
    for mood, seed in (("malinconica", 1), ("calma", 2), ("romantica", 3)):
        song, _project = _song("ballata", mood, seed)
        assert sum(s["role"] == "chorus" for s in song["sections"]) >= 2
        seconds = 4 * sum(s["bars"] for s in song["sections"]) * 60 / song["choices"]["bpm"]
        assert 95 <= seconds <= 150, (mood, seed, seconds)


def test_the_ballad_grows_from_the_piano_to_everyone():
    song, project = _song("ballata", "romantica", 1)
    assert not _section(song, project, "drums", "verse") and min(t for t, _d, _n in _section(song, project, "bass", "verse")) >= 16
    assert _section(song, project, "drums", "chorus") and _section(song, project, "pad", "chorus")
    names = {k: k for k in ("intro", "verse", "chorus", "bridge", "end")}
    for target in (24, 30, 40, 52, 64):
        assert abs(sum(b for _n, _r, b in ballata.layout(target, names)) - target) <= 10
