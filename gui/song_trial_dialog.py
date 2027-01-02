"""
Componi -> Prova sul brano...: un riff, un ritmo o una melodia su un brano esistente, e si sente subito come sta (core.song_trial).

Tre passi (il brano, che cosa ci metti, come si adatta), l'ascolto sempre in basso e le prove tenute. Il brano di partenza non
cambia mai: «Usa questa» ne fa uno nuovo.
"""

import copy
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QRadioButton, QScrollArea, QSpinBox, QTabBar,
    QVBoxLayout, QWidget,
)

from core import song_trial
from core.i18n import tr
from core.instruments import all_instruments
from core.project_io import project_to_text
from core.song_trial import ADAPTED, FAITHFUL, MAX_RIFF_BARS, MELODY, RHYTHM, RIFF, Chord, Material, Options, TrialError
from .theme import ACCENT, BAD, dim, text_dim
from .trial_player import ChordDialog, ListenBar


KINDS = (MELODY, RIFF, RHYTHM)
LOW_SOUNDS, BACK_SOUNDS = ("kick", "kick2", "floor", "conga_low", "bongo_low"), ("snare", "snare2", "rimshot", "side_stick", "clap")


def kind_name(kind: str) -> str:
    return {MELODY: tr("Melodia"), RIFF: tr("Riff"), RHYTHM: tr("Ritmo")}[kind]


def notes_picture(material: Material, width: int = 92, height: int = 34, usable: bool = True) -> QPixmap:
    """Il piccolo disegno delle note: il tempo da sinistra a destra, l'altezza dal basso in alto. Di un ritmo, i colpi su tre righe:
    acuti, rullante e cassa."""
    ratio = QApplication.instance().devicePixelRatio()
    pixmap = QPixmap(int(width * ratio), int(height * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.transparent)
    marks = [(n.start, n.duration, n.pitch) for n in material.notes]
    if material.kind == RHYTHM:
        marks = [(h.start, 0.2, 0 if h.name in LOW_SOUNDS else 4 if h.name in BACK_SOUNDS else 8) for h in material.hits]
    if not marks:
        return pixmap
    low = min(row for _a, _b, row in marks)
    steps = max(9, max(row for _a, _b, row in marks) - low + 1)
    length = max(material.bars * song_trial.BAR, 1.0)
    painter = QPainter(pixmap)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(ACCENT if usable else text_dim()))
    tall = max(2.0, (height - 2) / steps)
    for start, duration, row in marks:
        x = 1 + start / length * (width - 2)
        y = height - 1 - tall - (row - low) / steps * (height - 2)
        painter.drawRect(int(x), int(y), max(2, int(duration / length * (width - 2)) - 1), max(2, int(tall)))
    painter.end()
    return pixmap


def bars_text(n: int) -> str:
    return tr("1 battuta") if n == 1 else tr("{n} battute", n=n)


@dataclass
class TrialSong:
    """Un brano dell'elenco, con quello che se ne e' letto e le correzioni fatte nella finestra."""
    project: object
    text: str
    key: str = ""                              # la tonalita' scelta col menu
    chord_track: str = ""                      # la traccia da cui leggere gli accordi ("" = tutte)
    structure: Optional[song_trial.Structure] = None
    problem: str = ""
    corrections: Dict[float, Chord] = field(default_factory=dict)
    sections: Dict[str, List[int]] = field(default_factory=dict)            # quelle scelte, per ogni tipo di materiale
    materials: Dict[str, List[Material]] = field(default_factory=dict)

    def read(self):
        """Legge il brano, una volta per ogni tonalita' e traccia scelte."""
        self.structure, self.problem = None, ""
        try:
            self.structure = song_trial.read_structure(self.project, self.key, [self.chord_track] if self.chord_track else None)
        except TrialError as e:
            self.problem = str(e)
        except ValueError as e:                # un testo con errori di notazione
            self.problem = tr("Non riesco a leggere il brano: {error}", error=e)
        for kind in KINDS:
            if self.structure is not None and kind not in self.sections:
                self.sections[kind] = self.structure.proposed_sections(kind)


@dataclass
class Kept:
    """Una prova tenuta: la combinazione, da riascoltare o da usare."""
    number: int
    song: TrialSong
    material: Material
    adaptation: str
    sections: tuple
    instrument: object
    used: bool = False

    @property
    def name(self) -> str:
        return tr("Prova {n}: {material}", n=self.number, material=self.material.name)

    @property
    def how(self) -> str:
        if self.material.kind == RHYTHM:
            return tr("basso e accordi sui suoi colpi")
        return tr("fedele all'originale") if self.adaptation == FAITHFUL else tr("adattato al brano")

    def describe(self) -> str:
        """Il nome, il brano e come si adatta: due prove con lo stesso materiale si distinguono."""
        return f"{self.name}  ({self.song.project.name}, {self.how})" + (" · " + tr("usata") if self.used else "")

    def same(self, other: "Kept") -> bool:
        return (self.song is other.song and self.material is other.material and self.adaptation == other.adaptation
                and self.sections == other.sections and self.instrument == other.instrument)


class MaterialFileDialog(QDialog):
    """Da un file .mid o .st: come usarlo, la parte (o il pattern), la battuta da cui comincia e quante battute."""

    def __init__(self, parent, source: song_trial.MaterialFile, kind: str = RIFF):
        super().__init__(parent)
        self.setWindowTitle(tr("Da un file"))
        self.setMinimumWidth(420)
        self.source, self.material = source, None
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name_edit = QLineEdit(source.name)
        form.addRow(tr("Nome:"), self.name_edit)
        self.kind_combo = QComboBox()
        for value in KINDS:
            self.kind_combo.addItem(kind_name(value), value)
        self.kind_combo.setCurrentIndex(KINDS.index(kind))
        self.kind_combo.currentIndexChanged.connect(self._part_changed)
        form.addRow(tr("Usalo come:"), self.kind_combo)
        self.part_combo = QComboBox()
        for part in source.parts:
            self.part_combo.addItem(f"{part.name}  ({bars_text(part.bars)})")
        self.part_combo.currentIndexChanged.connect(self._part_changed)
        form.addRow(tr("Parte:"), self.part_combo)
        self.first_spin = QSpinBox()
        self.first_spin.valueChanged.connect(self._range_changed)
        form.addRow(tr("Dalla battuta:"), self.first_spin)
        self.bars_spin = QSpinBox()
        self.bars_spin.valueChanged.connect(self._update)
        form.addRow(tr("Quante battute:"), self.bars_spin)
        layout.addLayout(form)
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.picture)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet(f"color: {BAD};")
        layout.addWidget(self.status)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("Aggiungi"))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        usable = next((i for i, p in enumerate(source.parts) if p.percussion == (kind == RHYTHM)), 0)
        self.part_combo.setCurrentIndex(usable)
        self._part_changed()

    def part(self) -> song_trial.FilePart:
        return self.source.parts[max(0, self.part_combo.currentIndex())]

    def kind(self) -> str:
        return self.kind_combo.currentData()

    def _most_bars(self) -> int:
        return MAX_RIFF_BARS if self.kind() == RIFF else self.part().bars

    def _part_changed(self, *_):
        part = self.part()
        first = int(min([n.start for n in part.notes] + [h.start for h in part.hits], default=0.0) // song_trial.BAR)
        self.first_spin.setRange(1, part.bars)
        self.first_spin.setValue(first + 1)
        self._range_changed()
        usual = {RIFF: 2, RHYTHM: 2, MELODY: 8}[self.kind()]         # di una parte lunga se ne propone un pezzo
        self.bars_spin.setValue(min(usual if part.bars > MAX_RIFF_BARS else part.bars, self.bars_spin.maximum()))
        self._update()

    def _range_changed(self, *_):
        self.bars_spin.setRange(1, max(1, min(self._most_bars(), self.part().bars - self.first_spin.value() + 1)))
        self._update()

    def _update(self, *_):
        self.material = song_trial.material_from_part(self.part(), self.first_spin.value() - 1, self.bars_spin.value(),
                                                      self.source.name, self.kind(), self.source.key)
        self.picture.setPixmap(notes_picture(self.material, 380, 90))
        self.status.setText(self.material.problem)
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(not self.material.problem)

    def accept(self):
        self.material.name = self.name_edit.text().strip() or self.source.name
        super().accept()


class _DropBox(QGroupBox):
    """Il passo 2: accetta un file trascinato."""

    def __init__(self, title: str, dropped):
        super().__init__(title)
        self._dropped = dropped
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        path = next((url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()), "")
        if path:
            event.acceptProposedAction()
            self._dropped(path)


class SongTrialDialog(QDialog):
    def __init__(self, parent, project, use=None, before_listening=None):
        """'use'(progetto) apre il brano nuovo e ritorna True se l'ha fatto; 'before_listening' ferma l'altro ascolto."""
        super().__init__(parent)
        self.setWindowTitle(tr("Prova sul brano"))
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
        self.resize(1060, 760)
        # i pulsanti scelti (sezioni, Originale/Con la prova) col colore di evidenziazione del tema
        self.setStyleSheet("QPushButton:checked { background: palette(highlight); color: palette(highlighted-text); "
                           "font-weight: bold; } "
                           "QPushButton:checked:disabled { background: palette(button); color: %s; font-weight: normal; }" % text_dim())
        self._use = use
        self.songs: List[TrialSong] = []
        self.file_materials: List[Material] = []
        self.kind = RIFF
        self._chosen: Dict[str, Material] = {}             # il materiale scelto in ogni scheda...
        self._adaptation = {RIFF: FAITHFUL, MELODY: ADAPTED, RHYTHM: FAITHFUL}         # ... e come si adatta
        self.kept: List[Kept] = []
        self._next_number = 1
        self._renderer = song_trial.LoopRenderer()
        self._trials: Dict[tuple, tuple] = {}
        self._filling = True

        layout = QVBoxLayout(self)
        intro = QLabel(tr("Metti un riff, un ritmo o una melodia su un brano e ascolta subito come sta. Il brano di partenza non cambia: "
                          "la prova che scegli diventa un brano nuovo."))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        steps = QHBoxLayout()
        steps.addWidget(self._song_step(), 1)
        steps.addWidget(self._material_step(), 1)
        steps.addWidget(self._adapt_step(), 1)
        layout.addLayout(steps, 4)

        listen = QGroupBox(tr("Ascolto"))
        inside = QVBoxLayout(listen)
        self.summary = QLabel("")
        self.summary.setWordWrap(True)
        inside.addWidget(self.summary)
        self.bar = ListenBar()
        self.bar.chord_clicked.connect(self.correct_chord)
        self.bar.state_changed.connect(self._show_kept_state)
        if before_listening is not None:
            self.bar.about_to_listen.connect(before_listening)
        inside.addWidget(self.bar)
        layout.addWidget(listen)

        trials = QGroupBox(tr("Prove tenute"))
        row = QHBoxLayout(trials)
        self.keep_btn = QPushButton(tr("Tieni questa prova"))
        self.keep_btn.clicked.connect(self.keep)
        row.addWidget(self.keep_btn, 0, Qt.AlignTop)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.NoFrame)
        area.setMinimumHeight(84)
        holder = QWidget()
        self.kept_layout = QVBoxLayout(holder)
        self.kept_layout.setContentsMargins(0, 0, 0, 0)
        self.no_kept = QLabel(tr("Nessuna prova tenuta."))
        dim(self.no_kept)
        self.kept_layout.addWidget(self.no_kept)
        self.kept_layout.addStretch(1)
        area.setWidget(holder)
        row.addWidget(area, 1)
        layout.addWidget(trials, 1)
        self._kept_rows = []

        close = QDialogButtonBox(QDialogButtonBox.Close)
        close.button(QDialogButtonBox.Close).setText(tr("Chiudi"))
        close.rejected.connect(self.reject)
        layout.addWidget(close)
        for button in self.findChildren(QPushButton):      # Invio non deve premere un pulsante a caso
            button.setAutoDefault(False)
        self._filling = False
        self.add_song(project)

    # ---- i tre passi

    def _song_step(self) -> QWidget:
        box = QGroupBox(tr("1. Il brano"))
        layout = QVBoxLayout(box)
        self.song_list = QListWidget()
        self.song_list.setAccessibleName(tr("Il brano"))
        self.song_list.currentRowChanged.connect(self._song_changed)
        layout.addWidget(self.song_list, 1)
        self.open_btn = QPushButton(tr("Apri un altro brano..."))
        self.open_btn.clicked.connect(self._choose_song)
        layout.addWidget(self.open_btn)
        form = QFormLayout()
        self.key_combo = QComboBox()
        self.key_combo.currentIndexChanged.connect(self._reading_changed)
        form.addRow(tr("Tonalita':"), self.key_combo)
        self.chords_combo = QComboBox()
        self.chords_combo.setToolTip(tr("Da quali parti leggere gli accordi, quando non sono quelli giusti."))
        self.chords_combo.currentIndexChanged.connect(self._reading_changed)
        form.addRow(tr("Accordi da:"), self.chords_combo)
        layout.addLayout(form)
        self.song_status = QLabel("")
        self.song_status.setWordWrap(True)
        layout.addWidget(self.song_status)
        return box

    def _material_step(self) -> QWidget:
        box = _DropBox(tr("2. Che cosa ci metti"), self.add_file)
        layout = QVBoxLayout(box)
        self.kind_tabs = QTabBar()
        self.kind_tabs.setAccessibleName(tr("Che cosa ci metti"))
        self.kind_tabs.setExpanding(True)
        for kind in KINDS:
            self.kind_tabs.addTab(kind_name(kind))
        self.kind_tabs.setCurrentIndex(KINDS.index(self.kind))
        self.kind_tabs.currentChanged.connect(self._kind_changed)
        layout.addWidget(self.kind_tabs)
        self.material_list = QListWidget()
        self.material_list.setIconSize(QSize(92, 34))
        self.material_list.setWordWrap(True)
        self.material_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.material_list.currentRowChanged.connect(self._material_changed)
        layout.addWidget(self.material_list, 1)
        self.material_status = QLabel("")
        self.material_status.setWordWrap(True)
        layout.addWidget(self.material_status)
        self.file_btn = QPushButton(tr("Da un file..."))
        self.file_btn.setToolTip(tr("Un file .mid o .st: si puo' anche trascinare qui."))
        self.file_btn.clicked.connect(self._choose_file)
        layout.addWidget(self.file_btn)
        return box

    def _adapt_step(self) -> QWidget:
        box = QGroupBox(tr("3. Come si adatta"))
        layout = QVBoxLayout(box)
        self.adaptation_box = QWidget()                     # per il ritmo non c'e' niente da scegliere
        choices = QVBoxLayout(self.adaptation_box)
        choices.setContentsMargins(0, 0, 0, 0)
        self.adaptation_group = QButtonGroup(self)
        self.adaptation_buttons, self.adaptation_labels = {}, {}
        for value, name in ((FAITHFUL, tr("Resta fedele all'originale")), (ADAPTED, tr("Si adatta al brano"))):
            button = QRadioButton(name)
            button.setChecked(value == FAITHFUL)
            button.toggled.connect(lambda on, v=value: on and self._adaptation_changed(v))
            self.adaptation_group.addButton(button)
            self.adaptation_buttons[value] = button
            choices.addWidget(button)
            label = QLabel("")
            label.setWordWrap(True)
            label.setIndent(22)
            dim(label)
            self.adaptation_labels[value] = label
            choices.addWidget(label)
        layout.addWidget(self.adaptation_box)
        self.where_label = QLabel(tr("Dove suona:"))
        self.where_label.setWordWrap(True)
        layout.addWidget(self.where_label)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.NoFrame)
        holder = QWidget()
        self.sections_grid = QGridLayout(holder)
        self.sections_grid.setContentsMargins(0, 0, 0, 0)
        self.sections_grid.setAlignment(Qt.AlignTop)
        area.setWidget(holder)
        layout.addWidget(area, 1)
        self.section_buttons: List[QPushButton] = []
        form = QFormLayout()
        self.instrument_combo = QComboBox()
        self.instrument_combo.currentIndexChanged.connect(self._changed)
        self.instrument_label = QLabel(tr("Strumento:"))
        self.instrument_label.setBuddy(self.instrument_combo)
        form.addRow(self.instrument_label, self.instrument_combo)
        layout.addLayout(form)
        self._show_kind()
        return box

    def _show_kind(self):
        """Il passo 3 come serve alla scheda aperta."""
        texts = {RIFF: {FAITHFUL: tr("Tiene il suo disegno e si sposta con gli accordi; cambia solo le note che stonano"),
                        ADAPTED: tr("Cambia le note che servono per stare nella tonalita'")},
                 MELODY: {FAITHFUL: tr("Va nella tonalita' del brano e cambia solo le note lunghe che stonano"),
                          ADAPTED: tr("Porta sugli accordi del brano anche le note sui tempi forti e quelle che chiudono una frase")}}
        for value, text in texts.get(self.kind, {}).items():
            self.adaptation_labels[value].setText(text)
            self.adaptation_buttons[value].setAccessibleDescription(text)
        self.adaptation_buttons[self._adaptation[self.kind]].setChecked(True)
        for widget in (self.adaptation_box, self.instrument_label, self.instrument_combo):
            widget.setVisible(self.kind != RHYTHM)

    def _adaptation_changed(self, value: str):
        self._adaptation[self.kind] = value
        self._changed()

    def _kind_changed(self, index: int):
        """Un'altra scheda: il suo materiale, le sue sezioni e il suo adattamento, com'erano."""
        self.kind = KINDS[index]
        filling, self._filling = self._filling, True
        self._show_kind()
        self._filling = filling
        self._fill_sections()
        self._fill_materials()

    def set_kind(self, kind: str):
        self.kind_tabs.setCurrentIndex(KINDS.index(kind))

    # ---- 1: il brano

    def song(self) -> Optional[TrialSong]:
        row = self.song_list.currentRow()
        return self.songs[row] if 0 <= row < len(self.songs) else None

    def add_song(self, project, select: bool = True):
        """Aggiunge un brano all'elenco (una sua copia). Uno gia' presente non si aggiunge due volte."""
        text = project_to_text(project)
        row = next((i for i, s in enumerate(self.songs) if s.text == text), None)
        if row is None:
            song = TrialSong(copy.deepcopy(project), text)
            song.materials = {kind: song_trial.song_materials(song.project, kind) for kind in KINDS}
            self.songs.append(song)
            key = project.key or tr("tonalita' da stimare")
            self.song_list.addItem(QListWidgetItem(f"{project.name or tr('Senza titolo')}\n{key} · {project.tempo_bpm:g} BPM"))
            row = len(self.songs) - 1
            self._fill_materials()
        if select:
            if self.song_list.currentRow() == row:
                self._song_changed(row)
            else:
                self.song_list.setCurrentRow(row)

    def _choose_song(self):
        path, _filter = QFileDialog.getOpenFileName(self, tr("Apri un altro brano"), "", tr("Brani (*.st *.mid *.midi)"))
        if path:
            self.open_song(path)

    def open_song(self, path: str):
        try:
            self.add_song(song_trial.open_song(path))
        except (TrialError, ValueError) as e:
            QMessageBox.warning(self, tr("Prova sul brano"), str(e))

    def _song_changed(self, _row):
        song = self.song()
        if song is None or self._filling:
            return
        self._read_song(song)
        self._filling = True
        self.key_combo.clear()
        found = song.structure.key if song.structure else song.project.key
        certain = bool(song.project.key)
        self.key_combo.addItem((tr("{key} (scritta nel brano)", key=found) if certain
                                else tr("{key} (stimata)", key=found)) if found else "-", "")
        for suffix in ("", "m"):
            for tonic in ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"):
                self.key_combo.addItem(tonic + suffix, tonic + suffix)
        self.key_combo.setCurrentIndex(max(0, self.key_combo.findData(song.key)))
        self.chords_combo.clear()
        self.chords_combo.addItem(tr("tutte le parti"), "")
        for track in song.project.tracks:
            if not track.is_audio and not track.instrument.is_percussion:
                self.chords_combo.addItem(track.name, track.name)
        self.chords_combo.setCurrentIndex(max(0, self.chords_combo.findData(song.chord_track)))
        self._filling = False
        self._fill_sections()
        self._changed()

    def _read_song(self, song: TrialSong, again: bool = False):
        if song.structure is None or again:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                song.read()
            finally:
                QApplication.restoreOverrideCursor()

    def _reading_changed(self, *_):
        """Un'altra tonalita', o un'altra traccia per gli accordi."""
        song = self.song()
        if song is None or self._filling:
            return
        song.key, song.chord_track = self.key_combo.currentData() or "", self.chords_combo.currentData() or ""
        self._read_song(song, again=True)
        self._changed()

    def _fill_sections(self):
        for button in self.section_buttons:
            self.sections_grid.removeWidget(button)
            button.hide()
            button.deleteLater()
        self.section_buttons = []
        song = self.song()
        for i, section in enumerate(song.structure.sections if song and song.structure else ()):
            button = QPushButton(section.label)
            button.setCheckable(True)
            button.setAutoDefault(False)
            button.setChecked(i in song.sections.get(self.kind, ()))
            button.setToolTip(bars_text(section.bars))
            button.clicked.connect(self._sections_changed)
            self.section_buttons.append(button)
            self.sections_grid.addWidget(button, i // 3, i % 3)

    def _sections_changed(self, *_):
        self.song().sections[self.kind] = [i for i, b in enumerate(self.section_buttons) if b.isChecked()]
        self._changed()

    # ---- 2: il materiale

    def _fill_materials(self):
        """Il materiale della scheda: quello preso dai file, poi i pattern dei brani dell'elenco. Quello che non va bene si vede,
        ma spento."""
        current = self._chosen.get(self.kind)
        self.material_list.setAccessibleName(kind_name(self.kind))
        self._filling = True
        self.material_list.clear()
        self._materials = [(m, "") for m in self.file_materials if m.kind == self.kind]
        for song in self.songs:
            self._materials += [(m, song.project.name if len(self.songs) > 1 else "") for m in song.materials.get(self.kind, ())]
        if self.kind == RHYTHM:                            # prima le batterie, di tutti i brani, poi le parti con delle note
            self._materials.sort(key=lambda item: item[0] not in self.file_materials and bool(item[0].notes))
        elif self.kind == MELODY:                          # prima le melodie vere, poi i bassi e gli arpeggi
            self._materials.sort(key=lambda item: item[0] not in self.file_materials and not song_trial.sings(item[0]))
        for material, where in self._materials:
            detail = " · ".join(p for p in (material.instrument.name.replace("_", " "), bars_text(material.bars), where) if p)
            item = QListWidgetItem(QIcon(notes_picture(material, usable=not material.problem)),
                                   f"{material.name}\n{detail}" + (f"\n{material.problem}" if material.problem else ""))
            if material.problem:
                item.setFlags(Qt.NoItemFlags)
            self.material_list.addItem(item)
        self._filling = False
        row = next((i for i, (m, _w) in enumerate(self._materials) if m is current), None)
        if row is None:
            row = next((i for i, (m, _w) in enumerate(self._materials) if not m.problem), -1)
        self._filling = True
        self.material_list.setCurrentRow(row)
        self._filling = False
        self._material_changed(row)
        self.material_status.setText("" if row >= 0 else {
            RIFF: tr("Qui non c'e' ancora un riff: prendilo da un file .mid o .st."),
            RHYTHM: tr("Qui non c'e' ancora un ritmo: prendilo da un file .mid o .st."),
            MELODY: tr("Qui non c'e' ancora una melodia: prendila da un file .mid o .st.")}[self.kind])

    def material(self) -> Optional[Material]:
        row = self.material_list.currentRow()
        found = getattr(self, "_materials", [])
        return found[row][0] if 0 <= row < len(found) and not found[row][0].problem else None

    def _material_changed(self, _row):
        if self._filling:
            return
        material = self.material()
        if material is not None:
            self._chosen[self.kind] = material
        self._filling = True
        self.instrument_combo.clear()
        if material is not None:
            self.instrument_combo.addItem(material.instrument.name.replace("_", " "), material.instrument)
            known = dict(all_instruments())
            for song in self.songs:            # anche quelli scritti nei brani dell'elenco
                known.update({n: p for n, p in song.project.instruments.items() if n not in known})
            for profile in sorted(known.values(), key=lambda p: p.name.lower()):
                if not profile.is_percussion and profile.name != material.instrument.name:
                    self.instrument_combo.addItem(profile.name.replace("_", " "), profile)
        self._filling = False
        self._changed()

    def _choose_file(self):
        path, _filter = QFileDialog.getOpenFileName(self, tr("Da un file"), "", tr("Brani (*.st *.mid *.midi)"))
        if path:
            self.add_file(path)

    def add_file(self, path: str):
        """Materiale da un file: se il file non va bene lo si dice, e l'elenco resta com'era."""
        try:
            source = song_trial.open_material_file(path)
        except (TrialError, ValueError) as e:
            QMessageBox.warning(self, os.path.basename(path), str(e))
            return
        dialog = MaterialFileDialog(self, source, self.kind)
        self._file_dialog = dialog             # per i test
        if dialog.exec() == QDialog.Accepted:
            self.add_material(dialog.material)

    def add_material(self, material: Material):
        """Lo aggiunge alla sua scheda, la apre e lo sceglie."""
        self.file_materials.append(material)
        self._chosen[material.kind] = material
        if self.kind != material.kind:
            self.set_kind(material.kind)
        else:
            self._fill_materials()

    # ---- 3: la combinazione

    def current(self) -> Optional[Kept]:
        """La combinazione scelta, o None se manca qualcosa."""
        song, material = self.song(), self.material()
        if song is None or song.structure is None or material is None:
            return None
        instrument = material.instrument if self.kind == RHYTHM else self.instrument_combo.currentData()
        if instrument is None:
            return None
        return Kept(0, song, material, self._adaptation[self.kind], tuple(song.sections[self.kind]), instrument)

    def _changed(self, *_):
        """Una scelta e' cambiata: la frase, i pulsanti, e l'ascolto che passa alla versione nuova."""
        if self._filling:
            return
        song, choice = self.song(), self.current()
        structure = song.structure if song else None
        problem = song.problem if song else ""
        unknown = self.kind != RHYTHM and structure is not None and not structure.chords_found and not song.corrections
        if unknown:
            problem = tr("Non riconosco gli accordi del brano: scegli la traccia da cui leggerli, o scrivili a mano cliccando "
                         "sugli accordi sotto la barra.")
        self.song_status.setText(problem)
        self.song_status.setStyleSheet(f"color: {BAD};" if problem else "")
        ready = choice is not None and bool(choice.sections) and not unknown
        asking = self.kind == MELODY and choice is not None and not choice.sections       # dove va la melodia lo dice chi compone
        self.where_label.setText(tr("In quali sezioni metto la melodia?") if asking else tr("Dove suona:"))
        self.where_label.setStyleSheet("font-weight: bold;" if asking else "")
        self.keep_btn.setEnabled(ready)
        self.bar.trial_btn.setEnabled(ready)
        if structure is None:
            self.summary.setText("")
            self.bar.play_btn.setEnabled(False)
            self.bar.clear()
            return
        if ready:
            self.summary.setText(tr("{material} su {song}, {how}", material=choice.material.name, song=song.project.name,
                                    how=choice.how))
        elif choice is not None and not choice.sections:
            self.summary.setText(tr("Scegli almeno una sezione in cui suonare."))
        else:
            self.summary.setText(tr("{song}, senza prova", song=song.project.name))
        self.bar.play_btn.setEnabled(True)
        section = structure.sections[structure.listening_section(song.sections[self.kind])]
        chords = [c for c in song_trial.corrected_chords(structure, song.corrections)
                  if section.start <= c.start < section.end]
        self.bar.set_trial((id(song), section.start, section.end), self._builder(choice if ready else None, song, section), chords)

    def _builder(self, choice: Optional[Kept], song: TrialSong, section):
        """La funzione che calcola l'audio (in un altro thread) di questa combinazione."""
        corrections, structure = dict(song.corrections), song.structure

        def build(with_trial: bool, stop_check):
            project = song.project
            if with_trial and choice is not None:
                project = self._trial(choice, structure, corrections).project
            if stop_check():
                raise RuntimeError("")
            return self._renderer.render(project, song.project, section.start, section.end, stop_check)
        return build

    def _trial(self, choice: Kept, structure, corrections) -> song_trial.Trial:
        key = (id(choice.song), id(choice.material), choice.adaptation, choice.sections, choice.instrument.name,
               id(structure), tuple(sorted(corrections.items())))
        if key not in self._trials:
            options = Options(choice.adaptation, list(choice.sections), choice.instrument, corrections, structure.key)
            trial = song_trial.make_trial(choice.song.project, choice.material, options, structure)
            self._trials[key] = (trial, structure)     # tenendo la struttura, il suo id non torna per un'altra
            while len(self._trials) > 12:
                self._trials.pop(next(iter(self._trials)))
        return self._trials[key][0]

    def correct_chord(self, beat: float):
        song = self.song()
        structure = song.structure
        chord = structure.chord_at(beat, song_trial.corrected_chords(structure, song.corrections))
        section = structure.sections[structure.listening_section(song.sections[self.kind])]
        dialog = ChordDialog(self, chord, int((beat - section.start) // song_trial.BAR) + 1)
        self._chord_dialog = dialog            # per i test
        if dialog.exec() != QDialog.Accepted:
            return
        if dialog.result_chord is None:
            song.corrections.pop(chord.start, None)
        else:
            song.corrections[chord.start] = dialog.result_chord
        self._changed()

    # ---- le prove tenute

    def keep(self):
        choice = self.current()
        if choice is None or any(k.same(choice) for k in self.kept):
            return
        choice.number, self._next_number = self._next_number, self._next_number + 1
        self.kept.append(choice)
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        label = QLabel(choice.describe())
        line.addWidget(label, 1)
        buttons = {}
        for name, text, what in (("listen", tr("▶ Ascolta"), lambda: self.listen_kept(choice)),
                                 ("use", tr("Usa questa"), lambda: self.use_kept(choice)),
                                 ("remove", tr("Togli"), lambda: self.remove_kept(choice))):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.setAccessibleName(f"{text} {choice.name}")
            button.clicked.connect(lambda _on=False, f=what: f())
            line.addWidget(button)
            buttons[name] = button
        self._kept_rows.append((choice, row, label, buttons))
        self.kept_layout.insertWidget(self.kept_layout.count() - 1, row)
        self._show_kept_state()

    def _show_kept_state(self, *_):
        choice = self.current() if self.bar.is_listening() and self.bar.with_trial() else None
        for kept, _row, label, buttons in self._kept_rows:
            on = choice is not None and kept.same(choice)
            buttons["listen"].setText(tr("■ Ferma") if on else tr("▶ Ascolta"))
            buttons["listen"].setAccessibleName(f"{buttons['listen'].text()} {kept.name}")
            label.setText(kept.describe())
        self.no_kept.setVisible(not self.kept)

    def listen_kept(self, kept: Kept):
        """Riascolta una prova tenuta (rimettendo le sue scelte), o la ferma se e' quella che si sente."""
        now = self.current()
        if self.bar.is_listening() and self.bar.with_trial() and now is not None and kept.same(now):
            self.bar.stop()
            return
        self.restore(kept)
        self.bar.listen(with_trial=True)

    def restore(self, kept: Kept):
        self._filling = True
        kind = kept.material.kind
        kept.song.sections[kind] = list(kept.sections)
        self._adaptation[kind], self._chosen[kind] = kept.adaptation, kept.material
        self.set_kind(kind)
        self._show_kind()
        self._filling = False
        self._fill_materials()
        self.instrument_combo.setCurrentIndex(max(0, next(
            (i for i in range(self.instrument_combo.count()) if self.instrument_combo.itemData(i) == kept.instrument), 0)))
        row = next(i for i, s in enumerate(self.songs) if s is kept.song)
        if self.song_list.currentRow() != row:
            self.song_list.setCurrentRow(row)
        else:
            self._fill_sections()
            self._changed()

    def remove_kept(self, kept: Kept):
        index = next(i for i, k in enumerate(self.kept) if k is kept)
        del self.kept[index]
        _kept, row, _label, _buttons = self._kept_rows.pop(index)
        self.kept_layout.removeWidget(row)
        row.hide()
        row.deleteLater()
        self._show_kept_state()

    def use_kept(self, kept: Kept):
        """Ne fa un brano nuovo, non salvato, con il nome dell'originale seguito da quello della prova."""
        self.bar.stop()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            project = copy.deepcopy(self._trial(kept, kept.song.structure, dict(kept.song.corrections)).project)
        except ValueError as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, tr("Prova sul brano"), str(e))
            return
        QApplication.restoreOverrideCursor()
        # senza i due punti: il nome diventa quello del file
        project.name = f"{kept.song.project.name} - {kept.name.replace(':', '')}"
        if self._use is not None and self._use(project):
            kept.used = True
            self._show_kept_state()

    # ---- chiudere

    def _may_close(self) -> bool:
        unused = [k for k in self.kept if not k.used]
        if not unused:
            return True
        return QMessageBox.question(
            self, tr("Prove tenute"),
            tr("Hai tenuto delle prove che non hai usato: chiudendo si perdono. Chiudere?"),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes

    def reject(self):
        """Chiudi, Esc e la X passano di qui."""
        if not self._may_close():
            return
        self.bar.close_audio()
        super().reject()
