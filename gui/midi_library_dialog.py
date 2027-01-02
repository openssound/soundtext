import os
import shutil

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QGroupBox, QVBoxLayout, QHBoxLayout, QListWidget, QLabel, QPushButton,
    QComboBox, QMessageBox, QFileDialog, QInputDialog
)

from core import midi_convert, midi_library
from core.instruments import get_instrument, list_instrument_names
from core.playback import PlaybackEngine
from core.i18n import tr
from . import questions
from .dialog_style import explain, primary
from .file_dialogs import file_dialog_options
from .list_filter import ListFilter
from .listening import DrawnText, ListenButton


class MidiLibraryDialog(QDialog):
    """Vedi/modifica i file MIDI della libreria (cartella 'midi/', anche in
    sottocartelle), richiamabili nelle tracce con il prefisso &Nome,
    analogamente ai pattern %Nome."""

    def __init__(self, parent=None, midi_dir=None, project=None):
        """project: il brano aperto, per aggiornarne i richiami &"Nome" quando
        si rinomina un file (project_changed dice poi se e' successo)."""
        super().__init__(parent)
        self.project = project
        self.project_changed = False
        self.midi_dir = midi_library.ensure_midi_dir(midi_dir)
        self.setWindowTitle(tr('Libreria MIDI (&"Nome") — {midi_dir}', midi_dir=self.midi_dir))
        self.resize(860, 560)
        self._current_name = None
        self._loaded_text = ""                 # com'era il testo appena letto dal file
        self._playback = PlaybackEngine()

        layout = QVBoxLayout(self)
        layout.addWidget(explain(tr("I file .mid da richiamare in una traccia con &\"Nome\"."),
            tr("&\"Nome\" cerca in tutte le sottocartelle; &\"Sottocartella/Nome\" indica il percorso esatto, per evitare "
               "ambiguità.\nSi combina con ripetizione e trasposizione: 2&\"Nome\"+5.")))
        columns = QHBoxLayout()
        layout.addLayout(columns, 1)
        files_box = QGroupBox(tr("I file"))
        left = QVBoxLayout(files_box)
        self.list_widget = QListWidget()
        self.list_widget.setAccessibleName(tr("I file"))
        self.list_widget.currentTextChanged.connect(self._load_selected)
        self.filter_edit = ListFilter(self.list_widget, tr("Cerca un file"))
        left.addWidget(self.filter_edit)
        left.addWidget(self.list_widget, 1)
        import_btn = QPushButton(tr("Importa file..."))
        import_btn.setToolTip(tr("Copia un file .mid esistente nella libreria, opzionalmente in una sottocartella."))
        import_btn.clicked.connect(self._import_file)
        left.addWidget(import_btn)
        btn_row = QHBoxLayout()
        left.addLayout(btn_row)
        self.rename_btn = QPushButton(tr("Rinomina/sposta"))
        self.rename_btn.setToolTip(tr("Rinomina il file selezionato o spostalo in un'altra sottocartella."))
        self.rename_btn.clicked.connect(self._rename_selected)
        self.delete_btn = QPushButton(tr("Elimina"))
        self.delete_btn.setToolTip(tr("Elimina definitivamente il file dalla libreria."))
        self.delete_btn.clicked.connect(self._delete_selected)
        btn_row.addWidget(self.rename_btn)
        btn_row.addWidget(self.delete_btn)

        self.file_box = QGroupBox(" ")
        right = QVBoxLayout(self.file_box)
        from .voicing_picker import NotationEditor
        self.preview_edit = NotationEditor()
        self.preview_edit.setFont(QFont("Monospace", 10))
        from .highlighter import NotationHighlighter
        self._highlighter = NotationHighlighter(self.preview_edit.document())
        self.preview_edit.on_selection_context_menu = self._on_preview_selection_context_menu
        self.preview_edit.textChanged.connect(self._update_buttons)
        self.instrument_combo = QComboBox()
        self.instrument_combo.addItems(list_instrument_names())
        self.instrument_combo.setToolTip(tr("Lo strumento con cui si riscrive il file .mid se ne salvi le modifiche."))
        self.drawn = DrawnText(self.preview_edit, self._drawing_info, message=tr("Scegli un file dall'elenco."))
        self.instrument_combo.currentTextChanged.connect(self.drawn.redraw)
        right.addWidget(self.drawn.canvas, 1)
        right.addWidget(self.preview_edit, 1)
        play_row = QHBoxLayout()
        right.addLayout(play_row)
        self.play_btn = ListenButton(self._play_current, self._stop_playback, self._is_playing, tip=tr(
            "Riproduce il file .mid selezionato così com'è (tutti i canali, non solo l'anteprima)."))
        play_row.addWidget(self.play_btn)
        play_row.addStretch(1)
        instrument_label = QLabel(tr("Strumento:"))
        instrument_label.setBuddy(self.instrument_combo)
        play_row.addWidget(instrument_label)
        play_row.addWidget(self.instrument_combo)
        play_row.addWidget(self.drawn.button)
        columns.addWidget(files_box, 2)
        columns.addWidget(self.file_box, 5)

        bottom = QHBoxLayout()
        layout.addLayout(bottom)
        self.style_btn = QPushButton(tr("Salva come stile del generatore..."))
        self.style_btn.setToolTip(
            tr("Ricava da un canale del file (batteria, basso, accompagnamento, riff) un nuovo stile "
            "per i generatori; gli accordi si possono leggere da un altro canale dello stesso file."))
        self.style_btn.clicked.connect(self._save_as_style)
        bottom.addWidget(self.style_btn)
        bottom.addStretch(1)
        self.save_btn = primary(QPushButton(tr("Salva nel file MIDI")))
        self.save_btn.setToolTip(tr("Riscrive il file .mid a partire dal testo modificato qui sopra, con lo strumento scelto."))
        self.save_btn.clicked.connect(self._save_current)
        bottom.addWidget(self.save_btn)
        close_btn = QPushButton(tr("Chiudi"))
        close_btn.clicked.connect(self.reject)
        bottom.addWidget(close_btn)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)       # Invio nella ricerca non deve premere niente

        self._refresh_list()
        self._update_buttons()

    def _drawing_info(self):
        return {}, get_instrument(self.instrument_combo.currentText()), 4.0

    def _is_playing(self) -> bool:
        return self._playback.is_playing()

    def _update_buttons(self):
        """«Salva» si accende quando il testo e' cambiato; senza un file non c'e' niente da fare."""
        chosen = self._current_name is not None
        for button in (self.rename_btn, self.delete_btn, self.style_btn, self.play_btn):
            button.setEnabled(chosen)
        self.save_btn.setEnabled(chosen and self.preview_edit.toPlainText() != self._loaded_text)

    def _abspath(self, rel_name: str) -> str:
        """Percorso assoluto di un nome relativo tipo 'Guitar/Intro' -> midi_dir/Guitar/Intro.mid"""
        return os.path.join(self.midi_dir, *rel_name.split("/")) + ".mid"

    def _refresh_list(self, select=None):
        self.list_widget.blockSignals(True)
        self.list_widget.clear()
        names = midi_library.list_midi_library(self.midi_dir)
        self.list_widget.addItems(names)
        self.list_widget.blockSignals(False)
        if select and select in names:
            self.list_widget.setCurrentRow(names.index(select))
        elif names:
            self.list_widget.setCurrentRow(0)
        else:
            self._load_selected("")
        self.filter_edit.apply()

    def _load_selected(self, name):
        self._stop_playback()
        self._current_name = name or None
        self.file_box.setTitle(name or " ")
        text, self.drawn.message = "", tr("Scegli un file dall'elenco.")
        if name:
            try:
                _tempo, tpb, channels = midi_convert.analyze_midi(self._abspath(name))
                primary_channel = midi_convert.pick_primary_channel(channels)
                if primary_channel is None:
                    self.drawn.message = tr("(nessuna nota trovata nel file)")
                else:
                    guess = midi_convert.guess_instrument_name(primary_channel.program, primary_channel.is_percussion)
                    idx = self.instrument_combo.findText(guess)
                    if idx >= 0:
                        self.instrument_combo.setCurrentIndex(idx)
                    text = " ".join(midi_convert.channel_to_tokens(primary_channel, tpb))
            except Exception as e:
                self.drawn.message = tr("(errore lettura file: {e})", e=e)
        self._loaded_text = text
        self.preview_edit.setPlainText(text)
        self.drawn.redraw()
        self._update_buttons()

    def _import_file(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Importa MIDI nella libreria"), "", tr("MIDI (*.mid *.midi)"),
                                              options=file_dialog_options())
        if not path:
            return
        dest_name, ok = QInputDialog.getText(
            self, tr("Nome nella libreria"),
            tr("Nome da usare per &\"Nome\" (senza estensione).\n"
            "Puoi includere una sottocartella, es. Blues/bass_line:"),
            text=os.path.splitext(os.path.basename(path))[0]
        )
        if not ok or not dest_name.strip():
            return
        dest_name = dest_name.strip().strip("/")
        dest_path = self._abspath(dest_name)
        if os.path.exists(dest_path):
            if not questions.confirm(self, tr("Sovrascrivere?"),
                                     tr("'{dest_name}' esiste già nella libreria. Sovrascrivere?", dest_name=dest_name),
                                     tr("Sovrascrivi"), safe=True):
                return
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        shutil.copy(path, dest_path)
        midi_library.clear_midi_ref_cache()
        self._refresh_list(select=dest_name)

    def _rename_selected(self):
        if not self._current_name:
            return
        new_name, ok = QInputDialog.getText(
            self, "Rinomina/sposta",
            tr("Nuovo nome (senza estensione). Puoi includere una sottocartella\n"
            "per spostare il file, es. Blues/bass_line:"),
            text=self._current_name)
        if not ok or not new_name.strip():
            return
        new_name = new_name.strip().strip("/")
        if new_name == self._current_name:
            return
        src = self._abspath(self._current_name)
        dst = self._abspath(new_name)
        if os.path.exists(dst):
            QMessageBox.warning(self, tr("Errore"), tr("Esiste già un file con questo nome/percorso."))
            return
        before = midi_library.list_midi_library(self.midi_dir)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.rename(src, dst)
        midi_library.clear_midi_ref_cache()
        self._update_project_refs(self._current_name, new_name, before)
        self._refresh_list(select=new_name)

    def _update_project_refs(self, old_rel: str, new_rel: str, before):
        """Dopo la rinomina di old_rel in new_rel: propone di aggiornare i
        richiami &Nome del brano aperto. Un richiamo con la sottocartella
        (&Sub/Nome) resta con la sottocartella; uno col solo nome
        (&Nome, valido solo se il nome era unico nella libreria) resta col
        solo nome, se anche il nuovo lo e'."""
        if self.project is None:
            return
        after = [new_rel if rel == old_rel else rel for rel in before]
        basename = lambda rel: rel.split("/")[-1]
        old_base, new_base = basename(old_rel), basename(new_rel)
        old_unique = [basename(r) for r in before].count(old_base) == 1
        new_short = new_base if [basename(r) for r in after].count(new_base) == 1 else new_rel
        renames = []
        if "/" in old_rel:
            renames.append(([old_rel], new_rel))
        if old_unique:
            renames.append(([old_base], new_short))
        count = sum(self.project.rename_midi_ref(names, new, apply=False) for names, new in renames)
        if not count:
            return
        if not questions.confirm(
            self, tr("Aggiorna il brano"),
            tr("Il brano aperto richiama '&{old}' {n} volte. Aggiornare i richiami a '&{new}'?",
               old=old_rel, n=count, new=new_rel),
            tr("Aggiorna il brano"), tr("Lascia com'è")):
            return
        for names, new in renames:
            self.project.rename_midi_ref(names, new)
        self.project_changed = True

    def _delete_selected(self):
        if not self._current_name:
            return
        if questions.confirm(self, tr("Conferma"), tr("Eliminare '{_current_name}.mid' dalla libreria?", _current_name=self._current_name),
                             tr("Elimina il file"), safe=True):
            os.remove(self._abspath(self._current_name))
            midi_library.clear_midi_ref_cache()
            self._current_name = None
            self._refresh_list()

    def _save_current(self):
        if not self._current_name:
            QMessageBox.warning(self, tr("Nessun file selezionato"), tr("Seleziona o importa un file MIDI prima."))
            return
        path = self._abspath(self._current_name)
        try:
            midi_library.render_tokens_to_midi(
                self.preview_edit.toPlainText(),
                self.instrument_combo.currentText(),
                tempo_bpm=120,
                path=path,
            )
            self._loaded_text = self.preview_edit.toPlainText()
            self._update_buttons()
            questions.tell(self, tr("'{_current_name}.mid' rigenerato dal testo.", _current_name=self._current_name))
        except Exception as e:
            QMessageBox.critical(self, tr("Errore"), tr("Impossibile rigenerare il file MIDI:\n{e}", e=e))

    def _save_as_style(self):
        from .save_style_dialog import SaveStyleDialog, source_for_part
        if not self._current_name:
            QMessageBox.warning(self, tr("Nessun file selezionato"), tr("Seleziona o importa un file MIDI prima."))
            return
        try:
            _tempo, tpb, channels = midi_convert.analyze_midi(self._abspath(self._current_name))
        except Exception as e:
            QMessageBox.critical(self, tr("Errore"), tr("Impossibile leggere il file MIDI:\n{e}", e=e))
            return
        sources, chord_sources = [], []
        for number, channel in sorted(channels.items()):
            if channel.note_count <= 0:
                continue
            text = " ".join(midi_convert.channel_to_tokens(channel, tpb))
            name = midi_convert.guess_instrument_name(channel.program, channel.is_percussion)
            label = tr("canale {0} ({name})", number + 1, name=name)
            sources.append(source_for_part(label, text, get_instrument(name)))
            if not channel.is_percussion:
                chord_sources.append((label, text))
        if not sources:
            QMessageBox.information(self, tr("Niente da salvare"), tr("Il file non contiene note."))
            return
        dlg = SaveStyleDialog(self, sources, chord_sources, midi_dir=self.midi_dir)
        dlg.exec()

    def _play_current(self):
        if not self._current_name:
            QMessageBox.information(self, tr("Nessun file selezionato"), tr("Seleziona un file da ascoltare."))
            return
        path = self._abspath(self._current_name)
        if not os.path.exists(path):
            QMessageBox.warning(self, tr("File non trovato"), tr("Il file selezionato non esiste più su disco."))
            return
        self._playback.play_file(path)

    def _stop_playback(self):
        self._playback.stop()

    def _on_preview_selection_context_menu(self, sel_start: int, sel_end: int, global_pos) -> bool:
        """Tasto destro su una selezione del testo: ▶ Play la ascolta con lo
        strumento scelto sotto (a 120 BPM: la libreria non ha un progetto)."""
        from .selection_actions import handle_selection_context_menu
        instrument_name = self.instrument_combo.currentText()
        return handle_selection_context_menu(
            self.preview_edit, self.preview_edit.toPlainText(), sel_start, sel_end,
            {}, get_instrument(instrument_name), instrument_name, 120, self._playback, global_pos,
            midi_dir=self.midi_dir, play_only=True,
        )

    def done(self, result):
        # anche Esc e Chiudi passano da qui: il file non deve continuare a suonare
        self._playback.stop()
        super().done(result)

    def closeEvent(self, event):
        self._playback.stop()
        super().closeEvent(event)
