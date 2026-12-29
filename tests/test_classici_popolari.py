"""Quartetto d'archi, concerto barocco, notturno, reel irlandese, tango e canzone napoletana
(core.quartetto, core.concerto, core.notturno, core.reel, core.tango, core.napoletana)."""
import pytest

from core import harmony_check
from core import quicksong as q
from core.melody_generate import melody_measures
from core.rhythm_generate import parse_key
from core.varianti import counts
from tests.test_modale_blues_folk_sinfonica import _notes, _song, _track
from tests.test_quicksong import _valid

GENRES = ("quartetto", "concerto", "notturno", "reel", "tango", "napoletana")


@pytest.mark.parametrize("genre", GENRES)
def test_every_mood_writes_a_song_without_clashes(genre):
    for k, mood in enumerate(q.GENRES_DATA[genre]["moods"]):
        song, project = _song(genre, mood, seed=60 + k)
        _valid(q, song, 60)
        clashes = harmony_check.check_project(project, melody_tracks=[_track(song, "melody")])
        assert not clashes, (mood, clashes[:3])


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("duration", [15, 240, 600])
def test_short_and_long_songs_keep_their_length(genre, duration):
    song, _project = _song(genre, seed=5, duration=duration)
    _valid(q, song, duration)


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("more", [{"meter": "3/4"}, {"chords": "Am F C G"}, {"loop": True}, {"parts": {"melody": {"on": False}}}, {"parts": {"comp": {"on": False}}},
                                  {"ending": "sfumato", "key": "Fm"}, {"ensemble": "elettronica"}],
                         ids=["tre_quarti", "accordi_miei", "loop", "senza_melodia", "senza_accordi", "sfumato_minore", "elettronica"])
def test_the_choices_of_the_user_still_work(genre, more):
    song, project = _song(genre, seed=8, **more)
    assert song["bars"] > 0 and project.tracks


@pytest.mark.parametrize("genre", GENRES)
def test_the_songs_have_different_tunes_that_move_by_step(genre):
    tunes, found = set(), []
    for seed in range(8):
        song, project = _song(genre, seed=seed)
        root, notes = parse_key(song["choices"]["key"])[0], _notes(project, _track(song, "melody"))
        tunes.add(tuple((round(s % 4, 2), (p[-1] - root) % 12) for s, _d, p in notes[:8]))
        found.append(melody_measures([(s, d, p[-1]) for s, d, p in notes]))
    assert len(tunes) >= 5
    assert sum(m["step"] for m in found) / 8 >= 0.4 and sum(m["leap"] for m in found) / 8 <= 0.24


@pytest.mark.parametrize("genre", GENRES)
def test_every_variant_changes_the_song(genre):
    top = counts(genre)
    plain = _song(genre, seed=3)[0]["text"]
    for aspect in (1, 3):
        for number in range(1, top[aspect] + 1):
            song, _project = _song(genre, seed=3, variants=[number if k == aspect else 0 for k in range(5)])
            _valid(q, song, 60)
            assert song["text"] != plain, (aspect, number)


def test_the_quartet_is_four_different_voices():
    song, project = _song("quartetto", seed=2)
    names = [_track(song, part) for part in ("melody", "comp", "comp2", "bass")]
    assert len(set(names)) == 4 and all(_notes(project, name) for name in names)


def test_the_reel_runs_in_eighths_and_the_tango_ends_on_two_hits():
    song, project = _song("reel", "festosa", seed=2)
    notes = _notes(project, _track(song, "melody"))
    assert len(notes) / (song["bars"] * 4) >= 1.6
    song, project = _song("tango", "drammatica", seed=2)
    last = [s for s, _d, _p in _notes(project, _track(song, "comp")) if s >= (song["bars"] - 1) * 4]
    assert len(last) == 2, last


def test_the_neapolitan_refrain_turns_to_major():
    song, _project = _song("napoletana", "malinconica", seed=1, duration=120, key="Dm")
    keys = {s["role"]: s["key"] for s in song["sections"]}
    assert keys["verse"] == "Dm" and keys["chorus"] == "D", keys
