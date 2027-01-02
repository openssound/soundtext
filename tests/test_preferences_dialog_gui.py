"""Le schede di «Preferenze» (gui.preferences_dialog): ogni scelta vale subito."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QCheckBox, QWidget

_app = QApplication.instance() or QApplication([])

from core import settings
from gui.preferences_dialog import DISK_CACHE, MIDI_IMPORT, PreferencesDialog


class _Owner(QWidget):
    """Quello che le schede usano della finestra principale."""

    def __init__(self):
        super().__init__()
        self.humanize_checkbox = QCheckBox()
        self.restarted, self.reloaded = 0, 0
        self.metronome_engine = self

    def _on_mixer_changed(self, _track):
        self.restarted += 1

    def reload_sounds(self):
        self.reloaded += 1


def test_the_threshold_follows_slide_and_every_choice_is_saved_at_once():
    orig = (settings.get_midi_import_slide_sensitive(), settings.get_midi_import_slide_threshold())
    try:
        settings.set_midi_import_slide_sensitive(False)
        owner = _Owner()
        dlg = PreferencesDialog(owner, MIDI_IMPORT)
        page = dlg.tabs.currentWidget()
        assert not page.slide_check.isChecked()
        assert not page.threshold_spin.isEnabled()
        page.slide_check.setChecked(True)
        assert page.threshold_spin.isEnabled()
        page.threshold_spin.setValue(0.65)
        assert settings.get_midi_import_min_bend_semitones() == 0.65
    finally:
        settings.set_midi_import_slide_threshold(orig[1])
        settings.set_midi_import_slide_sensitive(orig[0])


def test_humanize_restarts_the_listening_only_when_it_is_on():
    original = settings.get_humanize_amount()
    try:
        settings.set_humanize_amount(30)
        owner = _Owner()
        dlg = PreferencesDialog(owner)
        page = dlg.tabs.currentWidget()
        page.amount_slider.setValue(40)
        assert owner.restarted == 0
        owner.humanize_checkbox.setChecked(True)
        page.amount_slider.setValue(50)
        assert owner.restarted == 1 and settings.get_humanize_amount() == 50
    finally:
        settings.set_humanize_amount(original)


def test_the_cache_is_measured_when_its_tab_is_shown(monkeypatch):
    from core import disk_cache
    measured = []
    monkeypatch.setattr(disk_cache, "total_size", lambda: measured.append(1) or 5 * 1024 ** 2)
    owner = _Owner()
    dlg = PreferencesDialog(owner)
    dlg.show()
    assert not measured
    dlg.tabs.setCurrentWidget(dlg.pages[DISK_CACHE])
    assert measured and dlg.pages[DISK_CACHE].total_label.text() == "5 MB"
    dlg.close()
