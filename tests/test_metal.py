"""Il metal: riff diversi per brano e per sezione (core.metal), col basso e la cassa che li seguono; il tema (core.melody_metal)."""

import re

import pytest

from core import metal
from core import quicksong as q
from core.melody_generate import _Harmony
from core.melody_metal import metal_notes
from core.rhythm_generate import ChordSpan

MINOR = [0, 1, 3, 5, 7, 8, 10]


def _chords(bars=8):
    return [ChordSpan(4.0 * k, 4.0, (0, 8, 10, 0)[k % 4], True, 3 if k % 4 in (0, 3) else 4, None) for k in range(bars)]


def _attacks(text):
    """I sedicesimi d'attacco di un testo «16:»."""
    t, out = 0, []
    for token in re.findall(r"\d*\[[^\]]*\]|\S+", text.split(":", 1)[1]):
        if token.endswith("@"):
            continue
        length = int(re.match(r"\d*", token).group() or 1)
        if not token.lstrip("0123456789").startswith("r"):
            out.append((t, token))
        t += length
    return out, t


def test_every_riff_is_a_full_bar():
    for table in (metal.VERSE_RIFFS, metal.CHORUS_RIFFS, metal.BRIDGE_RIFFS):
        for name, bars in table.items():
            assert all(len(b) == 16 and set(b) <= set("Xx-.37") and b[0] != "-" for b in bars), name


def test_the_songs_do_not_share_the_same_riff_and_the_sections_differ():
    plans = [metal.plan(s, s + 1000) for s in range(40)]
    assert len({p["verse"]["name"] for p in plans}) >= 6
    assert len({(p["verse"]["name"], p["verse"]["groove"], p["chorus"]["name"]) for p in plans}) >= 25
    for p in plans:
        assert len({p[k]["riff"] for k in ("verse", "chorus", "solo", "bridge")}) == 4
        assert p["verse"]["groove"] != p["chorus"]["groove"]


@pytest.mark.parametrize("name", sorted(metal.VERSE_RIFFS))
def test_bass_and_kick_follow_the_guitar(name):
    riff = metal.VERSE_RIFFS[name]
    guitar, total = _attacks(metal.guitar(_chords(), 8, riff, MINOR))
    bass, bass_total = _attacks(metal.bass(_chords(), 8, riff, MINOR))
    drums, drum_total = _attacks(metal.drums(8, riff, "riff", 1, fill_last=False))
    assert total == bass_total == drum_total == 128
    assert [t for t, _b in guitar] == [t for t, _b in bass]
    kicks = {t for t, body in drums if "kick" in body}
    played = {t for t, _b in guitar if t < 112 and t % 16 not in (4, 12)}       # l'ottava battuta ha il fill; sul 2 e sul 4 il rullante
    assert played <= kicks


def test_the_song_changes_the_rhythm_between_sections_and_a_chosen_style_stays():
    song = q.quick_song({"genre": "metal", "mood": "drammatica", "duration": 135, "seed": 201800371})
    bodies = {name: body for name, body in re.findall(r'^Box Distortion_Guitar "([^"]+)" \|\d+:\n(.*?)\n\n', song["text"] + "\n\n", re.S | re.M)}
    assert len({bodies[k] for k in ("Strofa", "Ritornello", "Assolo")}) == 3
    chosen = q.quick_song({"genre": "metal", "mood": "drammatica", "duration": 60, "seed": 5,
                           "parts": {"comp": {"style": "power_chords"}}})
    assert "%Riff" not in chosen["text"] and "%Riff" in song["text"]


@pytest.mark.parametrize("seed", range(8))
def test_the_theme_moves_with_the_chords_without_octave_breaks(seed):
    made = {r: metal_notes(_Harmony, _chords(16), MINOR, 0, 64.0, 4.0, 40, 88, 84, r, seed)[0] for r in ("verse", "chorus", "solo")}
    for notes in made.values():
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:]))
        assert all(40 <= p <= 84 for _s, _d, p, _b in notes)
        inside = [abs(b[2] - a[2]) for a, b in zip(notes, notes[1:]) if a[0] // 4 == b[0] // 4]
        assert max(inside) <= 9                                                  # dentro la battuta la linea non si spezza
        assert len({round(d, 3) for _s, d, _p, _b in notes}) >= 3
    mean = lambda notes: sum(n[2] for n in notes) / len(notes)
    assert mean(made["chorus"]) > mean(made["verse"]) + 2
    assert len(made["solo"]) > 1.3 * len(made["verse"])
