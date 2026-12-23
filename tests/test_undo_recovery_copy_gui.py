"""
Test GUI (PySide6, offscreen): dopo Annulla e Ripeti la copia di recupero e
la vista Partitura seguono il brano che si vede.

Esecuzione:
    python3 -m pytest tests/test_undo_recovery_copy_gui.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from PySide6.QtWidgets import QApplication

from core.model import Project
from core.project_io import load_project_file
from gui.main_window import MainWindow
from gui.score_view import ScoreView

_app = QApplication.instance() or QApplication([])

BEFORE, AFTER = "4: c d e f |", "4: g g g g |"


@pytest.fixture
def window():
    w = MainWindow()
    project = Project(name="prova")
    project.add_track("Piano", "Piano", BEFORE)
    w._replace_project(project)
    w.project.tracks[0].text = AFTER
    w._mark_dirty()
    assert w.autosave.save_now()
    yield w
    w.autosave.close()


def _copy_text(w):
    return load_project_file(w.autosave.session._st).tracks[0].text


def test_copy_follows_undo_and_redo(window):
    assert _copy_text(window) == AFTER
    window.undo()
    assert window.project.tracks[0].text == BEFORE
    assert window.autosave.save_now() and _copy_text(window) == BEFORE
    window.redo()
    assert window.autosave.save_now() and _copy_text(window) == AFTER


def test_undo_after_saving_makes_a_copy(window, tmp_path):
    window.current_path = str(tmp_path / "brano.st")
    window.save_project()
    assert not window._dirty and not window.autosave.save_now()
    window.undo()
    assert window._dirty and window.autosave.save_now() and _copy_text(window) == BEFORE


def test_undo_is_not_a_new_step(window):
    window.undo()
    assert not window.history.can_undo() and window.history.can_redo()
    window.redo()
    assert window.history.can_undo() and not window.history.can_redo()


def test_score_view_notices_undo(window):
    view = ScoreView(window)
    shown = view._shown_key
    window.undo()
    assert view._key() != shown
