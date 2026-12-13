"""
Test del motore SFZ interno (core.sfz_engine) sulla libreria sfizioso o
sfizz: si saltano se la libreria non c'e' (vedi SOUNDTEXT_SFZ_LIB).

Esecuzione:
    python3 -m pytest tests/test_sfz_engine.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pytest

from core.sfz_engine import SfzError, SfzInstance, sfz_available

RATE = 48000
needs_lib = pytest.mark.skipif(not sfz_available(), reason="libreria SFZ (sfizioso o sfizz) non trovata")


def _sfz(tmp_path, sample):
    path = tmp_path / f"{sample.strip('*')}.sfz"
    path.write_text(f"<region> sample={sample}\n")
    return str(path)


def _rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


@needs_lib
def test_plays_notes_at_their_time(tmp_path):
    inst = SfzInstance(_sfz(tmp_path, "*sine"), RATE)
    assert inst.regions == 1
    y = inst.render([(0.5, bytes([0x90, 69, 100])), (1.0, bytes([0x80, 69, 0]))], 1.5)
    assert y.shape == (int(1.5 * RATE), 2) and y.dtype == np.float32
    assert _rms(y[:int(0.45 * RATE)]) < 1e-5
    assert _rms(y[int(0.6 * RATE):int(0.9 * RATE)]) > 0.05
    inst.close()


@needs_lib
def test_silence_sfz_and_reset(tmp_path):
    inst = SfzInstance(_sfz(tmp_path, "*silence"), RATE)
    assert _rms(inst.render([(0.0, bytes([0x90, 60, 100]))], 0.3)) < 1e-6
    inst.close()
    inst = SfzInstance(_sfz(tmp_path, "*sine"), RATE)
    inst.render([(0.0, bytes([0x90, 60, 100]))], 0.3)            # nota lasciata accesa
    inst.reset()
    assert _rms(inst.render([], 0.3)[int(0.1 * RATE):]) < 1e-5
    inst.close()


@needs_lib
def test_missing_file_is_a_clear_error(tmp_path):
    with pytest.raises(SfzError, match="non trovato"):
        SfzInstance(str(tmp_path / "manca.sfz"), RATE)


# ------------------------------------------------------------------ come strumento di una traccia

@pytest.fixture
def _plugins():
    from core import plugins
    yield plugins
    plugins.shutdown()


@needs_lib
def test_describe_and_names(tmp_path, _plugins):
    path = _sfz(tmp_path, "*sine")
    ref = "sfz:" + path
    assert _plugins.display_name(ref) == "sine"
    info = _plugins.describe(ref)
    assert (info.format, info.format_label, info.name, info.instrument, info.params) == ("sfz", "SFZ", "sine", True, [])
    with pytest.raises(_plugins.PluginError, match="non trovato"):
        _plugins.describe("sfz:" + str(tmp_path / "manca.sfz"))


@needs_lib
def test_track_played_by_the_sfz_engine(tmp_path, _plugins):
    from core.effect_render import clear_stem_cache
    from core.model import Project
    from core.playback import render_project_mix
    p = Project(name="prova")
    track = p.add_track("Synth", "Piano", "4: c*4 e*4 g*4 c*5")
    for sample, loud in (("*sine", True), ("*silence", False)):
        clear_stem_cache()
        track.synth = "sfz:" + _sfz(tmp_path, sample)
        y, _rate = render_project_mix(p)
        assert (_rms(y) > 1e-3) == loud, sample


# ------------------------------------------------------------------ interfaccia

def _app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _picker(monkeypatch, found=True, current_ref=""):
    from core import plugins, sfz_engine
    from gui.plugin_dialogs import SFZ_CHOICE, PluginPickerDialog
    monkeypatch.setattr(plugins, "scan_plugins", lambda refresh=False, progress=None: [])
    monkeypatch.setattr(plugins, "quick_scan", lambda: ([], 0))
    monkeypatch.setattr(sfz_engine, "library_found", lambda: "/x/libsfizz.so" if found else "")
    dialog = PluginPickerDialog(None, instrument=True, current_ref=current_ref)
    item = next(dialog.tree.topLevelItem(i) for i in range(dialog.tree.topLevelItemCount())
                if dialog.tree.topLevelItem(i).data(0, 0x0100) == SFZ_CHOICE)
    return dialog, item


def test_picker_chooses_an_sfz_file(tmp_path, monkeypatch):
    _app()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QFileDialog
    path = _sfz(tmp_path, "*sine")
    dialog, item = _picker(monkeypatch)
    assert item.flags() & Qt.ItemIsEnabled
    dialog.tree.setCurrentItem(item)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: ("", "")))
    dialog._accept_if_usable()                                   # scelta del file annullata: si resta qui
    assert dialog.result() == 0 and dialog.selected_ref() is None
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (path, "")))
    from PySide6.QtWidgets import QMessageBox
    answers, asked = [QMessageBox.No, QMessageBox.Yes], []
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a: asked.append(a[2]) or answers.pop(0)))
    dialog._accept_if_usable()                                   # solo *sine: avviso, "No" non lo sceglie
    assert dialog.result() == 0 and dialog.selected_ref() is None and "sample=*sine" in asked[0]
    dialog._accept_if_usable()                                   # "Si'": lo usa lo stesso
    # il riferimento puo' essere "sfz:~/..." (su Windows la cartella dei file
    # temporanei sta in quella dell'utente): conta che porti allo stesso file
    from core.plugin_worker import parse_ref
    assert dialog.result() == 1 and dialog.selected_ref().startswith("sfz:")
    assert parse_ref(dialog.selected_ref())[1] == path


def test_picker_shows_the_current_sfz_and_a_missing_library(tmp_path, monkeypatch):
    _app()
    from PySide6.QtCore import Qt
    path = _sfz(tmp_path, "*sine")
    dialog, item = _picker(monkeypatch, current_ref="sfz:" + path)
    assert dialog.tree.currentItem() is item and "sine" in item.text(0)
    assert dialog.selected_ref() == "sfz:" + path
    dialog, item = _picker(monkeypatch, found=False)
    from gui.plugin_dialogs import SFZ_LIBRARY_COMMAND     # il comando cambia col sistema
    assert not item.flags() & Qt.ItemIsEnabled and SFZ_LIBRARY_COMMAND in item.toolTip(0)


def test_track_gets_the_sfz_instrument_without_parameters_window(tmp_path, monkeypatch):
    _app()
    from PySide6.QtWidgets import QDialog
    from gui import plugin_dialogs
    from gui.main_window import MainWindow
    ref = "sfz:" + _sfz(tmp_path, "*sine")

    class FakePicker:
        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.Accepted

        def selected_ref(self):
            return ref
    opened = []
    monkeypatch.setattr(plugin_dialogs, "PluginPickerDialog", FakePicker)
    monkeypatch.setattr(plugin_dialogs.PluginParamsDialog, "exec", lambda self: opened.append(self) or 1)
    w = MainWindow()
    w.project.add_track("Marimba", "Piano", "4: c d e f")
    w.refresh_mixer()
    w.choose_track_synth("Marimba")
    assert w.project.get_track("Marimba").synth == ref and not opened
    assert "sine (SFZ)" in w.track_headers["Marimba"].instr_label.toolTip() + w.track_headers["Marimba"].instr_label.text()


@needs_lib
def test_signature_follows_the_sfz_file(tmp_path, _plugins):
    path = _sfz(tmp_path, "*sine")
    before = _plugins.signature("sfz:" + path, {}, "")
    os.utime(path, (1, 1))
    assert _plugins.signature("sfz:" + path, {}, "") != before


@needs_lib
def test_instrument_in_the_home_folder_is_saved_portable(tmp_path, monkeypatch, _plugins):
    """Uno strumento nella cartella dell'utente si scrive "sfz:~/...": lo
    stesso progetto trova lo strumento su un altro computer (/home/...,
    /Users/...) dove sta nella stessa posizione."""
    from core.plugin_worker import parse_ref
    from core.plugins import home_relative
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    (tmp_path / "Strumenti").mkdir()
    path = _sfz(tmp_path / "Strumenti", "*sine")
    assert home_relative(path) == "~/Strumenti/" + os.path.basename(path)
    assert home_relative("/altrove/x.sfz") == "/altrove/x.sfz"
    ref = "sfz:" + home_relative(path)
    assert parse_ref(ref)[1] == path
    assert _plugins.describe(ref).name


def _random_choice_sfz(tmp_path):
    """Un .sfz con due campioni diversi scelti a caso (lorand/hirand)."""
    from core.audio_tracks import write_wav
    # piu' corti della parte che sfizz precarica (8192 frame): oltre, li legge
    # in sottofondo e su una macchina carica (test in parallelo) il risultato
    # dipende dai tempi del disco, non dalle scelte casuali che il test controlla
    t = np.arange(4000) / 48000.0
    for name, freq in (("a.wav", 220.0), ("b.wav", 330.0)):
        write_wav(str(tmp_path / name), (0.5 * np.sin(2 * np.pi * freq * t)).reshape(-1, 1).astype(np.float32), 48000)
    path = tmp_path / "caso.sfz"
    path.write_text("<region> sample=a.wav lorand=0 hirand=0.5 key=60 ampeg_release=0.01\n"
                    "<region> sample=b.wav lorand=0.5 hirand=1 key=60 ampeg_release=0.01\n")
    return str(path)


@needs_lib
def test_render_with_random_regions_is_repeatable(tmp_path):
    """Le scelte casuali di sfizz avanzano a ogni nota in tutta la libreria:
    render_reproducible e FreshSfz (un'istanza mai suonata, con una copia
    nuova della libreria) danno ogni volta lo stesso audio, con le note che
    scelgono comunque campioni diversi fra loro."""
    from core.sfz_engine import FreshSfz, render_reproducible
    path = _random_choice_sfz(tmp_path)
    events = []
    for k in range(16):
        events += [(k * 0.25, bytes([0x90, 60, 100])), (k * 0.25 + 0.2, bytes([0x80, 60, 0]))]
    first = render_reproducible(path, 48000, events, 4.5)
    assert np.abs(first).max() > 0.01
    notes = [first[int(k * 0.25 * 48000):int(k * 0.25 * 48000) + 3000, 0] for k in range(16)]
    assert any(not np.allclose(notes[0], n, atol=1e-4) for n in notes[1:])   # casuale dentro il render
    for _ in range(2):
        assert np.array_equal(render_reproducible(path, 48000, events, 4.5), first)
    fresh = FreshSfz(path, 48000)
    try:
        fresh.prepare()
        for _ in range(3):                   # l'istanza pronta e quelle preparate dopo
            assert np.array_equal(fresh.render(events, 4.5), first)
    finally:
        fresh.close()


@needs_lib
@pytest.mark.skipif(sys.platform == "win32", reason="il backslash e' gia' il separatore su Windows")
def test_a_file_written_for_windows_still_loads_its_samples(tmp_path):
    """La Shinyguitar scrive 'sample=electric\\db2.wav': su Linux e macOS non trovava nessun campione e la traccia
    restava muta. Il file si ricarica con la barra, e la copia di lavoro non resta nella cartella."""
    import wave
    samples = tmp_path / "Samples" / "electric"
    samples.mkdir(parents=True)
    t = np.arange(RATE) / RATE
    data = (np.sin(2 * np.pi * 440 * t) * 20000).astype("<i2")
    with wave.open(str(samples / "a.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    programs = tmp_path / "Programs"
    programs.mkdir()
    sfz = programs / "electric.sfz"
    sfz.write_text("<region>\nsample=..\\Samples\\electric\\a.wav\nkey=69\n")
    inst = SfzInstance(str(sfz), RATE)
    assert inst.regions == 1
    y = inst.render([(0.0, bytes([0x90, 69, 100])), (0.5, bytes([0x80, 69, 0]))], 0.8)
    assert _rms(y) > 1e-3
    assert os.listdir(programs) == ["electric.sfz"]                     # nessuna copia lasciata
    assert sfz.read_text().count("\\") == 3                              # e l'originale e' com'era


@needs_lib
def test_a_program_meant_to_be_included_finds_its_samples(tmp_path):
    """Programs/electric_one.sfz della Shinyguitar non ha default_path (lo mette chi lo include) e i campioni stanno in
    ../Samples: caricato da solo restava muto."""
    import wave
    samples = tmp_path / "Samples" / "electric"
    samples.mkdir(parents=True)
    t = np.arange(RATE) / RATE
    data = (np.sin(2 * np.pi * 440 * t) * 20000).astype("<i2")
    with wave.open(str(samples / "a.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    programs = tmp_path / "Programs"
    programs.mkdir()
    sfz = programs / "electric_one.sfz"
    sfz.write_text("<group>\nkey=69\n\n<region>\nsample=electric\\a.wav\n")
    inst = SfzInstance(str(sfz), RATE)
    assert inst.regions == 1
    y = inst.render([(0.0, bytes([0x90, 69, 100])), (0.5, bytes([0x80, 69, 0]))], 0.8)
    assert _rms(y) > 1e-3
    assert os.listdir(programs) == ["electric_one.sfz"]                  # nessuna copia lasciata
