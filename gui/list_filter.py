"""La casella di ricerca sopra un elenco: nasconde le voci che non contengono quello che si scrive."""

from PySide6.QtWidgets import QLineEdit, QListWidget

from core.i18n import tr


class ListFilter(QLineEdit):
    """La voce scelta resta scelta se si vede ancora, altrimenti passa alla prima trovata."""

    def __init__(self, listed: QListWidget, name: str = ""):
        super().__init__()
        self._list = listed
        self.setPlaceholderText(name or tr("Cerca"))
        self.setAccessibleName(name or tr("Cerca"))
        self.textChanged.connect(self.apply)

    def apply(self, *_args):
        wanted = self.text().casefold().split()
        first = None
        for i in range(self._list.count()):
            item = self._list.item(i)
            shown = all(word in item.text().casefold() for word in wanted)
            item.setHidden(not shown)
            if shown and first is None:
                first = item
        current = self._list.currentItem()
        if first is not None and (current is None or current.isHidden()):
            self._list.setCurrentItem(first)
