"""Il grunge dei brani rapidi (core.grunge): il riff, la voce bassa, il basso che guida la strofa, il salto fra piano e forte."""
import re
import statistics

import pytest

from core import grunge
from core import quicksong as q
from core.melody_generate import _Harmony
from core.rhythm_generate import ChordSpan


def _song(**options):
    return q.quick_song({"genre": "grunge", "mood": "malinconica", "seed": 3, "bars": 48, **options})


def _boxes(song, part):
    """{sezione: [testo, ...]} dei box di una parte, coi pattern scritti per esteso."""
    c = song["choices"]
    track = (c.get("tracks") or {}).get(part) or c["instruments"][part]
    patterns = {n: b.strip() for n, b in re.findall(r"Pattern (%\w+):\n(.*?)(?=\n\n|\Z)", song["text"], re.S)}
    out = {}
    for name, body in re.findall(r'Box %s "([^"]+)" \|\d+:\n(.*?)(?=\n\n|\Z)' % re.escape(track), song["text"], re.S):
        for _ in range(2):
            body = re.sub(r"%\w+", lambda m: re.sub(r"^\d+:\s*", "", patterns.get(m.group(0), m.group(0))), body)
        out.setdefault(name, []).append(" ".join(body.split()))
    return out


def _pitches(text):
    pcs = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
    return [pcs[n[0]] + n.count("#") + 12 * (int(o) + 1) for n, o in re.findall(r"([a-g]#?)\*(\d)", text)]


def _velocities(text):
    return [int(v) for v in re.findall(r"(\d+)@", text)]


CHORDS = [ChordSpan(4.0 * k, 4.0, root, third) for k, (root, third) in enumerate([(9, 3), (2, 3), (0, 4), (5, 4)] * 2)]
SCALE = [9, 11, 0, 2, 4, 5, 7]


def _notes(role, seed=8):
    return grunge.grunge_notes(_Harmony, CHORDS, SCALE, 9, 32.0, 4.0, 40, 88, 80, role, seed)[0]


def test_every_riff_has_sixteen_steps_accents_and_muted_strings():
    for name, riff in {**grunge.RIFFS, "ponte": grunge.BRIDGE}.items():
        for bar in riff:
            assert len(bar) == 16 and set(bar) <= set("Xx-.37un"), name
        assert "x" in riff[0] and riff[0] != riff[1], name
        assert any(sign == "X" and at % 4 for at, _d, sign in grunge._attacks(riff[0])) or name in ("strisciante", "cadente", "ponte", "pesante"), name


def test_songs_have_different_riffs_and_the_same_one_from_start_to_end():
    assert len({grunge.riff_of(seed)[0] for seed in range(40)}) == len(grunge.RIFFS)
    rhythm = lambda text: re.sub(r"\d+@|[a-g]#?\*\d| ", "", text.split("|")[0])
    for seed in (1, 2, 3):
        guitar = _boxes(_song(seed=seed), "comp")
        assert rhythm(guitar["Intro"][0]) == rhythm(guitar["Ritornello"][0]) == rhythm(guitar["Ritornello"][-1])


def test_the_riff_opens_alone_and_the_fill_brings_the_band_in():
    song = _song()
    for part in ("pad", "bass"):
        bars = _boxes(song, part)["Intro"][0].split("|")
        assert not _pitches(bars[0] + bars[1]) and _pitches(bars[2]), part
    drums = _boxes(song, "drums")["Intro"][0].split("|")
    assert "snare" not in drums[0] and drums[1].count("snare") >= 2 and "kick" in drums[2]


def test_the_verse_is_bass_drums_and_voice_then_the_clean_guitar():
    song = _song()
    assert "Strofa" not in _boxes(song, "comp") and "Strofa" not in _boxes(song, "pad")
    first, second = _boxes(song, "comp2")["Strofa"][:2]
    bars = first.split("|")
    assert not _pitches("".join(bars[:4])) and all(len(_pitches(b)) >= 5 for b in bars[4:8])
    assert all(len(_pitches(b)) >= 5 for b in second.split("|")[:8])


def test_the_chorus_is_louder_than_the_verse():
    for seed in (1, 2, 3):
        song = _song(seed=seed)
        drums = _boxes(song, "drums")
        assert statistics.mean(_velocities(drums["Ritornello"][0])) > statistics.mean(_velocities(drums["Strofa"][0])) + 5
        assert max(_velocities(_boxes(song, "comp")["Ritornello"][0])) > max(_velocities(_boxes(song, "comp2")["Strofa"][0])) + 15


def test_the_voice_is_low_and_the_verse_stays_on_few_notes():
    for seed in range(0, 64, 8):
        verse, chorus = _notes("verse", seed), _notes("chorus", seed)
        assert max(n[2] for n in chorus) <= 52 + 11 + 14 and max(n[2] for n in verse[:-6]) - min(n[2] for n in verse[:-6]) <= 12
        assert statistics.mean(n[2] for n in chorus) > statistics.mean(n[2] for n in verse) + 1
    for seed in (1, 2, 3):
        assert ".octave(1)" not in _song(seed=seed)["text"]


def test_the_chorus_hook_comes_back_and_the_second_verse_takes_another_road():
    for seed in range(0, 64, 8):
        rhythm = lambda notes, a: [(n[0] - a, n[1]) for n in notes if a <= n[0] < a + 4]
        chorus = _notes("chorus", seed)
        assert rhythm(chorus, 0.0) == rhythm(chorus, 8.0) == rhythm(chorus, 16.0)
        one, two = _notes("verse", seed), _notes("verse", seed + 1)
        assert [n[:3] for n in one if n[0] < 8] == [n[:3] for n in two if n[0] < 8] and one != two


def test_the_solo_twists_the_verse_an_octave_up():
    for seed in range(0, 64, 8):
        verse, solo = _notes("verse", seed), _notes("solo", seed)
        assert len(solo) > len(verse)
        assert statistics.mean(n[2] for n in solo) > statistics.mean(n[2] for n in verse) + 8


def test_the_bass_leads_the_verse_and_follows_the_riff_in_the_chorus():
    song = _song()
    bass = _boxes(song, "bass")
    assert len(set(_pitches(bass["Strofa"][0]))) >= 6 and "r" not in bass["Strofa"][0].replace("|", "").split()
    rhythm = lambda text: re.sub(r"\d+@|\[[^\]]*\]|[a-g]#?\*\d| ", "", text.split("|")[0])
    assert rhythm(bass["Ritornello"][0]) == rhythm(_boxes(song, "comp")["Ritornello"][0])


def test_the_solo_is_there_in_medium_and_long_songs():
    for bars in (48, 56, 80):
        for form in ("canzone", "ponte"):
            solos = [s["bars"] for s in _song(bars=bars, form=form)["sections"] if s["role"] == "solo"]
            assert solos and set(solos) == {8}, (bars, form)
    assert not [s for s in _song(bars=24)["sections"] if s["role"] == "solo"]


def test_the_song_ends_on_a_ringing_chord_in_time():
    song = _song()
    assert "tempo=" not in song["text"].split("Box ", 1)[1]
    for part in ("comp", "pad", "bass", "drums"):
        last = [b for b in _boxes(song, part)["Finale"][0].split("|") if b.strip()][-1]
        assert "16" in last and len(re.findall(r"[\[\s]?\w+#?\*\d|kick", last)) >= 1, part


@pytest.mark.parametrize("mood", ["tesa", "malinconica", "oscura", "epica", "grintosa"])
def test_the_voice_does_not_rub_against_the_guitars(mood):
    from core import harmony_check as hc
    from core.project_io import parse_project_text
    clashes = weighty = 0
    for seed in (1, 2):
        song = _song(mood=mood, seed=seed)
        project, melody = parse_project_text(song["text"], "x"), [song["choices"]["instruments"]["melody"]]
        clashes += len(hc.check_project(project, melody_tracks=melody))
        weighty += hc.weighty_notes(project, melody)
    assert clashes / weighty <= 0.08


def test_the_choices_of_the_user_stay():
    song = _song(parts={"bass": {"style": "root"}}, mood="tesa")
    assert song["choices"]["styles"]["bass"] == "root"
    assert "Assolo" not in _song(form="aaba")["text"].split("Box ")[0]
    assert _song(ending="sfumato")["choices"]["ending"] == "sfumato"


@pytest.mark.parametrize("variant", (1, 2, 3))
def test_the_variants_change_the_riff_and_keep_the_power_chords(variant):
    assert grunge.riff_of(5, variant)[0] != grunge.riff_of(5)[0]
    song = _song(variants=[0, variant, 0, 0, 0], mood="grintosa")
    chords = re.findall(r"\[([^\]]+)\]", "".join(_boxes(song, "comp")["Ritornello"]))
    for chord in chords:
        notes = sorted(_pitches(chord))
        assert all((n - notes[0]) % 12 in (0, 7) for n in notes), chord


def test_the_lead_guitar_has_accents_and_the_solo_runs():
    song = _song(mood="grintosa", bars=56)
    name = song["choices"]["instruments"]["melody"]
    loud = [int(v) for body in re.findall(r'^Box %s "[^"]+" \|\d+:\n(.*?)\n\n' % name, song["text"] + "\n\n", re.S | re.M) for v in re.findall(r"(\d+)@", body)]
    assert max(loud) < 127 and len(set(loud)) >= 4
    for seed in range(0, 64, 8):
        solo = _notes("solo", seed)
        assert sum(d <= 0.25 for _t, d, *_r in solo) >= 6
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(solo, solo[1:]))
