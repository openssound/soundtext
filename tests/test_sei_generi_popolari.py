"""Ragtime, klezmer, gospel, flamenco, rumba gitana e salsa (core.ragtime, core.klezmer, core.gospel, core.flamenco, core.salsa)."""
import pytest

from core import harmony_check
from core import quicksong as q
from core.melody_generate import melody_measures
from core.rhythm_generate import parse_key
from core.varianti import counts
from tests.test_modale_blues_folk_sinfonica import _notes, _song, _track
from tests.test_quicksong import _valid

GENRES = ("ragtime", "klezmer", "gospel", "flamenco", "rumba", "salsa")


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
@pytest.mark.parametrize("more", [{"meter": "3/4"}, {"meter": "4/4"}, {"meter": "6/8"}, {"chords": "Am F C G"}, {"loop": True}, {"parts": {"melody": {"on": False}}},
                                  {"parts": {"comp": {"on": False}}}, {"ending": "sfumato", "key": "Fm"}, {"ensemble": "elettronica"}],
                         ids=["tre_quarti", "quattro_quarti", "sei_ottavi", "accordi_miei", "loop", "senza_melodia", "senza_accordi", "sfumato_minore", "elettronica"])
def test_the_choices_of_the_user_still_work(genre, more):
    song, project = _song(genre, seed=8, **more)
    assert song["bars"] > 0 and project.tracks


@pytest.mark.parametrize("genre", GENRES)
def test_the_songs_have_different_tunes(genre):
    tunes, found, steps = set(), [], 3.0 if genre == "flamenco" else 4.0
    for seed in range(0, 64, 8):
        song, project = _song(genre, seed=seed)
        root, notes = parse_key(song["choices"]["key"])[0], _notes(project, _track(song, "melody"))
        tunes.add(tuple((round(s % steps, 2), (p[-1] - root) % 12) for s, _d, p in notes[:8]))
        found.append(melody_measures([(s, d, p[-1]) for s, d, p in notes], steps))
    assert len(tunes) == 8
    # il gospel canta sulla pentatonica, come gli spiritual: qui la terza minore e' un passo
    assert sum(m["step"] for m in found) / 8 >= (0.22 if genre == "gospel" else 0.28) and sum(m["leap"] for m in found) / 8 <= 0.24, found


@pytest.mark.parametrize("genre", GENRES)
def test_every_variant_changes_the_song(genre):
    top = counts(genre)
    plain = _song(genre, seed=3)[0]["text"]
    for aspect in (0, 1, 2, 3):
        for number in range(1, top[aspect] + 1):
            song, _project = _song(genre, seed=3, variants=[number if k == aspect else 0 for k in range(5)])
            _valid(q, song, 60)
            assert song["text"] != plain, (aspect, number)


def test_the_ragtime_is_a_piano_whose_trio_moves_up_a_fourth():
    song, project = _song("ragtime", "allegra", seed=2, duration=180, key="C")
    assert [t.instrument.name for t in project.tracks if _notes(project, t.name)] == ["Piano", "Piano"]
    keys = {s["role"]: s["key"] for s in song["sections"]}
    assert keys["verse"] == "C" and keys["solo"] == "F", keys


def test_the_flamenco_counts_twelve_beats_and_the_rumba_four():
    song, _project = _song("flamenco", seed=2)
    assert song["meter"] == "3/4" and all(s["bars"] % 4 == 0 for s in song["sections"])
    assert _song("rumba", seed=2)[0]["meter"] == "4/4"


def test_the_klezmer_ends_on_three_hits_and_the_salsa_on_two():
    for genre, hits in (("klezmer", 3), ("salsa", 2)):
        song, project = _song(genre, "festosa", seed=2)
        last = {s for s, _d, _p in _notes(project, _track(song, "comp")) if s >= (song["bars"] - 1) * 4}
        assert len(last) == hits, (genre, last)


def test_the_last_gospel_refrain_rises_a_semitone():
    song, _project = _song("gospel", "festosa", seed=2, duration=240, key="C")
    keys = [s["key"] for s in song["sections"] if s["role"] == "chorus"]
    assert keys[0] == "C" and parse_key(keys[-1])[0] == 1, keys
