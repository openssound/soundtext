"""
Test GUI (PySide6, offscreen) di Annulla durante la riorganizzazione dei
pattern: il lavoro si ferma, il progetto resta com'era e la finestra non si
blocca; senza Annulla il risultato arriva nel progetto e si puo' annullare.

Esecuzione:
    python3 -m pytest tests/test_reorganize_cancel_gui.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import copy
import os
import random
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox, QProgressDialog, QPushButton

from core.model import Project
from core.reorganize import apply_reorganized, expand_patterns_for_project, extract_patterns_for_project
from gui.main_window import MainWindow

_app = QApplication.instance() or QApplication([])


def _song(tracks=6, notes=120):
    rng = random.Random(3)
    motifs = [" ".join(rng.choice("cdefgab") for _ in range(8)) for _ in range(6)]
    project = Project(name="prova")
    for i in range(tracks):
        project.add_track(f"T{i}", "Piano", "4: " + " ".join(rng.choice(motifs) for _ in range(notes)))
    return project


def _until(condition, seconds=20.0):
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        _app.processEvents()
        time.sleep(0.002)
    assert condition()


@pytest.fixture
def window():
    w = MainWindow()
    w._replace_project(_song())
    return w


def _dialog(w):
    return w.findChildren(QProgressDialog)[-1]


def _press_cancel(dialog):
    # il pulsante: QProgressDialog.cancel() chiude la finestra ma non emette canceled
    dialog.findChild(QPushButton).click()


def test_cancel_stops_the_work_and_leaves_the_project(window):
    before = copy.deepcopy(window.project)
    done = []

    def unhurried(project, progress_callback):
        # a ogni passo un respiro: altrimenti su un computer veloce il lavoro finisce, e la finestra si chiude, prima di Annulla
        def step(frac):
            time.sleep(0.05)
            progress_callback(frac)
        return extract_patterns_for_project(project, progress_callback=step)

    window._run_reorganize(unhurried, done.append, "prova")
    dialog = _dialog(window)
    _until(lambda: dialog.value() >= 1)
    assert window._reorganize_workers
    _press_cancel(dialog)
    _until(lambda: not window._reorganize_workers, 5.0)
    _app.processEvents()
    assert not done and window.project == before
    assert not window._dirty and not window.history.can_undo()


def test_cancel_with_very_frequent_progress_does_not_freeze(window):
    def busy(project, progress_callback):
        i = 0
        while True:
            i += 1
            progress_callback((i % 100) / 100)

    for _ in range(5):
        window._run_reorganize(busy, lambda r: pytest.fail("annullata"), "prova")
        dialog = _dialog(window)
        _until(lambda: dialog.value() > 0)
        _press_cancel(dialog)
        _until(lambda: not window._reorganize_workers, 5.0)


def test_a_slow_window_never_has_more_than_one_progress_in_the_queue(window):
    calls = [0]

    def busy(project, progress_callback):
        while True:
            calls[0] += 1
            progress_callback((calls[0] % 100) / 100)

    window._run_reorganize(busy, lambda r: pytest.fail("annullata"), "prova")
    seen = []
    next(iter(window._reorganize_workers)).progress.connect(seen.append)
    time.sleep(0.5)                     # la finestra non risponde, il lavoro va avanti
    assert calls[0] > 100
    dialog = _dialog(window)
    dialog.setValue = lambda _v: None   # senza eventi annidati: si conta solo cio' che era in coda
    _press_cancel(dialog)
    _until(lambda: not window._reorganize_workers, 5.0)
    assert len(seen) <= 2


def test_cancel_after_the_work_has_ended_discards_the_result(window):
    before = copy.deepcopy(window.project)

    def quick(project, progress_callback):
        project.tracks[0].text = "4: c |"
        return {"T0": {}}

    window._run_reorganize(quick, lambda r: pytest.fail("annullata"), "prova")
    worker = next(iter(window._reorganize_workers))
    assert worker.wait(5000)            # finito, ma il segnale e' ancora in coda
    _press_cancel(_dialog(window))
    _until(lambda: not window._reorganize_workers, 5.0)
    assert window.project == before


def test_without_cancel_the_result_is_applied_and_undoable(window):
    window._replace_project(_song(tracks=2, notes=20))
    before = copy.deepcopy(window.project)
    track, patterns = window.project.tracks[0], window.project.patterns
    window._run_reorganize(extract_patterns_for_project, lambda r: window._finish_reorganize_ui("fatto"), "prova")
    _until(lambda: window.project.patterns)
    _until(lambda: not window._reorganize_workers)
    assert window.project.tracks[0] is track and window.project.patterns is patterns
    assert "%" in track.text
    window.undo()
    assert window.project == before


def test_error_leaves_the_project(window, monkeypatch):
    messages = []
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda _p, _t, text, *a: messages.append(text)))
    before = copy.deepcopy(window.project)

    def broken(project, progress_callback):
        project.tracks[0].text = ""
        raise ValueError("prova d'errore")

    window._run_reorganize(broken, lambda r: pytest.fail("errore"), "prova")
    _until(lambda: messages)
    assert messages == ["prova d'errore"] and window.project == before


def test_work_on_a_copy_gives_the_same_result():
    for func in (extract_patterns_for_project, expand_patterns_for_project):
        direct = _song(tracks=2, notes=20)
        if func is expand_patterns_for_project:
            extract_patterns_for_project(direct)
        project = copy.deepcopy(direct)
        work = copy.deepcopy(direct)
        assert func(direct) == func(work)
        apply_reorganized(project, work)
        assert project == direct
