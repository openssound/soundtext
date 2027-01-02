import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QGroupBox, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QListWidget,
    QComboBox, QInputDialog, QMenu, QMessageBox,
)

from core.model import Project
from core.notation import validate_track_text, tokenize, Pattern, comment_spans
from core.completion import completions_for_word
from core.instruments import get_instrument, list_instrument_names
from core.playback import PlaybackEngine
from core.rhythm_generate import project_bar_beats
from core import midi_library

from . import questions
from .dialog_style import explain, primary
from .list_filter import ListFilter
from .listening import DrawnText, ListenButton
from .play_highlight import PlayHighlighter
from .voicing_picker import NotationEditor, handle_chord_double_click
from .selection_actions import handle_selection_context_menu
from .audio_import_dialog import AudioImportDialog
from .keyboard_play_dialog import KeyboardPlayDialog
from .highlighter import NotationHighlighter
from core.i18n import tr


_RE_REF_IN_TEXT = re.compile(r"\d*%(\w+)(?:[+-]\d+)?")


def pattern_ref_at(text: str, offset: int, patterns) -> str:
    """Il nome del pattern richiamato (%Nome, anche 2%Nome o %Nome+3) dal
    token alla posizione 'offset' di 'text', o "" se li' non c'e' un
    richiamo a un pattern esistente (o se e' dentro un commento)."""
    for m in _RE_REF_IN_TEXT.finditer(text):
        if m.start() <= offset < m.end() and m.group(1) in patterns:
            if any(a <= m.start() < b for a, b in comment_spans(text)):
                return ""
            return m.group(1)
    return ""


class PatternEditorDialog(QDialog):
    """Gestione della libreria di pattern universali (sezione 6 delle specifiche).
    pattern_name: il pattern da mostrare all'apertura (es. doppio click su un
    %Nome); instrument_name: lo strumento iniziale di "Ascolta con:" (quello
    della traccia da cui lo si apre)."""

    def __init__(self, project: Project, parent=None, pattern_name: str = "", instrument_name: str = ""):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr("Libreria Pattern (%Nome)"))
        self.resize(860, 560)
        self._current_name = None
        self._loaded_text = ""
        self._playback = PlaybackEngine()

        layout = QVBoxLayout(self)
        layout.addWidget(explain(tr("Frammenti da richiamare con %Nome in qualunque traccia, quante volte vuoi.")))
        columns = QHBoxLayout()
        layout.addLayout(columns, 1)
        list_box = QGroupBox(tr("I pattern"))
        left = QVBoxLayout(list_box)
        self.list_widget = QListWidget()
        self.list_widget.setAccessibleName(tr("I pattern"))
        self.list_widget.addItems(sorted(self.project.patterns.keys()))
        self.list_widget.currentTextChanged.connect(self._load_pattern)
        self.filter_edit = ListFilter(self.list_widget, tr("Cerca un pattern"))
        left.addWidget(self.filter_edit)
        left.addWidget(self.list_widget, 1)
        self.list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._on_list_menu)
        add_btn = QPushButton(tr("Nuovo pattern..."))
        add_btn.setToolTip(tr("Crea un nuovo pattern vuoto da riempire."))
        add_btn.clicked.connect(self._new_pattern)
        left.addWidget(add_btn)
        btn_row = QHBoxLayout()
        left.addLayout(btn_row)
        self.rename_btn = QPushButton(tr("Rinomina"))
        self.rename_btn.setToolTip(
            tr("Rinomina il pattern selezionato, aggiornando automaticamente tutti i "
            "riferimenti %nome nelle tracce e negli altri pattern.")
        )
        self.rename_btn.clicked.connect(self._rename_pattern)
        self.delete_btn = QPushButton(tr("Elimina"))
        self.delete_btn.setToolTip(tr("Elimina il pattern selezionato (le tracce che lo richiamano smetteranno di funzionare)."))
        self.delete_btn.clicked.connect(self._delete_pattern)
        btn_row.addWidget(self.rename_btn)
        btn_row.addWidget(self.delete_btn)

        self.pattern_box = QGroupBox(" ")
        right = QVBoxLayout(self.pattern_box)
        self.body_edit = NotationEditor()
        self.body_edit.setFont(QFont("Monospace"))
        self.body_edit.setToolTip(
            tr("Sequenza di token della notazione (note, accordi, percussioni, comandi di stato...). "
            "Doppio click su un accordo per scegliere un voicing alternativo.")
        )
        self.body_edit.on_double_click_token = self._on_body_double_click
        self.body_edit.on_selection_context_menu = self._on_body_selection_context_menu
        self.body_edit.on_completion_request = self._body_completions
        self.body_edit.setToolTip(
            self.body_edit.toolTip() +
            tr("\nSeleziona una sequenza e tasto destro per Play / Raggruppa / Trasforma in pattern.")
        )
        self.body_edit.textChanged.connect(self._update_buttons)
        self._highlighter = NotationHighlighter(self.body_edit.document())
        self.instrument_combo = QComboBox()
        self.instrument_combo.addItems(list_instrument_names())
        self.instrument_combo.setToolTip(tr("Strumento usato solo per l'anteprima audio (il pattern resta universale)."))
        self.drawn = DrawnText(self.body_edit, self._drawing_info, message=tr("Il pattern è vuoto: scrivilo come testo, o riempilo."))
        self.instrument_combo.currentTextChanged.connect(self.drawn.redraw)
        right.addWidget(self.drawn.canvas, 1)
        right.addWidget(self.body_edit, 1)
        # Evidenziazione, nel corpo del pattern, di cio' che sta suonando
        # (l'anteprima suona %nome, che si espande nello stesso testo).
        self._play_highlight = PlayHighlighter(self.body_edit, self, "_playback")
        self.drawn.follow(self._play_highlight)

        play_row = QHBoxLayout()
        right.addLayout(play_row)
        self.play_btn = ListenButton(self._play_current, self._stop_playback, self._is_playing,
                                     tip=tr("Riproduce il pattern selezionato con lo strumento scelto qui a fianco."))
        play_row.addWidget(self.play_btn)
        with_label = QLabel(tr("Ascolta con:"))
        with_label.setBuddy(self.instrument_combo)
        play_row.addWidget(with_label)
        play_row.addWidget(self.instrument_combo)
        play_row.addStretch(1)
        play_row.addWidget(self.drawn.button)
        columns.addWidget(list_box, 2)
        columns.addWidget(self.pattern_box, 5)

        bottom = QHBoxLayout()
        layout.addLayout(bottom)
        self.fill_btn = QPushButton(tr("Riempi il pattern"))
        self.fill_btn.setToolTip(tr("Suonando o registrando: le note nuove prendono il posto di quelle del pattern."))
        fill_menu = QMenu(self.fill_btn)
        fill_menu.addAction(tr("Suona con la tastiera..."), self._play_keyboard)
        fill_menu.addAction(tr("Importa audio..."), self._import_audio)
        self.fill_btn.setMenu(fill_menu)
        bottom.addWidget(self.fill_btn)
        bottom.addStretch(1)
        self.save_btn = primary(QPushButton(tr("Salva il pattern")))
        self.save_btn.setToolTip(tr("Salva le modifiche al pattern selezionato."))
        self.save_btn.clicked.connect(self._save_current)
        bottom.addWidget(self.save_btn)
        close_btn = QPushButton(tr("Chiudi"))
        close_btn.clicked.connect(self.reject)
        bottom.addWidget(close_btn)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)       # Invio nella ricerca non deve premere niente

        if instrument_name and self.instrument_combo.findText(instrument_name) >= 0:
            self.instrument_combo.setCurrentText(instrument_name)
        found = self.list_widget.findItems(pattern_name, Qt.MatchExactly) if pattern_name else []
        if found:
            self.list_widget.setCurrentItem(found[0])
        elif self.list_widget.count():
            self.list_widget.setCurrentRow(0)
        else:
            self._load_pattern("")

    def _drawing_info(self):
        return self.project.patterns, get_instrument(self.instrument_combo.currentText()), project_bar_beats(self.project)

    def _is_playing(self) -> bool:
        return self._play_highlight.is_active()

    def _update_buttons(self):
        """«Salva» si accende quando il testo e' cambiato; senza un pattern non c'e' niente da fare."""
        chosen = self._current_name is not None
        for button in (self.rename_btn, self.delete_btn, self.fill_btn, self.play_btn):
            button.setEnabled(chosen)
        self.body_edit.setReadOnly(not chosen)
        self.save_btn.setEnabled(chosen and self.body_edit.toPlainText() != self._loaded_text)

    def _load_pattern(self, name):
        self._play_highlight.stop()
        self._current_name = name if name and name in self.project.patterns else None
        self.pattern_box.setTitle("%" + self._current_name if self._current_name else " ")
        self._loaded_text = " ".join(self.project.patterns[name].tokens) if self._current_name else ""
        self.drawn.message = (tr("Il pattern è vuoto: scrivilo come testo, o riempilo.") if self._current_name
                              else tr("Nessun pattern: creane uno con «Nuovo pattern...»."))
        self.body_edit.setPlainText(self._loaded_text)
        if self._current_name and not self._loaded_text:
            self.drawn.write()                 # un pattern nuovo si comincia scrivendo
        self.drawn.redraw()
        self._update_buttons()

    def _new_pattern(self):
        name, ok = QInputDialog.getText(self, tr("Nuovo pattern"), tr("Nome pattern (senza %):"))
        if ok and name.strip():
            name = name.strip()
            self.project.patterns[name] = Pattern(name=name, tokens=[])
            self.list_widget.addItem(name)
            self.list_widget.setCurrentRow(self.list_widget.count() - 1)

    def _rename_pattern(self):
        if not self._current_name:
            QMessageBox.information(self, tr("Nessun pattern selezionato"), tr("Seleziona un pattern da rinominare."))
            return
        new_name, ok = QInputDialog.getText(self, tr("Rinomina pattern"), tr("Nuovo nome (senza %):"),
                                             text=self._current_name)
        new_name = new_name.strip()
        if not ok or not new_name or new_name == self._current_name:
            return
        old_name = self._current_name
        try:
            self.project.rename_pattern(old_name, new_name)
        except (KeyError, ValueError) as e:
            QMessageBox.critical(self, tr("Impossibile rinominare"), str(e))
            return
        self.list_widget.clear()
        self.list_widget.addItems(sorted(self.project.patterns.keys()))
        items = self.list_widget.findItems(new_name, Qt.MatchExactly)
        if items:
            self.list_widget.setCurrentItem(items[0])
        questions.tell(
            self,
            tr("'%{old_name}' rinominato in '%{new_name}'. Riferimenti nelle tracce e negli altri pattern aggiornati automaticamente.", old_name=old_name, new_name=new_name)
        )

    def _delete_pattern(self):
        if self._current_name and self._current_name in self.project.patterns:
            places = self.project.pattern_usages(self._current_name)
            if places:
                shown = "\n".join("  - " + p for p in places[:12])
                if len(places) > 12:
                    shown += "\n  ..."
                if not questions.confirm(
                    self, tr("Pattern in uso"),
                    tr("'%{name}' è usato in:\n{places}\n\nSe lo elimini, quei richiami daranno errore. Eliminarlo lo stesso?",
                       name=self._current_name, places=shown),
                    tr("Elimina il pattern"), safe=True):
                    return
            del self.project.patterns[self._current_name]
            row = self.list_widget.currentRow()
            self.list_widget.takeItem(row)

    def _save_current(self):
        if not self._current_name:
            QMessageBox.warning(self, tr("Nessun pattern selezionato"), tr("Seleziona o crea un pattern prima di salvare."))
            return
        self.project.patterns[self._current_name] = Pattern(
            name=self._current_name, tokens=tokenize(self.body_edit.toPlainText())
        )
        self._loaded_text = self.body_edit.toPlainText()
        self._update_buttons()

    def _import_audio(self):
        if not self._current_name:
            QMessageBox.information(self, tr("Nessun pattern"), tr("Seleziona o crea un pattern prima di importare audio."))
            return
        instrument_name = self.instrument_combo.currentText()
        dlg = AudioImportDialog(self, project=self.project, instrument_name=instrument_name,
                                 context_label=tr("pattern '%{_current_name}'", _current_name=self._current_name))
        if dlg.exec() != QDialog.Accepted:
            return
        self.body_edit.setPlainText(dlg.result_text())

    def _play_keyboard(self):
        if not self._current_name:
            QMessageBox.information(self, tr("Nessun pattern"), tr("Seleziona o crea un pattern prima di suonare."))
            return
        instrument_name = self.instrument_combo.currentText()
        dlg = KeyboardPlayDialog(self, project=self.project, instrument_name=instrument_name,
                                  context_label=tr("pattern '%{_current_name}'", _current_name=self._current_name))
        if dlg.exec() != QDialog.Accepted:
            return
        self.body_edit.setPlainText(dlg.result_text())

    def _play_current(self):
        if not self._current_name:
            QMessageBox.information(self, tr("Nessun pattern"), tr("Seleziona un pattern da ascoltare."))
            return
        # Salva prima le eventuali modifiche non ancora confermate, cosi' l'anteprima
        # riflette esattamente cio' che si vede nell'editor.
        self.project.patterns[self._current_name] = Pattern(
            name=self._current_name, tokens=tokenize(self.body_edit.toPlainText())
        )
        preview = Project(name="preview", tempo_bpm=self.project.tempo_bpm, key=self.project.key,
                          key_changes=list(self.project.key_changes))
        preview.patterns = self.project.patterns
        preview.add_track("Anteprima", self.instrument_combo.currentText(), f"%{self._current_name}")

        ok, msg = validate_track_text(preview.tracks[0].text, preview.patterns,
                                       default_octave=preview.tracks[0].instrument.default_octave)
        if not ok:
            QMessageBox.critical(self, tr("Errore di sintassi"), tr("Impossibile riprodurre:\n{msg}", msg=msg))
            return
        self._play_highlight.play(preview, preview.patterns, preview.tracks[0].instrument.default_octave)

    def _stop_playback(self):
        self._play_highlight.stop()

    def _on_body_double_click(self, char_offset: int, global_pos) -> bool:
        instrument_name = self.instrument_combo.currentText()
        instrument = get_instrument(instrument_name)
        return handle_chord_double_click(
            self.body_edit, self.body_edit.toPlainText(), char_offset, global_pos,
            self.project.patterns, instrument, instrument_name,
            self.project.tempo_bpm, self._playback,
        )

    def _on_body_selection_context_menu(self, sel_start: int, sel_end: int, global_pos) -> bool:
        instrument_name = self.instrument_combo.currentText()
        instrument = get_instrument(instrument_name)
        return handle_selection_context_menu(
            self.body_edit, self.body_edit.toPlainText(), sel_start, sel_end,
            self.project.patterns, instrument, instrument_name,
            self.project.tempo_bpm, self._playback, global_pos, before_play=self._play_highlight.stop,
        )

    def _on_list_menu(self, pos):
        """Tasto destro sul nome di un pattern: Crea una trasformazione..."""
        item = self.list_widget.itemAt(pos)
        if item is None:
            return
        menu = QMenu(self)
        action = menu.addAction(tr("Crea una trasformazione..."))
        if menu.exec(self.list_widget.mapToGlobal(pos)) is action:
            self.create_transformation(item.text())

    def create_transformation(self, name: str):
        from .transform_dialog import TransformDialog
        dialog = TransformDialog(self, self.project, self._playback, self.instrument_combo.currentText(), pattern=name)
        if dialog.exec() == TransformDialog.Accepted and dialog.created_pattern:
            self.list_widget.addItem(dialog.created_pattern)

    def _body_completions(self, word: str):
        instrument = get_instrument(self.instrument_combo.currentText())
        return completions_for_word(
            word, patterns=self.project.patterns, instrument=instrument,
            midi_ref_names=midi_library.list_midi_library, text_before=self.body_edit.text_before_word(),
        )

    def closeEvent(self, event):
        self._play_highlight.stop()
        super().closeEvent(event)

    def done(self, result):
        # Esc chiude il dialogo passando da qui, senza closeEvent: l'anteprima
        # non deve continuare a suonare a dialogo chiuso.
        self._play_highlight.stop()
        super().done(result)
