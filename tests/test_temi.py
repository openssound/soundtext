"""Il quinto numero del codice: lo stesso brano con un altro tema (core.temi)."""
import pytest

from core import harmony_check
from core import quicksong as q
from core import varianti as V
from core.melody_generate import melody_measures
from core.temi import MORE_THEMES, THEMES
from tests.test_modale_blues_folk_sinfonica import _notes, _track
from tests.test_quicksong import _valid
from core.project_io import parse_project_text


def _tune(genre, number, seed=900, **more):
    song = q.quick_song({"genre": genre, "mood": q.GENRES_DATA[genre]["moods"][0], "seed": seed, "duration": 30, "variants": (0, 0, 0, 0, number), **more})
    project = parse_project_text(song["text"], "B")
    name = _track(song, "melody") or _track(song, "comp")
    return song, project, name, _notes(project, name)


def test_every_genre_with_a_tune_has_the_fifth_number():
    assert all(V.counts(g)[4] == (0 if g == "preludio" else THEMES + MORE_THEMES.get(g, 0)) for g in q.GENRES)


@pytest.mark.parametrize("genre", [g for g in q.GENRES if g != "preludio"])
def test_the_number_changes_the_tune_and_nothing_else(genre):
    song, _project, _name, plain = _tune(genre, 0)
    heads = {tuple(plain[:8])}
    clashes = weighty = 0
    for number in (2, 5, 9):
        other, project, name, notes = _tune(genre, number)
        _valid(q, other, 30)
        assert notes != plain, number
        heads.add(tuple(notes[:8]))
        assert [(s["name"], s["bars"]) for s in other["sections"]] == [(s["name"], s["bars"]) for s in song["sections"]]
        assert (other["key"], other["bpm"], other["choices"]["instruments"]) == (song["key"], song["bpm"], song["choices"]["instruments"])
        assert max(p[-1] for _s, _d, p in notes if p) <= max(p[-1] for _s, _d, p in plain if p) + 5
        clashes += len([c for c in harmony_check.check_project(project, melody_tracks=[name]) if not (genre in q.TRITONE_GENRES and c.kind == "tritone")])
        weighty += harmony_check.weighty_notes(project, [name])
    assert len(heads) >= 3, len(heads)
    assert clashes <= 1 + 0.05 * weighty, (clashes, weighty)


def test_the_same_number_remakes_the_same_tune_and_another_seed_another_one():
    assert _tune("pop", 3)[0]["text"] == _tune("pop", 3)[0]["text"]
    assert _tune("pop", 3)[3] != _tune("pop", 3, seed=901)[3]


@pytest.mark.parametrize("genre", ["marcia", "hiphop", "rocknroll", "funk", "disco", "pop", "lofi", "elettronica", "orchestrale", "corale"])
def test_the_genres_with_few_tunes_now_have_many(genre):
    """Su dodici semi prima erano da tre a otto; con il quinto numero undici o dodici."""
    heads, steps, leaps = set(), [], []
    for seed in range(8):
        song, _project, _name, notes = _tune(genre, 1 + seed, seed=900 + seed)
        first, top = notes[0][0], notes[0][2][-1]
        heads.add(tuple((round(s - first, 2), p[-1] - top) for s, _d, p in notes if s < first + 8))
        num, den = map(int, song["meter"].split("/"))
        m = melody_measures([(s, d, p[-1]) for s, d, p in notes], num * 4 / den)
        steps.append(m["step"])
        leaps.append(m["leap"])
    assert len(heads) >= 7, len(heads)
    assert sum(steps) / 8 >= 0.3 and sum(leaps) / 8 <= 0.25, (sum(steps) / 8, sum(leaps) / 8)


@pytest.mark.parametrize("genre", list(MORE_THEMES))
def test_the_tunes_beyond_nine_are_composed_on_the_free_songs(genre):
    """Dal decimo tema le figure le compone il seme (core.brasile, core.antichi): tutte diverse, per gradi, senza urti."""
    heads, steps, clashes, weighty = set(), [], 0, 0
    for k, number in enumerate((10, 17, 24, 36)):
        song, project, name, notes = _tune(genre, number, seed=40 + k)
        _valid(q, song, 30)
        num, den = map(int, song["meter"].split("/"))
        heads.add(tuple((s - notes[0][0], p[-1] - notes[0][2][-1]) for s, _d, p in notes[:8]))
        steps.append(melody_measures([(s, d, p[-1]) for s, d, p in notes], num * 4 / den)["step"])
        clashes += len(harmony_check.check_project(project, melody_tracks=[name]))
        weighty += harmony_check.weighty_notes(project, [name])
        assert _tune(genre, number, seed=40 + k)[3] == notes
    assert len(heads) == 4 and sum(steps) / 4 >= 0.3
    assert clashes <= 1 + 0.02 * weighty
