"""Ascoltare e guardare, uguale in tutte le finestre: ListenButton e' il pulsante unico che avvia e diventa «Ferma»,
DrawnText mostra un testo in notazione come note disegnate, con «Modifica come testo» per tornare a scriverlo."""

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QPushButton

from core import settings
from core.i18n import tr
from .note_drawing import NoteCanvas
from .weak_callback import WeakCallback

POLL_MS = 150


class ListenButton(QPushButton):
    """start() avvia l'ascolto, stop() lo ferma, playing() dice se suona ancora (anche mentre si prepara): quando l'ascolto
    finisce da solo il pulsante torna com'era. I tre sono metodi della finestra, tenuti con un riferimento debole."""

    _start = WeakCallback()
    _stop = WeakCallback()
    _playing = WeakCallback()

    def __init__(self, start, stop, playing, text: str = "", tip: str = ""):
        super().__init__(text or tr("▶ Ascolta"))
        self._start, self._stop, self._playing = start, stop, playing
        self._idle = self.text()
        self.setAutoDefault(False)
        self.setToolTip(tip)
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_MS)
        self._timer.timeout.connect(self.refresh)
        self.clicked.connect(self.toggle)

    def sizeHint(self):
        """Largo quanto il piu' lungo dei due testi: la riga non si sposta quando cambia."""
        hint, text = super().sizeHint(), self.text()
        metrics = self.fontMetrics()
        widest = max(metrics.horizontalAdvance(t) for t in (self._idle, tr("■ Ferma")))
        hint.setWidth(hint.width() + widest - metrics.horizontalAdvance(text))
        return hint

    def is_listening(self) -> bool:
        return self._timer.isActive()

    def toggle(self, *_args):
        if self.is_listening():
            self._stop()
        else:
            self._start()
        self.refresh()

    def refresh(self):
        """Rilegge se si sta ascoltando."""
        playing = self._playing
        on = bool(playing and playing())
        if on == self._timer.isActive():
            return
        self._timer.start() if on else self._timer.stop()
        self.setText(tr("■ Ferma") if on else self._idle)


class DrawnText(QObject):
    """'canvas' (le note disegnate) e 'editor' (lo stesso testo) uno al posto dell'altro; 'button' li scambia.
    La finestra mette i tre dove vuole. info() ritorna (pattern, strumento, quarti per battuta).
    Si apre come l'ultima volta, qui o nei generatori: con il disegno o con il testo."""

    _info = WeakCallback()

    def __init__(self, editor, info, message: str = ""):
        super().__init__(editor)
        self.editor, self._info = editor, info
        self.message = message or tr("Niente da mostrare: l'anteprima è vuota.")
        self.canvas = NoteCanvas()
        self.button = QPushButton()
        self.button.setCheckable(True)
        self.button.setAutoDefault(False)
        self.button.setProperty("disclosure", True)
        self.button.setToolTip(tr("Mostra il risultato in notazione, da correggere a mano, al posto del disegno."))
        self.button.setChecked(settings.get_generator_view()["text"])
        self.button.toggled.connect(self._chosen)
        self._timer = QTimer(self)              # il testo scritto a mano si ridisegna quando ci si ferma
        self._timer.setSingleShot(True)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self.redraw)
        editor.textChanged.connect(self._timer.start)
        self.show_view()

    def _chosen(self, as_text: bool):
        settings.set_generator_view(settings.get_generator_view()["more"], as_text)
        self.show_view()

    def write(self):
        """Mostra il testo, da scrivere, senza cambiare la scelta ricordata."""
        self.button.blockSignals(True)
        self.button.setChecked(True)
        self.button.blockSignals(False)
        self.show_view()

    def show_view(self):
        as_text = self.button.isChecked()
        self.editor.setVisible(as_text)
        self.canvas.setVisible(not as_text)
        self.button.setText(tr("Mostra le note") if as_text else tr("Modifica come testo"))

    def redraw(self):
        self._timer.stop()
        info = self._info
        if info is None:                        # finestra gia' chiusa
            return
        patterns, instrument, bar_beats = info()
        text = self.editor.toPlainText()
        self.canvas.show_text(text, patterns, instrument, bar_beats, "" if text.strip() else self.message)

    def follow(self, highlighter):
        """Mostra nel disegno il punto che 'highlighter' (PlayHighlighter) sta suonando."""
        highlighter.moved.connect(self.canvas.show_position)
        highlighter.active_changed.connect(lambda on: None if on else self.canvas.show_position(None))
