"""
La ripresa al sicuro mentre si registra (core.take_recovery): la copia su
disco cresce durante la registrazione, sparisce quando la ripresa si tiene o
si scarta, resta se il processo muore di colpo e al riavvio torna nella sua
traccia, al suo posto.
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import subprocess
import sys
import textwrap

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from PySide6.QtWidgets import QMessageBox

from core import autosave, take_recovery
from core.audio_tracks import AUDIO_SAMPLE_RATE, read_wav
from core.model import Project
from core.project_io import save_project_file
from core.take_recovery import TakeSaver, find_lost_takes
from test_audio_record_dialog_gui import _dialog
from test_autosave import _close_discarding, _crash_session, _window

RATE = AUDIO_SAMPLE_RATE
INFO = {"track_name": "Voce", "project_name": "Canzone", "original_path": None, "start_beat": 8.0,
        "count_in_seconds": 2.0, "latency_ms": 5.0, "input_profile": "voce", "input_channels": "1"}


class FakeRecorder:
    channels, rate = (0,), RATE

    def __init__(self):
        self.chunks, self.alignment_seconds = [], 0.0

    def chunks_from(self, first):
        return self.chunks[first:]

    def add(self, seconds, value=0.25):
        self.chunks.append(np.full((int(seconds * RATE), 1), value, np.float32))
        self.alignment_seconds = 0.008


@pytest.fixture(autouse=True)
def _clean():
    def clean():
        for t in find_lost_takes():
            t.discard()
        for c in autosave.find_recoverable():
            c.discard()
    clean()
    yield
    clean()


def _files():
    folder = take_recovery._folder()
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def _lost_take(seconds=5.0, **info):
    """Una ripresa rimasta su disco: il processo che la scriveva non c'e' piu'."""
    recorder = FakeRecorder()
    saver = TakeSaver(recorder, {**INFO, **info}, interval=60)
    assert saver.start()
    recorder.add(seconds)
    saver.finish()
    saver._lock.unlock()
    saver._lock = None
    [take] = find_lost_takes()
    return take


def test_file_is_readable_while_still_recording():
    recorder = FakeRecorder()
    saver = TakeSaver(recorder, INFO, interval=60)
    assert saver.start()
    path = take_recovery._paths(saver.take_id)[0]
    for n in (1, 2, 3):
        recorder.add(1.0, 0.1 * n)
        saver.flush()
        samples, rate = read_wav(path)
        assert rate == RATE and len(samples) == n * RATE
        assert samples[-1, 0] == pytest.approx(0.1 * n, abs=1e-5)
    assert find_lost_takes() == []                 # si sta ancora registrando
    saver.discard()
    assert _files() == []


def test_process_killed_while_recording_leaves_the_take():
    code = textwrap.dedent("""
        import os, sys, time
        sys.path[:0] = [%r, %r]
        from core import autosave
        autosave.RECOVERY_DIR = %r
        from test_take_recovery import FakeRecorder, INFO, TakeSaver
        r = FakeRecorder()
        s = TakeSaver(r, INFO, interval=0.05)
        assert s.start()
        r.add(3.0); r.add(1.5)
        end = time.time() + 20
        while s._next < 2 and time.time() < end:
            time.sleep(0.02)
        assert s._next == 2
        os._exit(9)                                # come un blocco: niente chiusura dei file
    """) % (ROOT, os.path.join(ROOT, "tests"), autosave.RECOVERY_DIR)
    # con pytest -n (come su GitHub) il figlio erediterebbe PYTEST_XDIST_WORKER, e _config_isolation gli darebbe
    # un'altra cartella quando core e' gia' importato: deve usare quella di questo processo
    env = {name: value for name, value in os.environ.items() if name != "PYTEST_XDIST_WORKER"}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=90, env=env)
    assert out.returncode == 9, out.stderr
    [take] = find_lost_takes()
    assert take.seconds == pytest.approx(2.5) and take.track_name == "Voce"
    assert take.alignment_seconds == pytest.approx(0.008)


def test_take_stopped_during_count_in_is_not_offered():
    recorder = FakeRecorder()
    saver = TakeSaver(recorder, INFO, interval=60)
    assert saver.start()
    recorder.add(1.0)
    saver.finish()
    saver._lock.unlock()
    saver._lock = None
    assert find_lost_takes() == [] and _files() == []


def test_half_written_info_goes_away_with_the_take():
    take = _lost_take()
    with open(take_recovery._paths(take.take_id)[1] + ".123.tmp", "w") as f:
        f.write("{")
    take.discard()
    assert _files() == []


def test_disk_error_does_not_stop_the_recording(monkeypatch):
    monkeypatch.setattr(take_recovery, "_folder", lambda: os.path.join(__file__, "impossibile"))
    saver = TakeSaver(FakeRecorder(), INFO)
    assert not saver.start()
    saver.finish()
    saver.discard()


def test_dialog_keeps_the_copy_until_the_take_is_kept(tmp_path):
    dlg, _t, streams = _dialog(tmp_path)
    dlg.count_in_spin.setValue(1)
    dlg.start_recording()
    streams["duplex"].pump(400)
    assert len(_files()) == 3
    dlg.stop_recording()
    path = take_recovery._paths(dlg._saver.take_id)[0]
    samples, _rate = read_wav(path)
    np.testing.assert_allclose(samples, dlg._take.samples, atol=1e-6)      # tutta la ripresa, uguale
    dlg.keep_take()
    assert os.path.isfile(dlg.result_clip().file) and _files() == []


def test_dialog_discards_the_copy(tmp_path):
    dlg, _t, streams = _dialog(tmp_path)
    dlg.count_in_spin.setValue(1)
    dlg.start_recording()
    streams["duplex"].pump(50)
    dlg.stop_recording()                           # fermata durante il conteggio
    assert _files() == []
    dlg.start_recording()
    streams["duplex"].pump(400)
    dlg.reject()                                   # finestra chiusa mentre registra
    assert _files() == []


def _answer(monkeypatch, *texts):
    asked, left = [], list(texts)
    monkeypatch.setattr(QMessageBox, "exec", lambda self: asked.append(self.text()) or 0)      # il titolo su macOS e' vuoto

    def clicked(self):
        text = left.pop(0)
        return next(b for b in self.buttons() if b.text() == text)
    monkeypatch.setattr(QMessageBox, "clickedButton", clicked)
    return asked


def test_startup_puts_the_take_back_in_the_recovered_project(monkeypatch):
    p = Project(name="Canzone", tempo_bpm=96)
    p.add_audio_track("Voce")
    _crash_session(p, None)
    _lost_take()
    w = _window()
    asked = _answer(monkeypatch, "Recupera", "Recupera")
    w.autosave.offer_recovery()
    assert asked == ["L'ultima volta SoundText non si è chiuso normalmente.",
                     "SoundText si è chiuso durante una registrazione, ma l'audio è stato salvato."]
    [clip] = w.project.find_track("Voce").audio_clips
    assert clip.start_beat == 8.0 and clip.trim_start == pytest.approx(2.0 + 0.008 + 0.005)
    samples, rate = read_wav(clip.file)
    assert rate == RATE and len(samples) == 5 * RATE
    assert w._dirty and _files() == []
    _close_discarding(w, monkeypatch)
    os.remove(clip.file)


def test_startup_opens_the_saved_project_of_the_take(tmp_path, monkeypatch):
    p = Project(name="Canzone", tempo_bpm=96)
    p.add_audio_track("Voce")
    path = str(tmp_path / "Canzone.st")
    save_project_file(p, path)
    _lost_take(original_path=path)
    w = _window()
    _answer(monkeypatch, "Recupera")
    w.autosave.offer_recovery()
    assert w.current_path == path
    [clip] = w.project.find_track("Voce").audio_clips
    assert os.path.dirname(clip.file) == str(tmp_path / "Canzone_audio")
    _close_discarding(w, monkeypatch)


def test_missing_track_is_created_and_later_leaves_the_take(monkeypatch):
    _lost_take(track_name="Chitarra")
    w = _window()
    _answer(monkeypatch, "Decidi dopo")
    w.autosave.offer_recovery()
    assert len(find_lost_takes()) == 1
    _answer(monkeypatch, "Recupera")
    w.autosave.offer_recovery()
    [clip] = w.project.find_track("Chitarra").audio_clips
    assert find_lost_takes() == []
    _close_discarding(w, monkeypatch)
    os.remove(clip.file)


def test_failed_recovery_keeps_the_take(monkeypatch):
    take = _lost_take()
    w = _window()
    monkeypatch.setattr(QMessageBox, "critical", lambda *a, **k: None)
    monkeypatch.setattr("core.audio_recording.write_wav", lambda *a, **k: (_ for _ in ()).throw(OSError("disco pieno")))
    assert not w.autosave.recover_take(take)
    assert os.path.isfile(take.path)
    _close_discarding(w, monkeypatch)
