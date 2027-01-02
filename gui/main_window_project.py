import copy
import os
import re
import threading

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QInputDialog, QMessageBox, QProgressDialog

from core import disk_cache
from core.accidental_style import rewrite_project_texts, styled
from core.model import Project
from core.box_conversion import (convert_project_to_boxes, convertible_tracks, split_imported_tracks,
                                 split_track_into_boxes)
from core.instruments import list_instrument_names, set_session_instruments
from core.notation import (validate_track_text, rewrite_tokens, map_nested_tokens, split_note_value,
                           RE_ARPEGGIO_SUFFIX, RE_CHORD, relative_text, key_signature_alters, NotationError)
from core.chords import parse_chord_symbol, voice_chord, midi_to_token, apply_bass_note
from core.project_io import load_project_file, save_project_file, ensure_songs_dir, EXAMPLES_DIR
from core.midi_export import export_project_to_midi
from core.musicxml_export import export_project_to_musicxml
from core.midi_import import import_midi_file
from core.score_import import import_score_file, read_abc_titles
from core.abc_export import export_project_to_abc
from core.mtxt_io import export_project_to_mtxt, import_mtxt_file
from core.key_detect import detect_key
from core import settings as app_settings

from core.version import APP_NAME

from . import questions
from .instrument_dialog import InstrumentManagerDialog
from .midi_library_dialog import MidiLibraryDialog
from .pattern_editor_dialog import PatternEditorDialog
from .help_dialog import HelpDialog
from .about_dialog import AboutDialog
from .worker import Worker, WorkerCancelled
from core.i18n import tr
from .file_dialogs import file_dialog_options

MAX_FILE_WARNINGS = 12          # quante righe elenca al massimo l'avviso all'apertura di un file


class ProjectMixin:
    """Ciclo di vita del progetto (nuovo/apri/salva, import/export MIDI
    dell'intero ensemble), congelamento accordi, gestione di
    strumenti/pattern/libreria MIDI e riorganizzazione con pattern."""

    # ------------------------------------------------------------ progetto

    def _on_tempo_changed(self, value):
        self.project.tempo_bpm = self.tempo_spin.bpm()     # intero se lo e', o con un decimale
        self._mark_dirty(merge_key="tempo")
        if any(t.audio_clips for t in self.project.tracks):
            # Le clip che seguono il tempo si sono gia' riadattate (time-stretch,
            # in _mark_dirty); le altre restano al loro beat ma durano gli stessi
            # secondi: in entrambi i casi i box vanno ridisegnati.
            self.arrangement_view.refresh()
            fixed = [c for t in self.project.tracks if t.is_audio for c in t.audio_clips if c.source_bpm <= 0]
            if fixed:
                self.statusBar().showMessage(
                    tr("Nota: {n} clip audio non seguono il cambio di tempo (restano alla stessa velocità); "
                       "tasto destro su una clip → Segui il tempo del brano.", n=len(fixed)), 6000)

    def _on_metrica_changed(self, text):
        text = text.strip()
        if re.match(r"^\d+/\d+$", text):
            self.project.time_sig = text
            self._mark_dirty(merge_key="metrica")
            self._validate_current()     # i controlli di battuta dipendono dalla metrica

    def _on_pickup_changed(self, value):
        self.project.pickup = float(value)
        self._mark_dirty(merge_key="pickup")
        self._validate_current()     # i controlli di battuta dipendono dal levare
        self.arrangement_view.refresh()

    def _on_key_changed(self, text):
        self.project.key = text.strip()
        self._mark_dirty(merge_key="key")

    def _on_master_volume_changed(self, value):
        self.project.master_volume = value
        self.master_vol_value_label.setText(f"{value}%")
        self._on_mixer_changed(None)  # marca gia' dirty (vedi gui.main_window_playback)

    APP_TITLE = APP_NAME

    def _update_window_title(self, filename: str | None = None):
        if filename:
            self.setWindowTitle(f"{self.APP_TITLE} — {filename}")
        else:
            self.setWindowTitle(self.APP_TITLE)

    def new_project(self):
        if not self._confirm_discard_unsaved():
            return
        self._replace_project(Project(name=tr("Nuovo progetto")))

    def new_quick_song(self):
        """«Nuovo brano in 60 secondi» (gui.quick_song_dialog, core.quicksong): il brano composto diventa il progetto."""
        from .quick_song_dialog import QuickSongDialog
        if not self._confirm_discard_unsaved():
            return
        dlg = QuickSongDialog(self)
        self._quick_song_dialog = dlg   # per i test
        if dlg.exec() != QDialog.Accepted or not dlg.song:
            return
        project = dlg.project()              # con gli strumenti campionati, se scelti nel dialogo
        rewrite_project_texts(project, styled)
        self._replace_project(project, title=dlg.song["name"],
                              status_msg=tr("Brano «{name}» creato: {bars} battute.", name=dlg.song["name"], bars=dlg.song["bars"]))
        self._mark_dirty()                  # e' un brano nuovo, da salvare
        self.balance_volumes(text=dlg.song["text"], automatic=True)      # i volumi col suono vero (un passo di Annulla)

    def song_trial(self, *_args):
        """Componi -> Prova sul brano... (gui.song_trial_dialog, core.song_trial): una finestra propria, che resta aperta mentre
        si lavora. «Usa questa» apre la prova come brano nuovo."""
        from .song_trial_dialog import SongTrialDialog
        dialog = self._song_trial_dialog
        if dialog is not None and dialog.isVisible():
            dialog.add_song(self.project)
        else:
            dialog = self._song_trial_dialog = SongTrialDialog(self, self.project, use=self._use_trial,
                                                                    before_listening=self._stop_other_listening)
            dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def audio_song(self, *_args):
        """Progetto -> Da audio a brano... (gui.audio_song_dialog, core.audio_song): chiede subito il file; se la finestra era gia'
        stata usata la riapre com'era. «Crea il brano» apre la trascrizione come brano nuovo."""
        from .audio_song_dialog import AudioSongDialog
        dialog = self._audio_song_dialog
        if dialog is None:
            dialog = self._audio_song_dialog = AudioSongDialog(self, use=self._use_trial, before_listening=self._stop_other_listening)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        if dialog.recording is None:
            dialog.choose_file()
        else:
            dialog.open_again()

    def _stop_other_listening(self):
        """Un solo ascolto alla volta: il brano, «Prova sul brano» e «Da audio a brano»."""
        self.stop()
        if self._song_trial_dialog is not None:
            self._song_trial_dialog.bar.stop()
        if self._audio_song_dialog is not None:
            self._audio_song_dialog.stop()

    def _use_trial(self, project) -> bool:
        """Una prova diventa il brano aperto, da salvare. False se si annulla per le modifiche non salvate."""
        if not self._confirm_discard_unsaved():
            return False
        rewrite_project_texts(project, styled)
        self._replace_project(project, title=project.name, status_msg=tr("Brano «{name}» creato.", name=project.name))
        self._mark_dirty()
        return True

    def balance_volumes(self, text: str = "", automatic: bool = False) -> dict:
        """Bilancia i volumi delle tracce (core.auto_balance): ognuna suonata da sola col suono vero del brano e portata al
        livello del suo ruolo rispetto alla melodia. 'text': il testo del brano generato (i ruoli delle sue parti). Un passo di
        Annulla. Ritorna {traccia: (volume di prima, volume nuovo)}; con 'automatic' un errore (niente SoundFont) non si mostra."""
        from core.auto_balance import balance_project
        from .worker import run_with_wait
        if not any(not t.is_audio or t.clips for t in self.project.tracks):
            return {}
        try:
            changes = run_with_wait(self, tr("Bilancio i volumi..."), balance_project, self.project, text)
        except Exception as e:
            if not automatic:
                QMessageBox.warning(self, tr("Bilancia i volumi"), str(e))
            return {}
        if changes:
            self.refresh_mixer()
            self._mark_dirty()
        message = (tr("Volumi bilanciati: {tracks}.", tracks=", ".join(f"{n} {a}→{b}" for n, (a, b) in changes.items()))
                   if changes else tr("I volumi erano già bilanciati."))
        self.statusBar().showMessage(message, 8000)
        return changes

    def _confirm_discard_unsaved(self) -> bool:
        """Se il progetto ha modifiche non salvate (vedi _mark_dirty), chiede
        se salvarle prima di procedere (Salva/Scarta/Annulla) - stessa logica
        usata da closeEvent, condivisa anche da nuovo/apri/importa MIDI
        prima di sostituire il progetto corrente (vedi _replace_project).
        Ritorna True se si puo' procedere (nessuna modifica da salvare, o
        l'utente ha scelto Scarta, o ha salvato con successo), False se
        l'operazione va annullata (Annulla, o 'Salva con nome' a sua volta
        annullato: non si puo' considerare salvato)."""
        if not self._dirty:
            return True
        reply = QMessageBox.question(
            self, tr("Modifiche non salvate"),
            tr("Il progetto contiene modifiche non salvate. Vuoi salvarle prima di continuare?"),
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )
        if reply == QMessageBox.Cancel:
            return False
        if reply == QMessageBox.Save:
            self.save_project()
            if self._dirty:
                return False
        return True

    def _sync_tempo_metrica_fields(self):
        """Aggiorna i campi Tempo/Metrica/Tonalita' della toolbar con i
        valori 'a riposo' (battuta 1) del progetto corrente, usato dopo aver
        sostituito self.project (nuovo/apri/importa) o dopo Annulla/Ripeti.
        Senza emettere i segnali di modifica: i valori vengono dal progetto
        stesso, e altrimenti un progetto appena aperto risulterebbe gia'
        "modificato" (con la richiesta di salvarlo alla chiusura)."""
        widgets = (self.tempo_spin, self.metrica_combo, self.key_combo, self.pickup_spin)
        for widget in widgets:
            widget.blockSignals(True)
        self.pickup_spin.setValue(self.project.pickup)
        self.tempo_spin.setValue(self.project.tempo_bpm)
        self.metrica_combo.setCurrentText(self.project.time_sig)
        self.key_combo.setCurrentText(self.project.key)
        for widget in widgets:
            widget.blockSignals(False)

    def _sync_master_volume_slider(self):
        """Aggiorna lo slider del volume master senza ri-emettere valueChanged
        (e quindi senza far ripartire una riproduzione in corso), usato dopo
        aver sostituito self.project (nuovo/apri/importa)."""
        self.master_vol_slider.blockSignals(True)
        self.master_vol_slider.setValue(self.project.master_volume)
        self.master_vol_slider.blockSignals(False)
        self.master_vol_value_label.setText(f"{self.project.master_volume}%")
        self.refresh_master_fx_button()

    def _replace_project(self, project, *, path=None, title=None, status_msg=None, status_timeout=4000):
        """Sostituisce self.project con `project` e aggiorna tutta la UI che ne
        dipende (campi tempo/metrica, slider volume master, mixer, titolo
        finestra ed eventuale messaggio in barra di stato). Usato da
        nuovo/apri/importa MIDI, che condividono questa sequenza."""
        self.effects_panel.discard()      # il pannello Effetti era sul brano precedente
        from core.memory import clear_memory_caches
        clear_memory_caches()             # l'audio del brano precedente non serve piu'
        self.project = project
        self.schedule_playback_prepare()
        set_session_instruments(project.instruments)
        self.current_path = path
        self._file_has_skipped_lines = False    # vedi _show_file_warnings
        disk_cache.set_project(path)       # i rendering salvati accanto al progetto
        self.current_track_name = None
        # Il progetto appena sostituito e' per definizione "a riposo": non ci
        # sono ancora modifiche da salvare rispetto a questo stato (vedi
        # _mark_dirty/closeEvent).
        self._dirty = False
        self.autosave.clear_copy()
        # Loop A-B e punto di ripresa si riferiscono al brano precedente.
        self._playback_paused_beat = None
        self.clear_loop()
        self.history.reset(project)
        self._update_undo_actions()
        self._sync_tempo_metrica_fields()
        self._sync_master_volume_slider()
        self.refresh_mixer()
        self._update_window_title(title)
        if status_msg:
            self.statusBar().showMessage(status_msg, status_timeout)

    def schedule_playback_prepare(self):
        """Prepara l'ascolto in sottofondo (vedi _prepare_playback_now)
        appena le modifiche si fermano."""
        self._playback_prepare_timer.start()

    def _prepare_playback_now(self):
        """Carica i plugin del brano nei processi del rendering e
        renderizza nella cache le tracce con plugin o effetti, cosi' il
        Play le trova pronte (vedi core.effect_render)."""
        from core.effect_render import prerender_stems, warm_plugins
        warm_plugins(self.project)
        prerender_stems(self.project)

    def open_project(self):
        if not self._confirm_discard_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Apri progetto"), ensure_songs_dir(),
                                              tr("Progetti (*.st *.txt)"),
                                              options=file_dialog_options())
        if not path:
            return
        try:
            self._load_and_apply_project(path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore apertura"), str(e))

    def open_path(self, path: str, ask_to_save: bool = True) -> bool:
        """Apre un file dato dal sistema: argomento all'avvio, o doppio clic
        su un brano nel Finder (macOS lo manda come evento, vedi main.py).
        .musicxml/.mxl e .abc si importano come progetto nuovo, il resto si
        apre come progetto. Prima chiede se salvare le modifiche (non
        all'avvio, quando non c'e' niente da perdere). False se non si e'
        aperto."""
        if not os.path.exists(path):
            return False
        if ask_to_save and not self._confirm_discard_unsaved():
            return False
        import logging
        logging.getLogger("soundtext").info("Apro dal sistema: %s", path)
        try:
            if path.lower().endswith((".musicxml", ".mxl")):
                self._import_musicxml_as_new_project(path)
            elif path.lower().endswith(".abc"):
                self._import_abc_as_new_project(path)
            else:
                self._load_and_apply_project(path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore apertura"), str(e))
            return False
        return True

    def open_example(self):
        """Apre un brano d'esempio (examples/*.st) a scopo didattico. Il
        progetto si apre senza percorso, come uno nuovo: Salva chiede dove
        salvarlo (nella cartella dei brani), cosi' l'esempio originale resta
        intatto, e la cartella dell'app puo' anche non essere scrivibile."""
        if not os.path.isdir(EXAMPLES_DIR):
            QMessageBox.warning(self, tr("Esempi non trovati"),
                                tr("La cartella degli esempi non c'è:\n{path}", path=EXAMPLES_DIR))
            return
        if not self._confirm_discard_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Apri esempio"), EXAMPLES_DIR,
                                              tr("Progetti (*.st *.txt)"),
                                              options=file_dialog_options())
        if not path:
            return
        try:
            self._load_and_apply_project(path, as_example=True)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore apertura"), str(e))

    def _load_and_apply_project(self, path, *, as_example=False):
        """Carica un progetto da percorso e aggiorna la UI, notificando
        l'utente se sono stati registrati automaticamente strumenti
        personalizzati incorporati nel file (usato da 'Apri progetto', da
        'Apri esempio' e dall'avvio da riga di comando). Con as_example il
        progetto non resta legato al file: vedi open_example."""
        before = set(list_instrument_names())
        project = load_project_file(path)
        after = set(list_instrument_names())
        newly_loaded = sorted(after - before)

        if as_example:
            title = tr("{name} (esempio)", name=os.path.basename(path))
            self._replace_project(project, path=None, title=title)
        elif not project.file_recognized:
            # un .txt qualunque: senza percorso, cosi' Salva non lo sostituisce con un brano vuoto
            self._replace_project(project, path=None, title=tr("Nuovo progetto"))
        else:
            self._replace_project(project, path=path, title=os.path.basename(path))

        self._show_file_warnings(project, path)

        from st_language.stfile import LANGUAGE_VERSION
        if project.st_version and project.st_version > LANGUAGE_VERSION:
            QMessageBox.warning(
                self, tr("File di una versione più recente"),
                tr("Il file è scritto con ST {0}.{1}, questa versione di SoundText conosce la {2}.{3}: "
                   "qualcosa potrebbe non essere letto: una traccia che usa una notazione nuova (per esempio le "
                   "funzioni sui pattern) non suona. Salvandolo, quelle parti andrebbero perse.",
                   *project.st_version, *LANGUAGE_VERSION))

        if newly_loaded:
            msg = tr("Brano aperto: {name}  —  strumenti personalizzati caricati automaticamente: {0}",
                     ', '.join(newly_loaded), name=project.name or os.path.basename(path))
            self.statusBar().showMessage(msg, 8000)
            # Solo nella barra di stato: gli strumenti arrivati con un brano
            # valgono per la sessione e non cambiano piu' la configurazione
            # (core.instruments._opened_instruments), quindi una finestra a ogni
            # apertura sarebbe solo un intralcio.
        else:
            self.statusBar().showMessage(tr("Brano aperto: {name}", name=project.name or os.path.basename(path)), 4000)

    def _show_file_warnings(self, project, path):
        """Dice che cosa non e' stato letto di un file appena aperto. Se delle
        righe sono state saltate, Salva chiedera' conferma prima di
        sovrascrivere il file (vedi save_project)."""
        name = os.path.basename(path)
        if not project.file_recognized:
            text = tr("In «{name}» non c'è niente che SoundText riconosca come un brano. Il progetto si apre vuoto e "
                      "senza nome: Salva chiederà dove salvarlo e il file resta com'è.", name=name)
            if project.file_warnings:           # "Pianoo:" da solo: puo' essere un nome scritto male
                text += "\n\n" + "\n".join(tr("Riga {line}: {message}", line=line, message=message)
                                          for line, message in project.file_warnings[:MAX_FILE_WARNINGS])
            self._show_plain_warning(tr("Non sembra un brano"), text)
            return
        self._file_has_skipped_lines = bool(project.skipped_lines) and self.current_path is not None
        warned = {line for line, _message in project.file_warnings}
        found = sorted(project.file_warnings
                       + [(line, tr("saltata: {content}", content=text if len(text) <= 60 else text[:59] + "…"))
                          for line, text in project.skipped_lines if line not in warned])
        if not found:
            return
        shown = [tr("Riga {line}: {message}", line=line, message=message)
                 for line, message in found[:MAX_FILE_WARNINGS]]
        if len(found) > MAX_FILE_WARNINGS:
            shown.append(tr("… e altre {n}.", n=len(found) - MAX_FILE_WARNINGS))
        text = tr("Aprendo «{name}» ho trovato questo:", name=name) + "\n\n" + "\n".join(shown)
        if project.skipped_lines:
            text += "\n\n" + tr("Le righe saltate non fanno parte del progetto. Una riga vuota chiude una traccia: "
                                "le note che seguono si saltano.")
        if self._file_has_skipped_lines:
            text += " " + tr("Prima di sovrascrivere il file, Salva chiederà conferma.")
        self._show_plain_warning(tr("Avvisi del file"), text)

    def _show_plain_warning(self, title: str, text: str) -> None:
        box = QMessageBox(QMessageBox.Warning, title, text, QMessageBox.Ok, self)
        box.setTextFormat(Qt.PlainText)         # dentro c'e' testo preso dal file
        box.exec()

    def _ask_overwrite_skipped(self) -> str:
        """Il file aperto ha righe che il progetto non contiene: "overwrite",
        "save_as" o "" (annulla)."""
        box = QMessageBox(QMessageBox.Warning, tr("Righe che andrebbero perse"),
                          tr("Il file contiene righe che SoundText ha saltato: sovrascrivendolo si perdono."),
                          QMessageBox.Cancel, self)
        save_as = box.addButton(tr("Salva con nome..."), QMessageBox.AcceptRole)
        overwrite = box.addButton(tr("Sovrascrivi"), QMessageBox.DestructiveRole)
        box.setDefaultButton(save_as)
        box.exec()
        return {save_as: "save_as", overwrite: "overwrite"}.get(box.clickedButton(), "")

    def save_project(self):
        if not self.current_path:
            self.save_project_as()
            return
        if self._file_has_skipped_lines:
            choice = self._ask_overwrite_skipped()
            if choice == "save_as":
                self.save_project_as()
            if choice != "overwrite":
                return
        try:
            save_project_file(self.project, self.current_path)
        except OSError as e:
            QMessageBox.critical(self, tr("Errore di salvataggio"), tr("Impossibile salvare '{current_path}':\n{e}", current_path=self.current_path, e=e))
            return
        self._file_has_skipped_lines = False
        self._dirty = False
        self.autosave.clear_copy()
        self._update_window_title(os.path.basename(self.current_path))
        self.statusBar().showMessage(tr("Salvato: {current_path}", current_path=self.current_path), 4000)

    def _default_save_filename(self) -> str:
        """Nome file proposto da 'Salva progetto come': il titolo del
        progetto (project.name), se ce n'e' uno diverso dal placeholder
        generico assegnato da new_project()/Project() — tipicamente
        impostato importando un MIDI (nome del file). 'progetto.st'
        resta il default solo per un progetto nuovo mai rinominato."""
        name = (self.project.name or "").strip()
        if not name or name == "Nuovo progetto":
            return "progetto.st"
        safe_name = re.sub(r'[\\/:*?"<>|]', "_", name).strip()
        return f"{safe_name}.st" if safe_name else "progetto.st"

    def save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("Salva progetto come"), self._default_export_path(".st"),
                                                tr("Progetto (*.st)"),
                                                options=file_dialog_options())
        if not path:
            return
        try:
            save_project_file(self.project, path)
        except OSError as e:
            QMessageBox.critical(self, tr("Errore di salvataggio"), tr("Impossibile salvare '{path}':\n{e}", path=path, e=e))
            return
        self.current_path = path
        self._file_has_skipped_lines = False
        disk_cache.set_project(path)
        # Come al caricamento (load_project_file), il nome del progetto e' il
        # nome del file: cosi' le esportazioni successive lo propongono.
        self.project.name = os.path.splitext(os.path.basename(path))[0]
        self._dirty = False
        self.autosave.clear_copy()
        self._update_window_title(os.path.basename(path))
        self.statusBar().showMessage(tr("Salvato: {path}", path=path), 4000)

    def _default_export_path(self, ext: str) -> str:
        """Percorso proposto da "Salva come" e dalle esportazioni del brano
        (MIDI, WAV): nome del progetto con l'estensione data, nella cartella
        del progetto salvato (o in quella dei brani se non e' ancora stato
        salvato)."""
        base = os.path.splitext(self._default_save_filename())[0]
        start_dir = os.path.dirname(self.current_path) if self.current_path else ensure_songs_dir()
        return os.path.join(start_dir, base + ext)

    def show_audio_pitch_settings(self):
        from .audio_pitch_dialog import AudioPitchDialog
        AudioPitchDialog(self).exec()

    def show_midi_import_slide_settings(self):
        from .preferences_dialog import MIDI_IMPORT, PreferencesDialog
        PreferencesDialog(self, MIDI_IMPORT).exec()

    def import_midi(self):
        if not self._confirm_discard_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Importa MIDI"), "", tr("MIDI (*.mid *.midi)"),
                                              options=file_dialog_options())
        if not path:
            return
        try:
            self._import_midi_as_new_project(
                path, project_name=os.path.splitext(os.path.basename(path))[0],
                title=os.path.basename(path), status_msg=tr("MIDI importato: {path}", path=path),
            )
        except Exception as e:
            QMessageBox.critical(self, tr("Errore import MIDI"), str(e))

    def import_musicxml(self):
        if not self._confirm_discard_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Importa MusicXML"), "",
                                              tr("MusicXML (*.musicxml *.mxl *.xml)"),
                                              options=file_dialog_options())
        if not path:
            return
        try:
            self._import_musicxml_as_new_project(path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore import MusicXML"), str(e))

    def _import_musicxml_as_new_project(self, path):
        """Importa una partitura MusicXML come nuovo progetto (vedi
        core.score_import)."""
        self._import_score_as_new_project(path, tr("MusicXML importato: {path}", path=path))

    def _import_score_as_new_project(self, path, status_msg, tune=0):
        """Il progetto di una partitura, con le tracce gia' in box (solo se
        suonano identiche: i ritornelli restano scritti come tali), e poi la
        lista di quello che non si e' potuto leggere."""
        from core.accidental_style import styled_notes
        before = set(list_instrument_names())
        project, warnings = import_score_file(path, tune=tune)
        newly_created = sorted(set(list_instrument_names()) - before)
        rewrite_project_texts(project, styled_notes)
        split_imported_tracks(project)
        self._replace_project(project, title=os.path.basename(path), status_msg=status_msg)
        self._show_import_warnings(warnings, path)
        self._notify_new_instruments(newly_created)

    def _show_import_warnings(self, warnings, path):
        if not warnings:
            return
        shown = warnings[:MAX_FILE_WARNINGS]
        if len(warnings) > len(shown):
            shown = shown + [tr("… e altre {n}.", n=len(warnings) - len(shown))]
        self._show_plain_warning(tr("Avvisi del file"),
                                 tr("Aprendo «{name}» ho trovato questo:", name=os.path.basename(path)) + "\n\n"
                                 + "\n".join(shown))

    def import_abc(self):
        if not self._confirm_discard_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Importa ABC"), "", tr("ABC (*.abc)"),
                                              options=file_dialog_options())
        if not path:
            return
        try:
            self._import_abc_as_new_project(path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore import ABC"), str(e))

    def _import_abc_as_new_project(self, path):
        """Importa un brano ABC come nuovo progetto; se il file ne contiene
        piu' d'uno chiede quale (Annulla: non cambia niente)."""
        titles = read_abc_titles(path)
        tune = 0
        if len(titles) > 1:
            names = [f"{n}. {title}" for n, title in enumerate(titles, 1)]
            name, ok = QInputDialog.getItem(self, tr("Importa ABC"), tr("Il file contiene più brani: quale importo?"),
                                            names, 0, False)
            if not ok:
                return
            tune = names.index(name)
        self._import_score_as_new_project(path, tr("ABC importato: {path}", path=path), tune)

    def import_mtxt(self):
        if not self._confirm_discard_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Importa MTXT"), "", tr("MTXT (*.mtxt)"),
                                              options=file_dialog_options())
        if not path:
            return
        try:
            self._import_mtxt_as_new_project(path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore import MTXT"), str(e))

    def _import_mtxt_as_new_project(self, path):
        """Importa un file MTXT come nuovo progetto (vedi core.mtxt_io),
        come l'import MIDI."""
        before = set(list_instrument_names())
        project = import_mtxt_file(
            path,
            recognize_chords=app_settings.get_midi_import_recognize_chords(),
            min_bend_semitones=app_settings.get_midi_import_min_bend_semitones(),
        )
        newly_created = sorted(set(list_instrument_names()) - before)
        self._split_tracks_into_boxes(project)
        self._replace_project(project, title=os.path.basename(path),
                              status_msg=tr("MTXT importato: {path}", path=path))
        self._notify_new_instruments(newly_created)

    def _import_midi_as_new_project(self, path, project_name, title, status_msg):
        """Importa un file MIDI come nuovo progetto (rimpiazza quello
        corrente, come new_project()) e notifica eventuali strumenti creati
        automaticamente."""
        before = set(list_instrument_names())
        project = import_midi_file(
            path, project_name=project_name,
            recognize_chords=app_settings.get_midi_import_recognize_chords(),
            min_bend_semitones=app_settings.get_midi_import_min_bend_semitones(),
            bend_curve=app_settings.get_midi_import_bend_curve(),
            fine_rhythm=app_settings.get_midi_import_fine_rhythm(),
        )
        newly_created = sorted(set(list_instrument_names()) - before)
        self._split_tracks_into_boxes(project)
        self._replace_project(project, title=title, status_msg=status_msg)
        self._notify_new_instruments(newly_created)

    def _split_tracks_into_boxes(self, project):
        """Racchiude il testo gia' importato/generato di ogni traccia in uno
        o piu' box (vedi core.box_conversion.split_track_into_boxes), cosi'
        il contenuto e' subito visibile e strutturato anche nella vista
        Struttura brano invece di apparire come un canvas vuoto."""
        # bemolli e diesis dell'importazione, nello stile scelto (♭ ♯ o b #)
        from core.accidental_style import styled_notes
        rewrite_project_texts(project, styled_notes)
        # le tracce importate con la curva del pitch bend la ritrovano nei box
        from core.midi_bend_curve import split_with_curves
        split_with_curves(project, split_track_into_boxes)

    def convert_to_boxes_action(self, *_):
        """Converte in box le tracce a testo libero del progetto aperto, solo
        dove il brano resta identico (vedi core.box_conversion); si annulla
        con Annulla come ogni altra modifica."""
        if not convertible_tracks(self.project):
            QMessageBox.information(self, tr("Niente da convertire"),
                                    tr("Tutte le tracce con delle note sono già divise in box."))
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            converted, kept = convert_project_to_boxes(self.project)
        finally:
            QApplication.restoreOverrideCursor()
        if converted:
            self._mark_dirty()
            self.refresh_mixer()
            if self.current_track_name:
                self.select_track(self.current_track_name)
            self.arrangement_view.refresh()
        message = tr("Tracce convertite in box: {0}.", len(converted))
        single = [n for n in converted if len(self.project.get_track(n).clips) == 1]
        if single:
            message += "\n\n" + tr("In un box solo (senza pause lunghe, o divise avrebbero perso dei comandi "
                                   "come vol= o una rampa):\n{names}",
                                   names="\n".join("  - " + n for n in single))
        if kept:
            message += "\n\n" + tr("Rimaste come testo libero (convertite non avrebbero suonato "
                                   "esattamente uguali):\n{names}",
                                   names="\n".join("  - " + n for n in kept))
        if converted:
            message += "\n\n" + tr("Per tornare indietro: Modifica → Annulla (Ctrl+Z).")
        if single or kept:                   # c'e' qualcosa da sapere, oltre al numero
            QMessageBox.information(self, tr("Converti le tracce in box"), message)
        else:
            questions.tell(self, message.replace("\n\n", " "), 8000)

    def _notify_new_instruments(self, newly_created):
        """Avvisa l'utente quando l'import MIDI ha registrato automaticamente
        nuovi strumenti personalizzati (nessuno strumento disponibile aveva
        esattamente il Program Change GM richiesto)."""
        if not newly_created:
            return
        QMessageBox.information(
            self, tr("Nuovi strumenti creati automaticamente"),
            tr("Il MIDI importato usa Program Change GM non presenti tra gli "
            "strumenti disponibili: sono stati creati automaticamente, con i "
            "parametri suggeriti per la famiglia General MIDI corrispondente "
            "(modificabili in Strumenti → Gestisci strumenti):\n\n")
            + "\n".join(f"• {n}" for n in newly_created)
        )

    def _check_tracks_syntax(self) -> bool:
        self.flush_validation()
        for t in self.project.tracks:
            ok, msg = validate_track_text(t.text, self.project.patterns)
            if not ok:
                QMessageBox.critical(self, tr("Errore di sintassi"),
                                      tr("Impossibile esportare: la traccia '{name}' contiene un errore:\n{msg}", name=t.name, msg=msg))
                return False
        return True

    def copy_share_link(self):
        """Copia negli appunti il link del brano per SoundText Mobile: chi lo apre (telefono o browser) lo ascolta, lo salva
        fra i suoi brani o ne fa un remix, senza installare niente. Il brano sta tutto nel link: non passa da nessun server."""
        from core.project_io import project_to_text
        from core.share_link import LONG_LINK, make_url
        if not self._check_tracks_syntax():
            return
        name = (self.project.name or "").strip() or (os.path.splitext(os.path.basename(self.current_path or ""))[0]) or "SoundText"
        try:
            url = make_url(name, project_to_text(self.project))
        except ValueError:
            QMessageBox.warning(self, tr("Link del brano"), tr("Il brano è troppo grande per un link: manda il file .st."))
            return
        QApplication.clipboard().setText(url)
        lines = [tr("Il link di «{name}» è negli appunti ({n} caratteri): incollalo in un messaggio, una mail o un post.", name=name, n=len(url)),
                 "",
                 tr("Chi lo apre ascolta il brano nell'app web di SoundText, sul telefono o nel browser, senza installare niente, "
                    "e può salvarlo fra i suoi brani. Il brano sta tutto nel link: non passa da nessun server.")]
        if len(url) > LONG_LINK:
            lines += ["", tr("Il link è lungo: alcune app lo tagliano. Se non si apre, manda il file .st.")]
        if any(t.is_audio or t.synth for t in self.project.tracks):          # audio, SFZ o plugin: il telefono non li ha
            lines += ["", tr("Nell'app web le tracce audio non ci sono e gli strumenti SFZ o plugin suonano con il SoundFont.")]
        QMessageBox.information(self, tr("Link del brano"), "\n".join(lines))
        self.statusBar().showMessage(tr("Link del brano copiato negli appunti"), 4000)

    def export_midi(self):
        if not self._check_tracks_syntax():
            return
        path, _ = QFileDialog.getSaveFileName(self, tr("Esporta MIDI"), self._default_export_path(".mid"), tr("MIDI (*.mid)"),
                                                options=file_dialog_options())
        if not path:
            return
        try:
            export_project_to_midi(self.project, path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore export MIDI"), str(e))
            return
        audio_tracks = [t.name for t in self.project.audible_tracks() if t.is_audio and t.audio_clips]
        if audio_tracks:
            QMessageBox.information(
                self, tr("Tracce audio non incluse"),
                tr("MIDI esportato: {path}\n\nUn file MIDI contiene solo note: {0} tracce audio non sono incluse ({1}).\nPer un file con tutto il brano usa Progetto → Esporta mix audio (WAV)...", len(audio_tracks), ', '.join(audio_tracks), path=path))
        self.statusBar().showMessage(tr("MIDI esportato: {path}", path=path), 4000)

    def export_musicxml(self):
        """Esporta le tracce udibili come partitura MusicXML (vedi
        core.musicxml_export)."""
        if not self._check_tracks_syntax():
            return
        path, _ = QFileDialog.getSaveFileName(self, tr("Esporta partitura (MusicXML)"),
                                                self._default_export_path(".musicxml"),
                                                tr("MusicXML (*.musicxml *.xml)"),
                                                options=file_dialog_options())
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += ".musicxml"
        try:
            export_project_to_musicxml(self.project, path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore export MusicXML"), str(e))
            return
        self.statusBar().showMessage(tr("Partitura MusicXML esportata: {path}", path=path), 4000)

    def export_abc(self):
        """Esporta le tracce udibili in notazione ABC (vedi core.abc_export)."""
        if not self._check_tracks_syntax():
            return
        path, _ = QFileDialog.getSaveFileName(self, tr("Esporta partitura (ABC)"),
                                                self._default_export_path(".abc"),
                                                tr("ABC (*.abc)"),
                                                options=file_dialog_options())
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += ".abc"
        try:
            export_project_to_abc(self.project, path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore export ABC"), str(e))
            return
        self.statusBar().showMessage(tr("Partitura ABC esportata: {path}", path=path), 4000)

    def export_mtxt(self):
        """Esporta le tracce udibili in MTXT (vedi core.mtxt_io)."""
        if not self._check_tracks_syntax():
            return
        path, _ = QFileDialog.getSaveFileName(self, tr("Esporta MTXT"), self._default_export_path(".mtxt"),
                                                tr("MTXT (*.mtxt)"),
                                                options=file_dialog_options())
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += ".mtxt"
        try:
            export_project_to_mtxt(self.project, path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore export MTXT"), str(e))
            return
        self.statusBar().showMessage(tr("MTXT esportato: {path}", path=path), 4000)

    def _score_unavailable(self) -> bool:
        """Avvisa se manca Verovio (la libreria che impagina la partitura)."""
        from core import score_render
        if score_render.available():
            return False
        QMessageBox.information(
            self, tr("Partitura"),
            tr("Per vedere e stampare la partitura serve la libreria Verovio, che non risulta "
               "installata.\n\nInstallala con:\n    {cmd}\npoi riavvia SoundText. Intanto puoi usare "
               "Esporta partitura (MusicXML) e aprire il file con MuseScore.", cmd="pip install verovio"))
        return True

    def show_score_view(self):
        """Vista Partitura (gui.score_view): finestra non modale, una sola."""
        if self._score_unavailable():
            return
        from .score_view import ScoreDialog
        dlg = getattr(self, "_score_dialog", None)
        if dlg is None:
            dlg = self._score_dialog = ScoreDialog(self)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def export_score_pdf(self):
        """Partitura delle tracce udibili in PDF, senza aprire la vista."""
        if self._score_unavailable() or not self._check_tracks_syntax():
            return
        from .score_view import export_pdf, render_score, score_tracks
        tracks = score_tracks(self.project)
        if not tracks:
            QMessageBox.information(self, tr("Partitura"), tr("Nessuna traccia con note da mettere in partitura."))
            return
        path, _ = QFileDialog.getSaveFileName(self, tr("Esporta partitura (PDF)"), self._default_export_path(".pdf"),
                                              tr("PDF (*.pdf)"), options=file_dialog_options())
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            export_pdf(render_score(self.project, tracks), path)
        except Exception as e:
            QMessageBox.critical(self, tr("Errore export PDF"), str(e))
            return
        self.statusBar().showMessage(tr("Partitura esportata: {path}", path=path), 4000)

    # ------------------------------------------------------------ strumenti / libreria MIDI / aiuto

    def manage_instruments(self):
        dlg = InstrumentManagerDialog(self)
        dlg.exec()
        # Le definizioni di strumenti personalizzati usati dalle tracce
        # vengono incorporate nel file al momento del salvataggio (vedi
        # _load_and_apply_project): una modifica qui puo' quindi cambiare
        # cio' che verrebbe salvato anche senza toccare le tracce stesse.
        self._mark_dirty()

    def manage_midi_library(self):
        dlg = MidiLibraryDialog(self, project=self.project)
        dlg.exec()
        if dlg.project_changed:
            # rinomina di un file: richiami &Nome aggiornati nel brano
            self._reload_editor_from_track()
            self.arrangement_view.refresh()
            self._mark_dirty()
        self._validate_current()

    def edit_download_sources(self):
        """Opzioni -> Sorgenti dei download... (gui.download_sources_dialog)."""
        from .download_sources_dialog import DownloadSourcesDialog
        DownloadSourcesDialog(self).exec()

    def open_download_dialog(self, preselect=None):
        """Suoni -> Scarica e installa... (gui.download_dialog); preselect:
        le voci da spuntare gia' (es. il SoundFont, se non ce n'e' nessuno)."""
        from .download_dialog import DownloadDialog
        dlg = DownloadDialog(self)
        if preselect:
            dlg.set_checked(preselect)
        dlg.exec()
        if dlg.changed:
            # un plugin appena installato: i processi dei plugin ripartono al
            # prossimo uso e rileggono i plugin installati
            from core import plugins
            plugins.shutdown()

    def show_help(self):
        dlg = HelpDialog(self)
        dlg.exec()

    def show_about(self):
        dlg = AboutDialog(self)
        dlg.exec()

    def freeze_chords(self):
        """Converte ('congela') ogni accordo astratto della traccia corrente
        nel blocco esplicito di note concrete generato dal motore di voicing."""
        if not self.current_track_name:
            return
        track = self.project.get_track(self.current_track_name)
        if self._reject_audio_track(track, tr("il congelamento degli accordi")):
            return
        instrument = track.instrument
        changed = False

        def freeze(tok):
            nonlocal changed
            arpeggio = RE_ARPEGGIO_SUFFIX.match(tok)    # le note si fissano, l'arpeggio resta
            suffix = tok[len(arpeggio.group(1)):] if arpeggio else ""
            tok, value = split_note_value(arpeggio.group(1) if arpeggio else tok)
            m = RE_CHORD.match(tok)
            if not m:
                return tok + value + suffix
            mult, letter, accidental, quality, voicing, bass, octv, _modifier = m.groups()
            symbol = letter + accidental + quality
            try:
                chord = parse_chord_symbol(symbol)
            except ValueError:
                return tok + value + suffix
            octave = int(octv) if octv else instrument.default_octave
            notes = voice_chord(chord, octave, instrument, voicing_override=voicing)
            if bass:
                notes = apply_bass_note(notes, bass, octave)
            note_tokens = [midi_to_token(n) for n in notes]
            changed = True
            return ("" if not mult else mult) + "[" + " ".join(note_tokens) + "]" + value + suffix

        # Solo i token cambiano: a capo e commenti restano dove sono.
        new_text = rewrite_tokens(track.text, lambda tok: map_nested_tokens(tok, freeze))
        if changed:
            track.text = new_text
            self.editor.blockSignals(True)
            self.editor.setPlainText(track.text)
            self.editor.blockSignals(False)
            self._mark_dirty()

    def rewrite_relative(self):
        """Riscrive la traccia corrente con le ottave relative (rel:) e la
        tonalita' del brano (key=), senza cambiare le note."""
        if not self.current_track_name:
            return
        track = self.project.get_track(self.current_track_name)
        if self._reject_audio_track(track, tr("la riscrittura delle altezze")):
            return
        ok, _message = validate_track_text(track.text, self.project.patterns,
                                           default_octave=track.instrument.default_octave)
        if not ok:
            QMessageBox.warning(self, tr("Altezze relative"),
                                tr("Correggi prima gli errori della traccia: la riscrittura deve sapere "
                                   "quali note ci sono."))
            return
        key = (self.project.key or "").strip() or None
        if key:
            try:
                key_signature_alters(key)
            except NotationError:
                key = None
        new_text = relative_text(track.text, track.instrument.default_octave, key)
        if new_text != track.text:
            track.text = new_text
            self.editor.blockSignals(True)
            self.editor.setPlainText(track.text)
            self.editor.blockSignals(False)
            self._mark_dirty()
            self._validate_current()

    def analyze_key_action(self):
        """Analizza le note di tutte le tracce non percussive del progetto e
        stima la tonalita' con l'algoritmo di Krumhansl-Schmuckler (vedi
        core.key_detect), impostandola nel campo Tonalita' della toolbar
        (che a sua volta aggiorna project.key tramite _on_key_changed, come
        se l'utente l'avesse digitata a mano - sovrascrive silenziosamente
        un eventuale valore gia' impostato)."""
        detected = detect_key(self.project)
        if detected is None:
            QMessageBox.information(
                self, tr("Nessuna nota da analizzare"),
                tr("Non ci sono note intonate nelle tracce del progetto (percussioni escluse): "
                "impossibile stimare una tonalità.")
            )
            return
        self.key_combo.setCurrentText(detected)
        self.statusBar().showMessage(tr("Tonalità rilevata dall'analisi delle tracce: {detected}", detected=detected), 6000)

    # ------------------------------------------------------------ pattern

    def manage_patterns(self, *_, pattern_name: str = "", instrument_name: str = ""):
        """Libreria Pattern; con pattern_name/instrument_name (doppio click su
        un %Nome) si apre gia' su quel pattern e con lo strumento della traccia."""
        dlg = PatternEditorDialog(self.project, self, pattern_name=pattern_name, instrument_name=instrument_name)
        dlg.exec()
        self._after_patterns_edited()

    def _after_patterns_edited(self):
        # Puo' aver aperto al suo interno "Importa audio", che puo' aver
        # cambiato Tempo/Metrica del progetto (stesso oggetto condiviso).
        self._sync_tempo_metrica_fields()
        # Una rinomina riscrive i richiami %Nome nei testi delle tracce.
        self._reload_editor_from_track()
        self.arrangement_view.refresh()
        self._validate_current()
        # self.project.patterns e' sempre lo stesso dict condiviso col
        # dialogo: non c'e' un modo semplice per sapere se e' stato
        # effettivamente modificato, quindi si segna dirty per sicurezza.
        self._mark_dirty()

    # ------------------------------------------------------------ riorganizzazione con pattern

    def extract_patterns_action(self):
        if not self.project.tracks:
            QMessageBox.information(self, tr("Nessuna traccia"), tr("Il progetto non ha tracce da riorganizzare."))
            return
        from core.reorganize import extract_patterns_for_project

        if not questions.confirm(
            self, tr("Estrai pattern dalle tracce"),
            tr("Verranno cercati blocchi di note/eventi ripetuti in ciascuna traccia e "
            "convertiti automaticamente in pattern riutilizzabili (%Nome).\n\n"
            "Il contenuto musicale non cambia: è solo una riscrittura più compatta."), tr("Estrai i pattern")):
            return

        def on_finished(summary):
            if not summary:
                QMessageBox.information(self, tr("Nessuna ripetizione trovata"),
                                         tr("Non sono stati trovati blocchi ripetuti abbastanza lunghi da convenire "
                                         "come pattern in nessuna traccia."))
                return
            total_patterns = sum(len(patterns) for patterns in summary.values())
            self._finish_reorganize_ui(tr("Estratti {total_patterns} pattern.", total_patterns=total_patterns))

        self._run_reorganize(extract_patterns_for_project, on_finished,
                              tr("Estrazione pattern in corso..."))

    def expand_patterns_action(self):
        if not self.project.tracks:
            QMessageBox.information(self, tr("Nessuna traccia"), tr("Il progetto non ha tracce da riorganizzare."))
            return
        if not self.project.patterns and not any(
            "%" in text or "&" in text for t in self.project.tracks for text in [t.text] + [c.text for c in t.clips]
        ):
            QMessageBox.information(self, tr("Niente da espandere"),
                                     tr("Nessuna traccia usa pattern (%) o riferimenti MIDI (&) al momento."))
            return
        from core.reorganize import expand_patterns_for_project

        if not questions.confirm(
            self, tr("Espandi pattern nelle tracce"),
            tr("Ogni riferimento %pattern e &midi verrà sostituito con i token letterali "
            "corrispondenti, rendendo le tracce autosufficienti. I pattern non più "
            "utilizzati verranno rimossi dal progetto.\n\n"
            "Il contenuto musicale non cambia."), tr("Espandi i pattern")):
            return

        def on_finished(summary):
            if not summary:
                QMessageBox.information(self, tr("Niente da espandere"),
                                         tr("Nessuna traccia conteneva riferimenti da espandere."))
                return
            self._finish_reorganize_ui(tr("Espanse {0} tracce.", len(summary)))

        self._run_reorganize(expand_patterns_for_project, on_finished,
                              tr("Espansione pattern in corso..."))

    def rewrite_text_action(self, rewrite, done_message: str, nothing_message: str):
        """Riscrive il testo con 'rewrite' (testo -> testo): la selezione
        dell'editor, se c'e', altrimenti tutte le tracce, i box e i pattern
        del brano. Il suono non cambia. Un Annulla riporta il testo di prima."""
        from core.accidental_style import rewrite_project_texts
        cursor = self.editor.textCursor()
        if (not self.arrangement_action.isChecked() and self.current_track_name and cursor.hasSelection()):
            old = cursor.selectedText().replace("\u2029", "\n")
            new = rewrite(old)
            if new == old:
                self.statusBar().showMessage(nothing_message, 4000)
                return
            cursor.insertText(new)
            self.editor.setTextCursor(cursor)
            self.statusBar().showMessage(done_message, 4000)
            return
        if not self.project.tracks and not self.project.patterns:
            QMessageBox.information(self, tr("Nessuna traccia"), tr("Il progetto non ha tracce."))
            return
        if not rewrite_project_texts(self.project, rewrite):
            self.statusBar().showMessage(nothing_message, 4000)
            return
        self._reload_editor_from_track()
        self._mark_dirty()
        self.refresh_mixer()
        self.arrangement_view.refresh()
        self._validate_current()
        self.statusBar().showMessage(done_message, 5000)

    def accidentals_with_symbols_action(self):
        from core.accidental_style import convert_accidentals
        self.rewrite_text_action(lambda t: convert_accidentals(t, "symbols"),
                                 tr("Bemolli e diesis scritti con ♭ e ♯."),
                                 tr("Niente da cambiare: bemolli e diesis sono già scritti con i simboli."))

    def accidentals_as_letters_action(self):
        from core.accidental_style import convert_accidentals
        self.rewrite_text_action(lambda t: convert_accidentals(t, "ascii"),
                                 tr("Bemolli e diesis scritti con b e #."),
                                 tr("Niente da cambiare: bemolli e diesis sono già scritti con b e #."))

    def percussion_abbreviations_action(self):
        from core.accidental_style import abbreviate_percussion
        self.rewrite_text_action(abbreviate_percussion, tr("Percussioni scritte con le abbreviazioni."),
                                 tr("Niente da cambiare: nessuna percussione con il nome lungo."))

    def percussion_long_names_action(self):
        from core.accidental_style import expand_percussion
        self.rewrite_text_action(expand_percussion, tr("Percussioni scritte con i nomi lunghi."),
                                 tr("Niente da cambiare: nessuna abbreviazione delle percussioni."))

    def _finish_reorganize_ui(self, status_msg):
        """Aggiorna mixer e traccia selezionata dopo una riorganizzazione
        (estrazione/espansione pattern) completata, e mostra il messaggio
        riassuntivo in barra di stato."""
        self._mark_dirty()
        self.refresh_mixer()
        if self.current_track_name:
            self.select_track(self.current_track_name)
        self.statusBar().showMessage(status_msg, 5000)

    def _run_reorganize(self, func, on_finished, title):
        """Esegue una funzione di riorganizzazione (core.reorganize) in un
        thread separato, mostrando una QProgressDialog con percentuale reale
        alimentata dal progress_callback della funzione core. Il lavoro si fa
        su una copia, che si riporta nel progetto solo alla fine: con Annulla
        il progetto resta com'era."""
        from core.reorganize import apply_reorganized
        project, work = self.project, copy.deepcopy(self.project)
        progress_dlg = QProgressDialog(title, tr("Annulla"), 0, 100, self)
        progress_dlg.setWindowTitle(tr("Riorganizzazione in corso"))
        progress_dlg.setWindowModality(Qt.WindowModal)
        progress_dlg.setMinimumDuration(0)
        progress_dlg.setAutoClose(False)
        progress_dlg.setValue(0)
        stop = threading.Event()        # Annulla: la legge il thread al passo successivo
        shown = [0]
        waiting = threading.Event()     # un segnale e' in coda e la finestra non l'ha ancora mostrato

        def report(frac):
            # Nel thread del lavoro. Un segnale solo quando la percentuale
            # cambia, e mai due in coda: setValue di una finestra modale fa
            # girare gli eventi, e tanti segnali si annidano; su un computer
            # lento la coda cresceva e Annulla doveva aspettarla.
            if stop.is_set():
                raise WorkerCancelled()
            percent = min(100, int(frac * 100))
            if percent != shown[0] and not waiting.is_set():
                waiting.set()
                shown[0] = percent
                worker.progress.emit(percent)

        worker = Worker(func, work, progress_callback=report, pass_progress=False)
        self._reorganize_workers.add(worker)    # un riferimento finche' il thread e' attivo

        def close_dialog():
            progress_dlg.canceled.disconnect(cancel)    # anche close() emette canceled
            progress_dlg.close()
            progress_dlg.deleteLater()

        def cancel():
            stop.set()
            close_dialog()
            self.statusBar().showMessage(tr("Riorganizzazione annullata: il progetto non è cambiato."), 5000)

        def handle_progress(percent):
            if not stop.is_set():
                progress_dlg.setValue(int(percent))
            waiting.clear()

        def handle_ok(result):
            if stop.is_set():
                return              # annullata quando il lavoro era gia' finito
            close_dialog()
            if self.project is not project:
                return              # intanto si e' aperto un altro brano
            apply_reorganized(project, work)
            on_finished(result)

        def handle_error(msg):
            if stop.is_set():
                return
            close_dialog()
            QMessageBox.critical(self, tr("Errore durante la riorganizzazione"), msg)

        worker.progress.connect(handle_progress)
        worker.finished_ok.connect(handle_ok)
        worker.finished_error.connect(handle_error)
        worker.finished.connect(lambda: self._reorganize_workers.discard(worker))
        progress_dlg.canceled.connect(cancel)

        worker.start()

    # ------------------------------------------------------------ avvio

    def show_config_problems(self):
        """All'avvio: i file di configurazione che non si sono letti (vedi
        core.settings.read_json_dict), con la copia che se ne e' tenuta."""
        problems = dict(app_settings.config_problems)       # un file una volta sola
        app_settings.config_problems.clear()
        if not problems:
            return
        lines = [tr("• {file}: copia in {copy}", file=path, copy=os.path.basename(copy)) if copy else f"• {path}"
                 for path, copy in problems.items()]
        self._show_plain_warning(
            tr("Impostazioni non lette"),
            tr("Questi file di configurazione sono rovinati o non si leggono del tutto. SoundText usa i valori "
               "predefiniti per quello che manca:") + "\n\n" + "\n".join(lines))

    def offer_instrument_fixes(self):
        """All'avvio, prima di aprire un brano: gli strumenti che le versioni
        prima della 2.11 di st-language avevano salvato in instruments.json
        come pianoforte (o fagotto) perche' non ne riconoscevano il nome, e
        che ora si riconoscono. Per ognuno si chiede conferma (un pianoforte
        chiamato "Flauto" puo' averlo creato l'utente apposta); la risposta
        vale anche per i brani che lo incorporano e non si chiede piu'."""
        from core.instruments import (all_instruments, gm_instrument_catalog, pending_instrument_fixes,
                                      replace_custom_instrument)
        from core.settings import get_declined_instrument_fixes, record_instrument_fix
        gm_names = {program: name for program, name, _family in gm_instrument_catalog()}

        def sound(profile):
            return tr("Batteria") if profile.is_percussion else gm_names.get(profile.gm_program, str(profile.gm_program))

        for fresh in pending_instrument_fixes(get_declined_instrument_fixes()):
            old = all_instruments()[fresh.name]
            accepted = questions.confirm(
                self, tr("Strumento da aggiornare"),
                tr("«{name}» era salvato come {old}: ora la notazione lo riconosce come {new}. Aggiorno?",
                   name=fresh.name, old=sound(old), new=sound(fresh)), tr("Aggiorna"), tr("Lascia com'è"))
            if accepted:
                replace_custom_instrument(fresh)
            record_instrument_fix(fresh.name, accepted)

    # ------------------------------------------------------------ chiusura finestra

    def closeEvent(self, event):
        """Se il progetto ha modifiche non salvate (vedi _mark_dirty), chiede
        se salvarle prima di uscire (Salva/Scarta/Annulla) - scegliendo
        Salva si passa da save_project(), che apre da solo 'Salva con nome'
        se il progetto non ha ancora un percorso; se quel dialogo viene
        annullato self._dirty resta True e la chiusura si annulla a sua
        volta, invece di uscire silenziosamente senza aver salvato nulla.

        ProjectMixin precede PlaybackMixin nell'MRO di MainWindow (vedi
        gui.main_window): questo override e super().closeEvent(event) fanno
        proseguire la catena fino a PlaybackMixin.closeEvent (ferma
        playback/metronomo) e infine QMainWindow.closeEvent."""
        dialog = self._song_trial_dialog
        if dialog is not None and dialog.isVisible() and not dialog.close():
            event.ignore()                     # ci sono prove tenute e non usate
            return
        if self._dirty:
            reply = QMessageBox.question(
                self, tr("Modifiche non salvate"),
                tr("Il progetto contiene modifiche non salvate. Vuoi salvarle prima di uscire?"),
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
                QMessageBox.Save,
            )
            if reply == QMessageBox.Cancel:
                event.ignore()
                return
            if reply == QMessageBox.Save:
                self.save_project()
                if self._dirty:
                    # 'Salva con nome' e' stato a sua volta annullato (nessun
                    # percorso scelto): non si puo' considerare salvato, si
                    # annulla anche la chiusura invece di uscire comunque.
                    event.ignore()
                    return

        # Chiusura normale: la copia di recupero non serve piu' (sia che le
        # modifiche siano state salvate sia che si sia scelto di scartarle).
        self.autosave.close()
        for worker in list(self._reorganize_workers):       # annullata, ma il thread sta ancora finendo un passo
            worker.wait(3000)
        if self._audio_song_dialog is not None:
            self._audio_song_dialog.close_audio()
        super().closeEvent(event)

    def manage_disk_cache(self):
        """Progetto → Cache su disco...: quanto occupano le cache dei
        rendering e i pulsanti per svuotarle (vedi core.disk_cache)."""
        from .preferences_dialog import DISK_CACHE, PreferencesDialog
        PreferencesDialog(self, DISK_CACHE).exec()
