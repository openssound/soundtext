"""I disegni di «Da audio a brano» (gui.audio_song_dialog): la registrazione con le linee delle battute e le note di ogni parte.

Tutti mostrano le stesse battute, quelle di Window, e il punto che si ascolta.
"""

from typing import List, Optional, Sequence

import numpy as np
from PySide6.QtCore import QObject, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QSizePolicy, QWidget

from core.audio_song import STEPS, Candidate
from core.chords import midi_to_pitch
from core.i18n import tr
from .note_drawing import drum_row
from .theme import ACCENT, text_dim

BARS = 8                      # quante battute si vedono
PEAKS = 200                   # punti al secondo nel disegno della registrazione
DRUM_HEIGHT = 62
NEAR = 4                      # a quanti punti da una nota vale ancora il clic


def pitch_name(pitch: int) -> str:
    letter, octave = midi_to_pitch(pitch)
    return f"{letter[0].upper()}{letter[1:]}{octave}"


class Window(QObject):
    """Le battute che si vedono e il punto d'ascolto. La battuta 0 comincia a 'start' secondi."""
    changed = Signal()                         # le battute che si vedono, il tempo...
    moved = Signal()                           # solo il punto d'ascolto

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tempo, self.start, self.first, self.seconds, self.position = 120.0, 0.0, 0, 0.0, 0.0

    def step_seconds(self) -> float:
        return 15 / self.tempo

    def step_at(self, seconds: float) -> float:
        return (seconds - self.start) / self.step_seconds()

    def second_at(self, x: float, width: int) -> float:
        return self.start + (self.first + x / max(1, width) * BARS) * STEPS * self.step_seconds()

    def x_of(self, step: float, width: int) -> float:
        return (step / STEPS - self.first) / BARS * width

    def bounds(self):
        """La prima e l'ultima battuta da cui si puo' cominciare a guardare."""
        bar = STEPS * self.step_seconds()
        first = min(0, int(np.floor(-self.start / bar + 0.02)))
        return first, max(first, int(np.ceil((self.seconds - self.start) / bar - 0.1)) - BARS)

    def set(self, **values):
        before, position = (self.tempo, self.start, self.first, self.seconds), self.position
        for name, value in values.items():
            setattr(self, name, value)
        low, high = self.bounds()
        self.first = max(low, min(high, self.first))
        if before != (self.tempo, self.start, self.first, self.seconds):
            self.changed.emit()
        elif position != self.position:
            self.moved.emit()

    def follow(self, position: float):
        """L'ascolto e' arrivato a 'position': si gira pagina quando esce dalla vista, non se chi guarda e' andato altrove."""
        seen = self.first <= self.step_at(self.position) / STEPS < self.first + BARS
        bar = int(np.floor(self.step_at(position) / STEPS))
        self.set(position=position, first=bar if seen and not self.first <= bar < self.first + BARS else self.first)


class _Lane(QWidget):
    """Un riquadro largo quanto la vista. Il disegno si tiene pronto: mentre si ascolta si rifa' solo la linea che avanza."""

    def __init__(self, window: Window, height: int):
        super().__init__()
        self.window_ = window
        self._picture: Optional[QPixmap] = None
        self._line_x: Optional[float] = None
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        window.changed.connect(self.redraw)
        window.moved.connect(self._move_line)

    def redraw(self):
        self._picture = None
        self.update()

    def changeEvent(self, event):              # il tema, o acceso e spento
        self.redraw()
        super().changeEvent(event)

    def _x_now(self) -> float:
        return self.window_.x_of(self.window_.step_at(self.window_.position), self.width())

    def _move_line(self):
        for x in (self._line_x, self._x_now()):
            if x is not None and -3 <= x <= self.width() + 3:
                self.update(int(x) - 3, 0, 7, self.height())

    def paintEvent(self, _event):
        ratio = self.devicePixelRatioF()
        size = self.size() * ratio
        if self._picture is None or self._picture.size() != size:
            self._picture = QPixmap(size)
            self._picture.setDevicePixelRatio(ratio)
            inside = QPainter(self._picture)
            inside.setFont(self.font())
            self._draw(inside)
            inside.end()
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._picture)
        self._line_x = x = self._x_now()
        if 0 <= x <= self.width():
            painter.setPen(QPen(self.palette().color(QPalette.Text), 2))
            painter.drawLine(QPointF(x, 0), QPointF(x, self.height()))

    def _background(self, painter: QPainter):
        painter.fillRect(self.rect(), self.palette().color(QPalette.Base))

    def _lines(self, painter: QPainter, numbers: bool = False, beats: bool = True):
        view, width = self.window_, self.width()
        line = QColor(text_dim())
        for quarter in range(BARS * 4 + 1):
            if quarter % 4 and not beats:
                continue
            x = quarter / (BARS * 4) * width
            line.setAlpha(60 if quarter % 4 else 170)
            painter.setPen(QPen(line, 1))
            painter.drawLine(QPointF(x, 0), QPointF(x, self.height()))
            if numbers and quarter % 4 == 0 and quarter < BARS * 4 and view.first + quarter // 4 >= 0:
                painter.setPen(QColor(text_dim()))
                painter.drawText(QPointF(x + 4, 13), str(view.first + quarter // 4 + 1))


class Waveform(_Lane):
    """La registrazione. Un clic fa ripartire l'ascolto da quel punto."""
    clicked = Signal(float)                    # secondi

    def __init__(self, window: Window):
        super().__init__(window, 64)
        self._peaks = np.zeros(0, np.float32)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(tr("Registrazione con le linee delle battute"))
        self.setToolTip(tr("Clicca per ascoltare da quel punto."))

    def set_peaks(self, peaks: np.ndarray):
        self._peaks = peaks
        self.redraw()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            second = self.window_.second_at(event.position().x(), self.width())
            if 0 <= second < self.window_.seconds:
                self.clicked.emit(second)

    def _draw(self, painter: QPainter):
        self._background(painter)
        middle = self.height() / 2
        painter.setPen(QPen(QColor(ACCENT), 1))
        view, width = self.window_, self.width()
        for x in range(width if len(self._peaks) else 0):
            a, b = (int(view.second_at(at, width) * PEAKS) for at in (x, x + 1))
            if b > 0 and a < len(self._peaks):
                tall = max(0.5, float(self._peaks[max(0, a):max(max(0, a) + 1, b)].max()) * (middle - 2))
                painter.drawLine(QPointF(x, middle - tall), QPointF(x, middle + tall))
        self._lines(painter, numbers=True)


def peaks_of(samples: np.ndarray, rate: int) -> np.ndarray:
    """Il massimo di ogni pezzetto della registrazione, da 0 a 1."""
    mono = np.abs(np.asarray(samples, np.float32)).reshape(len(samples), -1).max(1)
    size = max(1, round(rate / PEAKS))
    edges = np.minimum((np.arange(int(len(mono) / rate * PEAKS) + 1, dtype=float) * rate / PEAKS).astype(int), max(0, len(mono) - size))
    if not len(mono):
        return np.zeros(0, np.float32)
    peaks = np.maximum.reduceat(mono, np.unique(edges)) if len(edges) else mono[:0]
    return peaks / max(float(peaks.max()), 1e-9)


class NoteLane(_Lane):
    """Le note di una parte: piene quelle tenute, col solo contorno quelle scartate. Un clic (o le frecce e Spazio) le toglie e le
    rimette."""
    toggled = Signal(object, bool)             # la nota (Candidate.key) e se adesso si tiene

    def __init__(self, window: Window, name: str, drums: bool = False):
        super().__init__(window, DRUM_HEIGHT if drums else 84)
        self._drums, self._notes, self._message, self._selected = drums, [], "", None
        self._low, self._high = 48, 72
        self._name = name
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(tr("Note: {part}", part=name))
        self.setToolTip(tr("Clicca una nota per toglierla o rimetterla. Dalla tastiera: frecce per sceglierla, Spazio per cambiarla."))

    def set_notes(self, notes: Sequence[Candidate], message: str = ""):
        self._notes: List[Candidate] = list(notes)
        self._message = message
        if self._selected is not None and not any(c.key == self._selected for c in self._notes):
            self._selected = None
        if self._notes and not self._drums:
            pitches = [c.note.pitch for c in self._notes]
            self._low, self._high = min(pitches), max(max(pitches), min(pitches) + 11)
        self.redraw()

    def notes(self) -> List[Candidate]:
        return self._notes

    def rect_of(self, c: Candidate) -> QRectF:
        rows = 3 if self._drums else self._high - self._low + 1
        row = drum_row(c.note.name) if self._drums else self._high - c.note.pitch
        tall = (self.height() - 4) / rows
        x = self.window_.x_of(c.note.step, self.width())
        step = self.width() / (BARS * STEPS)
        long = step * (0.7 if self._drums else c.note.length) - 1
        bar = min(tall - 1, 10.0) if self._drums else max(3.0, tall)
        return QRectF(x + 0.5, 2 + row * tall + (tall - bar) / 2, max(3.0, long), bar)

    def _visible(self) -> List[Candidate]:
        a, b = self.window_.first * STEPS, (self.window_.first + BARS) * STEPS
        return [c for c in self._notes if c.note.step < b and c.note.step + c.note.length > a]

    def note_at(self, x: float, y: float) -> Optional[Candidate]:
        best, distance = None, NEAR + 0.01
        for c in self._visible():
            r = self.rect_of(c)
            away = max(r.left() - x, x - r.right(), r.top() - y, y - r.bottom(), 0.0)
            if away < distance or (away == distance and best is not None and c.kept and not best.kept):
                best, distance = c, away
        return best

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            c = self.note_at(event.position().x(), event.position().y())
            if c is not None:
                self._selected = c.key
                self.toggled.emit(c.key, not c.kept)

    def keyPressEvent(self, event):
        order = sorted(self._notes, key=lambda c: (c.note.step, c.note.pitch, c.note.name))
        here = next((i for i, c in enumerate(order) if c.key == self._selected), None)
        if event.key() in (Qt.Key_Left, Qt.Key_Right) and order:
            first = self.window_.first * STEPS
            if here is None:
                here = next((i for i, c in enumerate(order) if c.note.step >= first), 0)
            else:
                here = max(0, min(len(order) - 1, here + (1 if event.key() == Qt.Key_Right else -1)))
            self._select(order[here])
        elif event.key() == Qt.Key_Space and here is not None:
            self.toggled.emit(order[here].key, not order[here].kept)
            self._select(next((c for c in self._notes if c.key == self._selected), order[here]))
        else:
            super().keyPressEvent(event)

    def _select(self, c: Candidate):
        self._selected = c.key
        bar = c.note.step // STEPS
        if not self.window_.first <= bar < self.window_.first + BARS:
            self.window_.set(first=bar)
        name = c.note.name or pitch_name(c.note.pitch)
        self.setAccessibleDescription(tr("Battuta {n}: {note}, tenuta", n=bar + 1, note=name) if c.kept
                                      else tr("Battuta {n}: {note}, scartata", n=bar + 1, note=name))
        self.redraw()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.redraw()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.redraw()

    def _draw(self, painter: QPainter):
        self._background(painter)
        self._lines(painter)
        full, line = QColor(ACCENT), QColor(text_dim())
        for c in self._visible():
            r = self.rect_of(c)
            if c.kept:
                painter.fillRect(r, full)
            else:
                painter.setPen(QPen(line, 1))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(r.adjusted(0.5, 0.5, -0.5, -0.5))
            if c.key == self._selected and self.hasFocus():
                painter.setPen(QPen(self.palette().color(QPalette.Text), 1))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(r.adjusted(-2, -2, 2, 2))
        if self._message:
            painter.setPen(QColor(text_dim()))
            painter.drawText(self.rect(), Qt.AlignCenter, self._message)
        if self.hasFocus():
            painter.setPen(QPen(QColor(ACCENT), 1))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
