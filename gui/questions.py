"""Le domande e gli avvisi del programma.

confirm(): una domanda con i pulsanti che dicono che cosa succede («Elimina la traccia», non «Si'»).
tell(): una cosa andata bene, scritta nella barra di stato della finestra principale senza fermare il lavoro. Gli errori e
cio' che va letto restano finestre (QMessageBox).
"""

from PySide6.QtWidgets import QMessageBox

from core.i18n import tr


def confirm(parent, title: str, text: str, action: str, cancel: str = "", safe: bool = False) -> bool:
    """True se si preme 'action'. Esc e la X valgono come 'cancel' (Annulla); con 'safe' anche Invio: per cio' che non si
    recupera con Annulla."""
    box = QMessageBox(QMessageBox.Question, title, text, QMessageBox.NoButton, parent)
    yes = box.addButton(action, QMessageBox.AcceptRole)
    no = box.addButton(cancel or tr("Annulla"), QMessageBox.RejectRole)
    box.setEscapeButton(no)
    box.setDefaultButton(no if safe else yes)
    box.exec()
    accepted = box.clickedButton() is yes
    box.deleteLater()
    return accepted


def tell(widget, message: str, milliseconds: int = 6000):
    """'message' nella barra di stato della finestra che contiene 'widget', o di quella da cui il dialogo e' stato aperto."""
    while widget is not None:
        if hasattr(widget, "statusBar"):
            widget.statusBar().showMessage(message, milliseconds)
            return
        widget = widget.parentWidget()
