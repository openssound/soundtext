"""L'aspetto comune delle finestre di dialogo: margini, spazi e pulsante principale.

Il foglio di stile (gui.theme) colora i controlli, ma non puo' dare i margini ne' sapere quale pulsante conferma. Lo fa il
filtro installato sull'applicazione (install), prima che la finestra si apra:
- margini di 16 e spazi di 10 fra una riga e l'altra, dove la finestra non ha scelto i suoi;
- il pulsante che conferma (OK, Salva, Arrangia...) diventa quello principale, in blu. Una finestra con il solo Chiudi non
  ne ha; chi non usa QDialogButtonBox lo sceglie con primary().
Cosi' una finestra nuova ha gia' l'aspetto delle altre senza scrivere niente.
"""

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (
    QAbstractButton, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QStyle,
)

from core.i18n import tr
from .theme import dim

MARGIN = 16
SPACING = 10
WIDE = 1000           # una finestra gia' cosi' larga non si allarga ancora: deve stare nello schermo


def primary(button, on: bool = True):
    """Segna (o no) 'button' come principale: il blu lo da' il foglio di stile, regola [primary="true"]."""
    if bool(button.property("primary")) != on:
        button.setProperty("primary", on)
        button.style().unpolish(button)          # una proprieta' cambiata dopo il primo disegno non si vede da sola
        button.style().polish(button)
        button.updateGeometry()
    return button


def explain(text: str, more: str = "") -> QLabel:
    """La frase in cima a una finestra (o sotto un controllo): breve, in grigio; il resto, se serve, nel suggerimento."""
    label = dim(QLabel(text))
    label.setWordWrap(True)
    label.setToolTip(more)
    return label


def value_of(field):
    """Il valore di un controllo, per sapere se e' cambiato."""
    return (field.isChecked() if isinstance(field, QAbstractButton) else field.currentIndex() if isinstance(field, QComboBox)
            else field.text() if isinstance(field, QLineEdit) else field.value())


class Disclosure(QPushButton):
    """«Altre regolazioni»: apre e chiude 'panel', con le scelte che servono di rado. Anche da chiuso dice quante ne sono
    cambiate: 'fields' sono i suoi controlli, 'ignore'(controllo) ritorna True per quelli da non contare adesso."""

    def __init__(self, panel, fields, name: str = "", opened: bool = False, ignore=None):
        super().__init__()
        self.panel, self.fields, self._name, self._ignore = panel, fields, name or tr("Altre regolazioni"), ignore
        self._usual = []
        self.setCheckable(True)
        self.setAutoDefault(False)
        self.setProperty("disclosure", True)
        self.setChecked(opened)
        self.toggled.connect(self._show_panel)
        for field in fields:
            (field.toggled if isinstance(field, QAbstractButton) else field.currentIndexChanged if isinstance(field, QComboBox)
             else field.textChanged if isinstance(field, QLineEdit) else field.valueChanged).connect(self.refresh)
        self.settle()

    def settle(self, *only):
        """I valori di adesso sono quelli di partenza: di tutti i controlli, o solo di 'only'."""
        self._usual = [value_of(field) if not only or field in only else usual
                       for field, usual in zip(self.fields, self._usual or self.fields)]
        self._show_panel()

    def changed(self) -> int:
        return sum(value_of(field) != usual for field, usual in zip(self.fields, self._usual)
                   if not (self._ignore and self._ignore(field)))

    def _show_panel(self, *_args):
        self.panel.setVisible(self.isChecked())
        self.refresh()

    def refresh(self, *_args):
        n = self.changed()
        count = "" if not n else " · " + (tr("1 cambiata") if n == 1 else tr("{n} cambiate", n=n))
        self.setText(self._name + count + (" ▾" if self.isChecked() else " ▸"))


def _roomy(dialog):
    layout, style = dialog.layout(), dialog.style()
    default = [style.pixelMetric(metric, None, dialog) for metric in (
        QStyle.PM_LayoutLeftMargin, QStyle.PM_LayoutTopMargin, QStyle.PM_LayoutRightMargin, QStyle.PM_LayoutBottomMargin)]
    margins = layout.contentsMargins()
    if [margins.left(), margins.top(), margins.right(), margins.bottom()] == default:
        side = MARGIN if layout.minimumSize().width() < WIDE else default[0]
        layout.setContentsMargins(side, MARGIN, side, MARGIN)
    inherited = layout.spacing()
    chosen = inherited not in (-1, style.pixelMetric(QStyle.PM_LayoutVerticalSpacing, None, dialog))
    rows = [layout.itemAt(i).layout() for i in range(layout.count())]
    rows = [(row, row.spacing()) for row in rows if isinstance(row, QHBoxLayout)]
    if chosen:                                   # la finestra ha scelto i suoi spazi
        rows = []
    elif isinstance(layout, QFormLayout):
        layout.setVerticalSpacing(SPACING)
    elif not isinstance(layout, QHBoxLayout):
        layout.setSpacing(SPACING)
    for row, spacing in rows:                    # solo in verticale: le righe fitte dei generatori non si allargano
        row.setSpacing(spacing)
    if dialog.testAttribute(Qt.WA_Resized):      # misura scelta dalla finestra: non deve schiacciare i controlli
        width = max(dialog.width(), layout.totalMinimumSize().width())
        height = max(layout.totalMinimumSize().height(), layout.minimumHeightForWidth(width))
        if height > dialog.height():
            dialog.resize(width, height)


def apply(dialog):
    """Margini, spazi e pulsante principale di una finestra. Le finestre di Qt tengono la loro disposizione."""
    if isinstance(dialog, (QFileDialog, QColorDialog)):
        return
    if isinstance(dialog, QMessageBox):
        default = dialog.defaultButton()         # solo se scelto: e' quello che preme Invio
        if default is not None:
            primary(default)
        return
    if dialog.layout() is not None:
        _roomy(dialog)
    for box in dialog.findChildren(QDialogButtonBox):
        for button in box.buttons():
            if box.buttonRole(button) == QDialogButtonBox.AcceptRole:
                primary(button)
                break


class _Styler(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Polish and isinstance(obj, QDialog):      # una volta, prima di calcolare la misura
            apply(obj)
        return False


_styler = None


def install(app):
    """Da chiamare una volta all'avvio (main.py), prima di costruire le finestre."""
    global _styler
    if _styler is None:
        _styler = _Styler(app)
        app.installEventFilter(_styler)
    return _styler
