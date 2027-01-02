"""«Prova sul brano», ritmo e melodia (core.song_trial_rhythm, core.song_trial_melody)."""

import pytest

from core import song_trial as st
from core.harmony_check import check_project
from core.instruments import get_instrument, resolve_instrument_type
from core.model import Pattern
from core.project_io import load_project_file, project_to_text, save_project_file
from core.song_trial import ADAPTED, FAITHFUL, MELODY, RHYTHM, Chord, Note, Options, TrialError
from core.song_trial_melody import fill_section, phrase_ends
from core.song_trial_rhythm import hits_of_notes
from tests.test_song_trial import add, notes_of, played, song

GROOVE = ("16: 112@ [kick hihat] r 60@ hihat 100@ [snare hihat] 104@ [kick hihat] r [snare hihat] r "
          "110@ [kick hihat] r 60@ hihat 100@ [snare hihat] 104@ [kick hihat] r [snare hihat] r |")
LOW, BACK = [0, 1, 2, 3], [0.75, 1.5, 2.75, 3.5]
TUNE = "16: 4g*4 4a*4 8b*4 | 4c*5 4b*4 8a*4 | 4b*4 4d*5 4c*5 4a*4 | 12g*4 4r |"


def groove(text=GROOVE):
    return st.read_material(text, {}, RHYTHM, get_instrument("Drums"), "Ritmo")


def tune(text=TUNE, key="G"):
    return st.read_material(text, {}, MELODY, resolve_instrument_type("Clarinet", "Clarinet"), "Tema", key)


def drum_hits(project, name="Batteria"):
    return st.hits_of_events(project.get_track(name).parsed_events(project.patterns, meter=project.meter()))


def starts(hits, names, bar):
    return sorted({h.start - 4 * bar for h in hits if h.name in names and 4 * bar <= h.start < 4 * bar + 4})


def drums(project, *bars):
    """Un'altra batteria, una battuta per volta, ripetuta su tutto il brano."""
    track = project.get_track("Batteria")
    for clip in track.clips:
        clip.text = "16: " + " | ".join(bars[i % len(bars)] for i in range(4)) + " |"
    track.text = st.flatten_clips_to_text(track.clips, {}, 4)


# ---- il ritmo

def test_drums_bass_and_chords_follow_the_material():
    project = song()
    before = project_to_text(project)
    trial = st.make_trial(project, groove())
    assert project_to_text(project) == before and trial.sections == [0, 2, 3]
    for i in (0, 2):
        bar = 4 * i
        assert starts(trial.hits[i], ("kick",), bar) == LOW and starts(trial.hits[i], ("snare",), bar) == BACK
        bass = [n for n in notes_of(trial.project, "Basso") if 4 * bar <= n.start < 4 * bar + 4]
        assert [n.start - 4 * bar for n in bass] == sorted(LOW + BACK)
        assert {n.pitch for n in bass} == {n.pitch for n in notes_of(project, "Basso") if 4 * bar <= n.start < 4 * bar + 4}
        piano = [n for n in notes_of(trial.project, "Piano") if 4 * bar <= n.start < 4 * bar + 4]
        assert sorted({n.start - 4 * bar for n in piano}) == BACK
        assert {n.pitch for n in piano} == {n.pitch for n in notes_of(project, "Piano") if 4 * bar <= n.start < 4 * bar + 4}
    assert played(trial.project, "Flauto") == played(project, "Flauto")
    for name in ("Piano", "Basso", "Batteria"):                     # la strofa non e' stata scelta
        outside = [[x for x in played(p, name) if 16 <= x[0] < 32] for p in (project, trial.project)]
        assert outside[0] == outside[1]
    assert len(check_project(trial.project)) <= len(check_project(project))


def test_hits_come_from_the_material_and_not_from_the_code():
    other = groove("8: [bd hh] hh hh [sn hh] hh [bd hh] [sn hh] hh |")
    trial = st.make_trial(song(), other, Options(sections=[0]))
    assert starts(trial.hits[0], ("kick",), 0) == [0, 2.5] and starts(trial.hits[0], ("snare",), 0) == [1.5, 3]
    assert sorted({n.start for n in notes_of(trial.project, "Piano") if n.start < 4}) == [1.5, 3]


def test_the_same_choices_give_the_same_song_and_it_reopens(tmp_path):
    project = song()
    for material, options in ((groove(), Options(sections=[0, 1, 2])), (tune(), Options(ADAPTED, [2]))):
        new = st.apply_material(project, material, options)
        assert project_to_text(new) == project_to_text(st.apply_material(project, material, options))
        save_project_file(new, str(tmp_path / "prova.st"))
        again = load_project_file(str(tmp_path / "prova.st"))
        for track in new.tracks:
            assert played(again, track.name) == played(new, track.name)


def test_small_variations_of_the_drummer_are_kept():
    project = song(sections=(("Intro", 4), ("Ritornello", 8)))
    drums(project, "100@ shift=-5 4kick 110@ shift=6 4snare 100@ shift=-5 4kick 110@ shift=6 4snare shift=0",
          "106@ shift=-5 4kick 104@ shift=6 4snare 98@ shift=-5 4kick 112@ shift=6 4snare shift=0")
    hits = st.make_trial(project, groove(), Options(sections=[0])).hits[0]
    assert {h.shift for h in hits if h.name == "kick"} == {-5} and {h.shift for h in hits if h.start == 0.75} == {6}
    first, second = ([h.velocity for h in hits if h.name == "kick" and 4 * b <= h.start < 4 * b + 4] for b in (0, 1))
    assert first != second
    own = groove("16: shift=9 4kick shift=0 4snare 4kick 4snare")     # quelle del materiale valgono di piu'
    assert next(h.shift for h in st.make_trial(project, own, Options(sections=[0])).hits[0]) == 9


def test_the_fill_is_the_one_of_the_song():
    project = song()
    plain = "4[kick hihat] 4[snare hihat] 4[kick hihat] 4[snare hihat]"
    drums(project, plain, plain, plain, "4[kick hihat] 4[snare hihat] 4[kick hihat] snare snare tom1 floor")
    trial = st.make_trial(project, groove(), Options(sections=[0, 3]))
    assert [h.name for h in trial.hits[0] if h.start >= 15] == ["snare", "snare", "tom1", "floor"]
    assert starts(trial.hits[0], ("snare",), 3)[:3] == BACK[:3]
    without = st.make_trial(song(), groove(), Options(sections=[0])).hits[0]      # un brano che non ne ha: col disegno del materiale
    last = [h for h in without if h.start >= 15]
    assert {h.name for h in last} == {"snare"} and [h.velocity for h in last] == sorted(h.velocity for h in last)


def test_verses_are_lighter():
    trial = st.make_trial(song(), groove("16: [kick hihat] hihat hihat_open hihat [snare clap hihat] hihat hihat hihat "
                                         "[kick hihat] hihat hihat hihat [snare clap hihat] hihat hihat hihat |"), Options(sections=[1, 2]))
    verse, chorus = ([h for h in trial.hits[i] if h.start < 16 * i + 4] for i in (1, 2))
    assert len(verse) < len(chorus) and "clap" not in {h.name for h in verse}
    assert max(h.velocity for h in verse) < max(h.velocity for h in chorus)
    assert [h.start % 16 for h in verse if h.name == "snare"] == [h.start % 16 for h in chorus if h.name == "snare"]


def test_arpeggios_become_chords_and_pads_and_melodies_stay():
    project = song()
    piano = project.get_track("Piano")
    piano.clips[0].text = "16: " + " | ".join(["2g*3 2d*4 2b*3 2d*4 2g*3 2d*4 2b*3 2d*4"] * 4) + " |"
    piano.text = st.flatten_clips_to_text(piano.clips, {}, 4)
    add(project, "Archi", "Strings", ("Intro", 0, "16: " + " | ".join(["16[g*3 b*3 d*4]"] * 4) + " |"))
    add(project, "Chitarra", "Guitar", ("Intro", 0, "16: 6g*4 2a*4 4b*4 4a*4 | 6g*4 2a*4 8b*4 | 6g*4 2a*4 4b*4 4a*4 | 16g*4 |"))
    trial = st.make_trial(project, groove(), Options(sections=[0]))
    assert {n.pitch for n in notes_of(trial.project, "Piano") if n.start == 0.75} == {55, 59, 62}
    for name in ("Archi", "Chitarra"):
        assert played(trial.project, name) == played(project, name)


def test_a_song_without_drums_gets_them_and_other_percussion_stops():
    project = song()
    project.tracks.remove(project.get_track("Batteria"))
    new = st.apply_material(project, groove(), Options(sections=[0]))
    assert starts(drum_hits(new, "Drums"), ("kick",), 1) == LOW
    project = song()
    project.add_track("Conghe", "Drums", "8: " + "conga_open conga_low " * 64)
    trial = st.make_trial(project, groove(), Options(sections=[0]))
    assert trial.silenced == {0: ["Conghe"]}
    assert min(h.start for h in drum_hits(trial.project, "Conghe")) == 16


def test_automations_stay_where_they_were():
    project = song()
    piano = project.get_track("Piano")
    piano.clips[0].text = "vol=60 " + piano.clips[0].text.rstrip() + " vol=100"
    piano.text = st.flatten_clips_to_text(piano.clips, {}, 4)
    new = st.apply_material(project, groove(), Options(sections=[0]))
    values = [(e.start, e.value) for e in new.get_track("Piano").parsed_events({}) if e.kind == "control"]
    assert values[0] == (0, 60) and values[-1][1] == 100 and values[-1][0] <= 16


def test_a_box_across_two_sections_is_divided():
    project = song()
    bass = project.get_track("Basso")
    bass.clips = [st.Clip("Tutto", "4: " + "g*2 d*2 " * 32, 0.0)]
    bass.text = st.flatten_clips_to_text(bass.clips, {}, 4)
    new = st.apply_material(project, groove(), Options(sections=[2]))
    for a, b in ((0, 32), (48, 64)):
        assert [x for x in played(new, "Basso") if a <= x[0] < b] == [x for x in played(project, "Basso") if a <= x[0] < b]
    assert [n.start - 32 for n in notes_of(new, "Basso") if 32 <= n.start < 36] == sorted(LOW + BACK)


def test_rhythm_from_a_part_with_notes():
    accents = [Note(0, 1, 60, 120), Note(0.5, .5, 62, 70), Note(1, 1, 60, 118), Note(1.75, .25, 60, 119), Note(3.5, .5, 64, 60)]
    assert [(h.start, h.name) for h in hits_of_notes(accents)] == [
        (0, "kick"), (0.5, "hihat"), (1, "snare"), (1.75, "kick"), (3.5, "hihat")]
    even = [Note(x / 2, .5, 60, 90) for x in range(8)]
    assert [h.name for h in hits_of_notes(even)] == ["kick", "hihat", "snare", "hihat"] * 2
    material = st.read_material("16: 120@ 4[c*4 e*4] 80@ 4c*4 120@ 8e*4 |", {}, RHYTHM)
    assert [h.name for h in material.hits] == ["kick", "hihat", "kick"] and not material.problem
    assert st.read_material("16: 16r |", {}, RHYTHM).problem


def test_swing_of_the_song_is_followed():
    project = song()
    for track in project.tracks:
        for clip in track.clips:
            clip.text = "swing=66 " + clip.text
        track.text = st.flatten_clips_to_text(track.clips, {}, 4)
    for material in (groove(), tune()):
        new = st.apply_material(project, material, Options(ADAPTED, [2]))
        for track in new.tracks:
            here = [e for e in track.parsed_events(new.patterns, meter=new.meter()) if 32 <= e.start < 48 and e.kind not in ("rest", "control")]
            assert all(e.swing for e in here)


# ---- la melodia

def test_melody_replaces_the_one_of_the_song():
    project = song()
    before = project_to_text(project)
    with pytest.raises(TrialError):                        # dove va lo decide chi compone
        st.make_trial(project, tune(), Options(ADAPTED))
    trial = st.make_trial(project, tune(), Options(ADAPTED, [2]))
    assert project_to_text(project) == before and trial.sections == [2] and trial.silenced == {2: ["Flauto"]}
    assert not [n for n in notes_of(trial.project, "Flauto") if 32 <= n.start < 48]
    assert [x for x in played(trial.project, "Flauto") if not 32 <= x[0] < 48] == [x for x in played(project, "Flauto") if not 32 <= x[0] < 48]
    for name in ("Piano", "Basso", "Batteria"):
        assert played(trial.project, name) == played(project, name)
    new = trial.project.tracks[-1]
    assert new.name not in [t.name for t in project.tracks] and new.instrument.name == "Clarinet"
    assert {(round(n.start, 3), n.pitch) for n in notes_of(trial.project, new.name)} == {(round(n.start, 3), n.pitch) for n in trial.notes[2]}


@pytest.mark.parametrize("adaptation", [FAITHFUL, ADAPTED])
@pytest.mark.parametrize("key, text", [("G", TUNE), ("D", TUNE.replace("c*5", "c#*5")), ("E minor", "16: 4e*4 4f#*4 8g*4 | 6a*4 2b*4 8a*4 | 16g*4 |")])
def test_melody_keeps_rhythm_and_direction_and_does_not_clash(adaptation, key, text):
    project = song()
    material = tune(text, key)
    trial = st.make_trial(project, material, Options(adaptation, [1, 2]))
    for i, notes in trial.notes.items():
        source = fill_section(material, st.read_structure(project).sections[i])
        assert [(n.start, n.duration) for n in notes] == [(n.start, n.duration) for n in source]
        for (a, b), (c, d) in zip(zip(source, source[1:]), zip(notes, notes[1:])):
            assert (b.pitch > a.pitch) - (b.pitch < a.pitch) == (d.pitch > c.pitch) - (d.pitch < c.pitch)
        low, high = trial.project.tracks[-1].instrument.range_low, trial.project.tracks[-1].instrument.range_high
        assert all(low <= n.pitch <= high for n in notes)
    assert len(check_project(trial.project)) <= len(check_project(project))


def test_only_heavy_notes_change():
    project = song(chords=("G",))
    text = "16: 2g*4 2c*5 2a*4 2b*4 8c*5 |"                         # il do lungo urta il si di Sol; quello di passaggio no
    notes = st.make_trial(project, tune(text), Options(FAITHFUL, [2])).notes[2][:5]
    shift = notes[0].pitch - 67
    assert [n.pitch - shift for n in notes[:4]] == [67, 72, 69, 71] and (notes[4].pitch - shift) % 12 in (7, 11, 2)
    adapted = st.make_trial(project, tune("16: 4g*4 4r 8a*4 |"), Options(ADAPTED, [2])).notes[2][:2]
    assert adapted[1].pitch % 12 in (7, 11, 2)                      # lunga e in fondo alla frase: una nota dell'accordo
    faithful = st.make_trial(project, tune("16: 4g*4 4r 8a*4 |"), Options(FAITHFUL, [2])).notes[2][:2]
    assert faithful[1].pitch % 12 == 9                              # la nona non stona: resta


def test_short_melody_repeats_and_long_one_stops_at_a_phrase():
    section = st.read_structure(song()).sections[2]
    short = tune("16: 4g*4 4a*4 8b*4 |")
    assert [n.start - 32 for n in fill_section(short, section)][::3] == [0, 4, 8, 12]
    long = tune("4: g*4 a*4 2b*4 | g*4 a*4 b*4 c*5 | d*5 c*5 2b*4 | a*4 g*4 a*4 b*4 | c*5 b*4 a*4 g*4 | 4g*4 |")
    notes = fill_section(long, section)
    assert notes[-1].start == 32 + 10 and notes[-1].end == 32 + 12 and len(phrase_ends(long.notes)) == 3
    endless = tune("4: " + "g*4 a*4 b*4 a*4 | " * 6)
    notes = fill_section(endless, section)
    assert notes[-1].end == 48


def test_correcting_a_chord_changes_only_the_melody_around_it():
    project = song(sections=(("Intro", 4), ("Ritornello", 8)))
    s = st.read_structure(project)
    chord = s.chords[6]
    plain = st.make_trial(project, tune(), Options(ADAPTED, [1]), s)
    fixed = st.make_trial(project, tune(), Options(ADAPTED, [1], chords={chord.start: Chord(0, 4, 5, 4)}), s)
    changed = {int(a.start // 4) for a, b in zip(plain.notes[1], fixed.notes[1]) if a != b}
    assert changed and changed <= {5, 6, 7}
    assert plain.project.tracks[-1].volume == fixed.project.tracks[-1].volume


# ---- il materiale

def test_materials_of_every_tab():
    project = song()
    project.patterns.update({"Ritmo": Pattern("Ritmo", GROOVE.split()), "Tema": Pattern("Tema", TUNE.split()),
                             "Accordi": Pattern("Accordi", "8[c*4 e*4] 8[d*4 f*4]".split())})
    names = {kind: [m.name for m in st.song_materials(project, kind)] for kind in (st.RIFF, RHYTHM, MELODY)}
    assert names == {st.RIFF: ["Tema", "Accordi"], RHYTHM: ["Ritmo", "Tema", "Accordi"], MELODY: ["Tema"]}


def test_drums_are_not_a_melody(tmp_path):
    drum = st.read_material(GROOVE, {}, MELODY, get_instrument("Drums"))
    assert "ritmo" in drum.problem
    with pytest.raises(TrialError):
        st.make_trial(song(), drum)
    assert st.read_material("4: [c*4 e*4] [d*4 f*4] |", {}, MELODY).problem
    long = st.read_material(" | ".join(["4: c*4 d*4 e*4 f*4"] * 12), {}, MELODY)
    assert not long.problem and long.bars == 12
    save_project_file(song(), str(tmp_path / "pop.st"))
    source = st.open_material_file(str(tmp_path / "pop.st"))
    part = next(p for p in source.parts if p.percussion)
    material = st.material_from_part(part, 4, 2, "Ritmo", RHYTHM)
    assert material.bars == 2 and starts(material.hits, ("kick",), 0) == [0, 2] and not material.problem
