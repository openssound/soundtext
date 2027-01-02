"""«Da audio a brano» (core.audio_song), su un piccolo brano sintetizzato qui: se ne conoscono tutte le note."""

import numpy as np
import pytest

from core import audio_song as song
from core.audio_song import (BASS, COMP, DRUMS, HARMONY, MELODY, PARTS, SongAnalysis, SongChoices, SongChord, SongNote,
                             SongOptions)
from core.project_io import load_project_file, project_to_text, save_project_file

RATE, TEMPO = 44100, 120.0
STEP = 15 / TEMPO
BARS = 6
# un accordo per battuta: fondamentale del basso, note dell'accompagnamento
SONG_CHORDS = [(36, (52, 55, 60)), (45, (52, 57, 60)), (41, (53, 57, 60)), (43, (50, 55, 59))]
TUNE = [(0, 4, 76), (4, 4, 79), (8, 6, 74), (16, 4, 72), (20, 4, 76), (24, 6, 69), (32, 4, 72), (36, 4, 77), (40, 6, 81),
        (48, 4, 79), (52, 4, 74), (56, 6, 71)]


def bass_notes():
    return {(bar * 16 + a, SONG_CHORDS[bar % 4][0]) for bar in range(BARS) for a in (0, 8)}


def melody_notes():
    return {(a + 64 * turn, pitch) for turn in range(2) for a, _length, pitch in TUNE if a + 64 * turn < BARS * 16}


def drum_hits():
    return ({(bar * 16 + a, "kick") for bar in range(BARS) for a in (0, 8)}
            | {(bar * 16 + a, "snare") for bar in range(BARS) for a in (4, 12)}
            | {(bar * 16 + a, "hihat") for bar in range(BARS) for a in range(0, 16, 2)})


def make_audio(shift=0.0, before=0.0):
    """Il brano, scordato di 'shift' semitoni e con 'before' secondi di silenzio davanti."""
    out = np.zeros(int((BARS * 16 * STEP + 0.5) * RATE))
    noise = np.random.default_rng(1).normal(size=RATE)

    def add(step, sound):
        a = int(step * STEP * RATE)
        out[a:a + len(sound)] += sound[:len(out) - a]

    def tone(pitch, length, volume, fall):
        t = np.arange(int(length * STEP * RATE)) / RATE
        hz = 440 * 2 ** ((pitch + shift - 69) / 12)
        envelope = np.minimum(1, t / 0.005) * np.minimum(1, (t[-1] - t) / 0.02) * np.exp(-t / fall)
        return volume * envelope * sum(np.sin(2 * np.pi * hz * k * t) / k ** 1.2 for k in range(1, 9))

    for bar in range(BARS):
        root, chord = SONG_CHORDS[bar % 4]
        for a in (0, 8):
            add(bar * 16 + a, tone(root, 7, 0.35, 1.0))
        for a in (4, 12):
            for pitch in chord:
                add(bar * 16 + a, tone(pitch, 3, 0.1, 0.5))
    for turn in range(2):
        for a, length, pitch in TUNE:
            if a + 64 * turn < BARS * 16:
                add(a + 64 * turn, tone(pitch, length, 0.3, 3.0))
    t = np.arange(int(0.2 * RATE)) / RATE
    kick = 0.9 * np.sin(2 * np.pi * (50 * t + 6 * (1 - np.exp(-t / 0.02)))) * np.exp(-t / 0.05)
    snare = (0.25 * noise[:len(t)] + 0.25 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t / 0.04)
    high = np.diff(noise[:len(t) + 2], n=2) * 0.06 * np.exp(-t / 0.015)
    for step, name in drum_hits():
        add(step, {"kick": kick, "snare": snare, "hihat": high}[name])
    return np.concatenate([np.zeros(int(before * RATE)), out]).astype(np.float32)


@pytest.fixture(scope="module")
def analysis():
    return song.analyze_song(make_audio(), RATE, SongOptions(TEMPO, 0.0))


def found(notes, part):
    return {(n.step, n.name or n.pitch) for n in notes[part]}


def score(mine, true):
    return 2 * len(mine & true) / max(1, len(mine) + len(true))


# ---- l'analisi

def test_finds_the_parts_of_a_simple_song(analysis):
    notes = song.select_notes(analysis)
    assert analysis.steps == BARS * 16
    assert score(found(notes, BASS), bass_notes()) >= 0.9
    assert score(found(notes, MELODY), melody_notes()) >= 0.9
    assert score(found(notes, DRUMS), drum_hits()) >= 0.9
    assert [(c.root, c.quality) for c in analysis.chords[:8:2]] == [(0, ""), (9, "m"), (5, ""), (7, "")]
    low, high = analysis.melody_range
    assert high - low >= 12 and all(low <= n.pitch <= high for n in notes[MELODY])


def test_an_out_of_tune_recording_gives_almost_the_same_notes(analysis):
    shifted = song.analyze_song(make_audio(shift=1 / 3), RATE, SongOptions(TEMPO, 0.0))
    assert shifted.tuning == pytest.approx(1 / 3, abs=0.06)
    for part in (MELODY, BASS, DRUMS):
        assert score(found(shifted.notes, part), found(analysis.notes, part)) >= 0.9


def test_the_sampling_rate_and_the_start_do_not_change_the_notes(analysis):
    audio = make_audio(before=0.7)
    half = audio[:len(audio) // 2 * 2].reshape(-1, 2).mean(1)
    stereo = np.stack([half, half], 1)
    other = song.analyze_song(stereo, RATE // 2, SongOptions(TEMPO, 0.7))
    for part in (MELODY, BASS):
        assert score(found(other.notes, part), found(analysis.notes, part)) >= 0.9


def test_finds_the_tempo_and_the_first_beat():
    tempo, start, regular = song.estimate_tempo(make_audio(before=0.3), RATE)
    assert tempo == pytest.approx(TEMPO, abs=0.5)
    beat = 60 / TEMPO
    assert abs((start - 0.3 + beat / 2) % beat - beat / 2) < 0.04
    assert regular > song.UNSURE_TEMPO


def test_an_irregular_beat_is_uncertain():
    rng = np.random.default_rng(3)
    audio = np.zeros(RATE * 12, np.float32)
    for at in np.cumsum(rng.uniform(0.15, 0.9, 40)):
        a = int(at * RATE)
        if a + 2000 < len(audio):
            audio[a:a + 2000] += rng.normal(size=2000) * np.exp(-np.arange(2000) / 400)
    assert song.estimate_tempo(audio, RATE)[2] < song.UNSURE_TEMPO


@pytest.mark.parametrize("audio", [np.zeros(RATE * 10, np.float32), np.zeros(0, np.float32), np.full((RATE * 5, 2), 1e-5, np.float32)])
def test_silence_gives_a_message(audio):
    with pytest.raises(song.AudioSongError, match="Non sento musica"):
        song.analyze_song(audio, RATE)


@pytest.mark.parametrize("options", [SongOptions(), SongOptions(TEMPO, 0.0)])
def test_a_short_recording_gives_a_message(options):
    for seconds in (0.01, 1.5):
        with pytest.raises(song.AudioSongError, match="almeno due battute"):
            song.analyze_song(make_audio()[:int(seconds * RATE)], RATE, options)


def test_the_analysis_can_be_cancelled():
    parts = []

    def progress(part):
        parts.append(part)
        return part < 0.2

    with pytest.raises(song.AnalysisCancelled):
        song.analyze_song(make_audio(), RATE, SongOptions(TEMPO, 0.0), progress)
    assert parts == sorted(parts) and len(parts) >= 2


# ---- le scelte

def small(**more):
    """Un'analisi scritta a mano."""
    comp = [SongNote(i * 2, 2, pitch, certainty=1 - k / 20) for k, (i, pitch) in
            enumerate((i, p) for i in range(10) for p in (60, 64))]
    notes = {MELODY: [SongNote(0, 4, 60), SongNote(4, 4, 79), SongNote(14, 6, 84)], COMP: comp, BASS: [SongNote(0, 8, 36)],
             DRUMS: [SongNote(0, 1, 0, 90, "kick"), SongNote(0, 1, 0, 90, "hihat"), SongNote(4, 1, 0, 80, "snare")]}
    return SongAnalysis(**{**dict(tempo=100.0, start=0.0, tempo_certain=True, tuning=0.0, steps=32, chords=[SongChord(0, "")] * 4,
                                  notes=notes, melody_range=(60, 84)), **more})


def test_the_slider_only_changes_the_accompaniment():
    a = small()
    all_, few = (song.select_notes(a, SongChoices(amount)) for amount in (100, 0))
    assert found(few, COMP) < found(all_, COMP)
    assert len(all_[COMP]) == 20 and len(few[COMP]) == 7
    assert min(n.certainty for n in few[COMP]) > max(n.certainty for n in all_[COMP] if n not in few[COMP])
    for part in (MELODY, BASS, DRUMS):
        assert few[part] == all_[part] == a.notes[part]


def test_the_slider_on_a_real_analysis(analysis):
    sizes = []
    for amount in (0, 35, 70, 100):
        sizes.append(found(song.select_notes(analysis, SongChoices(amount)), COMP))
    assert sizes[0] < sizes[1] < sizes[2] < sizes[3]


def test_notes_chosen_by_hand_stay_when_the_slider_moves():
    a = small()
    least, best = a.notes[COMP][-1], a.notes[COMP][0]
    by_hand = {(COMP, *least.key): True, (COMP, *best.key): False, (MELODY, 4, 79): False, (DRUMS, 0, "kick"): False}
    for amount in (0, 50, 100):
        notes = song.select_notes(a, SongChoices(amount, by_hand=by_hand))
        assert least in notes[COMP] and best not in notes[COMP]
        assert found(notes, MELODY) == {(0, 60), (14, 84)}
        assert found(notes, DRUMS) == {(0, "hihat"), (4, "snare")}


def test_a_corrected_chord_moves_the_foreign_notes():
    notes = song.select_notes(small(), SongChoices(100, chords={0: (9, "m"), 1: (0, "m")}))
    assert {p for a, p in found(notes, COMP) if a < 8} == {60, 64}          # Do e Mi stanno anche in La minore
    assert {p for a, p in found(notes, COMP) if 8 <= a < 16} == {60, 63}
    assert {p for a, p in found(notes, COMP) if a >= 16} == {60, 64}


def test_the_melody_stays_in_the_chosen_range():
    notes = song.select_notes(small(), SongChoices(melody_range=(62, 74)))
    assert [n.pitch for n in notes[MELODY]] == [72, 67, 72]
    assert [n.pitch for n in song.select_notes(small(), SongChoices(melody_range=(61, 68)))[MELODY]] == [67]


def test_the_high_sound_of_the_drums():
    assert found(song.select_notes(small(), SongChoices(high_sound="tambourine")), DRUMS) == {
        (0, "kick"), (0, "hihat"), (0, "tambourine"), (4, "snare")}
    for name in song.HIGH_SOUNDS:
        project = song.build_project(small(), song.select_notes(small(), SongChoices(high_sound=name)))
        assert project.tracks[-1].parsed_events({})


# ---- il brano

def heard(project, name):
    from core.song_trial import notes_of_events
    track = project.find_track(name)
    return [(n.start * 4, n.duration * 4, n.pitch) for n in notes_of_events(track.parsed_events(project.patterns), track.instrument)]


def test_the_song_has_the_chosen_notes():
    a = small()
    project = song.build_project(a, song.select_notes(a), name="Prova")
    assert [t.name for t in project.tracks] == ["Melodia", "Accompagnamento", "Accordi", "Basso", "Batteria"]
    assert heard(project, "Melodia") == [(0, 4, 60), (4, 4, 79), (14, 6, 84)]           # l'ultima passa la stanghetta
    assert project.tempo_bpm == 100 and project.name == "Prova"
    only = song.build_project(a, song.select_notes(a), {BASS: "Acoustic_Bass"})
    assert [(t.name, t.instrument.name) for t in only.tracks] == [("Basso", "Acoustic_Bass")]


def test_same_choices_same_text_and_the_file_reopens_equal(analysis, tmp_path):
    audio = make_audio()
    before = audio.copy()
    again = song.analyze_song(audio, RATE, SongOptions(TEMPO, 0.0))
    assert np.array_equal(audio, before)
    texts = [project_to_text(song.build_project(a, song.select_notes(a), name="Ricavato")) for a in (analysis, again)]
    assert texts[0] == texts[1]
    project = song.build_project(analysis, song.select_notes(analysis), name="Ricavato")
    path = str(tmp_path / "Ricavato.st")
    save_project_file(project, path)
    opened = load_project_file(path)
    assert project_to_text(opened) == texts[0] and not opened.skipped_lines
    for part, track in zip(PARTS, opened.tracks):
        assert len(track.parsed_events(opened.patterns)) > 1, part


def test_empty_parts_still_make_a_song():
    a = small(notes={part: [] for part in PARTS})
    project = song.build_project(a, song.select_notes(a))
    assert len(project.tracks) == 5 and not heard(project, "Melodia")


def test_volumes_follow_the_role_of_each_part():
    """Con tutti i volumi a 100 il basso e l'accompagnamento coprono la batteria."""
    notes = {MELODY: [SongNote(s, 4, 72, 100) for s in range(0, 64, 4)],
             COMP: [SongNote(s, 4, p, 76) for s in range(0, 64, 4) for p in (60, 64, 67)],
             BASS: [SongNote(s, 4, 36, 91) for s in range(0, 64, 4)],
             DRUMS: [SongNote(s, 1, 0, 90, "snare" if s % 8 == 4 else "kick") for s in range(0, 64, 4)]}
    project = song.build_project(small(steps=64, notes=notes), notes)
    assert project.find_track("Batteria").volume > 100 > project.find_track("Basso").volume


# ---- gli accordi tenuti

def test_the_chords_are_held_and_follow_the_corrections():
    a = small()                                             # Do; le note arrivano fino al sedicesimo 20
    chords = [(n.step, n.length, n.pitch % 12) for n in song.select_notes(a)[HARMONY]]
    assert sorted(chords) == [(0, 16, 0), (0, 16, 4), (0, 16, 7), (16, 8, 0), (16, 8, 4), (16, 8, 7)]      # in fondo non suona niente
    notes = song.select_notes(a, SongChoices(chords={1: (9, "m")}))[HARMONY]
    assert [(n.step, n.length) for n in notes if n.step < 16] == [(0, 8)] * 3 + [(8, 8)] * 3
    assert {n.pitch % 12 for n in notes if n.step == 8} == {9, 0, 4}
    removed = notes[0]
    assert removed not in song.select_notes(a, SongChoices(chords={1: (9, "m")}, by_hand={(HARMONY, *removed.key): False}))[HARMONY]


def test_every_chord_has_its_notes_close_and_without_clashes():
    for root in range(12):
        for quality in song.QUALITIES:
            pcs = SongChord(root, quality).pcs
            pitches = song._close_voicing(pcs)
            assert {p % 12 for p in pitches} == pcs and len(pitches) == len(pcs)
            assert min(np.diff(pitches)) > 1 and 46 <= pitches[0] and pitches[-1] <= 68


def test_the_resampling_works_with_short_integers(monkeypatch):
    """Su Windows numpy 1 conta con interi a 32 bit: una registrazione a 48000 non deve perdersi dopo due secondi."""
    arange = np.arange

    def short(*args, **more):
        out = arange(*args, **more)
        return out.astype(np.int32) if out.dtype == np.int64 and "dtype" not in more else out
    audio = make_audio()
    x = np.interp(np.arange(int(len(audio) * 48000 / RATE)) * (RATE / 48000), np.arange(len(audio)), audio).astype(np.float32)
    monkeypatch.setattr(np, "arange", short)
    notes = song.analyze_song(x, 48000, SongOptions(TEMPO, 0.0)).notes
    assert score(found(notes, BASS), bass_notes()) >= 0.9
    assert score(found(notes, MELODY), melody_notes()) >= 0.9
