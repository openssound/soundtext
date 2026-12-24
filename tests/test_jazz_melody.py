"""Il tema, il ponte e l'assolo del jazz (core.melody_jazz) e l'assolo nell'ultimo giro dell'AABA."""

import re

import pytest

from core.melody_generate import _Harmony
from core.melody_jazz import jazz_notes
from core.rhythm_generate import ChordSpan

C = 0
MAJOR = [0, 2, 4, 5, 7, 9, 11]


def _section():
    """ii V I VI, due volte, con la chiusa sul I (otto battute in Do)."""
    out = []
    for k in range(2):
        t = k * 16.0
        out += [ChordSpan(t, 4, 2, True, 3, 10), ChordSpan(t + 4, 4, 7, True, 4, 10), ChordSpan(t + 8, 8, 0, True, 4, 11)]
    return out


def _notes(role, seed):
    return jazz_notes(_Harmony, _section(), MAJOR, C, 32.0, 4.0, 49, 84, 80, role, seed)[0]


@pytest.mark.parametrize("seed", range(8))
def test_the_theme_states_its_cell_twice_and_the_last_a_only_changes_the_close(seed):
    theme, last = _notes("theme", seed), _notes("end", seed)
    cells = [[(s - 8 * k, d) for s, d, _p, _b in theme if 8 * k <= s < 8 * k + 8] for k in range(4)]
    assert cells[0] == cells[1] and cells[2] != cells[0]                     # la cellula in sequenza, poi la linea
    assert [n for n in theme if n[0] < 24] == [n for n in last if n[0] < 24]
    assert last[-1][2] % 12 == C
    assert len({p for _s, _d, p, _b in theme}) >= 6                          # non gira intorno a tre note


@pytest.mark.parametrize("seed", range(8))
def test_the_bridge_is_higher_and_longer_and_the_solo_runs_in_eighths(seed):
    theme, bridge, solo = (_notes(r, seed) for r in ("theme", "bridge", "solo"))
    top = lambda notes: max(p for s, _d, p, _b in notes if s < 24)
    mean = lambda notes: sum(p for s, _d, p, _b in notes if s < 24) / sum(1 for n in notes if n[0] < 24)
    assert mean(bridge) > mean([n for n in theme if n[0] < 16])
    assert top(bridge) <= 80
    assert sum(1 for s, d, _p, _b in bridge if d >= 2) >= 3
    assert len(solo) > len(bridge) + 5
    assert sum(1 for n in solo if n[1] == 0.5) >= 0.6 * len(solo)


@pytest.mark.parametrize("role", ["theme", "end", "bridge", "solo"])
def test_one_voice_in_range_and_the_downbeat_on_a_chord_tone(role):
    for seed in range(8):
        notes = _notes(role, seed)
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:]))
        assert all(isinstance(p, int) and 49 <= p <= 80 for _s, _d, p, _b in notes)
        chords = {0: {2, 5, 9, 0, 4, 7}, 4: {7, 11, 2, 5, 9, 4}, 8: {0, 4, 7, 11, 2, 9}, 12: {0, 4, 7, 11, 2, 9}}      # con la nona e la sesta (l'undicesima sui minori)
        assert all(p % 12 in chords[int(s % 16)] for s, _d, p, _b in notes if s % 4 == 0)


def test_the_downbeat_is_not_always_the_third_or_the_seventh():
    """Misurato su 105 standard: sul primo tempo la fondamentale e' il 23 %, i colori il 19 %, la settima il 6 %. Prima 0, 0 e 30."""
    chords = {0: (2, 10), 4: (7, 10), 8: (0, 11), 12: (0, 11)}
    seen = [((p - chords[int(s % 16)][0]) % 12, chords[int(s % 16)][1]) for seed in range(30) for s, _d, p, _b in _notes("theme", seed) if s % 4 == 0]
    share = lambda test: sum(test(i, seventh) for i, seventh in seen) / len(seen)
    # qui la fondamentale conta poco: sul I con la settima maggiore starebbe a un semitono dalla settima, e non si usa
    assert share(lambda i, _s: i == 0) > 0 and share(lambda i, _s: i in (0, 2, 5, 9)) >= 0.15
    assert share(lambda i, seventh: i == seventh) <= 0.2


@pytest.mark.parametrize("genre", ["jazz", "swing"])
def test_the_last_chorus_is_a_solo_over_the_same_chords_and_the_theme_comes_back_at_the_bridge(genre):
    from core import quicksong as q
    song = q.quick_song({"genre": genre, "mood": "malinconica", "bars": 64, "form": "aaba", "seed": 4})
    roles = [s["role"] for s in song["sections"] if s["role"] not in ("break", "intro")]
    assert roles == ["verse", "verse", "bridge", "chorus", "solo", "solo", "bridge", "end"]
    name = song["choices"]["instruments"]["melody"]
    solos = re.findall(r'^Box %s "Assolo A" \|\d+:\n(.*?)\n\n' % name, song["text"] + "\n\n", re.S | re.M)
    assert len(solos) == 2 and solos[0] != solos[1]
    short = q.quick_song({"genre": genre, "mood": "malinconica", "bars": 32, "form": "aaba", "seed": 4})
    assert all(s["role"] != "solo" for s in short["sections"])               # un giro solo: e' tutto tema


@pytest.mark.parametrize("seed", range(8))
def test_the_quiet_theme_sings_in_long_notes(seed):
    quiet, plain = _notes("theme/lyric", seed), _notes("theme", seed)
    long_share = lambda notes: sum(d for _s, d, _p, _b in notes if d >= 1.5) / sum(d for _s, d, _p, _b in notes)
    assert long_share(quiet) >= 0.45 and len(quiet) <= len(plain) + 2
    peak = max(p for _s, _d, p, _b in quiet)
    assert any(16 <= s < 24 and p >= peak - 2 for s, _d, p, _b in quiet)      # il culmine alla terza cellula


@pytest.mark.parametrize("seed", range(8))
def test_the_solo_starts_from_the_head_of_the_theme_and_the_second_chorus_is_higher(seed):
    theme, first, second = (_notes(r, seed) for r in ("theme", "solo", "solo2"))
    assert [(s, d) for s, d, *_ in theme if s + d <= 4] == [(s, d) for s, d, *_ in first if s < 4][:len([n for n in theme if n[0] + n[1] <= 4])]
    mean = lambda notes: sum(p for _s, _d, p, _b in notes) / len(notes)
    assert mean(second) > mean(first)


def test_the_bridge_goes_elsewhere_and_the_a_is_a_standard():
    from core import quicksong as q
    from core.quicksong_data import _PROG_POOLS, _STANDARD_BRIDGES
    for seed in range(1, 9):
        for mood, mode in (("nostalgica", "minor"), ("allegra", "major")):
            verse, _chorus, bridge = q.resolve({"genre": "jazz", "mood": mood, "seed": seed})["prog"]
            assert bridge in _STANDARD_BRIDGES["major"] + _STANDARD_BRIDGES["minor"]
            assert verse in sum((list(p) for p in _PROG_POOLS["standard"].values()), []) + ["jazz_251", "minor_251"]
