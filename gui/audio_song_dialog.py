"""
Progetto -> Da audio a brano...: da una registrazione con piu' strumenti a un brano da modificare (core.audio_song).

Dall'alto in basso: il tempo e le battute, gli accordi, quante note tenere nell'accompagnamento, le cinque parti con le loro note.
In fondo l'ascolto: la registrazione, la trascrizione o le due insieme, senza perdere il punto. L'analisi gira in un altro thread e
si rifa' solo se cambia il tempo o l'inizio della battuta; tutto il resto e' immediato.

Chiudendo la finestra il lavoro non si perde: si ritrova riaprendola, finche' il programma resta aperto.
"""

import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QScrollArea, QScrollBar, QSizePolicy, QSlider, QVBoxLayout, QWidget,
)

from core import audio_song, audio_stream
from core.audio_song import (
    COMP, DRUMS, HALF, MELODY, PARTS, QUALITIES, STEPS, AnalysisCancelled, SongAnalysis, SongChoices, SongChord,
    SongOptions,
)
from core.audio_song_listen import BOTH, RECORDING, SONG, SongListener
from core.chords import pc_to_letter
from core.i18n import tr
from core.instruments import DEFAULT_INSTRUMENTS, all_instruments, gm_instrument_catalog, resolve_instrument_type
from . import questions
from .audio_import_dialog import AUDIO_FILE_FILTER
from .audio_song_view import BARS, DRUM_HEIGHT, NoteLane, Waveform, Window, peaks_of, pitch_name
from .dialog_style import explain, primary
from .theme import BAD, dim, warn_text
from .worker import Worker, WorkerCancelled

SIDE_WIDTH = 230              # la colonna a sinistra dei disegni
ANALYSIS_DELAY = 1200         # millisecondi: piu' ritocchi al tempo di fila fanno ripartire l'analisi una volta sola
LONG_MINUTES = 8              # da qui in su si avvisa: l'analisi prende qualche minuto e molta memoria
HALVES = BARS * STEPS // HALF


def chord_name(root: int, quality: str) -> str:
    letter = pc_to_letter(root)
    return letter[0].upper() + letter[1:] + quality


def clock(seconds: float) -> str:
    seconds = int(max(0.0, seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


@dataclass
class Recording:
    """Il file aperto."""
    path: str
    samples: np.ndarray
    rate: int
    listener: SongListener
    peaks: np.ndarray

    @property
    def name(self) -> str:
        return os.path.splitext(os.path.basename(self.path))[0]

    @property
    def seconds(self) -> float:
        return len(self.samples) / self.rate


def read_recording(path: str) -> Recording:
    from core.audio_decode import read_audio
    samples, rate = read_audio(path)
    return Recording(path, samples, rate, SongListener(samples, rate), peaks_of(samples, rate))


class SongChordDialog(QDialog):
    """Corregge l'accordo di una mezza battuta. 'result_chord' e' (nota, tipo), o None se si rimette quello trovato."""

    def __init__(self, parent, chord: SongChord, where: str, corrected: bool):
        super().__init__(parent)
        self.setWindowTitle(tr("Correggi l'accordo"))
        self.result_chord = None
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(where))
        form = QFormLayout()
        layout.addLayout(form)
        self.root_combo = QComboBox()
        for pc in range(12):
            self.root_combo.addItem(chord_name(pc, ""), pc)
        self.root_combo.setCurrentIndex(chord.root)
        form.addRow(tr("Nota:"), self.root_combo)
        self.quality_combo = QComboBox()
        names = {"": tr("maggiore"), "m": tr("minore"), "7": tr("settima"), "maj7": tr("settima maggiore"),
                 "m7": tr("minore settima"), "m7b5": tr("semidiminuito")}
        for quality in QUALITIES:
            self.quality_combo.addItem(names[quality], quality)
        self.quality_combo.setCurrentIndex(self.quality_combo.findData(chord.quality))
        form.addRow(tr("Tipo:"), self.quality_combo)
        self.all_check = QCheckBox(tr("Correggi tutti quelli uguali"))
        layout.addWidget(self.all_check)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(tr("Correggi l'accordo"))
        buttons.accepted.connect(self._use)
        buttons.rejected.connect(self.reject)
        self.reset_btn = buttons.addButton(tr("Rimetti quello trovato"), QDialogButtonBox.ResetRole)
        self.reset_btn.setVisible(corrected)
        self.reset_btn.clicked.connect(self.accept)
        layout.addWidget(buttons)

    def _use(self):
        self.result_chord = self.root_combo.currentData(), self.quality_combo.currentData()
        self.accept()


class AudioSongDialog(QDialog):
    _mixed = Signal(int, object)               # dal thread dell'ascolto: la richiesta e (campioni, frequenza)

    def __init__(self, parent, use=None, before_listening=None, player_class=None):
        """'use'(progetto) apre il brano nuovo e ritorna True se l'ha fatto; 'before_listening' ferma l'altro ascolto."""
        super().__init__(parent)
        self.setWindowTitle(tr("Da audio a brano"))
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
        self.setAcceptDrops(True)
        self.resize(1100, 820)
        self._use, self._before_listening = use, before_listening
        self._player_class = player_class or audio_stream.PcmPlayer
        self.recording: Optional[Recording] = None
        self.analysis: Optional[SongAnalysis] = None
        self.choices = SongChoices()
        self.view = Window(self)
        self._filling = False
        self._half_now = 0
        # l'analisi
        self._job = 0                          # cambia a ogni richiesta: un'analisi con un numero vecchio si ferma
        self._asked = -1                       # il numero dell'ultima analisi chiesta: se e' quello di adesso, si sta lavorando
        self._analyzer: Optional[Worker] = None
        self._loader: Optional[Worker] = None
        self._timing_given = False             # tempo o inizio scritti a mano
        self._delay = QTimer(self)
        self._delay.setSingleShot(True)
        self._delay.setInterval(ANALYSIS_DELAY)
        self._delay.timeout.connect(self.analyze)
        # l'ascolto
        self._token = 0
        self._mixer: Optional[Worker] = None
        self._player = None
        self._wanted = False
        self._volumes: Dict[tuple, Dict[str, int]] = {}
        self._mixed.connect(self._hear)
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._follow)

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        layout.addLayout(top)
        self.file_label = explain("")
        self.file_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        top.addWidget(self.file_label, 1)
        self.open_btn = QPushButton(tr("Apri un altro file..."))
        self.open_btn.clicked.connect(self.choose_file)
        top.addWidget(self.open_btn)
        working = QHBoxLayout()
        layout.addLayout(working)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        working.addWidget(self.status, 1)
        self.progress = QProgressBar()
        self.progress.setFixedWidth(220)
        working.addWidget(self.progress)
        self.cancel_btn = QPushButton(tr("Annulla"))
        self.cancel_btn.clicked.connect(self.cancel_analysis)
        working.addWidget(self.cancel_btn)
        self.again_btn = QPushButton(tr("Analizza"))
        self.again_btn.clicked.connect(self.analyze)
        working.addWidget(self.again_btn)

        layout.addWidget(self._timing_box())
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)            # sempre: i disegni restano in colonna con la registrazione
        self._area = area
        for row in self._timing_rows:
            row.layout().setContentsMargins(0, 0, area.verticalScrollBar().sizeHint().width(), 0)
        holder = QWidget()
        inside = QVBoxLayout(holder)
        inside.setContentsMargins(0, 0, 0, 0)
        inside.addWidget(self._chords_box())
        inside.addWidget(self._parts_box())
        inside.addStretch(1)
        area.setWidget(holder)
        layout.addWidget(area, 1)
        self._listen_row(layout)

        for button in self.findChildren(QPushButton):      # Invio non deve premere un pulsante a caso
            button.setAutoDefault(False)
        self.view.changed.connect(self._view_changed)
        self.view.moved.connect(self._position_changed)
        self._refresh()

    # ---- la finestra

    def _timing_box(self) -> QWidget:
        box = self._timing = QGroupBox(tr("1. Tempo e battute"))
        layout = QVBoxLayout(box)
        row = QHBoxLayout()
        layout.addLayout(row)
        label = QLabel(tr("Tempo:"))
        row.addWidget(label)
        self.tempo_spin = QDoubleSpinBox()
        self.tempo_spin.setRange(30, 260)
        self.tempo_spin.setDecimals(2)
        self.tempo_spin.setSuffix(" BPM")
        self.tempo_spin.setKeyboardTracking(False)
        self.tempo_spin.setValue(self.view.tempo)
        self.tempo_spin.valueChanged.connect(lambda value: self._filling or self.set_timing(value, self.view.start))
        label.setBuddy(self.tempo_spin)
        row.addWidget(self.tempo_spin)
        self.half_btn, self.double_btn = QPushButton("÷ 2"), QPushButton("× 2")
        for button, name, factor in ((self.half_btn, tr("Dimezza il tempo"), 0.5), (self.double_btn, tr("Raddoppia il tempo"), 2.0)):
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.clicked.connect(lambda _on=False, f=factor: self.tempo_spin.setValue(self.view.tempo * f))
            row.addWidget(button)
        row.addSpacing(16)
        row.addWidget(QLabel(tr("La battuta comincia")))
        self.before_btn, self.after_btn = QPushButton("◀"), QPushButton("▶")
        for button, name, move in ((self.before_btn, tr("Un quarto prima"), -1), (self.after_btn, tr("Un quarto dopo"), 1)):
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.clicked.connect(lambda _on=False, m=move: self.move_start(m))
            row.addWidget(button)
        row.addSpacing(16)
        self.click_btn = QPushButton(tr("Senti il clic"))
        self.click_btn.setCheckable(True)
        self.click_btn.toggled.connect(self._click_changed)
        row.addWidget(self.click_btn)
        row.addStretch(1)
        layout.addWidget(explain(tr("Il clic deve cadere sui battiti, quello più forte sull'inizio della battuta.")))
        self.wave = Waveform(self.view)
        self.wave.clicked.connect(self.listen_from)
        self.bar_scroll = QScrollBar(Qt.Horizontal)
        self.bar_scroll.setAccessibleName(tr("Le battute che si vedono"))
        self.bar_scroll.setPageStep(BARS)
        self.bar_scroll.valueChanged.connect(lambda value: self._filling or self.view.set(first=value))
        self._timing_rows = [self._beside(None, self.wave), self._beside(None, self.bar_scroll)]
        for line in self._timing_rows:
            layout.addWidget(line)
        return box

    def _beside(self, side: Optional[QWidget], lane: QWidget) -> QWidget:
        """Una riga: a sinistra i comandi, a destra il disegno. I disegni stanno tutti in colonna."""
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(10)
        side = side or QWidget()
        side.setFixedWidth(SIDE_WIDTH)
        line.addWidget(side, 0, Qt.AlignTop)
        line.addWidget(lane, 1)
        return row

    def _chords_box(self) -> QWidget:
        box = QGroupBox(tr("2. Accordi"))
        layout = QVBoxLayout(box)
        buttons = QWidget()
        grid = QGridLayout(buttons)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(0)
        self.chord_buttons: List[QPushButton] = []
        for i in range(HALVES):
            button = QPushButton()
            button.setMinimumWidth(24)
            button.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            button.clicked.connect(lambda _on=False, at=i: self.correct_chord(self.view.first * STEPS // HALF + at))
            self.chord_buttons.append(button)
            grid.addWidget(button, 0, i)
            grid.setColumnStretch(i, 1)
        note = explain(tr("Clicca un accordo per correggerlo. Il bordo tratteggiato segnala quelli incerti."))
        layout.addWidget(self._beside(note, buttons))
        return box

    def _parts_box(self) -> QWidget:
        box = QGroupBox(tr("3. Le parti"))
        layout = QVBoxLayout(box)
        self.part_checks: Dict[str, QCheckBox] = {}
        self.instrument_combos: Dict[str, QComboBox] = {}
        self.solo_buttons: Dict[str, QPushButton] = {}
        self.lanes: Dict[str, NoteLane] = {}
        names = audio_song.part_names()
        for part in PARTS:
            side = QWidget()
            column = QVBoxLayout(side)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(4)
            check = self.part_checks[part] = QCheckBox(names[part])
            check.setChecked(True)
            check.setStyleSheet("font-weight: bold;")
            check.setToolTip(tr("Metti questa parte nel brano."))
            check.toggled.connect(self._choices_changed)
            column.addWidget(check)
            row = QHBoxLayout()
            column.addLayout(row)
            combo = self.instrument_combos[part] = QComboBox()
            combo.setAccessibleName(tr("Strumento: {part}", part=names[part]))
            combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            self._fill_instruments(combo, part)
            combo.currentIndexChanged.connect(self._choices_changed)
            row.addWidget(combo, 1)
            solo = self.solo_buttons[part] = QPushButton(tr("Solo"))
            solo.setCheckable(True)
            solo.setAccessibleName(tr("Ascolta solo questa parte: {part}", part=names[part]))
            solo.toggled.connect(self._prepare)
            row.addWidget(solo)
            if part == MELODY:
                self._range_row(column)
            elif part == COMP:
                self._amount_row(column)
            elif part == DRUMS:
                column.addWidget(self._high_sounds())
                side = self._with_drum_rows(side)
            lane = self.lanes[part] = NoteLane(self.view, names[part], drums=part == DRUMS)
            lane.toggled.connect(self._note_toggled)
            layout.addWidget(self._beside(side, lane))
        return box

    def _fill_instruments(self, combo: QComboBox, part: str):
        """Prima quello proposto, poi quelli di chi compone, poi gli strumenti General MIDI."""
        usual, known = audio_song.DEFAULT_INSTRUMENTS[part], all_instruments()
        names = [usual] + [n for n in list(DEFAULT_INSTRUMENTS) + sorted(known) if n in known]
        if part != DRUMS:
            names += [re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_") for _program, name, _family in gm_instrument_catalog()]
        for name in dict.fromkeys(names):
            profile = known.get(name) or resolve_instrument_type(name, name)
            if profile.is_percussion == (part == DRUMS):
                combo.addItem(name.replace("_", " "), name)

    def _range_row(self, above: QVBoxLayout):
        row = QHBoxLayout()
        above.addLayout(row)              # subito: una riga sciolta manda in crash il garbage collector
        self.low_combo, self.high_combo = QComboBox(), QComboBox()
        for combo, text, name in ((self.low_combo, tr("Da"), tr("La nota più bassa della melodia")),
                                  (self.high_combo, tr("a"), tr("La nota più alta della melodia"))):
            for pitch in range(audio_song.LINE_LOW - 12, audio_song.LINE_HIGH + 1):
                combo.addItem(pitch_name(pitch), pitch)
            combo.setAccessibleName(name)
            combo.setToolTip(tr("L'estensione della melodia, almeno un'ottava: le note fuori si spostano d'ottava."))
            row.addWidget(QLabel(text))
            row.addWidget(combo, 1)
        self.low_combo.setCurrentIndex(-1)                  # vuoti finche' non c'e' un'analisi
        self.high_combo.setCurrentIndex(-1)
        self.low_combo.currentIndexChanged.connect(lambda _i: self._range_changed(self.low_combo))
        self.high_combo.currentIndexChanged.connect(lambda _i: self._range_changed(self.high_combo))

    def _amount_row(self, above: QVBoxLayout):
        column = QVBoxLayout()
        above.addLayout(column)              # subito: una riga sciolta manda in crash il garbage collector
        column.setSpacing(0)
        self.amount = QSlider(Qt.Horizontal)
        self.amount.setRange(0, 100)
        self.amount.setValue(audio_song.DEFAULT_AMOUNT)
        self.amount.setAccessibleName(tr("Quante note tenere nell'accompagnamento"))
        self.amount.valueChanged.connect(self._choices_changed)
        column.addWidget(self.amount)
        ends = QHBoxLayout()
        column.addLayout(ends)
        ends.addWidget(dim(QLabel(tr("Le più sicure")), "font-size: 11px;"))
        ends.addStretch(1)
        ends.addWidget(dim(QLabel(tr("Tutte")), "font-size: 11px;"))

    def _high_sounds(self) -> QComboBox:
        self.high_sound = QComboBox()
        for value, text in (("hihat", tr("Charleston chiuso")), ("hihat_open", tr("Charleston aperto")),
                            ("tambourine", tr("Charleston e tamburello")), ("ride", tr("Piatto ride"))):
            self.high_sound.addItem(text, value)
        self.high_sound.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.high_sound.currentIndexChanged.connect(self._choices_changed)
        self.high_sound.setAccessibleName(tr("Suono degli acuti"))
        self.high_sound.setToolTip(tr("Suono degli acuti: la riga in alto della batteria."))
        return self.high_sound

    @staticmethod
    def _with_drum_rows(side: QWidget) -> QWidget:
        """A destra dei comandi, accanto al disegno, i nomi delle tre righe della batteria."""
        whole = QWidget()
        line = QHBoxLayout(whole)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(6)
        line.addWidget(side, 1)
        rows = QWidget()
        rows.setFixedHeight(DRUM_HEIGHT)
        column = QVBoxLayout(rows)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        for name in (tr("acuti"), tr("rullante"), tr("cassa")):
            column.addWidget(dim(QLabel(name), "font-size: 11px;"), 1, Qt.AlignRight | Qt.AlignVCenter)
        line.addWidget(rows, 0, Qt.AlignTop)
        return whole

    def _listen_row(self, above: QVBoxLayout):
        row = QHBoxLayout()
        above.addLayout(row)              # subito: una riga sciolta manda in crash il garbage collector
        self.play_btn = QPushButton(tr("▶ Ascolta"))
        self.play_btn.clicked.connect(self.toggle)
        row.addWidget(self.play_btn)
        group = QButtonGroup(self)
        self.side_buttons: Dict[str, QPushButton] = {}
        for what, text in ((RECORDING, tr("Registrazione")), (SONG, tr("Trascrizione")), (BOTH, tr("Insieme"))):
            button = self.side_buttons[what] = QPushButton(text)
            button.setCheckable(True)
            group.addButton(button)
            row.addWidget(button)
        self.side_buttons[RECORDING].setChecked(True)
        group.buttonToggled.connect(lambda _button, on: on and self._prepare())
        self.time_label = dim(QLabel(""))
        row.addWidget(self.time_label)
        self.listen_status = QLabel("")
        self.listen_status.setWordWrap(True)
        row.addWidget(self.listen_status, 1)
        self.create_btn = primary(QPushButton(tr("Crea il brano")))
        self.create_btn.setToolTip(tr("Apre un brano nuovo con le parti scelte."))
        self.create_btn.clicked.connect(self.create_song)
        row.addWidget(self.create_btn)
        close = QPushButton(tr("Chiudi"))
        close.clicked.connect(self.reject)
        row.addWidget(close)

    # ---- il file

    def choose_file(self) -> bool:
        path, _filter = QFileDialog.getOpenFileName(self, tr("Apri un file audio"), "", AUDIO_FILE_FILTER)
        if path:
            self.open_file(path)
        return bool(path)

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        path = next((url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()), "")
        if path:
            event.acceptProposedAction()
            self.open_file(path)

    def open_file(self, path: str):
        """Legge il file in un altro thread, poi lo analizza. Se non si legge resta aperto quello di prima."""
        if self._loader is not None or not self._may_lose_corrections():
            return
        self.cancel_analysis()
        self.stop()
        outcome = {}
        worker = self._loader = Worker(read_recording, path, pass_progress=False)
        worker.finished_ok.connect(lambda result: outcome.update(ok=result))
        worker.finished.connect(lambda: self._file_read(path, outcome))
        self._refresh()
        worker.start()

    def _file_read(self, path: str, outcome: dict):
        worker, self._loader = self._loader, None
        if worker is not None:
            worker.deleteLater()
        recording = outcome.get("ok")
        if recording is None:
            self._refresh()
            QMessageBox.warning(self, os.path.basename(path), tr("Non riesco ad aprire questo file audio."))
            return
        minutes = int(round(recording.seconds / 60))
        if minutes >= LONG_MINUTES and not questions.confirm(
                self, tr("Da audio a brano"),
                tr("La registrazione dura {n} minuti: l'analisi può richiedere alcuni minuti e molta memoria.", n=minutes),
                tr("Analizza lo stesso")):
            self._refresh()
            return
        self.recording, self.analysis, self._timing_given = recording, None, False
        self._clear_corrections()
        self.wave.set_peaks(recording.peaks)
        self.view.set(seconds=recording.seconds, position=0.0, first=0, start=0.0)
        self.side_buttons[RECORDING].setChecked(True)
        if self.isVisible():
            self.analyze()
        self._refresh()

    # ---- l'analisi

    def has_corrections(self) -> bool:
        return bool(self.choices.chords or self.choices.by_hand)

    def _may_lose_corrections(self) -> bool:
        return not self.has_corrections() or questions.confirm(
            self, tr("Rifare l'analisi"),
            tr("Gli accordi corretti e le note scelte a mano andranno persi."), tr("Continua"), safe=True)

    def _clear_corrections(self):
        self.choices.chords, self.choices.by_hand, self.choices.melody_range = {}, {}, None

    def set_timing(self, tempo: float, start: float):
        """Un altro tempo o un altro inizio: le linee e il clic cambiano subito, l'analisi riparte poco dopo."""
        if self.recording is None:
            return
        tempo = min(260.0, max(30.0, tempo))
        if (tempo, start) != (self.view.tempo, self.view.start):
            if not self._may_lose_corrections():
                self._show_tempo()
                return
            self._clear_corrections()
            self._job += 1                     # quella in corso non serve piu'
            self.analysis, self._timing_given = None, True
            self.view.set(tempo=tempo, start=start)
            self._delay.start()
            self._prepare()
        self._show_tempo()
        self._refresh()

    def move_start(self, quarters: int):
        """L'inizio della battuta un quarto prima o dopo; dopo quattro quarti si torna allo stesso punto."""
        beat = 60 / self.view.tempo
        start = self.view.start + quarters * beat
        if abs(start) > 4 * beat - beat / 2:
            start -= 4 * beat * (1 if start > 0 else -1)
        self.set_timing(self.view.tempo, start)

    def _show_tempo(self):
        self._filling = True
        self.tempo_spin.setValue(self.view.tempo)
        self._filling = False

    def analyze(self):
        """Fa partire l'analisi; se ce n'e' una vecchia in corso, appena quella si ferma."""
        self._delay.stop()
        if self.recording is None:
            return
        self._job += 1
        self._asked = self._job
        self.analysis = None
        if self._analyzer is None:
            self._start_analysis()
        self._refresh()

    def _start_analysis(self):
        job, recording = self._job, self.recording
        options = SongOptions(self.view.tempo, self.view.start) if self._timing_given else SongOptions()

        def work(progress_callback):
            def tick(part: float) -> bool:
                progress_callback(part)
                return job == self._job
            try:
                return audio_song.analyze_song(recording.samples, recording.rate, options, tick)
            except AnalysisCancelled:
                raise WorkerCancelled from None
        outcome = {}
        worker = self._analyzer = Worker(work)
        worker.progress.connect(lambda part: self.progress.setValue(int(100 * part)) if job == self._job else None)
        worker.finished_ok.connect(lambda result: outcome.update(ok=result))
        worker.finished_error.connect(lambda message: outcome.update(error=message))
        worker.finished.connect(lambda: self._analysis_done(job, outcome))
        self.progress.setValue(0)
        worker.start()

    def _analysis_done(self, job: int, outcome: dict):
        worker, self._analyzer = self._analyzer, None
        if worker is not None:
            worker.deleteLater()
        if job != self._job:
            if self._waiting_analysis():
                self._start_analysis()
            self._refresh()
            return
        if "ok" not in outcome:
            self._job += 1
            self._refresh(outcome.get("error") or tr("L'analisi non è riuscita."))
            return
        self.analysis = outcome["ok"]
        self._volumes = {}
        self.recording.listener.forget_level()
        self.view.set(tempo=self.analysis.tempo, start=self.analysis.start)
        self._show_tempo()
        self._show_range(*self.analysis.melody_range)
        if self.side_buttons[RECORDING].isChecked() and not self._wanted:
            self.side_buttons[SONG].setChecked(True)
        self._choices_changed()

    def _waiting_analysis(self) -> bool:
        """Dopo la richiesta vecchia ne e' arrivata un'altra, e non e' stata annullata."""
        return self._job == self._asked

    def cancel_analysis(self):
        self._delay.stop()
        self._job += 1
        self._refresh()

    # ---- le scelte

    def project(self, notes: Optional[dict] = None):
        """Il brano com'e' adesso: quello che si ascolta e' lo stesso che si crea. I volumi si calcolano una volta per ogni scelta di parti
        e strumenti: cosi' togliere una nota non cambia il volume delle altre parti."""
        instruments = {part: self.instrument_combos[part].currentData() for part in PARTS if self.part_checks[part].isChecked()}
        notes = notes or audio_song.select_notes(self.analysis, self.choices)
        which = tuple(instruments.items())
        project = audio_song.build_project(self.analysis, notes, instruments, self.recording.name, self._volumes.get(which))
        names = audio_song.part_names()
        self._volumes.setdefault(which, {part: project.find_track(names[part]).volume for part in instruments})
        return project

    def _choices_changed(self, *_):
        self.choices.amount = self.amount.value()
        self.choices.high_sound = self.high_sound.currentData()
        self._refresh()
        self._prepare()

    def _show_range(self, low: int, high: int):
        self._filling = True
        self.low_combo.setCurrentIndex(self.low_combo.findData(low))
        self.high_combo.setCurrentIndex(self.high_combo.findData(high))
        self._filling = False

    def _range_changed(self, moved: QComboBox):
        if self._filling:
            return
        low, high = self.low_combo.currentData(), self.high_combo.currentData()
        if high - low < 12:                    # almeno un'ottava: l'altro estremo si sposta
            first, last = self.low_combo.itemData(0), self.low_combo.itemData(self.low_combo.count() - 1)
            low, high = (min(low, last - 12), min(low, last - 12) + 12) if moved is self.low_combo else (
                max(high, first + 12) - 12, max(high, first + 12))
            self._show_range(low, high)
        self.choices.melody_range = low, high
        self._choices_changed()

    def _note_toggled(self, key, kept: bool):
        self.choices.by_hand[key] = kept
        self._choices_changed()

    def chord(self, half: int) -> SongChord:
        return SongChord(*self.choices.chords[half]) if half in self.choices.chords else self.analysis.chords[half]

    def correct_chord(self, half: int):
        if self.analysis is None or not 0 <= half < len(self.analysis.chords):
            return
        chord = self.chord(half)
        bar, second = half // 2 + 1, half % 2
        where = tr("Battuta {n}, seconda metà", n=bar) if second else tr("Battuta {n}, prima metà", n=bar)
        dialog = self._chord_dialog = SongChordDialog(self, chord, where, half in self.choices.chords)
        if dialog.exec() != QDialog.Accepted:
            return
        same = [i for i in range(len(self.analysis.chords)) if i == half or (
            dialog.all_check.isChecked() and (self.chord(i).root, self.chord(i).quality) == (chord.root, chord.quality))]
        for i in same:
            if dialog.result_chord is None:
                self.choices.chords.pop(i, None)
            else:
                self.choices.chords[i] = dialog.result_chord
        self._choices_changed()

    # ---- che cosa si vede

    def _refresh(self, problem: str = ""):
        recording, analysis = self.recording, self.analysis
        loading, working = self._loader is not None, analysis is None and self._job == self._asked and recording is not None
        self.file_label.setText(tr("Leggo il file...") if loading else tr("Scegli una registrazione, o trascinala qui.") if recording is None
                                else f"{os.path.basename(recording.path)} · {clock(recording.seconds)}")
        for widget in (self._timing, self._area):
            widget.setEnabled(recording is not None and not loading)
        waiting = self._delay.isActive()
        self.progress.setVisible(working)
        self.cancel_btn.setVisible(working)
        self.again_btn.setVisible(recording is not None and analysis is None and not working and not waiting and not loading)
        text = problem or (tr("Analizzo la registrazione...") if working or waiting else
                           analysis.warning if analysis is not None else
                           tr("Analisi da fare.") if recording is not None and not loading else "")
        self.status.setText(text)
        self.status.setStyleSheet(f"color: {BAD};" if problem else f"color: {warn_text()};" if analysis is not None else "")
        self.status.setVisible(bool(text))
        found = audio_song.candidate_notes(analysis, self.choices) if analysis is not None else {}
        for part, lane in self.lanes.items():
            lane.set_notes(found.get(part, ()), tr("Non ho trovato note per questa parte.") if found and not found[part] else "")
            lane.setEnabled(analysis is not None)
        for what in (SONG, BOTH):
            self.side_buttons[what].setEnabled(analysis is not None)
        for button in (self.play_btn, self.side_buttons[RECORDING]):
            button.setEnabled(recording is not None and not loading)
        self.open_btn.setEnabled(not loading)
        self.open_btn.setText(tr("Apri un file audio...") if recording is None else tr("Apri un altro file..."))
        kept = {c.note.step for part, notes in found.items() if self.part_checks[part].isChecked() for c in notes if c.kept}
        self.create_btn.setEnabled(bool(kept))
        if found:
            comp = found[COMP]
            self.amount.setToolTip(tr("{kept} note su {all}", kept=sum(c.kept for c in comp), all=len(comp)))
        self._view_changed()

    def _view_changed(self):
        view, analysis = self.view, self.analysis
        self._filling = True
        low, high = view.bounds()
        self.bar_scroll.setRange(low, high)
        self.bar_scroll.setValue(view.first)
        self._filling = False
        self._position_changed(chords=False)
        self._half_now = self._half()
        for i, button in enumerate(self.chord_buttons):
            half = view.first * STEPS // HALF + i
            there = analysis is not None and 0 <= half < len(analysis.chords)
            button.setEnabled(there)
            if not there:
                text, style, tip = "", "", ""
            else:
                chord, corrected = self.chord(half), half in self.choices.chords
                text = chord_name(chord.root, chord.quality) + ("*" if corrected else "")
                style = "" if chord.certain or corrected else f" border: 1px dashed {warn_text()};"
                tip = tr("Battuta {n}: {chord}", n=half // 2 + 1, chord=chord_name(chord.root, chord.quality)) + "\n" + (
                    tr("Corretto a mano: clicca per cambiarlo.") if corrected else
                    tr("Clicca per correggerlo.") if chord.certain else tr("Incerto: clicca per correggerlo."))
                here = half == self._half_now
                style += " font-weight: bold;" if here else ""
            style = "padding: 4px 0px;" + style
            if button.text() != text:
                button.setText(text)
            if button.toolTip() != tip:
                button.setToolTip(tip)
                button.setAccessibleName(tip.replace("\n", ". "))
            if button.styleSheet() != style:
                button.setStyleSheet(style)

    def _half(self) -> int:
        """La mezza battuta che si ascolta: il suo accordo e' in grassetto."""
        return int(self.view.step_at(self.view.position) // HALF)

    def _position_changed(self, chords: bool = True):
        total = self.recording.seconds if self.recording else 0.0
        text = f"{clock(self.view.position)} / {clock(total)}" if total else ""
        if self.time_label.text() != text:
            self.time_label.setText(text)
        if chords and self._half() != self._half_now:
            self._view_changed()

    # ---- l'ascolto

    def is_listening(self) -> bool:
        return self._wanted

    def side(self) -> str:
        return next(what for what, button in self.side_buttons.items() if button.isChecked())

    def toggle(self):
        if self._wanted:
            self.stop()
        else:
            self.listen()

    def listen_from(self, seconds: float):
        self.view.set(position=seconds)
        if self._player is not None:
            samples, rate = self._player.content(), self._player.samplerate
            self._stop_player()
            self._play(samples, rate)
        elif not self._wanted:
            self.listen()

    def listen(self):
        if self.recording is None:
            return
        if self._before_listening is not None:
            self._before_listening()
        if not audio_stream.is_available():
            self._message(tr("Nessuna uscita audio: non posso far sentire la registrazione."), error=True)
            return
        self._wanted = True
        self.play_btn.setText(tr("■ Ferma"))
        self._prepare()

    def stop(self):
        self._wanted = False
        self._token += 1                       # anche il calcolo in corso si ferma
        self._stop_player()
        self._message("")
        self.play_btn.setText(tr("▶ Ascolta"))

    def _stop_player(self):
        self._timer.stop()
        if self._player is not None:
            self._player.stop()
            self._player = None

    def _message(self, text: str, error: bool = False):
        self.listen_status.setText(text)
        self.listen_status.setStyleSheet(f"color: {BAD};" if error else "")

    def _click_changed(self, on: bool):
        if on and not self._wanted:
            self.side_buttons[RECORDING].setChecked(True)
            self.listen()
        else:
            self._prepare()

    def _prepare(self, *_):
        """Qualcosa e' cambiato: se si sta ascoltando, la versione nuova entra appena e' pronta, nello stesso punto."""
        self._token += 1
        if self._wanted:
            self._message(tr("Preparo l'ascolto..."))
            if self._mixer is None:            # altrimenti parte quando il calcolo vecchio si ferma
                self._start_mix()

    def _start_mix(self):
        token, what, listener = self._token, self.side(), self.recording.listener
        names, project, notes = audio_song.part_names(), None, {}
        if self.analysis is not None and what != RECORDING:
            chosen = audio_song.select_notes(self.analysis, self.choices)
            project, notes = self.project(chosen), {names[part]: found for part, found in chosen.items()}
        solo = [names[part] for part in PARTS if self.solo_buttons[part].isChecked() and self.part_checks[part].isChecked()]
        tempo, start, click, position = self.view.tempo, self.view.start, self.click_btn.isChecked(), self.view.position

        def stopped() -> bool:
            return token != self._token

        def work():
            try:
                return listener.listen(what, project, notes, tempo, start, solo, click, position,
                                       lambda *sound: self._mixed.emit(token, sound), stopped)
            except RuntimeError:
                if stopped():                  # fermato perche' non serve piu': non e' un errore
                    raise WorkerCancelled from None
                raise
        outcome = {}
        worker = self._mixer = Worker(work, pass_progress=False)
        worker.finished_ok.connect(lambda result: outcome.update(ok=result))
        worker.finished_error.connect(lambda message: outcome.update(error=message))
        worker.finished.connect(lambda: self._mix_done(token, outcome))
        worker.start()

    def _mix_done(self, token: int, outcome: dict):
        worker, self._mixer = self._mixer, None
        if worker is not None:
            worker.deleteLater()
        if not self._wanted:
            return
        if token != self._token:               # nel frattempo e' cambiato qualcosa: conta solo l'ultima richiesta
            self._start_mix()
            return
        if "ok" not in outcome:
            self.stop()
            self._message(outcome.get("error") or tr("Non riesco a preparare l'ascolto."), error=True)
            return
        self._hear(token, outcome["ok"])

    def _hear(self, token: int, sound: tuple):
        """Una versione pronta, anche se in fondo mancano ancora dei pezzi: entra nello stesso punto."""
        if token != self._token or not self._wanted:
            return
        self._message("")
        if self._player is None or not self._player.is_active() or not self._player.replace_now(sound[0]):
            self._stop_player()
            self._play(*sound)

    def _play(self, samples: np.ndarray, rate: int):
        player = self._player_class(samples, rate)
        frame = int(self.view.position * rate)
        try:
            player.start(frame if frame < len(samples) else 0)
        except Exception as e:
            self.stop()
            self._message(str(e), error=True)
            return
        self._player = player
        self._timer.start()

    def _follow(self):
        if self._player is None:
            return
        if not self._player.is_active():       # arrivata in fondo
            self.stop()
            self.view.set(position=0.0)
            return
        self.view.follow(self._player.position_frames() / self._player.samplerate)

    # ---- uscire

    def create_song(self):
        """Il brano nuovo, non salvato. Quello aperto passa dagli avvisi abituali."""
        self.stop()
        if self._use is not None and self._use(self.project()):
            self.reject()

    def open_again(self):
        """La finestra si riapre com'era: se l'analisi non era finita, riparte."""
        if self.recording is not None and self.analysis is None:
            self.analyze()

    def close_audio(self):
        """Prima di chiudere il programma: ferma tutto e aspetta i calcoli in corso."""
        self.stop()
        self.cancel_analysis()
        for worker in (self._mixer, self._analyzer, self._loader):
            if worker is not None:
                worker.wait()

    def reject(self):
        """Chiudi, Esc e la X passano di qui."""
        self.stop()
        self.cancel_analysis()
        super().reject()
