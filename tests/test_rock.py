"""Il rock dei brani rapidi (core.rock): il riff, l'inno e la ballata che cresce."""

import pytest

from core import quicksong as q
from core.bigband import _melody_notes
from core.melody_generate import _Harmony
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan
from core.rock import RIFFS, _seven, band, drums, kind_of, riff_notes, riff_of, rock_notes

A_MINOR = _seven([9, 0, 2, 4], 9)


def _spans():
    return [ChordSpan(4.0 * k, 4.0, 9 if k % 4 < 3 else 7, True, 3 if k % 4 < 3 else 4) for k in range(8)]      # i-i-i-VII


def _sing(role, seed=8, lift=0, total=32.0):
    return rock_notes(_Harmony, _spans(), A_MINOR, 9, total, 4.0, 45, 88, 84, role, seed, lift)[0]


def _band(role, mood="tesa", **extra):
    c = {"mood": mood, "parts": {}, "seeds": {p: 3 for p in ("comp", "comp2", "bass", "drums")},
         "instruments": {"comp": "Distortion_Guitar", "comp2": "Rock_Organ", "bass": "Bass", "drums": "Drums", "melody": "Overdriven_Guitar"}}
    if mood == "malinconica":
        c["instruments"].update(comp="Clean_Guitar", comp2="Distortion_Guitar", pad="Rock_Organ")
    return band(c, {}, _spans(), role, A_MINOR, 9, 32.0, "normal", **extra)


def _starts(body):
    return [n[0] for n in _melody_notes(body)]


def test_the_mood_picks_one_of_the_three_ways():
    assert [kind_of({"mood": m}) for m in ("tesa", "allegra", "malinconica")] == ["riff", "inno", "ballata"]


def test_every_song_has_its_own_riff_and_it_stays_on_the_grid():
    assert len({riff_of(s)[0] for s in range(40)}) == len(RIFFS)
    for name, riff in RIFFS.items():
        ends = [a + d for a, d, _s in riff]
        assert all(e <= a for e, (a, _d, _s) in zip(ends, riff[1:])) and ends[-1] <= 32, name
        for at, dur, note in riff_notes(_spans(), 8, riff, A_MINOR):
            assert note % 12 in A_MINOR and 40 <= note <= 70 and at % 16 + dur <= 16 + 16, name


def test_the_voice_sings_short_phrases_and_leaves_room_for_the_answer():
    for seed in range(8, 80, 8):
        verse = sorted(_sing("verse", seed))
        gaps = [b[0] - (a[0] + a[1]) for a, b in zip(verse, verse[1:])]
        assert sum(1 for g in gaps if g >= 2.0) >= 2, seed


def test_the_second_verse_changes_and_the_chorus_is_higher_and_keeps_its_hook():
    assert _sing("verse", 8) != _sing("verse", 9)
    first, again = _sing("chorus", 8), _sing("chorus", 9)
    assert first != again and [n for n in first if n[0] < 16] == [n for n in again if n[0] < 16]      # il gancio resta, poi cambia
    mean = lambda notes: sum(n[2] * n[1] for n in notes) / sum(n[1] for n in notes)
    assert all(mean(_sing("chorus", s)) > mean(_sing("verse", s)) + 2 for s in range(8, 80, 8))


def test_the_solo_climbs_to_the_top():
    for seed in range(8, 80, 8):
        solo = sorted(_sing("solo", seed))
        assert max(n[2] for n in solo if n[0] >= 24) == max(n[2] for n in solo) and len(solo) >= 24, seed


def test_the_bass_doubles_the_riff_in_the_verse_and_the_kick_follows_it():
    parts = _band("verse")
    assert _starts(parts["bass"]) == [a / 4 for a, _d, _n in riff_notes(_spans(), 8, riff_of(3)[1], A_MINOR)]
    assert parts["drums"] and parts["comp"]


def test_the_ballad_grows_layer_by_layer():
    intro, verse = _band("intro", "malinconica"), _band("verse", "malinconica", turn=0)
    chorus, second = _band("chorus", "malinconica"), _band("verse", "malinconica", turn=1, opened=True)
    plays = lambda parts: {p for p, text in parts.items() if text}
    assert plays(intro) == {"comp", "bass"}
    assert "comp2" not in plays(verse) and "pad" not in plays(verse)
    assert "pad" in plays(second) and "comp2" not in plays(second)
    assert plays(chorus) == {"comp", "comp2", "pad", "bass", "drums"}


def test_the_drums_keep_the_backbeat_and_the_last_bar_rings():
    for seed in range(12):
        cells = drums(8, "chorus", seed, set(), "forte", 0, False, False, True)
        assert all("snare" in cells[16 * b + i][1] for b in range(7) for i in (4, 12)), seed
        assert drums(8, "end", seed, set(), "forte", 0, False, False, False, ring=True)[112][0] == 16


@pytest.mark.parametrize("mood", ("tesa", "allegra", "malinconica", "epica", "grintosa"))
def test_the_song_reads_back_with_plain_chords_and_a_solo(mood):
    for seed in (1, 2):
        song = q.quick_song({"genre": "rock", "mood": mood, "seed": seed, "bars": 56})
        assert "maj7" not in song["text"] and "m7" not in song["text"]
        assert any(s["role"] == "solo" for s in song["sections"])
        project = parse_project_text(song["text"], "x")
        for track in project.tracks:
            track.parsed_events(project.patterns, meter=project.meter())
