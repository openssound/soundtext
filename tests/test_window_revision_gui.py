"""Le finestre ritoccate: brano vuoto, pannello Effetti, domande, ricerca nei download, gruppi di parametri, clip.

Esecuzione:
    python3 -m pytest tests/test_window_revision_gui.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

app = QApplication.instance() or QApplication([])

from core.model import Project
from gui import questions
from gui.main_window import MainWindow
from gui.names import readable_name


@pytest.fixture
def window():
    w = MainWindow()
    w.resize(1200, 720)
    w.show()
    app.processEvents()
    yield w
    w._dirty = False
    w.close()


def test_an_empty_song_shows_three_invitations_in_both_views(window):
    welcome = window.welcome
    assert welcome.isVisible() and welcome.width() <= window.center_stack.width()
    window.arrangement_action.setChecked(False)
    assert window.center_stack.children()[-1] is welcome        # sopra la pagina appena scelta
    welcome.track_btn.menu().aboutToShow.emit()
    assert len(welcome.track_btn.menu().actions()) > 5
    window.project.add_track("Piano", "Piano", "")
    window.refresh_mixer()
    assert not welcome.isVisible()
    window.project.remove_track("Piano")
    window.refresh_mixer()
    assert welcome.isVisible()


def test_effects_panel_is_lower_until_the_first_effect(window):
    from core.effects import EFFECT_KINDS
    window.project.add_track("Piano", "Piano", "4: c")
    window.refresh_mixer()
    window.open_effects_panel("Piano")
    panel = window.effects_panel
    app.processEvents()
    low = panel.height()
    assert panel.add_btn.property("primary") and not panel.bypass_btn.isEnabled()
    panel.add_effect(next(k for k in EFFECT_KINDS if k not in ("nam", "plugin")))
    app.processEvents()
    assert panel.height() > low and panel.bypass_btn.isEnabled() and not panel.add_btn.property("primary")


def test_instrument_names_are_read_without_underscores(window):
    assert readable_name("Acoustic_Guitar_Steel") == "Acoustic Guitar Steel"


def test_opening_a_song_shows_its_name_and_not_the_path(window, tmp_path):
    from core.project_io import save_project_file
    path = str(tmp_path / "prova.st")
    save_project_file(Project(name="prova"), path)
    window._load_and_apply_project(path)
    message = window.statusBar().currentMessage()
    assert "prova" in message and str(tmp_path) not in message


@pytest.mark.parametrize("press, expected", [("Elimina la traccia", True), ("Annulla", False), (None, False)])
def test_questions_have_buttons_that_say_the_action(press, expected):
    seen = []

    def answer():
        box = QApplication.activeModalWidget()
        assert isinstance(box, QMessageBox)
        seen.extend(b.text() for b in box.buttons())
        if press is None:
            box.reject()                                # Esc o la X
        else:
            next(b for b in box.buttons() if b.text() == press).click()

    QTimer.singleShot(50, answer)
    assert questions.confirm(None, "Conferma", "Rimuovere?", "Elimina la traccia") is expected
    assert sorted(seen) == ["Annulla", "Elimina la traccia"]


@pytest.mark.parametrize("safe, default", [(False, "Elimina"), (True, "Annulla")])
def test_enter_does_not_confirm_what_cannot_be_undone(safe, default, monkeypatch):
    chosen = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: chosen.append(box.defaultButton().text()))
    questions.confirm(None, "t", "x", "Elimina", safe=safe)
    assert chosen == [default]


def test_tell_writes_in_the_status_bar_of_the_window_behind_a_dialog(window):
    questions.tell(QDialog(window), "Fatto")
    assert window.statusBar().currentMessage() == "Fatto"
    questions.tell(None, "Nessuna finestra")             # non deve fallire


def test_downloads_can_be_searched_and_show_the_total_size():
    from gui.download_dialog import DownloadDialog
    dialog = DownloadDialog()
    rows = dialog._rows()
    dialog.search.setText("fluidr3")
    shown = [r for r in rows if not r.isHidden()]
    assert shown and len(shown) < len(rows)
    dialog.search.setText("")
    assert not any(r.isHidden() for r in rows)
    dialog.set_checked([])
    empty = dialog.space_text()
    missing = [k for k, item in dialog._items.items() if not item.installed][:1]
    dialog.set_checked(missing)
    assert not missing or dialog.space_text() != empty
    dialog.close()


def test_harmonize_changes_one_chord_from_its_button():
    from gui.harmonize_dialog import HarmonizeDialog
    dialog = HarmonizeDialog(None, Project(name="t"), "4: c*5 e g e | a f a f | g b*5 g | c r r r", "Tema")
    before = dialog.result_text()
    assert dialog.chords.spans and before
    dialog._edited("1: 1F 1F 1F 1F")
    assert dialog.result_text() == "1: 1F 1F 1F 1F" != before
    dialog.close()


def test_plugin_parameters_are_under_the_title_of_their_group(monkeypatch):
    from core import plugins
    from gui.plugin_dialogs import PluginParamsDialog
    info = plugins.PluginInfo(ref="lv2:x", format="lv2", name="Synth", params=[
        plugins.PluginParam("a", "Pitch", 0, 1, 0.5, group="Osc 1"), plugins.PluginParam("b", "Cutoff", 0, 1, 0.3, group="Filtro"),
        plugins.PluginParam("c", "Volume", 0, 1, 0.3)])
    monkeypatch.setattr(plugins, "is_described", lambda ref: True)
    monkeypatch.setattr(plugins, "describe", lambda ref: info)
    monkeypatch.setattr(plugins, "parameter_texts", lambda *a: {})
    dialog = PluginParamsDialog(None, "lv2:x", {}, "")
    assert len(dialog._heads) == 3
    dialog.close()


def test_system_plugin_folders_are_listed_but_cannot_be_removed():
    from gui.plugin_dialogs import PluginDirsDialog
    dialog = PluginDirsDialog()
    system = dialog.list.count()
    dialog.list.addItem("/miei/vst3")
    assert dialog.dirs() == ["/miei/vst3"]
    dialog.list.setCurrentRow(system)
    assert dialog.remove_btn.isEnabled()
    dialog.remove_btn.click()
    assert dialog.list.count() == system and dialog.dirs() == [] and not dialog.remove_btn.isEnabled()
    dialog.close()


def test_clip_commands_appear_with_a_selection(window, tmp_path):
    import gui.clip_editor as clip_editor
    from core.audio_tracks import AUDIO_SAMPLE_RATE, AudioClip, write_wav
    path = str(tmp_path / "a.wav")
    write_wav(path, np.zeros((AUDIO_SAMPLE_RATE, 1), dtype=np.float32), AUDIO_SAMPLE_RATE)
    clip = AudioClip("Strofa", path, 0.0)
    window.project.add_audio_track("Voce").audio_clips.append(clip)
    window.refresh_mixer()
    dialog = clip_editor.ClipEditorDialog(window.arrangement_view, "Voce", clip)
    buttons = (dialog.silence_btn, dialog.attenuate_btn, dialog.restore_btn, dialog.split_btn, dialog.zoom_selection_btn)
    assert all(b.isHidden() for b in buttons)
    dialog.wave.selection = (0.2, 0.6)
    dialog._on_selection()
    assert not any(b.isHidden() for b in buttons)
    dialog.close()
