"""Le colonne di un elenco: larghe quanto il contenuto, con 'wide' che prende lo spazio che resta."""

from PySide6.QtWidgets import QHeaderView, QTreeWidget


def fit_columns(tree: QTreeWidget, wide: int):
    """I nomi non si tagliano: le altre colonne si stringono a quello che contengono."""
    header = tree.header()
    header.setStretchLastSection(False)
    for column in range(tree.columnCount()):
        header.setSectionResizeMode(column, QHeaderView.Stretch if column == wide else QHeaderView.ResizeToContents)
