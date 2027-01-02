"""A che punto e' l'ascolto di «Un brano in 60 secondi»: una barra che avanza, il tempo passato e quello totale, la sezione e la
battuta che si sentono. Trascinando la barra (o con un clic, o con le frecce) l'ascolto riparte da quel punto."""

import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QLabel, QSlider, QStyle, QStyleOptionSlider, QVBoxLayout, QWidget

from core.i18n import tr
from core.midi_export import compute_project_duration_beats
from core.tempo_map import beat_at_elapsed_seconds, seconds_for_beats, song_tempo_beat_map_heard

STEPS = 1000                 # la barra va da 0 a 1000: millesimi del brano, in quarti


def _clock(seconds: float) -> str:
    seconds = int(max(0.0, seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


class _JumpSlider(QSlider):
    """Un cursore che con un clic va dove si e' cliccato, invece di avanzare di una pagina."""

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            option = QStyleOptionSlider()
            self.initStyleOption(option)
            handle = self.style().subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, self)
            if not handle.contains(event.position().toPoint()):
                room = max(1, self.width() - handle.width())
                x = int(event.position().x() - handle.width() / 2)
                self.setValue(QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), max(0, min(room, x)), room))
        super().mousePressEvent(event)


class SongPosition(QWidget):
    listening_changed = Signal(bool)           # comincia o finisce (anche da solo)

    def __init__(self, playback, parent=None):
        super().__init__(parent)
        self._playback = playback
        self._project = None
        self._sections, self._bar_beats = [], 4.0
        self._tempo_map, self._total = [], 0.0
        self._from = 0.0                       # da dove e' partito l'ascolto, in quarti
        self._listen_id, self._started = 0, None     # il cronometro di chi non suona in streaming
        self._showing = False                  # la barra si muove da sola: non e' un salto
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.slider = _JumpSlider(Qt.Horizontal)
        self.slider.setRange(0, STEPS)
        self.slider.setPageStep(STEPS // 20)
        self.slider.setSingleStep(STEPS // 100)
        self.slider.setAccessibleName(tr("Posizione nel brano"))
        self.slider.valueChanged.connect(self._moved)
        self.slider.sliderReleased.connect(self._jump)
        self.label = QLabel("")
        layout.addWidget(self.slider)
        layout.addWidget(self.label)
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self.refresh)
        self._wait = QTimer(self)              # con le frecce si salta quando ci si ferma, non a ogni scatto
        self._wait.setSingleShot(True)
        self._wait.setInterval(300)
        self._wait.timeout.connect(self._jump)
        self.setEnabled(False)

    # ---- il brano

    def is_listening(self) -> bool:
        return self._timer.isActive()

    def _stop_timer(self):
        if self._timer.isActive():
            self._timer.stop()
            self.listening_changed.emit(False)

    def clear(self):
        self._stop_timer()
        self._wait.stop()
        self._project, self._total = None, 0.0
        self._put(0.0)
        self.label.setText("")
        self.setEnabled(False)

    def listen(self, project, song: dict, from_beat: float = 0.0):
        """Fa suonare 'project' (il brano 'song' di quick_song) da 'from_beat' e ne segue la posizione."""
        beats, unit = (int(x) for x in str(song["meter"]).split("/")[:2])
        self._project, self._sections, self._bar_beats = project, song["sections"], beats * 4.0 / unit
        self._tempo_map = song_tempo_beat_map_heard(project)
        self._total = compute_project_duration_beats(project)
        self._play(from_beat)

    def _play(self, beat: float):
        self._wait.stop()
        self._from, self._started = beat, None
        self._listen_id += 1
        mine = self._listen_id

        def started():                         # dal thread dell'audio: qui nessun widget
            if mine == self._listen_id:
                self._started = time.monotonic()
        self.setEnabled(True)
        self._put(beat)
        self.label.setText(tr("Preparazione…"))
        self._playback.play(self._project, start_offset_beats=beat, on_audio_started=started)
        self._timer.start()
        self.listening_changed.emit(True)

    # ---- la posizione

    def beat(self):
        """Il quarto che si sta ascoltando, o None se l'audio non e' ancora partito."""
        seconds = self._playback.position_seconds()
        if seconds is not None:
            return beat_at_elapsed_seconds(self._tempo_map, 0.0, seconds)
        if self._started is None:
            return None
        return beat_at_elapsed_seconds(self._tempo_map, self._from, time.monotonic() - self._started)

    def text(self, beat: float) -> str:
        """«0:34 / 2:00 · Ritornello · battuta 17 di 32»."""
        beat = max(0.0, min(beat, self._total))
        bars = sum(s["bars"] for s in self._sections)
        bar = min(max(0, bars - 1), int(beat / self._bar_beats + 1e-6))
        name = next((s["name"] for s in reversed(self._sections) if s["start_bar"] <= bar), "")
        clock = f"{_clock(seconds_for_beats(self._tempo_map, beat))} / {_clock(seconds_for_beats(self._tempo_map, self._total))}"
        return " · ".join(p for p in (clock, name, tr("battuta {n} di {total}", n=bar + 1, total=bars)) if p)

    def refresh(self):
        if self._project is None:
            return
        if not self._playback.is_playing():    # finito o fermato: si torna all'inizio, pronti a ripartire da un punto
            self._stop_timer()
            if not self.slider.isSliderDown() and not self._wait.isActive():
                self._put(0.0)
                self.label.setText(self.text(0.0))
            return
        beat = self.beat()
        if beat is None or self.slider.isSliderDown() or self._wait.isActive():
            return
        self._put(beat)
        self.label.setText(self.text(beat))

    def _put(self, beat: float):
        self._showing = True
        self.slider.setValue(round(STEPS * beat / self._total) if self._total > 0 else 0)
        self._showing = False

    # ---- il salto

    def _target(self) -> float:
        """Il quarto scelto con la barra: l'inizio della battuta."""
        beat = self.slider.value() / STEPS * self._total
        return self._bar_beats * int(min(beat, max(0.0, self._total - 0.01)) / self._bar_beats + 1e-6)

    def _moved(self, _value):
        if self._showing or self._project is None:
            return
        self.label.setText(self.text(self._target()))
        if not self.slider.isSliderDown():
            self._wait.start()

    def _jump(self):
        self._wait.stop()
        if self._project is None:
            return
        target = self._target()
        self._playback.stop()
        self._play(target)
