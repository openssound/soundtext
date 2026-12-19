"""Il cha-cha-cha: il montuno, il coro con la risposta dei fiati, il montuno con l'assolo, i tre colpi finali di tutti."""

import re

import pytest

from core import quicksong as q
from core.arrange import _parse as _read
from core.chacha import chacha_notes, three_hits
from core.melody_generate import _Harmony
from core.rhythm_generate import ChordSpan


def _parse(body):
    return _read(body.replace("|", " "))[2]


def _song(**options):
    return q.quick_song({"genre": "chacha", "mood": "allegra", "duration": 60, "seed": 5, "compact": False, "human": 0, **options})


def _boxes(song, part):
    name = song["choices"]["instruments"][part]
    out = {}
    for label, body in re.findall(r'^Box %s "([^"]+)" \|\d+:\n(.*?)\n\n' % re.escape(name), song["text"] + "\n\n", re.S | re.M):
        out.setdefault(label, []).append(body)
    return out


def _notes(role, seed, minor=False, bars=8):
    third = 3 if minor else 4
    roots = (0, 5, 7, 0) * (bars // 4)
    chords = [ChordSpan(4.0 * k, 4.0, r, True, 4 if r == 7 else third, 10 if r == 7 else None) for k, r in enumerate(roots)]
    scale = [0, 2, 3, 5, 7, 8, 11] if minor else [0, 2, 4, 5, 7, 9, 11]
    return chacha_notes(_Harmony, chords, scale, 0, 4.0 * bars, 4.0, 55, 91, 84, role, seed)[0]


@pytest.mark.parametrize("minor", [False, True])
@pytest.mark.parametrize("role", ["verse", "chorus", "solo", "end", "bridge"])
def test_the_melody_is_in_range_and_in_order(role, minor):
    for seed in range(16):
        notes = _notes(role, seed, minor)
        assert all(55 <= n[2] <= 84 for n in notes)
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:]))


def test_the_coro_leaves_the_horns_their_gap():
    for seed in range(0, 64, 8):
        notes = _notes("chorus", seed)
        for cell in range(4):
            assert not [n for n in notes if n[0] < 8 * cell + 7 and n[0] + n[1] > 8 * cell + 5 + 1e-6]
    song = _song()
    horn, voice = _boxes(song, "horn")["Ritornello"][0], _boxes(song, "melody")["Ritornello"][0]
    answers = [i for i in _parse(horn) if not i.rest]
    assert len(answers) >= 8
    for a in answers:                                                        # rispondono, o suonano il coro insieme al solista
        sung = [i for i in _parse(voice) if not i.rest and i.start < a.end and a.start < i.end]
        assert not sung or any(i.start == a.start for i in sung)


def test_the_second_verse_starts_the_same_and_goes_on_differently():
    assert any(_notes("verse", 8 * s) != _notes("verse", 8 * s + 1) for s in range(4))
    for s in range(8):
        first, second = _notes("verse", 8 * s), _notes("verse", 8 * s + 1)
        assert [n for n in first if n[0] < 8] == [n for n in second if n[0] < 8]


def test_the_piano_plays_a_syncopated_figure_in_every_section():
    for mood in ("allegra", "romantica", "nostalgica"):
        song = _song(mood=mood, duration=120)
        assert song["choices"]["styles"]["comp"] == "montuno"
        for label, bodies in _boxes(song, "comp").items():
            for body in bodies:
                starts = [i.start for i in _parse(body) if not i.rest]
                total = _parse(body)[-1].end
                assert sum(1 for s in starts if s % 1) >= 0.5 * len(starts) and max(i.end - i.start for i in _parse(body) if not i.rest) <= 1
                assert len(starts) >= total * 0.6, label


@pytest.mark.parametrize("mood", ["allegra", "romantica", "nostalgica"])
def test_everybody_ends_on_cha_cha_cha(mood):
    song = _song(mood=mood)
    assert song["choices"]["ending"] == "cadenza" and "tempo=" not in song["text"]
    for part in ("comp", "comp2", "bass", "horn"):
        items = _parse(_boxes(song, part)["Finale"][-1])
        total = items[-1].end
        assert [i.start - total for i in items if not i.rest and i.start >= total - 5] == [-5, -4.5, -4], part
    items = _parse(_boxes(song, "melody")["Finale"][-1])
    total = items[-1].end
    assert [i.start - total for i in items if not i.rest][-3:] == [-5, -4.5, -4]


def test_the_long_song_has_the_montuno_with_the_horns_coming_in_halfway():
    song = _song(duration=120)
    assert [s for s in song["sections"] if s["name"] == "Montuno" and s["role"] == "solo"]
    horn = _parse(_boxes(song, "horn")["Montuno"][0])
    total = horn[-1].end
    played = [i.start for i in horn if not i.rest]
    assert played and min(played) >= total / 2


def test_the_drums_have_the_guiro_and_the_two_open_congas():
    body = _boxes(_song(), "drums")["Ritornello"][0]
    items = _parse(body)
    assert any("guiro_long" in i.body for i in items) and any("guiro_short" in i.body for i in items)
    assert {3, 3.5} <= {float(i.start % 4) for i in items if "conga_open" in i.body}


def test_an_unreadable_part_is_left_alone_and_the_choices_of_the_user_win():
    assert three_hits("non si legge", ["c*4"] * 3, 16) is None
    song = _song(parts={"comp": {"style": "sustained"}})
    assert song["choices"]["styles"]["comp"] == "sustained"
    assert _song(ending="rallentando")["choices"]["ending"] == "rallentando"
    assert _song()["text"] == _song()["text"]
