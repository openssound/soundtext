"""Le linee bebop degli assoli jazz e dei temi veloci (core.bebop)."""

import random

import pytest

from core import bebop
from core.melody_generate import _Harmony
from core.melody_jazz import jazz_notes
from core.rhythm_generate import ChordSpan

MAJOR = [0, 2, 4, 5, 7, 9, 11]


def _section():
    """Re-7 Sol7 Domaj7 La-7 Sol7, due volte."""
    out = []
    for k in range(2):
        t = k * 16.0
        out += [ChordSpan(t, 4, 2, True, 3, 10), ChordSpan(t + 4, 4, 7, True, 4, 10), ChordSpan(t + 8, 4, 0, True, 4, 11),
                ChordSpan(t + 12, 2, 9, True, 3, 10), ChordSpan(t + 14, 2, 7, True, 4, 10)]
    return out


def _notes(role, seed, chords=None):
    return jazz_notes(_Harmony, chords or _section(), MAJOR, 0, 32.0, 4.0, 49, 84, 80, role, seed)[0]


@pytest.mark.parametrize("cells,good", [
    (bebop.MINOR, {0, 2, 3, 7, 9, 10}), (bebop.HALF_DIMINISHED, {0, 3, 6, 10}), (bebop.DIMINISHED, {0, 3, 6, 9}),
    (bebop.DOMINANT, {0, 2, 4, 7, 9, 10}), (bebop.ALTERED, {0, 1, 3, 4, 7, 8, 10}), (bebop.MAJOR, {0, 2, 4, 7, 9, 11})])
def test_every_formula_fills_its_chord_and_puts_the_chord_on_the_beat(cells, good):
    for size, group in cells.items():
        for cell in group:
            assert all(abs(a[0] + a[1] - b[0]) < 1e-6 for a, b in zip(cell, cell[1:])) and cell[-1][0] + cell[-1][1] == size
            assert all(p % 12 in good for s, _d, p in cell if s % 1 == 0), cell
            assert all(a[2] != b[2] for a, b in zip(cell, cell[1:])), cell


@pytest.mark.parametrize("role", ["solo/bop", "solo2/bop", "theme/bop/fast", "end/bop/fast", "bridge/bop/fast"])
def test_one_voice_in_range_without_wild_leaps(role):
    leaps = joined = 0
    for seed in range(40):
        notes = _notes(role, seed)
        assert notes == _notes(role, seed)
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:])) and notes[-1][0] + notes[-1][1] <= 32
        assert all(isinstance(p, int) and 49 <= p <= 80 for _s, _d, p, _b in notes)
        near = [abs(a[2] - b[2]) for a, b in zip(notes, notes[1:]) if b[0] - a[0] - a[1] < 0.1]
        joined, leaps = joined + len(near), leaps + sum(g > 7 for g in near)
    assert leaps / joined < 0.02


def test_the_solo_has_chromatic_notes_breathes_and_changes_from_song_to_song():
    chromatic = total = 0
    for seed in range(20):
        first, second = _notes("solo/bop", seed), _notes("solo2/bop", seed)
        for notes in (first, second):
            assert 36 <= len(notes) and sum(d for _s, d, _p, _b in notes) <= 30.5
            assert sum(1 for a, b in zip(notes, notes[1:]) if b[0] - a[0] - a[1] >= 0.5 - 1e-6) >= 2
            chromatic, total = chromatic + sum(p % 12 not in MAJOR for _s, _d, p, _b in notes), total + len(notes)
        assert first != second
    assert 0.08 <= chromatic / total <= 0.3                                     # il colore, non un'altra tonalita'
    assert len({tuple(p for _s, _d, p, _b in _notes("solo/bop", seed)) for seed in range(20)}) == 20


def test_the_altered_notes_only_on_a_dominant_that_resolves():
    dominant, tonic, other = ChordSpan(0, 4, 7, True, 4, 10), ChordSpan(4, 4, 0, True, 4, 11), ChordSpan(4, 4, 5, True, 4, 11)
    assert bebop.kind_of(dominant, tonic) is bebop.ALTERED
    assert bebop.kind_of(dominant, other) is bebop.kind_of(dominant, None) is bebop.DOMINANT


def test_the_line_reaches_the_landing_note_by_a_small_interval():
    harmony = _Harmony(_section(), MAJOR, 49, 80)
    for seed in range(20):
        line = bebop.line(harmony, set(MAJOR), 0.5, 8.0, 67, 49, 80, random.Random(seed), land=64)
        assert 0.5 <= line[0][0] <= 1.0 and line[-1][0] < 8 and 0 < abs(line[-1][2] - 64) <= 7


def test_strange_chords_do_not_stop_the_line():
    chords = [ChordSpan(0, 3, 2, False, 3, 9), ChordSpan(3, 1, 7, True, None, 10), ChordSpan(4, 1.5, 0, False, 4, None), ChordSpan(5.5, 6.5, 11, False, 3, 10),
              ChordSpan(12, 20, 5, True, 4, None)]
    for role in ("solo/bop", "solo2/bop", "theme/bop/fast", "bridge/bop/fast"):
        assert all(len(_notes(role, seed, chords)) >= 15 for seed in range(10))


def test_the_fast_theme_states_its_motto_twice_and_the_last_a_goes_home():
    for seed in range(12):
        theme, last = _notes("theme/bop/fast", seed), _notes("end/bop/fast", seed)
        rhythm = lambda a: [(s - a, d) for s, d, _p, _b in theme if a <= s < a + 8]
        assert rhythm(0) == rhythm(16) and rhythm(8) != rhythm(0)
        assert [n for n in theme if n[0] < 24] == [n for n in last if n[0] < 24]
        assert last[-1][2] == max(last)[2] and last[-1][0] == 29.5


def test_the_fast_songs_have_the_bebop_theme_and_the_slow_and_swing_ones_keep_theirs():
    from core.quicksong import _standard_role
    c = {"genre": "jazz", "meter": "4/4", "mood": "allegra", "bpm": 155}
    assert _standard_role(c, "verse") == "theme/bop/fast" and _standard_role({**c, "bpm": 120}, "verse") == "theme/bop"
    assert _standard_role({**c, "mood": "calma", "bpm": 145}, "solo") == "solo/bop/lyric"
    assert _standard_role({**c, "mood": "calma", "bpm": 145, "_turn": 1}, "solo") == "solo2/bop/lyric"
    assert _standard_role({**c, "genre": "swing"}, "solo") == "solo"
    assert _notes("theme/bop", 3) == _notes("theme", 3) and _notes("theme/bop/lyric", 3) == _notes("theme/lyric", 3)
