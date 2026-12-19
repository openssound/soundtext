"""Lo ska (core.ska): il riff dei fiati apre il brano e torna nel ritornello, la strofa a botta e risposta, l'assolo che sale."""

import re

import pytest

from core import quicksong as q
from core.bigband import _melody_notes
from core.melody_generate import _Harmony
from core.rhythm_generate import ChordSpan
from core.ska import horns, ska_notes

MAJOR = [0, 2, 4, 5, 7, 9, 11]


def _chords(bars=8):
    return [ChordSpan(4.0 * k, 4.0, (0, 5, 7, 0)[k % 4], True, 4, None) for k in range(bars)]


def _notes(role, seed, bars=8):
    return ska_notes(_Harmony, _chords(bars), MAJOR, 0, 4.0 * bars, 4.0, 52, 84, 80, role, seed)[0]


@pytest.mark.parametrize("theme", range(8))
def test_the_phrases_start_in_different_places_and_the_second_verse_changes(theme):
    first, second = _notes("verse", theme * 8), _notes("verse", theme * 8 + 1)
    assert [n for n in first if n[0] < 8] == [n for n in second if n[0] < 8]      # la chiamata resta
    assert first != second
    starts = {min(s - 8 * k for s, _d, _p, _b in first if s >= 8 * k) for k in range(4)}
    assert len(starts) >= 2
    gaps = [b[0] - a[0] - a[1] for a, b in zip(first, first[1:])]
    assert sum(g >= 2 for g in gaps) >= 3                                          # i buchi per i fiati


@pytest.mark.parametrize("theme", range(8))
def test_the_solo_climbs_to_its_peak_near_the_end(theme):
    solo = _notes("solo", theme * 8, bars=16)
    mean = lambda a, b: sum(p for s, _d, p, _b in solo if a <= s < b) / sum(1 for s, *_ in solo if a <= s < b)
    assert mean(48, 64) > mean(0, 16) + 3
    peak = max(p for _s, _d, p, _b in solo)
    assert min(s for s, _d, p, _b in solo if p == peak) >= 32
    assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(solo, solo[1:]))


def test_the_horns_answer_in_the_gaps_of_the_verse():
    melody = "8: 90@ g*4 g*4 2e*4 4r | 8r | 90@ g*4 g*4 2e*4 4r | 8r"
    text = horns("verse", melody, _chords(4), MAJOR, 0, 16.0, 4.0, 8, 3, turn=1)
    sung = [(s, s + d) for s, d, _p, _v in _melody_notes(melody)]
    t, hits = 0.0, 0
    for token in re.findall(r"\d*\[[^\]]*\]|\S+", text.split(":", 1)[1]):
        if token.endswith("@"):
            continue
        length = int(re.match(r"\d*", token).group() or 1) / 2
        if "[" in token:
            hits += 1
            assert all(t + length <= a + 1e-6 or t >= b - 1e-6 for a, b in sung)
        t += length
    assert hits >= 3 and t == 16.0


def test_the_horns_open_with_the_riff_and_play_in_every_section():
    song = q.quick_song({"genre": "ska", "mood": "allegra", "duration": 110, "seed": 539538811})
    horn = song["choices"]["instruments"]["horn"]
    boxes = {}
    for name, body in re.findall(r'^Box %s "([^"]+)" \|\d+:\n(.*?)\n\n' % horn, song["text"] + "\n\n", re.S | re.M):
        boxes.setdefault(name, []).append(body)
    assert {"Intro", "Strofa", "Ritornello", "Assolo"} <= set(boxes)
    assert boxes["Strofa"][0] != boxes["Strofa"][1]
    assert boxes["Ritornello"][-1] != boxes["Ritornello"][0]                        # l'ultimo: il riff e le risposte
    assert boxes["Intro"][0].count("[") >= 8
