"""La chitarra jazz che accompagna sta sotto la melodia: il valore del genere, tarato sul pianoforte, non vale per lei."""

import re

import pytest

from core import quicksong as q


@pytest.mark.parametrize("genre", ["jazz", "swing"])
def test_the_rhythm_guitar_is_softer_than_the_piano_and_than_the_theme(genre):
    def loud(instrument, part):
        song = q.quick_song({"genre": genre, "mood": "allegra", "seed": 11, "duration": 45, "compact": False,
                             "parts": {"comp": {"instrument": instrument}}})
        assert song["choices"]["instruments"]["comp"] == instrument
        name = re.escape(q.part_track(song["choices"], part))
        boxes = re.findall(r'^Box %s "[^"]+" \|\d+:\n(.*?)\n\n' % name, song["text"] + "\n\n", re.S | re.M)
        found = [int(v) for box in boxes for v in re.findall(r"(\d+)@", box)]
        return sum(found) / len(found)
    assert loud("Jazz_Guitar", "comp") < 0.85 * loud("Piano", "comp")
    assert loud("Jazz_Guitar", "comp") < 0.85 * loud("Jazz_Guitar", "melody")
