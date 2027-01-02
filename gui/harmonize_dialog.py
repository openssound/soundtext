"""
Armonizza una melodia (core.harmonize): dal box, dalla traccia o dalla clip
audio scelta, gli accordi in tre versioni (semplice, diatonica, ricca), un
accordo per battuta o per mezza battuta; il risultato va in una traccia di
accordi nuova, allineata alla melodia.
"""

import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QGroupBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from core.accidental_style import styled
from core.harmonize import harmonize, melody_key, melody_notes
from core.i18n import tr
from core.instruments import get_instrument
from core.playback import PlaybackEngine

from .dialog_style import explain
from .listening import ListenButton
from .note_drawing import ChordButtons
from .reharmonize_dialog import KEYS, preview_project
from .rhythm_generate_dialog import project_bar_beats
from .theme import BAD


def version_labels():
    return {"simple": tr("Semplice (I, IV, V)"), "diatonic": tr("Diatonica (tutti i gradi)"),
            "rich": tr("Ricca (settime, dominanti secondarie)")}


class HarmonizeDialog(QDialog):
    def __init__(self, parent, project, melody_text: str, source_name: str, instrument_name: str = "Piano"):
        """instrument_name: lo strumento della melodia, per ascoltarla insieme agli accordi."""
        super().__init__(parent)
        self.setWindowTitle(tr("Armonizza '{name}'", name=source_name))
        self.project = project
        self.melody, self.instrument_name = melody_text, instrument_name
        self._playback = PlaybackEngine()
        self.notes = melody_notes(melody_text, project.patterns)
        self._seed = random.randrange(1 << 30)
        self._result = None
        self.bar_beats = project_bar_beats(project) or 4.0
        layout = QVBoxLayout(self)
        layout.addWidget(explain(tr("Trova gli accordi per questa melodia e li mette in una traccia nuova. Un clic su un accordo lo cambia.")))

        row = QHBoxLayout()
        layout.addLayout(row)
        row.addWidget(QLabel(tr("Versione:")))
        self.version_combo = QComboBox()
        for key, label in version_labels().items():
            self.version_combo.addItem(label, key)
        self.version_combo.setCurrentIndex(1)
        self.version_combo.currentIndexChanged.connect(self._update)
        row.addWidget(self.version_combo)
        row.addSpacing(12)
        row.addWidget(QLabel(tr("Un accordo ogni:")))
        self.step_combo = QComboBox()
        self.step_combo.addItem(tr("battuta"), 1.0)
        self.step_combo.addItem(tr("mezza battuta"), 0.5)
        self.step_combo.currentIndexChanged.connect(self._update)
        row.addWidget(self.step_combo)
        row.addSpacing(12)
        row.addWidget(QLabel(tr("Tonalità:")))
        self.key_combo = QComboBox()
        self.key_combo.setEditable(True)
        self.key_combo.addItems(KEYS)
        self.key_combo.setCurrentText(melody_key(self.notes) if self.notes else (project.key or "C"))
        self.key_combo.currentTextChanged.connect(self._update)
        row.addWidget(self.key_combo)
        self.other_btn = QPushButton(tr("Altra versione"))
        self.other_btn.setToolTip(tr("Solo per la versione ricca: altre dominanti secondarie e sostituzioni."))
        self.other_btn.clicked.connect(self._reroll)
        row.addWidget(self.other_btn)
        for name, field in ((tr("Versione:"), self.version_combo), (tr("Un accordo ogni:"), self.step_combo),
                            (tr("Tonalità:"), self.key_combo)):
            field.setAccessibleName(name.rstrip(": "))

        chords_box = QGroupBox(tr("Gli accordi proposti"))
        side = QVBoxLayout(chords_box)
        self.chords = ChordButtons()
        self.chords.setMinimumHeight(60)
        self.chords.text_edited.connect(self._edited)
        side.addWidget(self.chords)
        self.play_btn = ListenButton(self._play, self._playback.stop, self._playback.is_playing,
                                     tr("▶ Ascolta con la melodia"))
        side.addWidget(self.play_btn, 0, Qt.AlignLeft)
        layout.addWidget(chords_box, 1)
        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet(f"color: {BAD};")
        layout.addWidget(self.error_label)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("Crea la traccia di accordi"))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.resize(760, 320)
        self._update()

    def version(self) -> str:
        return self.version_combo.currentData()

    def _reroll(self):
        self._seed = random.randrange(1 << 30)
        self._update()

    def _update(self, *_args):
        self.other_btn.setEnabled(self.version() == "rich")
        try:
            self._result = harmonize(self.notes, self.key_combo.currentText().strip() or "C", self.version(),
                                     step_beats=self.bar_beats * self.step_combo.currentData(),
                                     bar_beats=self.bar_beats, seed=self._seed)
            self.error_label.setText("")
            self.error_label.hide()
            self.chords.key = self.key_combo.currentText().strip() or "C"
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
        self.chords.show_text(self._result or "", self.project.patterns, get_instrument("Piano"), self.bar_beats)
        self.play_btn.setEnabled(bool(self._result))
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(bool(self._result))
        if self._playback.is_playing():        # si sente subito la versione nuova
            self._play() if self._result else self._playback.stop()

    def _play(self):
        self._playback.stop()
        self._playback.play(preview_project(self.project, (self.instrument_name, self.melody), ("Piano", self._result)),
                            only_audible=False)

    def done(self, result):
        self._playback.stop()
        super().done(result)

    def result_text(self):
        return styled(self._result)


def add_harmony_track(view, source_name: str, text: str, start_beat: float) -> str:
    """Una traccia di accordi nuova (Piano) con un box all'inizio della
    melodia; ritorna il suo nome."""
    from core.model import Clip
    project = view.host.project
    base = tr("Accordi di {name}", name=source_name)
    name, n = base, 2
    while project.find_track(name) is not None:
        name, n = f"{base} {n}", n + 1
    track = project.add_track(name, "Piano", "")
    track.clips = [Clip(name=tr("Armonia"), text=text, start_beat=round(start_beat, 6))]
    view.on_clip_changed(name)
    if hasattr(view.host, "refresh_mixer"):
        view.host.refresh_mixer()
    return name
