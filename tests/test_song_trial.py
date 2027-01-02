"""«Prova sul brano» (core.song_trial): leggere un brano e un riff, applicarlo senza toccare il resto, sempre allo stesso modo."""

import os

import numpy as np
import pytest

from core import song_trial as st
from core.harmony_check import check_project
from core.instruments import get_instrument, resolve_instrument_type
from core.midi_export import export_project_to_midi
from core.model import Clip, Project
from core.project_io import load_project_file, parse_project_text, project_to_text, save_project_file
from core.quicksong import quick_song
from core.song_trial import ADAPTED, BAR, FAITHFUL, Chord, Note, Options, TrialError

RIFF = "16: 2e*3 2b*3 4e*4 e*4 2g*4 2g*4 2e*4 d*3 | 2e*3 2a*3 4c#*4 a*3 2d*4 2d*4 2c#*4 d*3 |"
BLOCKS = {"G": "[g*3 b*3 d*4]", "D": "[f#*3 a*3 d*4]", "Em": "[g*3 b*3 e*4]", "C": "[g*3 c*4 e*4]", "Am": "[a*3 c*4 e*4]"}
ROOTS = {"G": "g*2", "D": "d*2", "Em": "e*2", "C": "c*2", "Am": "a*2"}


def riff(text=RIFF, key="E minor", instrument="Guitar"):
    return st.read_material(text, {}, name="Riff a scatti", key=key, instrument=get_instrument(instrument))


def add(project, name, instrument, *boxes):
    """boxes: (nome, battuta, testo)."""
    if instrument not in ("Piano", "Guitar", "Bass", "Drums"):      # gli altri viaggiano col brano
        project.instruments[instrument] = resolve_instrument_type(instrument, instrument)
    track = project.add_track(name, instrument)
    track.clips = [Clip(box, text, bar * BAR) for box, bar, text in boxes]
    track.text = st.flatten_clips_to_text(track.clips, project.patterns, track.instrument.default_octave, meter=project.meter())
    return track


def song(chords=("G", "D", "Em", "C"), key="G", sections=(("Intro", 4), ("Strofa", 4), ("Ritornello", 4), ("Finale", 4)),
         melody_in=(1, 2, 3), blocks=None):
    """Un brano piccolo: accordi a blocchi, basso, batteria e una melodia (d*5 lunga) nelle sezioni 'melody_in'."""
    project = Project("Pop di prova", tempo_bpm=120, key=key)
    at, places = 0, []
    for name, bars in sections:
        places.append((name, at, bars))
        at += bars
    def box(table, form):
        return [(name, start, "16: " + " | ".join(form.format(table[chords[(start + i) % len(chords)]]) for i in range(bars)) + " |")
                for name, start, bars in places]
    add(project, "Piano", "Piano", *box(blocks or BLOCKS, "8{0} 8{0}"))
    add(project, "Basso", "Bass", *box(ROOTS, "8{0} 8{0}"))
    add(project, "Batteria", "Drums", *[(n, a, "8: " + " | ".join(["bd hh sn hh bd hh sn hh"] * b) + " |") for n, a, b in places])
    add(project, "Flauto", "Flute", *[(n, a, "16: " + " | ".join(["8d*5 4d*5 4r"] * b) + " |")
                                      for i, (n, a, b) in enumerate(places) if i in melody_in])
    return project


def notes_of(project, name):
    track = project.get_track(name)
    return st.notes_of_events(track.parsed_events(project.patterns, meter=project.meter()), track.instrument)


def played(project, name):
    return [(e.start, e.duration, e.velocity, st.event_notes(e, project.get_track(name).instrument), e.name, str(e.items))
            for e in project.get_track(name).parsed_events(project.patterns, meter=project.meter()) if e.kind not in ("rest", "control")]


def names(chords):
    return [c.name for c in chords]


# ---- leggere il brano

def test_reads_sections_key_chords_and_melody():
    s = st.read_structure(song())
    assert [(x.label, x.kind, x.bars) for x in s.sections] == [
        ("Intro", "intro", 4), ("Strofa", "verse", 4), ("Ritornello", "chorus", 4), ("Finale", "ending", 4)]
    assert s.key == "G" and s.key_certain
    assert names(s.chords) == ["G", "D", "Em", "C"] * 4
    assert s.roles == {"Piano": "comp", "Basso": "bass", "Batteria": "drums", "Flauto": "melody"}
    assert {n.pitch for n in s.melody} == {74}


def test_song_without_sections_is_one_section():
    project = song()
    for track in project.tracks:
        track.clips = []
    s = st.read_structure(project)
    assert len(s.sections) == 1 and s.sections[0].bars == 16
    assert s.proposed_sections("riff") == [0]


def test_an_intro_played_by_another_part_only():
    project = song()
    for name in ("Piano", "Basso", "Flauto"):
        track = project.get_track(name)
        track.clips = [c for c in track.clips if c.name != "Intro"]
        track.text = st.flatten_clips_to_text(track.clips, {}, track.instrument.default_octave)
    assert [x.name for x in st.read_structure(project).sections] == ["Intro", "Strofa", "Ritornello", "Finale"]


def test_repeated_sections_are_numbered():
    s = st.read_structure(song(sections=(("Strofa", 4), ("Ritornello", 4), ("Strofa", 4), ("Ritornello", 4))))
    assert [x.label for x in s.sections] == ["Strofa 1", "Ritornello 1", "Strofa 2", "Ritornello 2"]


def test_written_chords_keep_their_seventh_and_bass():
    project = song(blocks={"G": "Gmaj7", "D": "D7", "Em": "Em7", "C": "C/E"})
    project.tracks.remove(project.get_track("Basso"))
    assert names(st.read_structure(project).chords)[:4] == ["Gmaj7", "D7", "Em7", "C/E"]


def test_a_symbol_contradicted_by_the_bass_is_only_the_upper_part():
    project = song(blocks={"G": "Bm", "D": "F#m", "Em": "G", "C": "Em"})     # senza la fondamentale, che ha il basso
    assert names(st.read_structure(project).chords)[:4] == ["Gmaj7", "Dmaj7", "Em7", "Cmaj7"]


def test_a_passing_note_does_not_make_a_seventh():
    passing = dict(BLOCKS, D="[f#*3 a*3 d*4]")
    project = song(blocks=passing)
    piano = project.get_track("Piano")
    piano.clips[0].text = piano.clips[0].text.replace("8[f#*3 a*3 d*4] 8[f#*3 a*3 d*4]", "8[f#*3 a*3 d*4] 4[f#*3 a*3 d*4] 2c*4 2d*4")
    piano.text = st.flatten_clips_to_text(piano.clips, {}, 4)
    assert names(st.read_structure(project).chords)[1] == "D"
    held = song(blocks=dict(BLOCKS, D="[f#*3 a*3 c*4 d*4]"))
    assert names(st.read_structure(held).chords)[1] == "D7"


def test_two_chords_in_a_bar():
    project = song()
    for name, text in (("Piano", "16: 8[g*3 b*3 d*4] 8[g*3 c*4 e*4] | 16[f#*3 a*3 d*4] | 16[g*3 b*3 e*4] | 16[g*3 c*4 e*4] |"),
                       ("Basso", "16: 8g*2 8c*2 | 16d*2 | 16e*2 | 16c*2 |")):
        track = project.get_track(name)
        track.clips[0].text = text
        track.text = st.flatten_clips_to_text(track.clips, {}, 4)
    s = st.read_structure(project)
    assert [(c.name, c.start, c.duration) for c in s.chords[:3]] == [("G", 0, 2), ("C", 2, 2), ("D", 4, 4)]


@pytest.mark.parametrize("genre, mood", [("pop", "allegra"), ("rock", "tesa"), ("valzer", "serena"), ("polka", "allegra"),
                                         ("country", "allegra"), ("flamenco", "tesa")])
def test_generated_songs_read_from_the_notes_like_their_symbols(genre, mood, monkeypatch):
    """Tonalita', melodia e accordi dei brani generati; gli accordi letti dalle sole note coincidono con quelli scritti."""
    made = quick_song({"genre": genre, "mood": mood, "duration": "60", "seed": 11, "meter": "4/4"})
    project = parse_project_text(made["text"], made["name"])
    written = st.read_structure(project)
    assert written.key == made["key"] and written.melody
    monkeypatch.setattr(st, "_written_chords", lambda *a, **k: {})
    derived = st.read_structure(project)
    known = [c for c in written.chords if c.written]
    same = sum(c.duration for c in known if (c.root, c.third) == (lambda d: (d.root, d.third))(derived.chord_at(c.start)))
    assert same >= 0.85 * sum(c.duration for c in known)


def test_only_four_four():
    for change in ({"time_sig": "3/4"}, {"metrica_changes": [(3, "3/4")]}):
        project = song()
        for name, value in change.items():
            setattr(project, name, value)
        with pytest.raises(TrialError, match="4/4"):
            st.read_structure(project)


def test_song_without_notes_or_chords():
    with pytest.raises(TrialError):
        st.read_structure(Project("Vuoto"))
    project = song()
    for name in ("Piano", "Basso"):
        project.tracks.remove(project.get_track(name))
    s = st.read_structure(project)
    assert not s.chords_found
    with pytest.raises(TrialError, match="accordi"):
        st.make_trial(project, riff(), None, s)
    corrected = {s.chords[0].start: Chord(0, 4, 9, 3)}            # scritti a mano
    assert st.make_trial(project, riff(), Options(chords=corrected), s).notes


# ---- le sezioni proposte

def test_proposed_sections_look_at_the_melody():
    sections = (("Intro", 4), ("Strofa", 4), ("Ritornello", 4), ("Dub", 4), ("Finale", 4), ("Sfumato", 4))
    s = st.read_structure(song(sections=sections, melody_in=(1, 2, 4)))
    assert [s.sections[i].name for i in s.proposed_sections("riff")] == ["Intro", "Dub"]
    assert [s.sections[i].name for i in s.proposed_sections("rhythm")] == ["Intro", "Ritornello", "Finale"]
    assert s.proposed_sections("melody") == []             # si chiede
    s = st.read_structure(song(sections=sections[:3] + sections[4:], melody_in=(1, 2, 3)))
    assert [s.sections[i].name for i in s.proposed_sections("riff")] == ["Intro", "Ritornello", "Finale"]
    assert s.sections[s.listening_section(s.proposed_sections())].name == "Ritornello"
    assert s.sections[s.listening_section([1, 3])].name == "Strofa"


# ---- il materiale

def test_material_from_patterns_and_files_gives_the_same_notes(tmp_path):
    project = Project("Riff", tempo_bpm=88, key="E minor")
    add(project, "Chitarra", "Guitar", ("Riff", 0, RIFF + " " + RIFF))
    save_project_file(project, str(tmp_path / "riff.st"))
    export_project_to_midi(project, str(tmp_path / "riff.mid"))
    found = []
    for name in ("riff.st", "riff.mid"):
        source = st.open_material_file(str(tmp_path / name))
        material = st.material_from_part(source.parts[0], 2, 2, "Riff")
        assert not material.problem and material.bars == 2
        found.append([(round(n.start, 2), n.pitch) for n in material.notes])
    assert found[0] == found[1] == [(round(n.start, 2), n.pitch) for n in riff().notes]


def test_unusable_material_says_why(tmp_path):
    assert riff("16: 16r | 16r |").problem
    assert riff(" | ".join(["4: c*4 d*4 e*4 f*4"] * 9)).problem
    assert riff("8: bd hh sn hh bd hh sn hh", instrument="Drums").problem
    with pytest.raises(TrialError):
        st.make_trial(song(), riff("16: 16r |"))
    for name, content in (("rotto.mid", b"non e' un midi"), ("vuoto.st", b""), ("altro.txt", b"ciao")):
        (tmp_path / name).write_bytes(content)
        with pytest.raises(TrialError):
            st.open_material_file(str(tmp_path / name))


# ---- il riff fedele

def _distances(notes, a, b):
    here = [n for n in notes if a <= n.start < b]
    return [n.pitch - here[0].pitch for n in here]


def test_faithful_riff_keeps_its_shape_on_every_chord():
    project = song(melody_in=())
    trial = st.make_trial(project, riff(), Options(FAITHFUL, [0]))
    notes = trial.notes[0]
    original = riff().notes
    for bar in range(3):                                            # la quarta ha la coda e la chiusura
        assert _distances(notes, bar * 4, bar * 4 + 4) == _distances(original, bar % 2 * 4, bar % 2 * 4 + 4)
    # le fondamentali del riff (mi e la) sono quelle degli accordi del brano (sol, re, mi)
    assert [next(n.pitch % 12 for n in notes if n.start == s) for s in (0, 4.5, 8)] == [7, 2, 4]


def test_faithful_riff_stays_on_one_root_when_the_chord_lasts_as_long():
    trial = st.make_trial(song(chords=("G",), melody_in=()), riff(), Options(FAITHFUL, [0]))
    assert _distances(trial.notes[0], 0, 8) == _distances(riff().notes, 0, 8)


def test_faithful_riff_avoids_a_semitone_with_the_melody():
    project = song()                                                # la melodia tiene un re
    flute = project.get_track("Flauto")
    for clip in flute.clips:
        clip.text = clip.text.replace("d*5", "f#*5")                # contro il sol del riff
    flute.text = st.flatten_clips_to_text(flute.clips, {}, 5)
    for adaptation in (FAITHFUL, ADAPTED):
        trial = st.make_trial(project, riff(), Options(adaptation, [1, 2, 3]))
        melody = st.read_structure(project).melody
        for notes in trial.notes.values():
            assert not any(st._clashes(n.pitch, [n], melody) for n in notes)


def test_two_clashing_notes_do_not_become_the_same():
    notes = [Note(0, 1, 60), Note(1, 1, 62)]
    melody = [Note(0, 1, 73), Note(1, 1, 75)]                       # urtano tutte e due
    moved = st._without_clashes(notes, Chord(0, 4, 7), st.scale_pcs("G"), melody, 48, 84)
    assert len({n.pitch for n in moved}) == 2
    assert not any(st._clashes(n.pitch, [n], melody) for n in moved)


def test_a_different_third_silences_the_third_of_the_accompaniment():
    project = song(melody_in=())                                    # sul sol il riff (minore) suona si bemolle
    trial = st.make_trial(project, riff(), Options(FAITHFUL, [0]))
    bar = lambda p, k: {n.pitch % 12 for n in notes_of(p, "Piano") if k * 4 <= n.start < k * 4 + 4}
    assert bar(project, 0) == {7, 11, 2} and bar(trial.project, 0) == {7, 2}
    assert bar(trial.project, 2) == bar(project, 2) == {4, 7, 11}   # sul mi minore la terza e' la stessa
    assert bar(trial.project, 4) == bar(project, 4)                 # un'altra sezione


# ---- il riff adattato

def test_adapted_riff_is_in_the_key_and_keeps_its_order():
    project = song(melody_in=())
    structure = st.read_structure(project)
    for material in (riff(), riff("16: 2a*3 2c*4 4e*4 e*4 2g*4 2f#*4 2e*4 d*4 |", "A minor")):
        trial = st.make_trial(project, material, Options(ADAPTED, [0, 1]), structure)
        pitches = {n.pitch % 12 for v in trial.notes.values() for n in v}
        assert pitches <= st.scale_pcs("G")
        source = [n.pitch for n in material.notes if n.start < 4]
        for bar in range(3):
            if material.bars == 2 and bar % 2:
                continue
            got = [n.pitch for n in trial.notes[0] if bar * 4 <= n.start < bar * 4 + 4]
            for (a, x), (b, y) in zip(zip(source, got), list(zip(source, got))[1:]):
                assert (a > b) - (a < b) == (x > y) - (x < y)
    assert st._into_key(riff("16: 4a*3 4c*4 8e*4 |", "A minor"), "G") == -5      # la minore -> mi minore


# ---- le regole comuni

def test_every_section_is_filled_and_ends_on_a_held_root():
    project = song()
    for adaptation in (FAITHFUL, ADAPTED):
        trial = st.make_trial(project, riff(), Options(adaptation, [0, 2]))
        s = st.read_structure(project)
        for i, notes in trial.notes.items():
            section = s.sections[i]
            assert {int(n.start // 4) for n in notes} == set(range(int(section.start // 4), int(section.end // 4)))
            last = max(notes, key=lambda n: n.start)
            assert last.start == section.end - 2 and last.duration == 2 and last.pitch % 12 == s.chords[-1].root
            low, high = get_instrument("Guitar").range_low, get_instrument("Guitar").range_high
            assert all(low <= n.pitch <= high for n in notes)


def test_every_fourth_bar_changes_only_its_tail():
    project = song(chords=("Em",), key="Em", sections=(("Intro", 8),), melody_in=())
    notes = st.make_trial(project, riff("16: 2e*3 2b*3 4e*4 e*4 2g*4 2g*4 2e*4 d*3 |"), Options(FAITHFUL, [0])).notes[0]
    bar = lambda k: [(round(n.start - 4 * k, 3), n.pitch) for n in notes if 4 * k <= n.start < 4 * k + 4]
    assert bar(0) == bar(1) == bar(2) == bar(4)
    assert bar(3) != bar(0) and [x for x in bar(3) if x[0] < 3] == [x for x in bar(0) if x[0] < 3]


@pytest.mark.parametrize("adaptation", [FAITHFUL, ADAPTED])
def test_the_rest_of_the_song_stays_the_same(adaptation, tmp_path):
    project = song(sections=(("Intro", 4), ("Strofa", 4), ("Ritornello", 8), ("Finale", 4)))
    before = project_to_text(project)
    options = Options(adaptation, [0, 2])
    new = st.apply_material(project, riff(), options)
    assert project_to_text(project) == before                       # l'originale non cambia
    assert project_to_text(st.apply_material(project, riff(), options)) == project_to_text(new)      # sempre uguale
    for name in ("Basso", "Batteria", "Flauto"):
        assert played(new, name) == played(project, name)
    outside = lambda p: [x for x in played(p, "Piano") if 16 <= x[0] < 32 or x[0] >= 64]
    assert outside(new) == outside(project)
    assert [t.name for t in new.tracks] == [t.name for t in project.tracks] + ["Riff"]
    assert len(check_project(new)) <= len(check_project(project))
    save_project_file(new, str(tmp_path / "prova.st"))              # si salva e si riapre uguale
    again = load_project_file(str(tmp_path / "prova.st"))
    assert notes_of(again, "Riff") == notes_of(new, "Riff")
    for track in again.tracks:
        assert played(again, track.name) == played(new, track.name)
    written = {(round(n.start, 3), n.pitch) for n in notes_of(new, "Riff")}      # cio' che si sente e' cio' che si apre
    trial = st.make_trial(project, riff(), options)
    assert written == {(round(n.start, 3), n.pitch) for v in trial.notes.values() for n in v}


def test_dense_accompaniment_and_brass_make_room():
    project = song(melody_in=(1,))
    places = [("Intro", 0), ("Strofa", 4), ("Ritornello", 8), ("Finale", 12)]
    dense = "16: " + " | ".join(" ".join([BLOCKS[c].replace("*4", "*3") if c == "x" else BLOCKS[c]] * 16) for c in ("G", "D", "Em", "C")) + " |"
    add(project, "Organo", "Organ", *[(n, a, dense) for n, a in places])
    add(project, "Fiati", "Brass_Section", *[(n, a, "16: " + " | ".join(["2r 2[g*4 b*4 d*5] 12r"] * 4) + " |") for n, a in places])
    trial = st.make_trial(project, riff(), Options(FAITHFUL, [0, 2]))
    assert trial.silenced == {0: ["Organo", "Fiati"], 2: ["Organo", "Fiati"]}
    for name in ("Organo", "Fiati"):
        starts = {int(n.start // 16) for n in notes_of(trial.project, name)}
        assert starts == {1, 3}                                     # tace solo dove suona il riff
    assert notes_of(trial.project, "Piano")                         # due attacchi per battuta: resta


def test_the_only_accompaniment_is_never_silenced():
    project = song(melody_in=())
    dense = "16: " + " | ".join(" ".join([BLOCKS[c]] * 16) for c in ("G", "D", "Em", "C")) + " |"
    piano = project.get_track("Piano")
    for clip in piano.clips:
        clip.text = dense
    piano.text = st.flatten_clips_to_text(piano.clips, {}, 4)
    assert st.make_trial(project, riff(), Options(FAITHFUL, [0])).silenced == {0: []}


def test_volumes_leave_room_for_the_riff():
    project = song()
    project.get_track("Piano").volume = 160
    trial = st.make_trial(project, riff(), Options(FAITHFUL, [0, 2]))
    s = st.read_structure(project)
    chorus = s.sections[2]
    melody = st._level(project, project.get_track("Flauto"), chorus.start, chorus.end)
    level = st._level(trial.project, trial.project.get_track("Riff"), chorus.start, chorus.end)
    assert abs(level - (melody - st.RIFF_BELOW_DB)) < 2.0
    piano = trial.project.get_track("Piano")
    assert ["vol=" in c.text for c in piano.clips] == [True, False, True, False]
    assert all(c.text.rstrip().endswith("vol=100") for c in piano.clips if "vol=" in c.text)
    controls = [e for e in piano.parsed_events({}) if e.kind == "control"]
    assert [e.start for e in controls] == [0, 16, 32, 48]


def test_correcting_a_chord_changes_only_its_bars():
    project = song(sections=(("Intro", 4), ("Strofa", 4), ("Ritornello", 8), ("Finale", 4)))
    s = st.read_structure(project)
    plain = st.make_trial(project, riff(), Options(FAITHFUL, [0, 2]), s).project
    chord = s.chords[9]
    fixed = st.make_trial(project, riff(), Options(FAITHFUL, [0, 2], chords={chord.start: Chord(0, 4, 9, 3)}), s).project
    a, b = ({(n.start, n.pitch, n.duration) for n in notes_of(p, "Riff")} for p in (plain, fixed))
    assert {int(x[0] // 4) for x in a ^ b} == {9}
    assert plain.get_track("Riff").volume == fixed.get_track("Riff").volume
    assert st.corrected_chords(s, {chord.start: Chord(0, 4, 9, 3)})[9].corrected


def test_other_instrument_and_names():
    project = song()
    project.add_track("Riff", "Piano").text = "4: 4r"
    flute = resolve_instrument_type("Flute", "Flute")
    new = st.apply_material(project, riff("16: 4[e*4 g*4] 4b*4 8e*5 |"), Options(FAITHFUL, [0], flute))
    track = new.get_track("Riff 2")
    assert track.instrument.name == "Flute"
    notes = notes_of(new, "Riff 2")
    assert len({n.start for n in notes}) == len(notes)              # uno strumento a una voce
    assert all(flute.range_low <= n.pitch <= flute.range_high for n in notes)


# ---- il pezzo da ascoltare

def test_excerpt_has_the_same_notes_as_the_song():
    new = st.apply_material(song(), riff(), Options(FAITHFUL, [0, 2]))
    piece = st.excerpt(new, 32.0, 48.0)
    for track in piece.tracks:
        want = [(round(n.start - 32, 3), n.pitch) for n in notes_of(new, track.name) if 32 <= n.start < 48] \
            if track.name != "Batteria" else None
        if want is not None:
            assert [(round(n.start, 3), n.pitch) for n in notes_of(piece, track.name)] == want
    volumes = [e.value for e in piece.get_track("Piano").parsed_events({}) if e.kind == "control"]
    lowered = [e.value for e in new.get_track("Piano").parsed_events({}) if e.kind == "control" and e.start == 32]
    assert lowered[0] < 100 and volumes == [100, lowered[0]]         # quello di prima, poi quello della sezione


def test_loop_renderer_reuses_the_unchanged_parts(monkeypatch):
    from core import effect_render, playback
    calls = []

    def fake(project, tracks=None, **_kwargs):
        calls.append([t.name for t in tracks])
        return np.full((120000, 2), 0.1, dtype=np.float32), 8000

    monkeypatch.setattr(playback, "render_project_mix", fake)
    monkeypatch.setattr(effect_render, "apply_master", lambda mixed, *_a: mixed)
    project = song()
    s = st.read_structure(project)
    renderer = st.LoopRenderer()
    trials = [st.make_trial(project, riff(), Options(a, [0]), s).project for a in (FAITHFUL, ADAPTED)]
    first, rate = renderer.render(trials[0], project, 0.0, 16.0)
    assert len(first) == 8 * rate and first.dtype == np.int16        # 16 quarti a 120
    assert first[0, 0] > first[-1, 0]                                # la coda torna all'inizio del giro
    done = len(calls)
    assert calls[0] and "Riff" in calls[1]
    renderer.render(trials[0], project, 0.0, 16.0)
    assert len(calls) == done                                        # gia' sentita
    renderer.render(trials[1], project, 0.0, 16.0)
    assert "Batteria" not in calls[-1]


def test_songs_open_from_files(tmp_path):
    save_project_file(song(), str(tmp_path / "pop.st"))
    assert st.open_song(str(tmp_path / "pop.st")).name == "pop"
    with pytest.raises(TrialError):
        st.open_song(os.path.join(str(tmp_path), "manca.st"))
