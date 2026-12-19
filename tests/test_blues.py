"""Il blues: la chitarra risponde nelle battute libere, il turnaround, l'assolo che cresce, lo stop e l'accordo finale insieme."""

import re

import pytest

from core import quicksong as q
from core.arrange import _parse as _read
from core.blues import blues_notes
from core.melody_generate import _Harmony
from core.rhythm_generate import ChordSpan

TWELVE = (0, 0, 0, 0, 5, 5, 0, 0, 7, 5, 0, 7)


def _parse(body):
    return _read(re.sub(r"^\s*swing=\d+ ", "", body).replace("|", " "))


def _notes(role, seed, minor=False):
    third = 3 if minor else 4
    chords = [ChordSpan(4.0 * k, 4.0, r, True, third if r != 7 else 4, 10) for k, r in enumerate(TWELVE)]
    scale = [0, 3, 5, 6, 7, 10] if minor else [0, 2, 3, 4, 7, 9]
    return blues_notes(_Harmony, chords, scale, 0, 48.0, 4.0, 50, 91, 84, role, seed)[0]


def _boxes(song, part):
    name = song["choices"]["instruments"][part]
    return [b for b in re.findall(r'^Box %s "[^"]+" \|\d+:\n(.*?)\n\n' % re.escape(name), song["text"] + "\n\n", re.S | re.M)]


def _sounding(body, a, b):
    return [i for i in _parse(body)[2] if not i.rest and a <= i.start < b]


@pytest.mark.parametrize("minor", [False, True])
@pytest.mark.parametrize("role", ["verse", "chorus", "end"])
def test_the_voice_leaves_two_bars_free_after_each_call(role, minor):
    for seed in range(8):
        notes = _notes(role, seed, minor)
        for a, b in ((8, 16), (24, 32)):
            assert not [n for n in notes if n[0] < b and n[0] + n[1] > a + 1e-6]
        assert all(50 <= n[2] <= 84 for n in notes)
        assert all(x[0] + x[1] <= y[0] + 1e-6 for x, y in zip(notes, notes[1:]))


def test_the_answer_stays_on_its_chords():
    """Alla nona e alla decima battuta le note sono della settima di quell'accordo: niente terza minore ribattuta sul maggiore."""
    for seed in range(8):
        for role in ("verse", "chorus"):
            for start, _dur, pitch, _b in _notes(role, seed, True):
                if 32 <= start < 40:
                    assert (pitch - TWELVE[int(start // 4)]) % 12 in (0, 3 if start >= 36 else 4, 7, 9, 10)


def test_the_solo_grows_and_the_second_one_starts_higher():
    for seed in range(8):
        for role in ("solo", "solo2"):
            notes = _notes(role, seed)
            top = max(n[2] for n in notes)
            assert 32 <= next(n[0] for n in notes if n[2] == top) < 48 or \
                max(n[2] for n in notes if 32 <= n[0] < 48) >= top - 3          # il culmine verso la fine
        mean = lambda role: sum(n[2] for n in _notes(role, seed) if n[0] < 16) / max(1, sum(1 for n in _notes(role, seed) if n[0] < 16))
        assert mean("solo2") > mean("solo")


@pytest.mark.parametrize("mood", ["tesa", "allegra"])
def test_the_band_answers_and_stops_together(mood):
    song = q.quick_song({"genre": "blues", "mood": mood, "duration": 90, "seed": 5, "compact": False})
    guitar = [b for b in _boxes(song, "comp") if _parse(b)[2][-1].end == 48]
    assert len(guitar) >= 2
    # la risposta: note singole dove la voce tace
    assert [i for i in _sounding(guitar[0], 8, 16) if not i.body.startswith("[")]
    for part in ("comp", "comp2", "bass"):
        last = _boxes(song, part)[-1]
        assert not _sounding(last, 41, 43), part                                # la voce da sola
        assert [i.start for i in _sounding(last, 43, 48)] == [43.5, 44], part   # il semitono sopra e la tonica
    voice = _boxes(song, "melody")[-1]
    assert _sounding(voice, 40, 43) and _sounding(voice, 44, 45)


def test_it_is_reproducible_and_fades_without_the_stop():
    options = {"genre": "blues", "mood": "tesa", "duration": 60, "seed": 3}
    assert q.quick_song(options)["text"] == q.quick_song(options)["text"]
    faded = q.quick_song({**options, "ending": "sfumato"})
    assert [i.start for i in _sounding(_boxes(faded, "comp")[-1], 43, 48)] != [43.5, 44]


def test_no_section_goes_back_to_the_rock_and_roll_shuffle():
    for options in ({"duration": 60, "ending": "sfumato"}, {"duration": 90, "form": "canzone"}, {"duration": 30}):
        song = q.quick_song({"genre": "blues", "mood": "tesa", "seed": 4, **options})
        assert song["choices"]["styles"]["comp"] == "chuck_guitar"
        for body in _boxes(song, "comp"):
            items = _parse(body)[2]
            beats = float(items[-1].end)
            assert sum(1 for i in items if not i.rest) <= 1.6 * beats and any(i.rest for i in items) or beats <= 4
