"""
Riarmonizza un giro gia' scritto (un box di soli accordi): le stesse
trasformazioni del giro armonico generato (core.rhythm_generate.
reharmonize_text) con un cursore "quanto ricco" e un'altra versione a ogni
clic. Il risultato si vede prima di sostituire il box.
"""

import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QGroupBox, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout,
)

from core.accidental_style import styled
from core.i18n import tr
from core.instruments import get_instrument
from core.key_detect import detect_key_of_text
from core.model import Project
from core.playback import PlaybackEngine
from core.rhythm_generate import reharmonize_text

from .dialog_style import explain
from .listening import ListenButton
from .note_drawing import ChordButtons
from .rhythm_generate_dialog import project_bar_beats
from .theme import BAD

KEYS = ["C", "G", "D", "A", "E", "B", "F#", "F", "Bb", "Eb", "Ab", "Db",
        "Am", "Em", "Bm", "F#m", "C#m", "G#m", "Dm", "Gm", "Cm", "Fm", "Bbm", "Ebm"]


def can_reharmonize(text: str, patterns) -> bool:
    try:
        reharmonize_text(text, patterns, "C", 0.0)
        return True
    except Exception:       # testo non valido (NotationError) o con note: non si offre
        return False


def preview_project(project, *parts) -> Project:
    """Un brano di prova con il tempo e la metrica di 'project': una traccia per ogni (strumento, testo)."""
    preview = Project(name="preview", tempo_bpm=project.tempo_bpm, time_sig=project.time_sig, key=project.key)
    preview.patterns = project.patterns
    for i, (instrument, text) in enumerate(parts, 1):
        preview.add_track(f"Anteprima {i}", instrument, text)
    return preview


class ReharmonizeDialog(QDialog):
    def __init__(self, parent, project, text: str, box_name: str):
        super().__init__(parent)
        self.setWindowTitle(tr("Riarmonizza '{name}'", name=box_name))
        self.project = project
        self.source = text
        self._seed = random.randrange(1 << 30)
        self._result = None
        self._playback = PlaybackEngine()
        self._sounding = None                  # quale dei due giri si sta ascoltando
        self._bar_beats = project_bar_beats(project) or 4.0
        layout = QVBoxLayout(self)
        layout.addWidget(explain(tr("Cambia gli accordi del giro senza toccare la melodia. Un clic su un accordo nuovo lo sostituisce.")))

        row = QHBoxLayout()
        layout.addLayout(row)
        key_label = QLabel(tr("Tonalità:"))
        row.addWidget(key_label)
        self.key_combo = QComboBox()
        self.key_combo.setEditable(True)
        self.key_combo.addItems(KEYS)
        key = project.key or detect_key_of_text(text, project.patterns) or "C"
        self.key_combo.setCurrentText(key)
        self.key_combo.currentTextChanged.connect(self._update)
        key_label.setBuddy(self.key_combo)
        row.addWidget(self.key_combo)
        row.addSpacing(12)
        rich_label = QLabel(tr("Quanto ricco:"))
        row.addWidget(rich_label)
        self.richness = QSlider(Qt.Horizontal)
        self.richness.setRange(0, 100)
        self.richness.setValue(50)
        self.richness.setToolTip(tr(
            "0 = il giro com'è. Salendo: settime e none, dominanti secondarie e II-V verso l'accordo "
            "dopo, sostituti di tritono, iv minore prima del I."))
        self.richness.valueChanged.connect(self._update)
        rich_label.setBuddy(self.richness)
        row.addWidget(self.richness, 1)
        self.other_btn = QPushButton(tr("Altra versione"))
        self.other_btn.clicked.connect(self._reroll)
        row.addWidget(self.other_btn)

        before_box = QGroupBox(tr("Prima"))
        before_side = QVBoxLayout(before_box)
        self.before_chords = ChordButtons(editable=False)
        self.before_chords.setMinimumHeight(60)
        self.before_chords.show_text(text, project.patterns, get_instrument("Piano"), self._bar_beats)
        before_side.addWidget(self.before_chords)
        self.play_before = ListenButton(self._play_before, self._playback.stop, self._before_sounds)
        before_side.addWidget(self.play_before, 0, Qt.AlignLeft)
        layout.addWidget(before_box, 1)
        after_box = QGroupBox(tr("Dopo"))
        after_side = QVBoxLayout(after_box)
        self.after_chords = ChordButtons()
        self.after_chords.setMinimumHeight(60)
        self.after_chords.text_edited.connect(self._edited)
        after_side.addWidget(self.after_chords)
        self.play_after = ListenButton(self._play_after, self._playback.stop, self._after_sounds)
        after_side.addWidget(self.play_after, 0, Qt.AlignLeft)
        layout.addWidget(after_box, 1)
        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet(f"color: {BAD};")
        layout.addWidget(self.error_label)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("Usa questi accordi"))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.resize(720, 430)
        self._update()

    def _reroll(self):
        self._seed = random.randrange(1 << 30)
        self._update()

    def _update(self, *_args):
        key = self.key_combo.currentText().strip()
        try:
            self._result = reharmonize_text(self.source, self.project.patterns, key,
                                            self.richness.value() / 100.0, seed=self._seed, bar_beats=self._bar_beats)
            self.error_label.setText("")
            self.error_label.hide()
            self.after_chords.key = key or "C"
        except ValueError as e:
            self._result = None
            self.error_label.setText(str(e))
            self.error_label.show()
        self._show_result()

    def _edited(self, text: str):
        """Un accordo cambiato a mano: resta finche' non si chiede un'altra versione."""
        self._result = text
        self._show_result()

    def _show_result(self):
        self.after_chords.show_text(self._result or "", self.project.patterns, get_instrument("Piano"), self._bar_beats)
        self.play_after.setEnabled(bool(self._result))
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(bool(self._result))
        if self._after_sounds():               # si sente subito la versione nuova
            self._play_after() if self._result else self._playback.stop()

    def _play(self, text: str, which: str):
        self._playback.stop()
        self._sounding = which
        self._playback.play(preview_project(self.project, ("Piano", text)), only_audible=False)

    def _play_before(self):
        self._play(self.source, "before")

    def _play_after(self):
        self._play(self._result, "after")

    def _before_sounds(self) -> bool:
        return self._sounding == "before" and self._playback.is_playing()

    def _after_sounds(self) -> bool:
        return self._sounding == "after" and self._playback.is_playing()

    def done(self, result):
        self._playback.stop()
        super().done(result)

    def result_text(self):
        return styled(self._result)
