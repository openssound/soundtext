"""I tre inviti al centro della finestra quando il brano e' vuoto: un brano in 60 secondi, una traccia, un file."""

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMenu, QPushButton, QVBoxLayout

from core.i18n import tr
from .dialog_style import explain, primary


class Welcome(QFrame):
    """Sta sopra 'area' (le viste Testo e Struttura), al centro; 'host' e' la finestra principale."""

    def __init__(self, area, host):
        super().__init__(area)
        self.setObjectName("panelBox")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        title = QLabel(tr("Il brano è vuoto: da dove cominci?"))
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        row = QHBoxLayout()
        layout.addLayout(row)
        row.setSpacing(16)
        self.quick_btn = primary(QPushButton(tr("Un brano in 60 secondi")))
        self.quick_btn.clicked.connect(host.new_quick_song)
        self.track_btn = QPushButton(tr("Aggiungi una traccia"))
        menu = QMenu(self.track_btn)
        menu.aboutToShow.connect(lambda: host.populate_add_track_menu(menu))
        self.track_btn.setMenu(menu)
        self.open_btn = QPushButton(tr("Apri un brano"))
        self.open_btn.clicked.connect(host.open_project)
        for button, text in ((self.quick_btn, tr("Scegli il genere: SoundText compone tutte le parti.")),
                             (self.track_btn, tr("Uno strumento, una registrazione o una parte generata.")),
                             (self.open_btn, tr("Un file .st salvato, o uno degli esempi."))):
            column = QVBoxLayout()
            row.addLayout(column, 1)
            column.setSpacing(6)
            button.setMinimumHeight(38)
            button.setAutoDefault(False)
            column.addWidget(button)
            hint = explain(text)
            hint.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
            column.addWidget(hint, 1)
        area.installEventFilter(self)
        area.currentChanged.connect(self.raise_)       # cambiando vista la pagina nuova va sopra
        self.hide()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Resize:
            self._centre()
        return False

    def _centre(self):
        area = self.parentWidget()
        width = min(720, max(self.minimumSizeHint().width(), area.width() - 40))
        height = max(self.sizeHint().height(), self.heightForWidth(width))
        self.setGeometry((area.width() - width) // 2, max(20, (area.height() - height) // 2), width, height)

    def refresh(self, empty: bool):
        self.setVisible(empty)
        if empty:
            self._centre()
            self.raise_()
