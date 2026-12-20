"""Il rock'n'roll (core.rocknroll): il blues di dodici battute, la frase ripetuta, il ritornello gridato, lo stop-time."""

import re

import pytest

from core.melody_generate import _Harmony
from core.rhythm_generate import ChordSpan
from core.rocknroll import rocknroll_notes, sections, stop_time

C = 0
BLUES = [0, 2, 3, 4, 7, 9]


def _twelve_bars():
    plan = ((0, 4), (5, 2), (0, 2), (7, 1), (5, 1), (0, 1), (7, 1))
    out, t = [], 0.0
    for root, bars in plan:
        out.append(ChordSpan(t, 4.0 * bars, root, True, 4, 10))
        t += 4.0 * bars
    return out


def _notes(role, seed, turn=0):
    return rocknroll_notes(_Harmony, _twelve_bars(), BLUES, C, 48.0, 4.0, 44, 79, 75, role, 8 * seed + turn)[0]


@pytest.mark.parametrize("seed", range(8))
def test_the_verse_repeats_its_call_bends_it_on_the_four_and_leaves_room_to_the_band(seed):
    verse = _notes("verse", seed)
    calls = [[(s - 8 * k, d, p) for s, d, p, _b in verse if 8 * k <= s < 8 * k + 8] for k in range(4)]
    assert calls[0] == calls[1] == calls[3]                                   # sul I la frase torna identica
    assert [n[:2] for n in calls[2]] == [n[:2] for n in calls[0]]             # sul IV lo stesso ritmo
    assert all(p % 12 != 4 for s, d, p in calls[2] if s % 1 == 0)             # la terza maggiore stride con la settima del IV
    gaps = [b[0] - a[0] - a[1] for a, b in zip(verse, verse[1:])]
    assert sum(g >= 2.5 for g in gaps) >= 3
    assert verse[-1][2] % 12 == C and verse[-1][0] < 44                       # la tonica all'undicesima battuta, poi la band


@pytest.mark.parametrize("seed", range(8))
def test_the_second_verse_keeps_the_call_and_changes_its_end(seed):
    first, second = _notes("verse", seed), _notes("verse", seed, 1)
    assert [n for n in first if n[0] < 24] == [n for n in second if n[0] < 24]
    assert [n for n in first if n[0] >= 24] != [n for n in second if n[0] >= 24]


@pytest.mark.parametrize("seed", range(8))
def test_the_chorus_shouts_above_the_verse_and_the_solo_runs_in_eighths(seed):
    verse, chorus, solo = (_notes(r, seed) for r in ("verse", "chorus", "solo"))
    mean = lambda notes: sum(n[2] for n in notes) / len(notes)
    assert mean(chorus) >= mean(verse) + 3
    assert len(solo) > len(verse)
    for notes in (verse, chorus, solo):
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:]))
        assert all(44 <= p <= 75 for _s, _d, p, _b in notes)


def test_every_section_is_a_chorus_of_twelve_bars():
    names = ("i", "v", "c", "s", "e")
    for target in range(14, 260, 7):
        plan = sections(target, names)
        assert plan[0] == ("i", "intro", 4) and plan[-1] == ("e", "end", 4) and plan[-2][1] == "chorus"
        assert all(b == 12 for _n, _r, b in plan[1:-1])
        assert abs(sum(b for _n, _r, b in plan) - target) <= 6


def test_stop_time_leaves_only_the_first_beat_of_four_bars():
    body = "4: 80@ " + "c*2 e*2 g*2 a*2 " * 6
    out = stop_time(body)
    assert out.split()[:4] == ["4:", "88@", "c*2", "3r"]
    assert out.count("3r") == 4
    tied = "4: 80@ 20c*2 4r"
    assert stop_time(tied) == tied                                            # una nota a cavallo della quarta battuta resta


def test_the_song_is_a_major_twelve_bar_blues_with_stop_time_from_the_second_verse():
    from core import quicksong as q
    for mood in ("allegra", "tesa"):
        song = q.quick_song({"genre": "rocknroll", "mood": mood, "duration": 130, "seed": 5})
        assert not song["key"].endswith("m")
        assert all(s["bars"] == 12 for s in song["sections"] if s["role"] in ("verse", "chorus", "solo"))
        bass = re.findall(r'^Box Bass "Strofa" \|\d+:\n(.*?)\n\n', song["text"] + "\n\n", re.S | re.M)
        assert len(bass) >= 2
        assert not re.search(r"\b7r\b", bass[0])
        assert "7r" in bass[1] or "%" in bass[1]
