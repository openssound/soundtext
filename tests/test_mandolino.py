"""Il mandolino: non e' fra i suoni General MIDI, sta nel banco 16 di MuseScore General (e di FluidR3), programma 25."""
import io
import json
import os
import sys

import mido
import pytest

import _config_isolation  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONG = "ST: 2.6\nTempo: 100 BPM\nMetrica: 4/4\n\nTraccia Tremolo [{0}]:\n4: a*4 b*4 c*5 d*5\n\nGuitar:\n4: a*3 b*3 c*4 d*4\n"


def _heads(project, tmp_path):
    from core.midi_export import export_project_to_midi
    path = str(tmp_path / "m.mid")
    export_project_to_midi(project, path)
    return {t.name: [(m.type, getattr(m, "value", None) if m.type == "control_change" else m.program) for m in t
                     if m.type == "program_change" or m.type == "control_change" and m.control == 0] for t in mido.MidiFile(path).tracks}


@pytest.mark.parametrize("name", ["Mandolin", "Mandolino", "Mandoline", "Mandolina"])
def test_the_name_is_known_in_every_language_and_chooses_the_bank(name, tmp_path):
    from core.project_io import parse_project_text
    project = parse_project_text(SONG.format(name), "x")
    assert not project.file_warnings
    heads = _heads(project, tmp_path)
    assert heads["Tremolo"] == [("control_change", 16), ("program_change", 25)]
    assert heads["Guitar"] == [("program_change", 25)]                      # la chitarra resta la chitarra
    assert project.tracks[0].instrument.range_low == 55


def test_a_short_header_and_a_saved_song_keep_the_mandolin(tmp_path):
    from core.instruments import sound_bank
    from core.project_io import parse_project_text, project_to_text
    project = parse_project_text("ST: 2.6\nTempo: 100 BPM\n\nMandolino:\n4: a*4 b*4 c*5 d*5\n", "x")
    assert [sound_bank(t.instrument) for t in project.tracks] == [16]
    again = parse_project_text(project_to_text(project), "x")
    assert [sound_bank(t.instrument) for t in again.tracks] == [16] and not again.file_warnings


def test_other_instruments_stay_in_the_first_bank():
    from core.instruments import DEFAULT_INSTRUMENTS, resolve_instrument_type, sound_bank
    for name in ("Guitar", "Piano", "Violin", "Banjo", "Acoustic_Guitar_Steel", "Drums"):
        assert sound_bank(DEFAULT_INSTRUMENTS.get(name) or resolve_instrument_type(name, name)) == 0, name


def test_the_live_keyboard_falls_back_when_the_soundfont_has_no_such_bank():
    from core.playback import LiveSynth

    class Synth:
        def __init__(self, banks):
            self.banks, self.now = banks, None

        def program_select(self, _channel, _sfid, bank, program):
            if bank not in self.banks:
                return -1
            self.now = (bank, program)
            return 0
    for banks, expected in (((0, 16), (16, 25)), ((0,), (0, 25))):
        live = LiveSynth.__new__(LiveSynth)
        live._synth, live._sfid, live._program_by_channel = Synth(banks), 1, {}
        live.set_program(0, 25, 16)
        assert live._synth.now == expected
        live.set_program(0, 25)                                              # dal mandolino alla chitarra, stesso programma
        assert live._synth.now == (0, 25)
        live._synth = None


def test_no_guitar_samples_are_suggested_for_the_mandolin():
    from core.project_io import parse_project_text
    from core import sound_advice
    project = parse_project_text(SONG.format("Mandolin"), "x")
    programs = {t.name: sound_advice._kind(t) for t in project.tracks}
    assert programs == {"Tremolo": None, "Guitar": 25}


def test_it_can_be_chosen_in_the_formation_of_a_quick_song():
    from core.quick_formation import catalog, role_of
    values = [i["value"] for g in catalog() for i in g["instruments"]]
    assert values.count("Mandolin") == 1 and role_of("Mandolin")


def test_the_phone_packs_and_the_app_know_the_mandolin():
    sys.path.insert(0, os.path.join(ROOT, "mobile", "tools"))
    import riduci_sf3
    spec = json.load(open(riduci_sf3.DATI, encoding="utf-8"))
    assert [16, 25] in spec["varianti"] and (16, 25) in riduci_sf3.wanted_from(spec) and "16/25" in spec["guadagni_db"]
    source = open(os.path.join(ROOT, "mobile", "app", "fonts.js"), encoding="utf-8").read()
    assert 'variants: ["16/25"]' in source


def test_the_engine_of_the_app_tells_the_bank():
    from test_quicksong import _mobile_engine
    e = _mobile_engine().Engine()
    info = e.load(SONG.format("Mandolino"), "x")
    assert [(t["program"], t["bank"]) for t in info["tracks"]] == [(25, 16), (25, 0)]
    track = next(t for t in mido.MidiFile(file=io.BytesIO(e.midi_bytes(0))).tracks if t.name == "Tremolo")
    assert [m.value for m in track if m.type == "control_change" and m.control == 0] == [16]


def test_the_tremolo_of_the_mandolin_is_a_hand_and_not_a_machine():
    from core.midi_export import MANDOLIN_PICKS_PER_SECOND, TICKS_PER_BEAT, mandolin_tremolo
    for bpm in (60, 90, 140):                                                # la mano va uguale a ogni tempo
        picks = mandolin_tremolo(0, 4 * TICKS_PER_BEAT, 74, 100, bpm)
        assert abs(len(picks) / (4 * 60 / bpm) - MANDOLIN_PICKS_PER_SECOND) < 0.5
        assert picks[0][0] == 0 and picks[-1][1] == 4 * TICKS_PER_BEAT and all(a[1] == b[0] and a[0] < a[1] for a, b in zip(picks, picks[1:]))
        assert picks[0][3] == 100 and all(60 <= v < 95 for _a, _b, _n, v in picks[1:]) and len({v for *_x, v in picks}) > 5
        assert picks == mandolin_tremolo(0, 4 * TICKS_PER_BEAT, 74, 100, bpm)
    assert mandolin_tremolo(0, 60, 74, 100, 120) == [(0, 60, 74, 100)]       # una nota troppo breve si pizzica e basta


def test_only_the_mandolin_shakes_that_way(tmp_path):
    from core.midi_export import export_project_to_midi
    from core.project_io import parse_project_text
    notes = {}
    for name in ("Mandolino", "Guitar"):
        path = str(tmp_path / "t.mid")
        export_project_to_midi(parse_project_text(f"ST: 2.6\nTempo: 60 BPM\n\nTraccia Tremolo [{name}]:\n4: 100@ 4a*4$trem\n", "x"), path)
        notes[name] = [m.velocity for t in mido.MidiFile(path).tracks for m in t if m.type == "note_on" and m.velocity]
    assert len(notes["Guitar"]) == 32 and len(set(notes["Guitar"])) == 1
    assert len(notes["Mandolino"]) == 46 and len(set(notes["Mandolino"])) > 5
