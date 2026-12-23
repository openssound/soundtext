"""La big band: il tema a riff (core.melody_bigband), la sezione dei sassofoni a blocchi, i colpi degli ottoni e la cassa che
li sottolinea (core.bigband), il pianoforte rado."""

import re

import pytest

from core.bigband import add_kicks, block_below, brass_part, sax_section
from core.melody_bigband import RIFFS, chart_notes
from core.melody_generate import _Harmony
from core.rhythm_generate import ChordSpan

EB = 3


def _span(start, dur, root, third=4, seventh=None):
    return ChordSpan(start, dur, root, True, third, seventh)


def _a_section():
    """Il giro di un'A in Mib: I vi ii V, due volte (otto battute)."""
    out = []
    for k in range(2):
        t = k * 16.0
        out += [_span(t, 4, EB, 4, 11), _span(t + 4, 4, 0, 3, 10), _span(t + 8, 4, 5, 3, 10), _span(t + 12, 4, 10, 4, 10)]
    return out


SCALE = [(EB + s) % 12 for s in (0, 2, 4, 5, 7, 9, 11)]


def _notes(role, seed=3, chords=None):
    notes, _h, _starts, _pb = chart_notes(_Harmony, chords or _a_section(), SCALE, EB, 32.0, 4.0, 49, 82, 80, role, seed)
    return notes


@pytest.mark.parametrize("seed", range(8))
def test_the_theme_is_a_two_bar_riff_stated_three_times_with_the_last_bar_left_to_the_band(seed):
    notes = _notes("theme", seed)
    onsets = [[round(s - 8 * k, 3) for s, _d, _p, _b in notes if 8 * k <= s < 8 * k + 8] for k in range(3)]
    assert onsets[0] == onsets[1] == onsets[2]                              # lo stesso ritmo ogni volta
    assert tuple(onsets[0]) in {tuple(start for start, *_ in r) for r in RIFFS}
    for k in range(3):                     # nel riff c'e' il buco (un tempo e mezzo, come in core.bigband._gaps) per gli ottoni
        inside = sorted((s, s + d) for s, d, _p, _b in notes if 8 * k <= s < 8 * k + 8)
        ends = [8 * k] + [e for _s, e in inside]
        starts = [s for s, _e in inside] + [8 * k + 8]
        assert max(b - a for a, b in zip(ends, starts)) >= 1.5 - 1e-6
    assert not [n for n in notes if n[0] + n[1] > 28 + 1e-6]              # l'ottava battuta e' vuota


@pytest.mark.parametrize("seed", range(4))
def test_the_last_a_ends_on_the_tonic_held_through_the_last_bar(seed):
    cadence = _a_section()[:-1] + [_span(28, 4, EB, 4, 11)]                 # l'ultima battuta sulla tonica
    notes = _notes("end", seed, cadence)
    start, dur, pitch, _b = notes[-1]
    assert pitch % 12 == EB and start == 28.0 and dur == 4.0
    theme = _notes("theme", seed, cadence)
    assert [n for n in notes if n[0] < 24] == [n for n in theme if n[0] < 24]   # lo stesso riff delle altre A


def test_the_bridge_holds_guide_tones_and_climbs_back_to_the_a():
    chords = [_span(0, 8, 8, 4, 10), _span(8, 8, EB, 4, 10), _span(16, 8, 10, 4, 10), _span(24, 8, 10, 4, 10)]
    notes = _notes("bridge", 1, chords)
    for t0 in (0.0, 8.0, 16.0, 24.0):
        long_note = next(n for n in notes if n[0] in (t0, t0 - 0.5))   # la seconda frase di ogni coppia: anticipata
        assert (long_note[0] == t0) == (t0 in (0.0, 16.0))
        span = next(c for c in chords if c.start_beat <= t0 < c.start_beat + c.duration_beats)
        assert long_note[1] >= 2.5
        assert (long_note[2] - span.root_pc) % 12 in (span.third, span.seventh)     # terza o settima
    run = [p for s, _d, p, _b in notes if s >= 29.5]
    assert len(run) >= 3 and run == sorted(run)                             # le crome che salgono verso l'A


def test_block_voicings_are_close_and_use_the_diminished_chord_for_passing_notes():
    eb6 = _span(0, 4, EB, 4, None)
    assert block_below(67, eb6) == [63, 60, 58]                            # sol: mib, do, sib (Mib6 stretto)
    assert block_below(68, eb6, passing=True) == [65, 62, 59]             # lab di passaggio: diminuito
    ebmaj7 = _span(0, 4, EB, 4, 11)
    assert block_below(67, ebmaj7) == [63, 60, 58]                         # sull'accordo maggiore la sesta, non la settima
    assert block_below(62, ebmaj7) == [58, 55, 51]                         # se la settima e' la melodia, resta
    f9 = _span(0, 4, 5, 3, 10)
    assert 65 not in block_below(67, f9)                                   # sopra la nona niente fondamentale
    for top in range(60, 80):
        voices = block_below(top, _span(0, 4, 10, 4, 10))
        assert len(voices) == 3 and all(top - 12 < v < top for v in voices)


def test_the_sax_section_plays_three_voices_under_every_note_of_the_theme():
    text = sax_section("8: 90@ g*4 r 2a#*4 4r | 8r |", _a_section(), 8.0, 49)
    assert text == "8: 73@ [a#*3 c*4 d#*4] r 73@ 2[c*4 d#*4 g*4] 12r"       # Mib6 a blocchi sotto il sol e sotto il sib
    assert all(len(chord.split()) == 3 for chord in re.findall(r"\[([^\]]+)\]", text))


def test_brass_answer_in_the_gaps_of_the_riff_and_shout_the_last_a():
    from core.bigband import _melody_notes
    theme = "8: " + " ".join("90@ g*4 r 2a#*4 2r a#*4 r" + " 8r" for _ in range(4))
    melody = _melody_notes(theme)
    text, hits = brass_part("chorus", theme, _a_section(), 32.0, 4.0, 1)
    assert hits
    for t in hits:
        assert not any(s - 1e-6 <= t < s + d - 1e-6 for s, d, _p, _v in melody)     # mai sopra una nota del riff
    tops = [max((int(o) + 1) * 12 + "c d ef g a b".index(n[0]) + n.count("#") for n, o in re.findall(r"([a-g]#?)\*(\d)", ch))
            for ch in re.findall(r"\[([^\]]+)\]", text)]
    assert 70 <= min(tops) and max(tops) <= 81                        # la prima tromba fra il la#4 e il la5
    shout, shout_hits = brass_part("end", theme, _a_section(), 32.0, 4.0, 1)
    assert shout.count("[") == len(melody)                                 # tutti gli ottoni sul ritmo del riff
    run = "8: 90@ g*4 a*4 a#*4 c*5 2d*5 2r 8r 8r 8r"                       # la cassa: chi apre la frase e le note lunghe
    assert brass_part("end", run, _a_section(), 16.0, 4.0, 1)[1] == [0.0, 2.0]
    assert max(map(int, re.findall(r"(\d+)@", shout))) > max(map(int, re.findall(r"(\d+)@", text)))   # piu' forte
    intro, intro_hits = brass_part("intro", None, _a_section()[:4], 16.0, 4.0, 1)
    assert intro_hits[:2] == [0.0, 1.5] and intro_hits[-3:] == [12.0, 13.0, 14.0]   # il charleston, poi tre colpi
    bridge, bridge_hits = brass_part("bridge", theme, _a_section(), 32.0, 4.0, 1)  # il ponte: le risposte, piu' piano
    assert bridge_hits and not any(s - 1e-6 <= t < s + d - 1e-6 for t in bridge_hits for s, d, _p, _v in melody)
    assert max(map(int, re.findall(r"(\d+)@", bridge))) < max(map(int, re.findall(r"(\d+)@", text)))
    solo, solo_hits = brass_part("solo", None, _a_section(), 32.0, 4.0, 1)        # l'assolo: i riff di sottofondo, piano
    assert solo_hits and all(t % 8 >= 4 for t in solo_hits)                       # nella seconda battuta di ogni coppia
    assert max(map(int, re.findall(r"(\d+)@", solo))) < max(map(int, re.findall(r"(\d+)@", bridge)))
    assert brass_part("break", theme, _a_section(), 32.0, 4.0, 1) is None


def test_the_kick_drum_catches_the_brass_hits():
    drums = "8T: 80@ ride 2r 70@ [ride hihat_pedal] 2r 80@ ride 2r 70@ [ride hihat_pedal] 2r"
    out = add_kicks(drums, [0.0, 1.5])
    assert out.startswith("8T: 80@ [ride kick]")                          # il piatto resta al suo volume
    assert "kick" in out.split("[ride hihat_pedal]")[1]                    # il levare del due: l'ultima terzina
    assert add_kicks("non e' batteria", [0.0]) == "non e' batteria"


def test_a_big_band_song_has_the_riff_the_section_the_brass_answers_and_a_sparse_piano():
    from core import quicksong as q
    song = q.quick_song({"genre": "bigband", "mood": "allegra", "seed": 7, "duration": 90})
    text, inst = song["text"], song["choices"]["instruments"]
    assert song["choices"]["styles"]["comp2"] == "piano_fills"
    assert inst["harm"] in ("Alto_Sax", "Tenor_Sax", "Baritone_Sax")
    section = re.search(r'Box %s "A" \|\d+:\n(.*?)\n\n' % inst["harm"], text, re.S).group(1)
    chords = re.findall(r"\[([^\]]+)\]", section)
    assert len(chords) >= 10 and all(2 <= len(c.split()) <= 3 for c in chords)
    assert re.search(r'Box %s "B" \|' % inst["harm"], text)                # la sezione anche nel ponte
    brass_a = re.search(r'Box %s "A" \|\d+:\n(.*?)\n\n' % inst["horn"], text, re.S).group(1)
    assert "8r" in brass_a                                                  # risponde: non un tappeto
    piano = re.search(r'Box Piano "A" \|\d+:\n(.*?)\n\n', text, re.S).group(1)
    assert len(re.findall(r"\[|[A-G][#b]?m?7", piano)) <= 16               # al piu' due accordi a battuta
    assert "kick" in re.search(r'Box Drums "Intro" \|\d+:\n(.*?)\n\n', text, re.S).group(1)


def test_the_basie_ending_rests_three_beats_with_the_piano_plinks_then_the_band_hits_on_four():
    from core.bigband import basie_ending
    band = basie_ending("8: 90@ 8a*4 99@ 8[g*4 a#*4 c*5 d#*5]", 8.0, 4.0)
    assert band == "8: 90@ 8a*4 6r 112@ 2[g*4 a#*4 c*5 d#*5]"                # tre tempi di silenzio, il colpo sul quattro
    piano = basie_ending("8: 8r 107@ [d*4 g*4 a#*4] 2r 113@ 2[d*4 g*4 a#*4] 3r", 8.0, 4.0, 2, "minor", plinks=True)
    assert piano == "8: 8r 72@ a*5 r 72@ c*6 r 72@ d*6 r 112@ 2[d*4 g*4 a#*4]"   # plink plink plink (la do re acuti in re minore)
    assert basie_ending("16: 80@ ride 15r 106@ [crash kick] 15r", 8.0, 4.0).endswith("12r 112@ 4[crash kick]")
    assert basie_ending("8: 8r 4r 8d*5 4r", 12.0, 4.0) == "8: 8r 4r 8d*5 4r"   # una nota che scavalca il barline: com'era


def test_the_baritone_doubles_the_lead_an_octave_or_two_below():
    from core.bigband import baritone
    assert baritone("8: 90@ d*5 r 2g*5 4r", 4.0) == "8: 72@ d*4 r 72@ 2g*4 4r"
    assert baritone("8: 90@ 8b*5", 4.0, 49, 69) == "8: 72@ 8b*3"                   # il si4 sarebbe troppo alto: due ottave


def test_a_two_chorus_chart_solos_on_the_first_two_a_and_the_theme_comes_back_at_the_bridge():
    from core.quicksong import _chart_sections
    roles = [r for _n, r, _b in _chart_sections(68)]
    assert roles == ["intro", "chorus", "chorus", "bridge", "chorus", "solo", "solo", "bridge", "end"]
