"""La new wave: il riff di synth, il basso a crome, la drum machine, la parte strumentale a strati e la chiusura netta."""

import re

import pytest

from core import quicksong as q
from core.arrange import _parse as _read
from core.melody_generate import _Harmony
from core.newwave import _scale_on, is_nervous, newwave_notes
from core.rhythm_generate import ChordSpan

PITCH = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def _parse(body):
    return _read(body.replace("|", " "))[2]


def _midi(item):
    return [PITCH[n] + (a == "#") + 12 * (int(o) + 1) for n, a, o in re.findall(r"\b([a-g])(#?)\*(\d)", item.body)]


def _sounding(body):
    return [i for i in _parse(body) if not i.rest]


def _song(**options):
    return q.quick_song({"genre": "newwave", "mood": "allegra", "bars": 56, "seed": 1, "form": "canzone", "compact": False, "human": 0, **options})


def _boxes(song, part):
    name = song["choices"]["instruments"][part]
    out = {}
    for label, body in re.findall(r'^Box %s "([^"]+)" \|\d+:\n(.*?)\n\n' % re.escape(name), song["text"] + "\n\n", re.S | re.M):
        out.setdefault(label, []).append(body)
    return out


def _pair():
    """(un brano acceso dritto, uno nervoso)."""
    songs = {}
    for seed in range(1, 30):
        c = q.resolve({"genre": "newwave", "mood": "allegra", "seed": seed, "bars": 56})
        songs.setdefault(is_nervous(c), seed)
    return _song(seed=songs[False]), _song(seed=songs[True])


def _notes(role, seed, minor=False, bars=8):
    roots = ((0, 3), (8, 4), (10, 4), (0, 3)) if minor else ((0, 4), (10, 4), (5, 4), (0, 4))
    chords = [ChordSpan(4.0 * k, 4.0, r, True, t, None) for k, (r, t) in enumerate(roots * (bars // 4))]
    scale = [0, 2, 3, 5, 7, 8, 10] if minor else [0, 2, 4, 5, 7, 9, 11]
    return newwave_notes(_Harmony, chords, scale, 0, 4.0 * bars, 4.0, 48, 96, 84, role, seed)[0]


@pytest.mark.parametrize("minor", [False, True])
@pytest.mark.parametrize("role", ["verse", "chorus", "solo", "end", "bridge"])
def test_the_melody_is_in_range_and_in_order(role, minor):
    for seed in range(16):
        for bars in (4, 8, 16):
            notes = _notes(role, seed, minor, bars)
            assert all(48 <= n[2] <= 84 and n[1] > 0 for n in notes)
            assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:])) and notes[-1][0] + notes[-1][1] <= 4 * bars + 1e-6


def test_the_scale_leaves_room_to_a_foreign_chord_note():
    major = [0, 2, 4, 5, 7, 9, 11]
    assert _scale_on([10, 2, 5], major) == [0, 2, 4, 5, 7, 10]               # il bVII: niente la ne' si contro il si bemolle
    assert _scale_on([0, 4, 7], major) == major


def test_the_verse_is_spoken_and_the_chorus_is_wide():
    for seed in range(0, 64, 8):
        verse, chorus = _notes("verse", seed), _notes("chorus", seed)
        mean = lambda notes: sum(n[1] for n in notes) / len(notes)
        assert mean(verse) < 0.75 < 0.95 < mean(chorus)
        assert max(n[2] for n in chorus) > max(n[2] for n in verse)
        second = _notes("verse", seed + 1)
        assert [n for n in verse if n[0] < 8] == [n for n in second if n[0] < 8] and verse != second


def test_songs_have_different_synth_riffs_and_the_riff_opens_the_song():
    riffs = set()
    for seed in range(1, 9):
        intro = _sounding(_boxes(_song(seed=seed, bars=24, key="C"), "comp2")["Intro"][0])
        assert intro[0].start < 2 and len(intro) >= 8
        riffs.add(str([(i.start, i.end) for i in intro if i.start < 16]))
    assert len(riffs) >= 3


def test_the_synth_answers_in_the_gaps_of_the_voice():
    for song in _pair():
        for synth, voice in zip(_boxes(song, "comp2")["Strofa"], _boxes(song, "melody")["Strofa"]):
            answers, sung = _sounding(synth), _sounding(voice)
            assert answers and not any(a.start < s.end and s.start < a.end for a in answers for s in sung)


def test_the_bass_drives_in_eighths_and_the_nervous_one_is_dry():
    straight, nervous = _pair()
    for label in ("Strofa", "Ritornello"):
        notes = _sounding(_boxes(straight, "bass")[label][0])
        assert len(notes) == 64 and all((i.end - i.start) * 2 == 1 for i in notes)
        assert len(_sounding(_boxes(nervous, "bass")[label][0])) == 40        # cinque colpi a battuta, il resto e' silenzio


def test_the_drum_machine_has_no_ghosts_and_no_delays():
    for options in ({"mood": "allegra"}, {"mood": "malinconica"}):
        song = _song(human=1, **options)
        drums = _boxes(song, "drums")
        assert "shift" not in "".join(sum(drums.values(), []))
        hits = [i for body in drums["Strofa"] + drums["Ritornello"] for i in _sounding(body) if "snare" in i.body]
        assert hits and min(i.velocity for i in hits) >= 85


def test_the_instrumental_section_is_built_one_instrument_at_a_time():
    for bars in (56, 80):
        song = _song(bars=bars)
        assert "Strumentale" in [s["name"] for s in song["sections"]] and "Assolo" not in song["text"]
        starts = []
        for part in ("drums", "bass", "comp2", "comp"):
            items = _parse(_boxes(song, part)["Strumentale"][0])
            starts.append(float(next(i.start for i in items if not i.rest) / items[-1].end))
        assert starts[0] == 0 and starts == sorted(starts) and len(set(starts)) == 4


def test_the_last_chorus_is_fuller():
    song = _song()
    drums, synth = _boxes(song, "drums")["Ritornello"], _boxes(song, "comp2")["Ritornello"]
    assert drums[-1].count("crash") > drums[0].count("crash") and "clap" in drums[-1] and "clap" not in drums[0]
    assert len(_sounding(synth[-1])) > len(_sounding(synth[0]))


@pytest.mark.parametrize("mood", ["allegra", "malinconica", "energica"])
def test_everybody_stops_on_the_same_hit(mood):
    song = _song(mood=mood, ending="cadenza")
    for part, _name in song["choices"]["instruments"].items():
        body = _boxes(song, part).get("Finale") if part in song["parts"] else None
        if not body or part == "harm":
            continue
        items = _parse(body[0])
        bar = items[-1].end * 3 / 4
        last = [i for i in items if not i.rest and i.end > bar]
        assert len(last) == 1 and last[0].start == bar and (last[0].end - bar) * 4 == items[-1].end / 4, part


def test_the_chosen_styles_win():
    song, plain = _song(parts={"bass": {"style": "walking"}, "drums": {"style": "bossa"}}), _song()
    for part in ("bass", "drums"):
        assert _boxes(song, part)["Strofa"] != _boxes(plain, part)["Strofa"]
    assert "rimshot" in _boxes(song, "drums")["Strofa"][0]


def test_the_strings_hold_the_harmony_under_the_verse():
    for mood in ("allegra", "malinconica"):
        song = _song(mood=mood)
        assert song["choices"]["instruments"]["pad"] == "Synth_Strings_1"
        items = _parse(_boxes(song, "pad")["Strofa"][0])
        assert not any(i.rest for i in items) and all(len(_midi(i)) >= 2 for i in items)


def test_the_dark_bass_sings_in_its_high_register():
    song = _song(mood="malinconica")
    notes = [m for i in _sounding(_boxes(song, "bass")["Strofa"][0]) for m in _midi(i)]
    assert min(notes) >= 33 and len(set(notes)) >= 6


def test_a_reopened_song_keeps_every_track():
    """In una sessione nuova (nessuno strumento registrato) il brano riletto ha tutte le sue tracce, anche i brani vecchi col
    Polysynth, che sparivano."""
    import os
    import subprocess
    import sys
    code = ("import sys; from core.project_io import parse_project_text\n"
            "p = parse_project_text(sys.stdin.read(), 'x')\n"
            "print(*sorted(t.name for t in p.tracks if t.clips))")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    song = _song()
    for text, names in ((song["text"], {song["choices"]["instruments"][p] for p in song["parts"]}),
                        ('ST: 2.6\nTempo: 120 BPM\nMetrica: 4/4\n\nPolysynth:\n\nBox Polysynth "Intro" |0:\n  4: c*4 d*4 e*4 f*4\n', {"Polysynth"})):
        done = subprocess.run([sys.executable, "-c", code], input=text, capture_output=True, text=True, cwd=root)
        assert set(done.stdout.split()) == names, done.stderr


def test_in_minor_the_voice_is_low_and_the_synth_is_above():
    for seed in range(0, 64, 8):
        assert max(n[2] for n in _notes("chorus", seed, minor=True)) < max(n[2] for n in _notes("chorus", seed))
    song = _song(mood="malinconica", key="Am")
    mean = lambda part, label: (lambda m: sum(m) / len(m))([n for i in _sounding(_boxes(song, part)[label][0]) for n in _midi(i)])
    assert mean("melody", "Strofa") < mean("comp2", "Strofa")
    assert ".octave(1)" not in q.quick_song({"genre": "newwave", "mood": "malinconica", "bars": 56, "seed": 1})["text"]


def test_the_dark_songs_have_toms_a_still_note_and_no_claps():
    for seed in range(1, 6):
        song = _song(mood="oscura", seed=seed, key="Am")
        drums = _boxes(song, "drums")
        assert drums["Strofa"][0].count("floor") >= 14 and "clap" not in "".join(drums["Ritornello"])
        held = [_midi(i) for i in _sounding(_boxes(song, "pad")["Strofa"][0])]
        assert sum(76 in notes for notes in held) >= len(held) / 2             # il mi, la quinta del tono, fermo sopra gli accordi


def test_the_bright_songs_often_dance_in_minor():
    modes = [q.resolve({"genre": "newwave", "mood": "allegra", "seed": seed, "bars": 56})["key"].endswith("m") for seed in range(1, 25)]
    assert 12 <= sum(modes) <= 21
    assert q.resolve({"genre": "newwave", "mood": "allegra", "seed": 1, "key": "G"})["key"] == "G"        # la tonalita' scelta resta


def test_the_low_voice_does_not_rub_against_the_band():
    """La voce bassa sta nell'ottava di archi, chitarra e synth: loro le fanno posto, senza semitoni veri."""
    from core import harmony_check as hc
    from core.project_io import parse_project_text
    clashes = weighty = 0
    for mood, seed in (("allegra", 2), ("malinconica", 4), ("oscura", 5), ("energica", 3)):
        song = _song(mood=mood, seed=seed, key="Am")
        project, melody = parse_project_text(song["text"], "x"), [song["choices"]["instruments"]["melody"]]
        clashes += len(hc.check_project(project, melody_tracks=melody))
        weighty += hc.weighty_notes(project, melody)
    assert clashes / weighty <= 0.04
