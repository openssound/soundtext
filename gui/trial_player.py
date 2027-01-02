"""
L'ascolto delle prove: un pezzo di brano che si ripete, e che cambia mentre suona.

ListenBar chiede l'audio a una funzione che gira in un altro thread: finche' la versione nuova non e' pronta si sente quella di
prima, poi la nuova entra nello stesso punto con una breve dissolvenza. Di piu' cambi veloci conta solo l'ultimo. Sotto la barra
ci sono gli accordi: un clic li fa correggere (ChordDialog).
"""

from typing import Callable, List, Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout,
    QWidget,
)

from core import audio_stream
from core.chords import pc_to_letter
from core.i18n import tr
from core.song_trial import BAR, QUALITIES, Chord
from .song_position import STEPS, _JumpSlider
from .theme import BAD, dim
from .worker import Worker, WorkerCancelled


class ListenBar(QWidget):
    """Ascolta/Ferma, Originale/Con la prova, la barra che scorre e gli accordi."""

    chord_clicked = Signal(float)              # l'inizio dell'accordo, in quarti del brano
    about_to_listen = Signal()
    state_changed = Signal()                   # parte, si ferma, o cambia versione

    def __init__(self, parent=None, player_class=None):
        super().__init__(parent)
        self._player_class = player_class or audio_stream.PcmPlayer
        self._player = None
        self._build: Optional[Callable] = None # build(con la prova?, stop_check) -> (campioni int16, frequenza)
        self._loop = None                      # (brano, inizio, fine) del pezzo da ripetere
        self._playing_loop = None
        self._wanted = False                   # chi ascolta ha premuto Ascolta
        self._token = 0                        # cambia a ogni richiesta: un calcolo con un numero vecchio si ferma
        self._worker = None
        self._chords: List[Chord] = []
        self._start_at = 0.0
        self._showing = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.play_btn = QPushButton(tr("▶ Ascolta"))
        self.play_btn.clicked.connect(self.toggle)
        row.addWidget(self.play_btn)
        self.original_btn = QPushButton(tr("Originale"))
        self.trial_btn = QPushButton(tr("Con la prova"))
        group = QButtonGroup(self)
        for button in (self.original_btn, self.trial_btn):
            button.setCheckable(True)
            group.addButton(button)
            row.addWidget(button)
        self.trial_btn.setChecked(True)
        group.buttonToggled.connect(lambda _button, on: on and self._side_changed())
        self.status = QLabel("")
        self.status.setWordWrap(True)
        row.addWidget(self.status, 1)
        layout.addLayout(row)
        self.slider = _JumpSlider(Qt.Horizontal)
        self.slider.setRange(0, STEPS)
        self.slider.setSingleStep(STEPS // 32)
        self.slider.setPageStep(STEPS // 8)
        self.slider.setAccessibleName(tr("Posizione nella parte che si ripete"))
        self.slider.valueChanged.connect(self._moved)
        self.slider.sliderReleased.connect(self._jump)
        layout.addWidget(self.slider)
        self.chord_row = QHBoxLayout()
        self.chord_row.setSpacing(2)
        self.chord_buttons: List[QPushButton] = []
        layout.addLayout(self.chord_row)
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._follow)

    # ---- che cosa si ascolta

    def with_trial(self) -> bool:
        return self.trial_btn.isChecked()

    def is_listening(self) -> bool:
        return self._wanted

    def set_trial(self, loop, build: Callable, chords: List[Chord]):
        """Il pezzo da ripetere, chi ne calcola l'audio e i suoi accordi. Se si sta ascoltando, la versione nuova entra appena
        e' pronta: nello stesso punto se il pezzo e' lo stesso, altrimenti dall'inizio."""
        if loop != self._loop:
            self._start_at = 0.0
        self._loop, self._build = loop, build
        self._show_chords(chords)
        self._token += 1
        if self._wanted:
            self._prepare()

    def clear(self):
        """Niente da ascoltare (il brano o il materiale non vanno bene)."""
        self.stop()
        self._loop = self._build = None
        self._show_chords([])

    def toggle(self):
        if self._wanted:
            self.stop()
        else:
            self.listen()

    def listen(self, with_trial: Optional[bool] = None):
        if with_trial is not None:
            (self.trial_btn if with_trial else self.original_btn).setChecked(True)
        if self._build is None:
            return
        self.about_to_listen.emit()
        if not audio_stream.is_available():
            self._message(tr("Nessuna uscita audio: non posso far sentire la prova."), error=True)
            return
        self._wanted = True
        self._update_button()
        self._prepare()

    def stop(self):
        self._wanted = False
        self._token += 1                       # anche il calcolo in corso si ferma
        self._timer.stop()
        if self._player is not None:
            self._player.stop()
            self._player = None
        self._playing_loop = None
        self._message("")
        self._update_button()

    def close_audio(self):
        """Prima di chiudere la finestra: ferma l'audio e aspetta il calcolo in corso."""
        self.stop()
        if self._worker is not None:
            self._worker.wait()

    def _side_changed(self):
        self._token += 1
        if self._wanted:
            self._prepare()
        self.state_changed.emit()

    def _update_button(self):
        self.play_btn.setText(tr("■ Ferma") if self._wanted else tr("▶ Ascolta"))
        self.state_changed.emit()

    def _message(self, text: str, error: bool = False):
        self.status.setText(text)
        self.status.setStyleSheet(f"color: {BAD};" if error else "")

    # ---- il calcolo, in un altro thread

    def _prepare(self):
        self._message(tr("Preparo la prova..."))
        if self._worker is None:               # altrimenti parte quando quello vecchio si ferma
            self._start_worker(self.with_trial(), listen=True)

    def _start_worker(self, side: bool, listen: bool):
        token, loop, build = self._token, self._loop, self._build

        def stopped() -> bool:
            return token != self._token

        def work():
            try:
                return build(side, stopped)
            except RuntimeError:
                if stopped():                  # fermato a meta' perche' non serve piu': non e' un errore
                    raise WorkerCancelled from None
                raise
        worker = Worker(work, pass_progress=False)
        outcome = {}
        worker.finished_ok.connect(lambda result: outcome.update(ok=result))
        worker.finished_error.connect(lambda message: outcome.update(error=message))
        worker.finished.connect(lambda: self._worker_done(token, loop, side, listen, outcome))
        self._worker = worker
        worker.start()

    def _worker_done(self, token, loop, side, listen, outcome):
        worker, self._worker = self._worker, None
        if worker is not None:
            worker.deleteLater()
        if token != self._token:               # nel frattempo e' cambiato qualcosa: conta solo l'ultima richiesta
            if self._wanted:
                self._start_worker(self.with_trial(), listen=True)
            return
        if not listen:
            return
        if "ok" not in outcome:
            self.stop()
            self._message(outcome.get("error") or tr("Non riesco a preparare l'ascolto."), error=True)
            return
        self._message("")
        self._play(loop, *outcome["ok"])
        if self._wanted:                       # l'altra versione si prepara subito: il confronto e' immediato
            self._start_worker(not side, listen=False)

    def _play(self, loop, samples, rate):
        if (self._player is not None and self._player.is_active() and self._playing_loop == loop
                and self._player.samplerate == rate and self._player.replace_now(samples)):
            return
        if self._player is not None:
            self._player.stop()
        player = self._player_class(samples, rate)
        player.set_loop((0, len(samples)))
        try:
            player.start(int(self._start_at * len(samples)))
        except Exception as e:
            self.stop()
            self._message(str(e), error=True)
            return
        self._player, self._playing_loop = player, loop
        self._timer.start()

    # ---- la posizione

    def _follow(self):
        if self._player is None:
            return
        if not self._player.is_active():       # l'uscita audio si e' chiusa da sola
            self.stop()
            return
        if self._playing_loop != self._loop or self.slider.isSliderDown():
            return
        self._start_at = (self._player.position_frames() / max(1, self._player.total_frames)) % 1.0
        self._showing = True
        self.slider.setValue(int(self._start_at * STEPS))
        self._showing = False
        self._mark_chord()

    def _moved(self, _value):
        if not self._showing and not self.slider.isSliderDown():
            self._jump()

    def _jump(self):
        """Si riparte dal punto scelto con la barra."""
        self._start_at = min(self.slider.value() / STEPS, 0.999)
        self._mark_chord()
        if self._player is not None and self._playing_loop == self._loop:
            samples, rate = self._player.content(), self._player.samplerate
            self._player.stop()
            self._player = None
            self._play(self._loop, samples, rate)

    # ---- gli accordi

    def _show_chords(self, chords: List[Chord]):
        self._chords = list(chords)
        focused = next((i for i, b in enumerate(self.chord_buttons) if b.hasFocus()), None)
        while len(self.chord_buttons) > len(chords):
            button = self.chord_buttons.pop()
            self.chord_row.removeWidget(button)
            button.hide()
            button.deleteLater()
        while len(self.chord_buttons) < len(chords):
            button = QPushButton()
            button.setMinimumWidth(24)
            button.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            button.setStyleSheet("padding: 3px 1px;")
            index = len(self.chord_buttons)
            button.clicked.connect(lambda _on=False, i=index: self.chord_clicked.emit(self._chords[i].start))
            self.chord_buttons.append(button)
            self.chord_row.addWidget(button)
        first = self._loop[1] if self._loop else 0.0
        for i, (chord, button) in enumerate(zip(chords, self.chord_buttons)):
            button.setText(chord.name + ("*" if chord.corrected else ""))
            bar = int((chord.start - first) // BAR) + 1
            button.setAccessibleName(tr("Battuta {n}: {chord}", n=bar, chord=chord.name))
            button.setToolTip(tr("Battuta {n}: {chord}", n=bar, chord=chord.name) + "\n"
                              + (tr("Corretto a mano: clicca per cambiarlo.") if chord.corrected
                                 else tr("Clicca per correggerlo.")))
            self.chord_row.setStretch(i, max(1, int(round(chord.duration * 2))))
        if focused is not None and focused < len(self.chord_buttons):
            self.chord_buttons[focused].setFocus()
        self._mark_chord()

    def _mark_chord(self):
        if not self._loop:
            return
        beat = self._loop[1] + self._start_at * (self._loop[2] - self._loop[1])
        for chord, button in zip(self._chords, self.chord_buttons):
            here = chord.start <= beat < chord.end
            if button.font().bold() != here:
                font = button.font()
                font.setBold(here)
                button.setFont(font)
                button.setStyleSheet("padding: 3px 1px;" + (" font-weight: bold;" if here else ""))


class ChordDialog(QDialog):
    """Corregge un accordo: la fondamentale e il tipo. 'result_chord' e' None se si torna all'accordo letto dal brano."""

    def __init__(self, parent, chord: Chord, bar: int):
        super().__init__(parent)
        self.setWindowTitle(tr("Correggi l'accordo"))
        self.chord, self.result_chord = chord, None
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr("Accordo della battuta {n}", n=bar)))
        form = QFormLayout()
        self.root_combo = QComboBox()
        for pc in range(12):
            letter = pc_to_letter(pc)
            self.root_combo.addItem(letter[0].upper() + letter[1:], pc)
        self.root_combo.setCurrentIndex(chord.root)
        form.addRow(tr("Nota:"), self.root_combo)
        self.quality_combo = QComboBox()
        names = {"": tr("maggiore"), "m": tr("minore"), "7": "7", "m7": "m7", "maj7": "maj7"}
        for suffix, shape in QUALITIES.items():
            self.quality_combo.addItem(names[suffix], suffix)
            if shape == (chord.third, chord.seventh):
                self.quality_combo.setCurrentIndex(self.quality_combo.count() - 1)
        form.addRow(tr("Tipo:"), self.quality_combo)
        layout.addLayout(form)
        note = QLabel(tr("Vale per tutte le prove su questo brano, finché la finestra resta aperta. Il brano non cambia."))
        note.setWordWrap(True)
        dim(note)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(tr("Correggi l'accordo"))
        buttons.accepted.connect(self._use)
        buttons.rejected.connect(self.reject)
        self.reset_btn = buttons.addButton(tr("Togli la correzione"), QDialogButtonBox.ResetRole)
        self.reset_btn.setVisible(chord.corrected)
        self.reset_btn.clicked.connect(self.accept)
        layout.addWidget(buttons)

    def _use(self):
        third, seventh = QUALITIES[self.quality_combo.currentData()]
        self.result_chord = Chord(self.chord.start, self.chord.duration, self.root_combo.currentData(), third, seventh, corrected=True)
        self.accept()
