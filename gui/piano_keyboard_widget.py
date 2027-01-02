"""
Tastiera pianistica visuale per il dialogo "Suona con la tastiera" (vedi
gui.keyboard_play_dialog): mostra N ottave di una tastiera di pianoforte e
colora i tasti corrispondenti alle note (singole o in accordo) che stanno
suonando in questo momento sulla tastiera del computer - puro riscontro
visivo, non cliccabile (le note si suonano solo dalla tastiera del
computer, vedi gui.keyboard_note_map). Su ogni tasto c'e' la lettera che lo
suona; per le percussioni, che non hanno altezza, DrumPadsWidget mostra i
colpi con la loro lettera.
"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QWidget

from core.chords import midi_note

# Pitch class (0-11) -> indice del tasto bianco nell'ottava (0=do...6=si).
_WHITE_PCS = [0, 2, 4, 5, 7, 9, 11]
# Pitch class dei tasti neri -> indice (0-6) del tasto bianco nella stessa
# ottava subito alla sua sinistra, per posizionarlo a cavallo del confine
# tra i due tasti bianchi.
_BLACK_PC_AFTER_WHITE = {1: 0, 3: 1, 6: 3, 8: 4, 10: 5}

WHITE_KEY_COLOR = QColor("#f5f2ea")
BLACK_KEY_COLOR = QColor("#1c1c1a")
KEY_BORDER_COLOR = QColor("#30302c")
# Stesso colore usato per evidenziare il token in esecuzione nell'editor
# durante la riproduzione (vedi gui.play_highlight.TEXT_DIM_INVERT_BG):
# un solo colore di evidenziazione in tutta l'app per lo stesso concetto
# ("questo sta suonando ORA").
HIGHLIGHT_COLOR = QColor("#e8c96d")


WHITE_KEY_WIDTH = 29           # ci stanno due lettere (nella disposizione Jankó due tasti suonano la stessa nota)


class PianoKeyboardWidget(QWidget):
    """Tastiera di n_octaves ottave a partire dal Do di start_octave
    (convenzione scientifica: Do4 = MIDI 60, vedi core.chords.midi_note).
    set_active() riceve l'insieme delle note MIDI da evidenziare."""

    def __init__(self, n_octaves: int = 4, start_octave: int = 3, parent=None):
        super().__init__(parent)
        self.n_octaves = n_octaves
        self.start_octave = start_octave
        self._active = frozenset()
        self.labels = {}                 # altezza MIDI -> lettere dei tasti che la suonano
        self.setFixedHeight(104)
        # Larghezza fissa (non solo minima): senza, il layout verticale del
        # dialogo la stirerebbe per riempire tutta la larghezza disponibile,
        # con tasti molto piu' larghi di quelli di una tastiera vera.
        self.setFixedWidth(7 * n_octaves * WHITE_KEY_WIDTH)

    def set_labels(self, labels: dict):
        self.labels = dict(labels)
        self.update()

    def set_range(self, start_octave: int):
        if start_octave != self.start_octave:
            self.start_octave = start_octave
            self.update()

    def set_active(self, midi_pitches):
        new_active = frozenset(midi_pitches)
        if new_active != self._active:
            self._active = new_active
            self.update()

    def _white_key_count(self) -> int:
        return 7 * self.n_octaves

    def paintEvent(self, event):
        n_white = self._white_key_count()
        if n_white == 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        white_w = w / n_white
        start_midi = midi_note(0, self.start_octave)
        pen = QPen(KEY_BORDER_COLOR, 1)

        for i in range(n_white):
            octave_idx, white_idx = divmod(i, 7)
            pitch = start_midi + octave_idx * 12 + _WHITE_PCS[white_idx]
            painter.setBrush(HIGHLIGHT_COLOR if pitch in self._active else WHITE_KEY_COLOR)
            painter.setPen(pen)
            painter.drawRect(QRectF(i * white_w, 0, white_w, h))
            self._letter(painter, pitch, QRectF(i * white_w, h - 24, white_w, 20), BLACK_KEY_COLOR)

        black_w = white_w * 0.68
        black_h = h * 0.6
        for octave_idx in range(self.n_octaves):
            for pc, after_white_idx in _BLACK_PC_AFTER_WHITE.items():
                pitch = start_midi + octave_idx * 12 + pc
                boundary_x = (octave_idx * 7 + after_white_idx + 1) * white_w
                painter.setBrush(HIGHLIGHT_COLOR if pitch in self._active else BLACK_KEY_COLOR)
                painter.setPen(pen)
                key = QRectF(boundary_x - black_w / 2, 0, black_w, black_h)
                painter.drawRect(key)
                self._letter(painter, pitch, QRectF(key.left(), black_h - 20, black_w, 18),
                             BLACK_KEY_COLOR if pitch in self._active else WHITE_KEY_COLOR)

    def _letter(self, painter, pitch: int, rect: QRectF, color: QColor):
        text = self.labels.get(pitch, "")
        if not text:
            return
        font = painter.font()
        font.setPixelSize(13 if len(text) == 1 else 9)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(color)
        painter.drawText(rect, Qt.AlignCenter, text)


class DrumPadsWidget(QWidget):
    """I colpi della batteria, riga per riga come sulla tastiera: la lettera e sotto il nome del suono."""

    def __init__(self, rows, parent=None):
        """rows: una lista per riga di (lettera, nome del suono)."""
        super().__init__(parent)
        self.rows = [row for row in rows if row]
        self._active = frozenset()
        self.setMinimumWidth(780)
        self.setFixedHeight(40 * len(self.rows) + 2)

    def set_active(self, names):
        new_active = frozenset(names)
        if new_active != self._active:
            self._active = new_active
            self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        wide = self.width() / max(len(row) for row in self.rows)
        for y, row in enumerate(self.rows):
            for x, (letter, name) in enumerate(row):
                pad = QRectF(x * wide + 1.5, y * 40 + 1.5, wide - 3, 37)
                painter.setPen(QPen(KEY_BORDER_COLOR, 1))
                painter.setBrush(HIGHLIGHT_COLOR if name in self._active else WHITE_KEY_COLOR)
                painter.drawRoundedRect(pad, 4, 4)
                painter.setPen(BLACK_KEY_COLOR)
                font = painter.font()
                font.setBold(True)
                font.setPixelSize(13)
                painter.setFont(font)
                painter.drawText(pad.adjusted(0, 2, 0, -18), Qt.AlignCenter, letter)
                font.setBold(False)
                font.setPixelSize(9)
                painter.setFont(font)
                shown = painter.fontMetrics().elidedText(name.replace("_", " "), Qt.ElideRight, int(pad.width()) - 4)
                painter.drawText(pad.adjusted(0, 18, 0, -2), Qt.AlignCenter, shown)
