"""
Il salvataggio automatico della finestra principale e il recupero dopo una
chiusura anomala.

La finestra possiede un ProjectAutosave (MainWindow.autosave): mentre ci sono
modifiche non salvate, ogni AUTOSAVE_INTERVAL_S secondi ne scrive una copia di
recupero (core.autosave), che al prossimo avvio si puo' recuperare se
SoundText non si e' chiuso normalmente (offer_recovery, chiamata da main.py).
Il file del progetto non viene toccato.

generation conta le modifiche (la finestra chiama changed() da _mark_dirty):
la copia si riscrive solo se ce ne sono di nuove. Lo usa anche la vista
Partitura per sapere se il brano e' cambiato.
"""

import os
import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox

from core.audio_tracks import prune_staging_audio, target_audio_dir
from core.autosave import AUTOSAVE_INTERVAL_S, RecoverySession, find_recoverable
from core.i18n import tr
from core.project_io import load_project_file
from core.take_recovery import find_lost_takes


class ProjectAutosave:
    def __init__(self, window):
        self.window = window
        self.session = RecoverySession()
        self.generation = 0             # modifiche dall'avvio
        self._saved_generation = 0      # quelle gia' nella copia di recupero
        self._timer = QTimer(window)
        self._timer.setInterval(AUTOSAVE_INTERVAL_S * 1000)
        self._timer.timeout.connect(self.save_now)
        self._timer.start()

    def changed(self):
        """Il progetto e' stato modificato."""
        self.generation += 1

    def save_now(self) -> bool:
        """Scrive la copia di recupero se ci sono modifiche non salvate nuove
        rispetto all'ultima copia; True se l'ha scritta."""
        window = self.window
        if not window._dirty or self.generation == self._saved_generation:
            return False
        if not self.session.save(window.project, window.current_path):
            return False
        self._saved_generation = self.generation
        return True

    def clear_copy(self):
        """Progetto salvato o sostituito: la copia di recupero non serve piu'."""
        self.session.clear()
        self._saved_generation = self.generation

    def close(self):
        """Chiusura normale della finestra: la copia di recupero si toglie."""
        self._timer.stop()
        self.session.close()

    # ------------------------------------------------------------ recupero

    def offer_recovery(self):
        """All'avvio: se una sessione precedente si e' chiusa male lasciando
        modifiche non salvate, propone di recuperarle (la piu' recente; le
        altre al prossimo avvio)."""
        prune_staging_audio()           # prima di toccare le copie: i file che nominano restano
        if self._offer_project():
            self._offer_take()

    def _offer_project(self) -> bool:
        """La copia del progetto; False se si e' rimandata la scelta (anche
        la ripresa interrotta aspetta: va in quel progetto)."""
        candidates = find_recoverable()
        if not candidates:
            return True
        cand = candidates[0]
        when = time.strftime("%d/%m/%Y %H:%M", time.localtime(cand.saved_at))
        name = cand.project_name or tr("Nuovo progetto")
        if cand.original_path:
            where = tr("File del progetto: {path}", path=cand.original_path)
        else:
            where = tr("Il progetto non era mai stato salvato.")
        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle(tr("Recupero del progetto"))
        box.setText(tr("L'ultima volta SoundText non si è chiuso normalmente."))
        box.setInformativeText(
            tr("C'è una copia di recupero del progetto «{name}» con le modifiche non salvate "
               "(salvata automaticamente il {when}).\n{where}\n\nVuoi recuperarla?",
               name=name, when=when, where=where))
        recover_btn = box.addButton(tr("Recupera"), QMessageBox.AcceptRole)
        discard_btn = box.addButton(tr("Elimina la copia"), QMessageBox.DestructiveRole)
        box.addButton(tr("Decidi dopo"), QMessageBox.RejectRole)
        box.setDefaultButton(recover_btn)
        box.exec()
        clicked = box.clickedButton()
        if clicked is discard_btn:
            cand.discard()
            return True
        return clicked is recover_btn and self.recover(cand)

    def _offer_take(self):
        """Una ripresa rimasta su disco da una registrazione interrotta
        (core.take_recovery): la piu' recente, le altre al prossimo avvio."""
        takes = find_lost_takes()
        if not takes:
            return
        take = takes[0]
        seconds = int(take.seconds)
        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle(tr("Recupero di una registrazione"))
        box.setText(tr("SoundText si è chiuso durante una registrazione, ma l'audio è stato salvato."))
        box.setInformativeText(
            tr("Traccia «{track}» del progetto «{name}», {length} ({when}).\n\nVuoi recuperarla?",
               track=take.track_name, name=take.project_name or tr("Nuovo progetto"),
               length=f"{seconds // 60:02d}:{seconds % 60:02d}",
               when=time.strftime("%d/%m/%Y %H:%M", time.localtime(take.saved_at))))
        recover_btn = box.addButton(tr("Recupera"), QMessageBox.AcceptRole)
        discard_btn = box.addButton(tr("Elimina la registrazione"), QMessageBox.DestructiveRole)
        box.addButton(tr("Decidi dopo"), QMessageBox.RejectRole)
        box.setDefaultButton(recover_btn)
        box.exec()
        clicked = box.clickedButton()
        if clicked is discard_btn:
            take.discard()
        elif clicked is recover_btn:
            self.recover_take(take)

    def recover_take(self, take) -> bool:
        """Mette la ripresa nella sua traccia audio, al punto da cui si
        registrava. Se il progetto non e' quello aperto e il suo file c'e'
        ancora lo apre prima; se la traccia non c'e' la crea. La copia si
        toglie solo quando la clip e' nel progetto."""
        window = self.window
        original = take.original_path
        if original and os.path.isfile(original) and window.current_path != original:
            if not window.open_path(original):
                return False
        try:
            clip = take.save(target_audio_dir(window.current_path))
        except Exception as e:
            QMessageBox.critical(window, tr("Recupero di una registrazione"),
                                 tr("La registrazione non si può recuperare:\n{e}", e=e))
            return False
        project = window.project
        track = project.find_track(take.track_name)
        if track is None or not track.is_audio:
            name, n = take.track_name, 2
            while project.find_track(name) is not None:
                name, n = f"{take.track_name} {n}", n + 1
            track = project.add_audio_track(name)
            window.refresh_mixer()
        window._add_recorded_clip(track, clip, take.input_profile, take.input_channels)
        self.save_now()
        take.discard()
        return True

    def recover(self, cand) -> bool:
        """Apre la copia di recupero cand al posto del progetto corrente,
        come progetto con modifiche non salvate (Salva scrive sul file
        originale, se c'era)."""
        window = self.window
        if not window._confirm_discard_unsaved():
            return False
        try:
            project = cand.load()
        except Exception as e:
            QMessageBox.critical(window, tr("Recupero del progetto"),
                                 tr("La copia di recupero non si può aprire:\n{e}", e=e))
            return False
        original = cand.original_path if cand.original_path and os.path.isdir(
            os.path.dirname(cand.original_path)) else None
        # le righe saltate del file originale non sono nella copia: Salva deve chiedere conferma come dopo Apri
        try:
            has_skipped_lines = bool(original) and bool(load_project_file(original).skipped_lines)
        except Exception:
            has_skipped_lines = False           # il file non c'e' piu' o non si legge
        title = os.path.basename(original) if original else (project.name or tr("Nuovo progetto"))
        window._replace_project(project, path=original, title=tr("{title} (recuperato)", title=title),
                                status_msg=tr("Progetto recuperato: salvalo per conservare le modifiche."),
                                status_timeout=10000)
        window._file_has_skipped_lines = has_skipped_lines
        cand.discard()
        # Recuperato ma non ancora salvato: resta "modificato", e la copia
        # passa subito a questa sessione (se si chiudesse male di nuovo).
        window._dirty = True
        self.changed()
        self.save_now()
        return True
