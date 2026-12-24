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


def _pitches(text):
    from core.bigband import _melody_notes
    return _melody_notes(text)


def test_the_riff_has_its_own_notes_over_the_low_string_and_the_same_rhythm():
    """Le note stoppate restano sulla tonica; gli accenti si muovono, con la seconda bemolle o la quinta diminuita. Il ritmo e' quello."""
    chords = [ChordSpan(4.0 * k, 4.0, 4, True, 3, None) for k in range(8)]
    for name, riff in metal.VERSE_RIFFS.items():
        plain, moving = (metal.bass(chords, 8, riff, MINOR, False, False, *extra) for extra in ((), (4, metal.LINES["cupo"][:2])))
        assert _attacks(plain)[0] != _attacks(moving)[0], name
        assert [t for t, _b in _attacks(plain)[0]] == [t for t, _b in _attacks(moving)[0]], name
        steps = {n[2] - 28 for n in _pitches(moving)}
        assert 0 in steps and steps & {1, 6}, (name, steps)


def test_the_dark_riffs_touch_the_flat_second_or_the_tritone():
    assert all(set(line) & {1, 6} for line in metal.LINES["cupo"])
    assert all(line[0] == 0 and len(line) == 5 for lines in metal.LINES.values() for line in lines)


@pytest.mark.parametrize("mood", ("oscura", "epica"))
def test_the_song_is_minor_has_a_solo_and_two_lead_guitars(mood):
    for seed in (1, 2, 3):
        song = q.quick_song({"genre": "metal", "mood": mood, "seed": seed, "bars": 56})
        assert song["key"].endswith("m") and any(s["role"] == "solo" for s in song["sections"])
        assert re.search(r"^Traccia \w+ \[Overdriven_Guitar\]:", song["text"], re.M)
        assert len(set(re.findall(r'^Box (\S+) "Ritornello"', song["text"], re.M))) == 5      # ritmica, basso, batteria, due soliste


def test_the_verse_theme_is_lower_than_the_chorus_and_pounds_the_tonic():
    notes = [n for seed in range(12) for n in metal_notes(_Harmony, _chords(8), MINOR, 0, 32.0, 4.0, 40, 88, 84, "verse", seed)[0]]
    assert sum(b[2] - a[2] in (0, 1, -1) for a, b in zip(notes, notes[1:])) / len(notes) > 0.3


def _rubs(theme, riff):
    """Le note del tema di almeno mezzo beat a un semitono da un accordo del riff che suona insieme."""
    from core.bigband import _events
    from core.rhythm_generate import pitch_to_midi
    hits = [(e.start, e.start + e.duration, [pitch_to_midi(n["letter"], n["octave"]) for n in e.items]) for e in _events(riff) if e.kind == "block"]
    return [n for n in _pitches(theme) for a, b, notes in hits
            if n[1] >= 0.5 and min(b, n[0] + n[1]) - max(a, n[0]) > 0.2 and any((n[2] - x) % 12 in (1, 11) for x in notes)]


def test_the_verse_theme_agrees_with_the_riff():
    riff = "16: e*2 e*2 2[e*2 b*2] e*2 e*2 2[a#*2 f*3] e*2 e*2 2[a*2 e*3] e*2 e*2 2[g*2 d*3]"
    theme = "8: 90@ 2b*4 a#*4 a*4 g*4 f*4 2e*4"
    fitted = metal.fit_theme(theme, riff, [4, 5, 7, 9, 10, 0, 2])
    assert _rubs(theme, riff) and not _rubs(fitted, riff)
    assert fitted.startswith("8: 90@ 2b*4 a#*4 a#*4 g*4")
    assert [n[0] for n in _pitches(fitted)] == [n[0] for n in _pitches(theme)]
    # la nota tenuta finisce dove arriva l'accordo che la urta, e le pause si sommano
    assert metal.fit_theme("8: 4e*4 4r", "16: 4e*2 2[f*2 c*3] 10r", [4, 5, 7]) == "8: 2e*4 6r"
    # quello che non si legge, e la volata a sedicesimi, restano
    for same in ("8: %Melodia | 8r", "16: e*4 f*4 g*4 a*4 12r"):
        assert metal.fit_theme(same, riff, [4, 5, 7, 9]) == same


@pytest.mark.parametrize("seed", range(12))
def test_the_chorus_closes_near_where_the_theme_has_arrived(seed):
    chords = [ChordSpan(4.0 * k, 4.0, (4, 2, 0, 11)[k % 4], True, (3, 4, 4, 4)[k % 4], None) for k in range(8)]
    notes = metal_notes(_Harmony, chords, [4, 6, 7, 9, 11, 0, 2], 4, 32.0, 4.0, 40, 88, 84, "chorus", seed)[0]
    first = next(i for i, n in enumerate(notes) if n[0] >= 28.0)
    assert abs(notes[first][2] - notes[first - 1][2]) <= 7


def test_the_two_lead_guitars_never_hold_a_second():
    from core.harmony_check import _sounding
    from core.project_io import parse_project_text
    for seed in (1006746829, 23768, 47525):
        song = q.quick_song({"genre": "metal", "mood": "tesa", "seed": seed, "duration": 90})
        project = parse_project_text(song["text"], "x")
        theme, voice = ([(float(t), float(t + d), n) for x in project.tracks if x.name == q.part_track(song["choices"], p) for t, d, n in _sounding(project, x)]
                        for p in ("melody", "harm"))
        assert voice and not [1 for a, b, n in theme for s, e, m in voice if min(b, e) - max(a, s) >= 0.9 and abs(n - m) in (1, 2)]
