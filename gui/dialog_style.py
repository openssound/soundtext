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
    QColorDialog, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
    QMessageBox, QStyle,
)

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
