"""Il punk (core.melody_punk): strofa quasi parlata, slogan con la risposta del coro, chitarra dritta, assolo corto."""

import re

import pytest

from core import quicksong as q
from core.melody_generate import _Harmony
from core.melody_punk import punk_notes
from core.rhythm_generate import ChordSpan

PENTATONIC = [0, 2, 4, 7, 9]


def _notes(role, seed, roots=(0, 5, 7, 0)):
    chords = [ChordSpan(4.0 * k, 4.0, roots[k % 4], True, 4, None) for k in range(8)]
    return punk_notes(_Harmony, chords, PENTATONIC, 0, 32.0, 4.0, 40, 79, 76, role, seed)[0]


@pytest.mark.parametrize("seed", range(8))
def test_the_verse_is_nearly_spoken_and_the_chorus_shouts_above_it(seed):
    verse, chorus, solo = (_notes(r, seed) for r in ("verse", "chorus", "solo"))
    mean = lambda notes: sum(n[2] for n in notes) / len(notes)
    assert max(p for _s, _d, p, _b in verse) - min(p for _s, _d, p, _b in verse) <= 12
    assert mean(chorus) >= mean(verse) + 3
    gaps = [b[0] - a[0] - a[1] for a, b in zip(verse, verse[1:])]
    assert sum(g >= 2.5 for g in gaps) == 3                                   # dopo ogni frase la band da sola
    assert verse[-1][2] % 12 == 0
    for k in range(3):                                                        # la risposta del coro: semiminime nella seconda battuta
        answer = [(s - 8 * k, d) for s, d, _p, _b in chorus if 8 * k + 4 <= s < 8 * k + 8]
        assert answer == [(4.0, 1.0), (5.0, 1.0)]
    for notes in (verse, chorus, solo):
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:]))
        assert all(40 <= p <= 76 for _s, _d, p, _b in notes)


def test_the_guitar_hammers_eighths_on_three_chords_and_the_solo_is_short():
    for mood, seed in (("allegra", 1309228188), ("tesa", 3)):
        song = q.quick_song({"genre": "punk", "mood": mood, "duration": 110, "seed": seed})
        assert [s["bars"] for s in song["sections"] if s["role"] == "solo"] in ([], [8])
        guitar = song["choices"]["instruments"]["comp"]
        assert guitar == "Distortion_Guitar"
        text = song["text"] + "\n\n"
        boxes = re.findall(r'^Box Distortion_Guitar "(?:Strofa|Ritornello)" \|\d+:\n(.*?)\n\n', text, re.S | re.M)
        patterns = re.findall(r"^Pattern %PowerChords\w*:\n(.*?)\n\n", text, re.S | re.M)
        assert boxes
        for body in boxes + patterns:
            assert not re.search(r"(?<![\w#*])\d*r\b|~", re.sub(r"3r \|\s*$", "|", body)), body      # salvo lo stop in fondo alla strofa
