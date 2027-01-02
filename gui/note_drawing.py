"""Il risultato di un generatore da vedere, non solo da leggere: NoteCanvas disegna le note (o i colpi di batteria, su tre righe),
ChordButtons mette in fila gli accordi di un giro, da cliccare per cambiarli. Tutti e due mostrano il punto che si ascolta."""

import re
from typing import List, Optional

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QGridLayout, QInputDialog, QLabel, QMenu, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QWidget

from core.chords import pc_to_letter
from core.i18n import tr
from core.notation import NotationError, compute_token_spans, parse_track_text
from core.rhythm_generate import parse_key
from core.song_trial import hits_of_events, notes_of_events
from .theme import ACCENT, WARN, dim, text_dim

LOW_SOUNDS = ("kick", "kick2", "floor", "conga_low", "bongo_low")
BACK_SOUNDS = ("snare", "snare2", "rimshot", "side_stick", "clap")
MIN_BAR_WIDTH = 26            # sotto, le battute non si distinguono: il disegno si allarga e scorre
MOST_NOTE_HEIGHT = 14         # in un disegno alto le note restano barre, non mattoni
LABEL_HEIGHT = 16             # la riga dei numeri di battuta
DRUM_MARGIN = 62              # i nomi delle tre righe della batteria
MOST_CHORDS = 64              # oltre, i pulsanti non aiutano piu': c'e' il testo
CHORDS_PER_ROW = 8
_CHORD_TOKEN = re.compile(r"^(\d+(?:/\d+)?\.*)?([A-G].*)$")


def drum_row(name: str) -> int:
    """La riga di un colpo: 0 piatti e altri suoni acuti, 1 rullante, 2 cassa."""
    return 2 if name in LOW_SOUNDS else 1 if name in BACK_SOUNDS else 0


class _Canvas(QWidget):
    """Il foglio dentro NoteCanvas: il tempo da sinistra a destra, l'altezza dal basso in alto."""

    def __init__(self, owner):
        super().__init__()
        self._owner = owner
        self.setMouseTracking(False)
        self._from_bar: Optional[int] = None

    def _bar_at(self, x: float) -> int:
        o = self._owner
        return max(1, min(o.bars, int((x - o.margin()) / max(1.0, o.bar_width(self.width()))) + 1))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._from_bar = self._bar_at(event.position().x())
            self._owner.bars_chosen.emit(self._from_bar, self._from_bar)

    def mouseMoveEvent(self, event):
        if self._from_bar is not None:
            here = self._bar_at(event.position().x())
            self._owner.bars_chosen.emit(min(here, self._from_bar), max(here, self._from_bar))

    def mouseReleaseEvent(self, _event):
        self._from_bar = None

    def paintEvent(self, _event):
        o, palette = self._owner, self.palette()
        width, height, left = self.width(), self.height(), o.margin()
        bar = o.bar_width(width)
        top, room = LABEL_HEIGHT, height - LABEL_HEIGHT - 4
        text, grey = palette.color(QPalette.Text), QColor(text_dim())
        faint = QColor(grey)
        faint.setAlpha(70)
        painter = QPainter(self)
        painter.fillRect(self.rect(), palette.color(QPalette.Base))
        if o.message:
            painter.setPen(grey)
            painter.drawText(self.rect().adjusted(12, 4, -12, -4), Qt.AlignCenter | Qt.TextWordWrap, o.message)
            return
        first, last = o.selected
        if (first, last) != (1, o.bars) and o.bars > 1:
            chosen = QColor(ACCENT)
            chosen.setAlpha(45)
            painter.fillRect(QRectF(left + (first - 1) * bar, 0, (last - first + 1) * bar, height), chosen)
        font = painter.font()
        font.setPixelSize(11)
        painter.setFont(font)
        step = next(s for s in (1, 2, 4, 8, 16, 32, 64, 128, 256) if s * bar >= 30 or s == 256)
        for i in range(o.bars + 1):
            x = left + i * bar
            painter.setPen(QPen(faint, 1))
            painter.drawLine(int(x), LABEL_HEIGHT if i % step else 0, int(x), height)
            if i < o.bars and i % step == 0:
                painter.setPen(grey)
                painter.drawText(QRectF(x + 3, 0, step * bar, LABEL_HEIGHT), Qt.AlignLeft | Qt.AlignVCenter, str(i + 1))
        painter.setRenderHint(QPainter.Antialiasing)
        beat = bar / o.bar_beats
        if o.drums:
            tall = room / 3
            painter.setPen(text)
            for row, name in enumerate((tr("Piatti"), tr("Rullante"), tr("Cassa"))):
                painter.drawText(QRectF(8, top + row * tall, DRUM_MARGIN - 10, tall), Qt.AlignLeft | Qt.AlignVCenter, name)
            size = max(3.0, min(9.0, tall * 0.5, beat * 0.25 - 1))
            painter.setPen(Qt.NoPen)
            for start, row, strength in o.hits:
                colour = QColor(ACCENT)
                colour.setAlpha(110 + int(145 * strength))
                painter.setBrush(colour)
                painter.drawRoundedRect(QRectF(left + start * beat + 1, top + (row + 0.5) * tall - tall * 0.3, size, tall * 0.6), 2, 2)
        elif o.notes:
            low, high = min(n[2] for n in o.notes), max(n[2] for n in o.notes)
            steps = max(12, high - low + 1)
            tall = min(room / steps, MOST_NOTE_HEIGHT)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(ACCENT))
            extra = (room / tall - (high - low + 1)) / 2
            for start, length, pitch in o.notes:
                y = top + room - (pitch - low + 1 + extra) * tall
                painter.drawRoundedRect(QRectF(left + start * beat + 0.5, y, max(2.0, length * beat - 1.5), max(2.5, tall - 0.5)), 2, 2)
        if o.playing is not None:
            x = left + o.playing * beat
            painter.setPen(QPen(QColor(WARN), 2))
            painter.drawLine(int(x), 0, int(x), height)


class NoteCanvas(QScrollArea):
    """Le note di un testo in notazione. Un clic sceglie una battuta, trascinando se ne scelgono di piu' (bars_chosen)."""

    bars_chosen = Signal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.notes, self.hits = [], []         # (inizio, durata, altezza) e (inizio, riga, forza), in quarti
        self.bars, self.bar_beats, self.drums = 1, 4.0, False
        self.selected = (1, 1)
        self.playing: Optional[float] = None
        self.message = ""
        self.setFocusPolicy(Qt.NoFocus)        # da tastiera le battute si scelgono con i due numeri accanto
        self.setWidgetResizable(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumHeight(110)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAccessibleName(tr("Le note generate"))
        self._canvas = _Canvas(self)
        self.setWidget(self._canvas)

    def sizeHint(self) -> QSize:
        return QSize(600, 170)

    def margin(self) -> int:
        return DRUM_MARGIN if self.drums else 0

    def bar_width(self, width: int) -> float:
        return max(1.0, (width - self.margin() - 1) / self.bars)

    def show_text(self, text: str, patterns: dict, instrument, bar_beats: float, message: str = ""):
        """Disegna 'text'; 'message' al suo posto se non c'e' niente da disegnare. Un testo sbagliato lo dice."""
        self.notes, self.hits, self.message, self.playing = [], [], message, None
        self.bar_beats, self.drums = bar_beats, instrument.is_percussion
        end = 0.0
        if text.strip() and not message:
            try:
                events = parse_track_text(text, patterns, default_octave=instrument.default_octave)
                end = max((e.start + e.duration for e in events), default=0.0)
                if self.drums:
                    self.hits = [(h.start, drum_row(h.name), getattr(h, "velocity", 100) / 127.0) for h in hits_of_events(events)]
                else:
                    self.notes = [(n.start, n.duration, n.pitch) for n in notes_of_events(events, instrument)]
            except (NotationError, ValueError) as e:
                self.message = tr("Il testo ha un errore: {error}", error=e)
        self.bars = max(1, int(-(-round(end, 6) // bar_beats)))
        self.selected = (1, self.bars)
        self._canvas.setMinimumWidth(int(self.margin() + self.bars * MIN_BAR_WIDTH) if not self.message else 0)
        what = len(self.hits) if self.drums else len(self.notes)
        self.setAccessibleDescription(self.message or (tr("{n} colpi in {bars} battute", n=what, bars=self.bars) if self.drums
                                                       else tr("{n} note in {bars} battute", n=what, bars=self.bars)))
        self._canvas.update()

    def select(self, first: int, last: int):
        self.selected = (min(first, last), max(first, last))
        self._canvas.update()

    def show_position(self, beat: Optional[float]):
        """Il punto che si ascolta, o None; il disegno scorre per tenerlo in vista."""
        self.playing = beat
        if beat is not None:
            x = int(self.margin() + beat * self.bar_width(self._canvas.width()) / self.bar_beats)
            bar = self.horizontalScrollBar()
            if not bar.value() <= x <= bar.value() + self.viewport().width() - 20:
                bar.setValue(max(0, x - 40))
        self._canvas.update()


def chords_of_key(key: str) -> List[str]:
    """Gli accordi di casa della tonalita': le sette triadi, e in minore anche la dominante maggiore."""
    tonic, mode, flats = parse_key(key)
    if mode == "minor":
        degrees = ((0, "m"), (2, "dim"), (3, ""), (5, "m"), (7, "m"), (7, ""), (8, ""), (10, ""))
    else:
        degrees = ((0, ""), (2, "m"), (4, "m"), (5, ""), (7, ""), (9, "m"), (11, "dim"))
    names = {1: "Db", 3: "Eb", 6: "Gb", 8: "Ab", 10: "Bb"} if flats else {}
    out = []
    for step, kind in degrees:
        pc = (tonic + step) % 12
        letter = names.get(pc) or pc_to_letter(pc)
        out.append(letter[0].upper() + letter[1:] + kind)
    return out


class ChordButtons(QScrollArea):
    """Gli accordi di un giro, uno per pulsante: un clic propone quelli della tonalita' o ne fa scrivere un altro."""

    text_edited = Signal(str)

    def __init__(self, parent=None, editable: bool = True):
        super().__init__(parent)
        self._editable = editable              # False: si guardano soltanto
        self.key, self._text, self._patterns, self._octave = "C", "", {}, 4
        self.spans: list = []                  # (inizio, fine nel testo, inizio, fine in quarti) dei soli accordi
        self.buttons: List[QPushButton] = []
        self.setWidgetResizable(True)
        self.setMinimumHeight(110)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAccessibleName(tr("Gli accordi del giro"))
        holder = QWidget()
        self._grid = QGridLayout(holder)
        self._grid.setContentsMargins(6, 6, 6, 6)
        self._grid.setSpacing(6)
        self._grid.setAlignment(Qt.AlignTop)
        self.more = dim(QLabel(""))
        self.more.setWordWrap(True)
        self.setWidget(holder)

    def sizeHint(self) -> QSize:
        return QSize(600, 170)

    def show_text(self, text: str, patterns: dict, instrument, bar_beats: float, message: str = ""):
        self._text, self._patterns, self._octave = text, patterns, instrument.default_octave
        spans = []
        if text.strip() and not message:
            try:
                spans = [(first, last, start, start + length)
                         for first, last, start, length in compute_token_spans(text, patterns, default_octave=self._octave)
                         if _CHORD_TOKEN.match(text[first:last])]
            except (NotationError, ValueError) as e:
                message = tr("Il testo ha un errore: {error}", error=e)
        self.spans = spans
        shown = spans[:MOST_CHORDS]
        while len(self.buttons) > len(shown):
            button = self.buttons.pop()
            self._grid.removeWidget(button)
            button.hide()
            button.deleteLater()
        while len(self.buttons) < len(shown):
            i = len(self.buttons)
            button = QPushButton()
            button.setMinimumHeight(34)
            button.setAutoDefault(False)
            if self._editable:
                button.clicked.connect(lambda _on=False, n=i: self.choose(n))
            else:
                button.setFocusPolicy(Qt.NoFocus)
                button.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.buttons.append(button)
            self._grid.addWidget(button, i // CHORDS_PER_ROW, i % CHORDS_PER_ROW)
        for i, (button, span) in enumerate(zip(self.buttons, shown)):
            name = self.chord(i)
            bar = int(span[2] / bar_beats + 1e-6) + 1
            button.setText(name)
            button.setAccessibleName(tr("Battuta {n}: {chord}", n=bar, chord=name))
            button.setToolTip(button.accessibleName() + ("\n" + tr("Clicca per cambiarlo.") if self._editable else ""))
        rest = len(spans) - len(shown)
        self.more.setText(message or (tr("Altri {n} accordi: si vedono con «Modifica come testo».", n=rest) if rest else ""))
        self.more.setVisible(bool(self.more.text()))
        self._grid.removeWidget(self.more)
        self._grid.addWidget(self.more, MOST_CHORDS // CHORDS_PER_ROW, 0, 1, CHORDS_PER_ROW)
        self.show_position(None)

    def chord(self, i: int) -> str:
        return _CHORD_TOKEN.match(self._text[self.spans[i][0]:self.spans[i][1]]).group(2)

    def replace(self, i: int, name: str) -> bool:
        """Mette 'name' al posto dell'accordo i, con la stessa durata. False (e niente cambia) se non e' un accordo."""
        start, end = self.spans[i][:2]
        length = _CHORD_TOKEN.match(self._text[start:end]).group(1) or ""
        text = self._text[:start] + length + name + self._text[end:]
        if not _CHORD_TOKEN.match(name) or len(name.split()) != 1:
            return False
        try:
            parse_track_text(text, self._patterns, default_octave=self._octave)
        except (NotationError, ValueError):
            return False
        self.text_edited.emit(text)
        return True

    def choose(self, i: int):
        """Il menu del pulsante i."""
        menu, button = QMenu(self), self.buttons[i]
        for name in chords_of_key(self.key):
            menu.addAction(name, lambda n=name: self.replace(i, n))
        menu.addSeparator()
        menu.addAction(tr("Un altro accordo..."), lambda: self.write(i))
        menu.exec(button.mapToGlobal(button.rect().bottomLeft()))
        menu.deleteLater()

    def write(self, i: int):
        name, ok = QInputDialog.getText(self, tr("Un altro accordo"), tr("Accordo (per esempio Am7, F#dim, C/G):"), text=self.chord(i))
        if ok and name.strip() and not self.replace(i, name.strip()):
            QMessageBox.warning(self, tr("Un altro accordo"), tr("«{name}» non è un accordo che SoundText conosce.", name=name.strip()))

    def select(self, _first: int, _last: int):
        pass                                   # le battute da rigenerare si scelgono con i due numeri

    def show_position(self, beat: Optional[float]):
        for button, span in zip(self.buttons, self.spans):
            here = beat is not None and span[2] <= beat < span[3]
            if bool(button.property("playing")) != here:
                button.setProperty("playing", here)
                button.setStyleSheet(f"border: 2px solid {WARN};" if here else "")
                if here:
                    self.ensureWidgetVisible(button)
