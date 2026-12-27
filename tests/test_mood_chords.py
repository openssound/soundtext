"""Gli accordi seguono l'atmosfera (core.quicksong._mood_choice, quicksong_data._MOOD_PROGS): fra i giri del genere escono piu' spesso
quelli adatti all'atmosfera, e il genere resta riconoscibile."""
import random

import pytest

from core import quicksong as q
from core import rhythm_generate as rg

FIXED = ("blues", "rocknroll", "minuetto", "preludio", "corale")        # la loro forma vuole un giro preciso


def test_every_preferred_progression_exists_and_every_mood_has_some():
    known = {name for table in vars(rg).values() if isinstance(table, dict) for name, v in table.items() if isinstance(v, dict) and "chords" in v}
    assert set(q._MOOD_PROGS) == set(q.MOODS)
    for mood, names in q._MOOD_PROGS.items():
        assert names and len(set(names)) == len(names), mood
        assert set(names) <= known, (mood, set(names) - known)


def test_no_genre_lists_a_mood_twice():
    for genre in q.GENRES:
        moods = q.GENRES_DATA[genre]["moods"]
        assert len(set(moods)) == len(moods), genre


def test_moods_of_the_same_mode_no_longer_share_the_same_chords():
    """Con lo stesso seme le atmosfere dello stesso modo avevano quasi sempre lo stesso giro (88 volte su 100)."""
    same = []
    for genre in q.GENRES:
        if genre in FIXED:
            continue
        for mode in ("major", "minor"):
            moods = [m for m in q.GENRES_DATA[genre]["moods"] if q.MOODS_DATA[m][0] == mode]
            if len(moods) > 1:
                same += [len({tuple(q.resolve({"genre": genre, "mood": m, "seed": seed})["prog"]) for m in moods}) == 1 for seed in range(6)]
    assert sum(same) / len(same) < 0.3


def test_the_preferred_chords_come_out_more_often_but_not_always():
    pool, rng = ("pop", "canon", "three_chord", "plagal", "royal_road"), random.Random(1)
    calm = [q._mood_choice(rng, pool, "calma") for _ in range(600)]
    share = sum(p in ("canon", "plagal") for p in calm) / 600
    assert 0.7 < share < 0.9 and set(calm) == set(pool)


@pytest.mark.parametrize("genre", ["jazz", "metal", "polka", "reggae", "balcanico78", "chitarrasola", "grunge", "psichedelico"])
def test_a_genre_with_its_own_language_keeps_it(genre):
    """Nei generi con i loro giri l'atmosfera sceglie fra quelli: non ne porta di estranei."""
    own = set()

    def walk(o):
        if isinstance(o, str):
            own.add(o)
        elif isinstance(o, dict):
            [walk(v) for v in o.values()]
        elif isinstance(o, (list, tuple)):
            [walk(v) for v in o]
    walk(q._PROG_POOLS[q._PROG_POOL_OF[genre]])
    walk(q.GENRES_DATA[genre]["prog"])
    walk([f["recipe"].get("prog") for f in q._GENRE_FLAVORS.get(genre, ()) if f["recipe"].get("prog")])
    walk({"jazz": q._STANDARD_BRIDGES, "metal": q._METAL_PROGS, "polka": q._PROG_POOLS["liscio"], "reggae": q._REGGAE_PROGS,
          "balcanico78": q._BALKAN_PROGS, "chitarrasola": q._GUITAR_PROGS}.get(genre, ()))
    for mood in q.GENRES_DATA[genre]["moods"]:
        for seed in range(12):
            assert set(q.resolve({"genre": genre, "mood": mood, "seed": seed})["prog"]) <= own, (mood, seed)


def test_the_same_choices_and_seed_still_give_the_same_chords():
    options = {"genre": "pop", "mood": "misteriosa" if "misteriosa" in q.GENRES_DATA["pop"]["moods"] else "tesa", "seed": 9}
    assert q.resolve(options)["prog"] == q.resolve(options)["prog"]
