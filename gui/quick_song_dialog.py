"""
«Un brano in 60 secondi» (core.quicksong): genere, atmosfera e durata, e un brano completo, scritto in box (uno per
sezione e per traccia), si ascolta e, con «Crea il brano», diventa il progetto. Con «Dettagli» si scelgono anche
tonalita', tempo, metrica, forma, organico, melodia, finale, modulazione, densita', un giro di accordi scritto a mano e
il seme: con le stesse scelte e lo stesso seme esce lo stesso brano, come sul telefono (SoundText Mobile).
"""

import logging
import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QScrollArea, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from core import varianti
from core.i18n import tr
from core.playback import PlaybackEngine
from core.project_io import parse_project_text
from core.quicksong import quick_choices, quick_song
from gui.dialog_style import Disclosure, explain, primary
from gui.song_position import SongPosition


def _clock(seconds: float) -> str:
    seconds = int(round(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


class QuickSongDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Un brano in 60 secondi"))
        self.resize(980, 700)
        self.choices = quick_choices()
        self.song = None                   # l'ultimo brano composto (il dizionario di quick_song)
        self._seed = None                  # None: un seme nuovo a ogni brano
        self._recalled_density = (None, None)   # posizione del cursore e ricchezza del brano ripreso (vedi _recall)
        self._daily_seed = None            # il seme del brano del giorno, usato una volta (vedi _daily)
        self._formation_dialog = None
        self._playback = PlaybackEngine()

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        layout.addLayout(top)
        top.addWidget(explain(tr("Scegli un genere, un'atmosfera e una durata: il brano si scrive da solo, "
                                 "in sezioni che poi puoi cambiare.")), 1)
        self.surprise_btn = QPushButton(tr("Sorprendimi"))
        self.surprise_btn.setToolTip(tr("Una combinazione di genere e atmosfera scelta a caso."))
        self.surprise_btn.clicked.connect(self._surprise)
        self.daily_btn = QPushButton(tr("Brano del giorno"))
        self.daily_btn.setToolTip(tr("Genere, atmosfera e seme di oggi: lo stesso brano per tutti, sul computer e sul telefono."))
        self.daily_btn.clicked.connect(self._daily)
        top.addWidget(self.surprise_btn)
        top.addWidget(self.daily_btn)
        columns = QHBoxLayout()
        layout.addLayout(columns, 1)
        genre_box = QGroupBox(tr("1. Il genere"))
        genre_side = QVBoxLayout(genre_box)
        self.genre_filter = QLineEdit()
        self.genre_filter.setPlaceholderText(tr("Cerca un genere"))
        self.genre_filter.setAccessibleName(tr("Cerca un genere"))
        self.genre_filter.textChanged.connect(self._filter_genres)
        genre_side.addWidget(self.genre_filter)
        self.genre_list = QListWidget()
        self.genre_list.setAccessibleName(tr("Genere"))
        for genre in self.choices["genres"]:
            item = QListWidgetItem(genre["label"])
            item.setData(Qt.UserRole, genre["value"])
            self.genre_list.addItem(item)
        self.genre_list.setCurrentRow(0)
        self.genre_list.currentRowChanged.connect(self._genre_changed)
        genre_side.addWidget(self.genre_list, 1)
        columns.addWidget(genre_box, 1)

        choices_box = QGroupBox(tr("2. Come lo vuoi"))
        side = QVBoxLayout(choices_box)
        form = QFormLayout()
        side.addLayout(form)
        self.mood_combo = QComboBox()
        form.addRow(tr("Atmosfera:"), self.mood_combo)
        self.duration_combo = QComboBox()
        for d in self.choices["durations"]:
            self.duration_combo.addItem(d["label"], d["value"])
        self.duration_combo.setCurrentIndex(3)             # 1 minuto
        form.addRow(tr("Durata:"), self.duration_combo)
        # la formazione: gli strumenti scelti uno per uno (core.quick_formation); senza, vale l'organico della ricetta
        self.formation = []
        formation_row = QHBoxLayout()
        form.addRow(tr("Formazione:"), formation_row)
        self.formation_button = QPushButton(tr("Formazione..."))
        self.formation_button.setToolTip(tr("Apre l'elenco di tutti gli strumenti: spunti quelli che devono suonare nel brano."))
        self.formation_button.clicked.connect(self.choose_formation)
        formation_row.addWidget(self.formation_button)
        self.formation_label = QLabel("")
        self.formation_label.setWordWrap(True)
        formation_row.addWidget(self.formation_label, 1)

        self.detail_box = QScrollArea()        # le scelte sono tante: scorrono, e la finestra non cresce
        self.detail_box.setWidgetResizable(True)
        self.detail_box.setFrameShape(QScrollArea.NoFrame)
        self.detail_box.setMinimumHeight(150)
        holder = QWidget()
        self.detail_box.setWidget(holder)
        detail = QFormLayout(holder)
        detail.setContentsMargins(0, 0, 8, 0)
        self.key_combo = QComboBox()
        self.key_combo.addItem(tr("della ricetta"), "")
        for key in self.choices["keys"]:
            for suffix, label in (("", key), ("m", key + "m")):
                self.key_combo.addItem(label, key + suffix)
        detail.addRow(tr("Tonalità:"), self.key_combo)
        self.bpm_spin = QSpinBox()
        self.bpm_spin.setRange(0, 240)
        self.bpm_spin.setSpecialValueText(tr("automatico"))
        detail.addRow(tr("Tempo (BPM):"), self.bpm_spin)
        self.meter_combo = self._combo(self.choices["meters"], tr("della ricetta"))
        detail.addRow(tr("Metrica:"), self.meter_combo)
        self.form_combo = self._combo([(f["value"], f["label"]) for f in self.choices["forms"]], tr("della ricetta"))
        detail.addRow(tr("Forma:"), self.form_combo)
        self.ensemble_combo = self._combo([(e["value"], e["label"]) for e in self.choices["ensembles"]], tr("della ricetta"))
        detail.addRow(tr("Organico:"), self.ensemble_combo)
        self.melody_combo = self._combo([(m["value"], m["label"]) for m in self.choices["melodies"]], tr("della ricetta"))
        detail.addRow(tr("Melodia:"), self.melody_combo)
        self.ending_combo = self._combo([(e["value"], e["label"]) for e in self.choices["endings"]], tr("della ricetta"))
        detail.addRow(tr("Finale:"), self.ending_combo)
        self.energy_combo = self._combo([(e["value"], e["label"]) for e in self.choices["energies"]], tr("della ricetta"))
        detail.addRow(tr("Energia del brano:"), self.energy_combo)
        self.modulation_check = QCheckBox(tr("L'ultimo ritornello sale di un tono"))
        detail.addRow("", self.modulation_check)
        self.density = QSlider(Qt.Horizontal)
        self.density.setRange(0, 100)
        self.density.setValue(50)
        self.density.setToolTip(tr("A sinistra più semplice, a destra più ricco."))
        self.density.setAccessibleName(tr("Densità (più semplice - più ricco)"))
        detail.addRow(tr("Densità:"), self.density)
        self.human = QSlider(Qt.Horizontal)
        self.human.setRange(0, 100)
        self.human.setValue(100)
        self.human.setToolTip(tr("0 = tutte le note esattamente sulla griglia; 100 = il micro-tempo dello stile (per esempio il rullante un po' indietro nel funk)."))
        self.human.setAccessibleName(tr("Umano (griglia esatta - micro-tempo dello stile)"))
        detail.addRow(tr("Umano:"), self.human)
        self.swing = QSlider(Qt.Horizontal)
        self.swing.setRange(49, 75)
        self.swing.setValue(49)
        self.swing.setToolTip(tr("Lo swing di melodia, accompagnamento e basso. Tutto a sinistra: quello del genere (jazz, blues, swing, rock'n'roll, soul, funk, lo-fi). 50 = ottavi dritti, 66 = terzinato."))
        self.swing.setAccessibleName(tr("Swing (del genere - 50 dritto - 66 terzinato)"))
        detail.addRow(tr("Swing:"), self.swing)
        self.loop_check = QCheckBox(tr("Un loop senza fine"))
        detail.addRow("", self.loop_check)
        self.second_voice_check = QCheckBox(tr("Seconda voce in terze nell'ultimo ritornello"))
        detail.addRow("", self.second_voice_check)
        self.compact_check = QCheckBox(tr("Testo compatto (battute e pattern)"))
        self.compact_check.setChecked(True)
        detail.addRow("", self.compact_check)
        self.chords_edit = QLineEdit()
        self.chords_edit.setPlaceholderText("Am F C G")
        detail.addRow(tr("Parto da un giro scritto:"), self.chords_edit)
        self.seed_spin = QSpinBox()
        self.seed_spin.setRange(0, 2 ** 31 - 1)
        self.seed_spin.setSpecialValueText(tr("nuovo ogni volta"))
        detail.addRow(tr("Seme:"), self.seed_spin)
        # i cinque numeri del codice (core.varianti), accanto al seme
        numbers = QHBoxLayout()
        detail.addRow(tr("Varianti:"), numbers)
        self.variant_spins = []
        for tip in (tr("Forma: l'ordine delle sezioni"), tr("Accompagnamento e basso: un'altra figura"),
                    tr("Batteria: un altro ritmo"), tr("Strumenti e giri di accordi"), tr("Tema: un'altra melodia")):
            spin = QSpinBox()
            spin.setFixedWidth(60)
            spin.setToolTip(tip + "\n" + tr("0 = sceglie il seme"))
            spin.setAccessibleName(tip)
            self.variant_spins.append(spin)
            numbers.addWidget(spin)
        self.recall_btn = QPushButton(tr("Riprendi dal brano"))
        self.recall_btn.setToolTip(tr("Scrive qui il codice del brano appena composto: cambia un numero solo e ricomponi."))
        self.recall_btn.clicked.connect(self._recall)
        self.recall_btn.setEnabled(False)
        numbers.addStretch(1)
        detail.addRow("", self.recall_btn)
        for combo in holder.findChildren(QComboBox):
            combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(14)
        self.detail_check = Disclosure(self.detail_box, [
            self.key_combo, self.bpm_spin, self.meter_combo, self.form_combo, self.ensemble_combo, self.melody_combo, self.ending_combo,
            self.energy_combo, self.modulation_check, self.density, self.human, self.swing, self.loop_check, self.second_voice_check,
            self.compact_check, self.chords_edit, self.seed_spin] + self.variant_spins, tr("Dettagli"))
        self.set_formation([])
        detail_row = QHBoxLayout()
        side.addLayout(detail_row)
        detail_row.addWidget(self.detail_check)
        detail_row.addStretch(1)
        side.addWidget(self.detail_box, 1)
        side.addStretch(0)
        columns.addWidget(choices_box, 2)

        listen_box = QGroupBox(tr("3. Ascolta"))
        listen = QVBoxLayout(listen_box)
        row = QHBoxLayout()
        listen.addLayout(row)
        self.make_btn = QPushButton(tr("▶ Componi e ascolta"))
        self.make_btn.setToolTip(tr("Ogni volta un brano nuovo con le stesse scelte; con un seme scritto nei Dettagli, sempre lo stesso."))
        self.make_btn.clicked.connect(self._make_or_stop)
        row.addWidget(self.make_btn)
        self.replay_btn = QPushButton(tr("Riascolta"))
        self.replay_btn.setToolTip(tr("Suona di nuovo, dall'inizio, il brano appena composto."))
        self.replay_btn.setEnabled(False)
        self.replay_btn.clicked.connect(self._replay)
        row.addWidget(self.replay_btn)
        self.position = SongPosition(self._playback)
        self.position.listening_changed.connect(self._listening_changed)
        row.addWidget(self.position, 1)

        self.summary = QLabel("")
        self.summary.setWordWrap(True)
        self.summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
        listen.addWidget(self.summary)

        # i suoni consigliati (core.sound_advice): si mostrano dopo aver composto, non cambiano niente da soli
        self._advice = None
        from core.sound_advice import forget_installed, prefetch
        forget_installed()                 # gli strumenti SFZ si cercano di nuovo a ogni apertura (anche quelli messi a mano),
        prefetch()                         # in background mentre si sceglie il genere: comporre non ferma la finestra
        self.sounds_label = QLabel("")
        self.sounds_label.setWordWrap(True)
        self.sounds_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        listen.addWidget(self.sounds_label)
        sounds = QHBoxLayout()
        listen.addLayout(sounds)
        self.sfz_check = QCheckBox(tr("Usa gli strumenti campionati già scaricati"))
        self.sfz_check.setToolTip(tr("Le tracce indicate suonano con lo strumento SFZ invece che col SoundFont "
                                     "(si cambia poi dal mixer, come ogni strumento plugin)."))
        from core.settings import get_quick_song_sfz
        self.sfz_check.setChecked(get_quick_song_sfz())
        self.sfz_check.toggled.connect(self._sfz_toggled)
        self.use_soundfont_btn = QPushButton(tr("Usa il SoundFont completo"))
        self.use_soundfont_btn.clicked.connect(self._use_soundfont)
        self.download_btn = QPushButton(tr("Scarica e installa..."))
        self.download_btn.setToolTip(tr("Apre «Scarica e installa» con i suoni consigliati già spuntati."))
        self.download_btn.clicked.connect(self._download)
        for w in (self.sfz_check, self.use_soundfont_btn, self.download_btn):
            sounds.addWidget(w)
        sounds.addStretch(1)
        layout.addWidget(listen_box)
        self._update_sounds()

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("Crea il brano"))
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(False)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        for button in self.findChildren(QPushButton):      # Invio nella ricerca non deve premere un pulsante a caso
            button.setAutoDefault(False)
        self._genre_changed(0)
        self.detail_check.settle()
        primary(self.make_btn)                 # il passo da fare adesso; composto il brano, lo diventa «Crea il brano»

    # ---- campi

    @staticmethod
    def _combo(items, blank):
        combo = QComboBox()
        if blank is not None:
            combo.addItem(blank, "")
        for item in items:
            value, label = item if isinstance(item, tuple) else (item, item)
            combo.addItem(label, value)
        return combo

    def _genre(self) -> str:
        item = self.genre_list.currentItem()
        return item.data(Qt.UserRole) if item else "pop"

    def _filter_genres(self, text: str):
        """Mostra solo i generi che contengono le parole scritte; se quello scelto sparisce, si sceglie il primo che resta."""
        words = text.casefold().split()
        found = []
        for row in range(self.genre_list.count()):
            item = self.genre_list.item(row)
            hit = all(w in item.text().casefold() for w in words)
            item.setHidden(not hit)
            if hit:
                found.append(row)
        if found and self.genre_list.currentRow() not in found:
            self.genre_list.setCurrentRow(found[0])

    def choose_formation(self):
        """Il bottone «Formazione»: l'elenco di tutti gli strumenti con una casella ciascuno."""
        from .quick_formation_dialog import FormationDialog
        dlg = FormationDialog(self, self.formation)
        self._formation_dialog = dlg           # per i test
        if dlg.exec() == QDialog.Accepted:
            self.set_formation(dlg.selected())

    def set_formation(self, instruments):
        """Gli strumenti scelti ([] = l'organico della ricetta): il bottone dice quali sono, e l'organico si spegne."""
        self.formation = list(instruments)
        if self.formation:
            from core import quick_formation
            try:
                parts, _left_out = quick_formation.assign(self.formation)
                self.formation_label.setText(quick_formation.describe(parts))
            except ValueError as e:
                self.formation_label.setText("✗ " + str(e))
        else:
            self.formation_label.setText(tr("della ricetta"))
        self.ensemble_combo.setEnabled(not self.formation)
        self.ensemble_combo.setToolTip(tr("Con una formazione scelta non serve: suonano gli strumenti della formazione.")
                                       if self.formation else "")

    def _genre_changed(self, _row):
        data = next(g for g in self.choices["genres"] if g["value"] == self._genre())
        labels = {m["value"]: m["label"] for m in self.choices["moods"]}
        previous = self.mood_combo.currentData()
        self.mood_combo.clear()
        for mood in data["moods"]:
            self.mood_combo.addItem(labels[mood], mood)
        i = self.mood_combo.findData(previous)
        self.mood_combo.setCurrentIndex(max(0, i))
        for spin, most in zip(self.variant_spins, varianti.counts(self._genre())):
            spin.setMaximum(most)
            spin.setEnabled(most > 0)

    def options(self) -> dict:
        """Le scelte per core.quicksong.quick_song."""
        o = {"genre": self._genre(), "mood": self.mood_combo.currentData(), "duration": self.duration_combo.currentData()}
        if self.formation:
            o["formation"] = list(self.formation)
        self._seed = None
        detailed = self.detail_check.isChecked() or self.detail_check.changed() > 0        # da chiusi valgono se cambiati: il pulsante lo dice
        if detailed:
            if self.key_combo.currentData():
                o["key"] = self.key_combo.currentData()
            if self.bpm_spin.value():
                o["bpm"] = self.bpm_spin.value()
            for name, combo in (("meter", self.meter_combo), ("form", self.form_combo), ("ensemble", self.ensemble_combo),
                                ("melody", self.melody_combo), ("ending", self.ending_combo),
                                ("energy", self.energy_combo)):
                if combo.currentData():
                    o[name] = combo.currentData()
            o["modulation"] = self.modulation_check.isChecked()
            position, exact = self._recalled_density       # il cursore va a scatti: se non si e' mosso, vale la ricchezza esatta
            o["density"] = exact if position == self.density.value() else self.density.value() / 100.0
            if self.human.value() != 100:
                o["human"] = self.human.value() / 100.0
            if self.swing.value() >= 50:
                o["swing"] = self.swing.value()
            o["loop"] = self.loop_check.isChecked()
            if self.chords_edit.text().strip():
                o["chords"] = self.chords_edit.text().strip()
            if self.seed_spin.value():
                self._seed = self.seed_spin.value()
                o["variants"] = [spin.value() for spin in self.variant_spins]
        if not self.compact_check.isChecked():
            o["compact"] = False
        if detailed and self.second_voice_check.isChecked():
            o["second_voice"] = True
        o["seed"] = self._seed if self._seed is not None else random.randrange(2 ** 31)
        if self._seed is None:
            o["variants"] = "new"                        # un brano nuovo: anche i cinque numeri a caso
        if self._daily_seed is not None:                 # il brano del giorno: solo le scelte di oggi, uguali per tutti
            o = {"genre": o["genre"], "mood": o["mood"], "duration": o["duration"], "seed": self._daily_seed}
            self._daily_seed = None
        return o

    # ---- comporre e ascoltare

    def _make_or_stop(self):
        if self.position.is_listening():
            self._playback.stop()
            self.position.refresh()
        else:
            self.compose(listen=True)

    def _replay(self):
        self._playback.stop()
        self._listen()

    def _listening_changed(self, on: bool):
        self.make_btn.setText(tr("■ Ferma") if on else tr("▶ Componi e ascolta"))
        self.replay_btn.setEnabled(bool(self.song) and not on)

    def compose(self, listen: bool = True):
        self._playback.stop()
        self.position.clear()
        QApplication.setOverrideCursor(Qt.WaitCursor)      # un brano da 10 minuti si compone in parecchi secondi
        try:
            self.song = quick_song(self.options())
        except (ValueError, KeyError) as e:
            self.song = None
            self.summary.setText("✗ " + str(e))
            self.replay_btn.setEnabled(False)
            primary(self.make_btn)
            self.buttons.button(QDialogButtonBox.Ok).setEnabled(False)
            return
        finally:
            QApplication.restoreOverrideCursor()
        s = self.song
        parts = [s["name"], _clock(s["seconds"]), s["key"], f"{s['bpm']} BPM", s["meter"], tr("{n} battute", n=s["bars"])]
        text = " · ".join(str(p) for p in parts) + (f"\n{s['fallback']}" if s.get("fallback") else "")
        if s.get("formation"):
            from core import quick_formation
            text += "\n" + tr("Formazione: {list}", list=quick_formation.describe(
                {p: (s["choices"]["instruments"].get(p) or "") for p in s["parts"] if p in s["choices"]["instruments"]}))
            if s.get("left_out"):
                text += "\n" + tr("Non c'è posto per: {list}", list=", ".join(n.replace("_", " ") for n in s["left_out"]))
        self.summary.setText(text + "\n" + tr("Seme: {seed}", seed=s["code"]))
        self.recall_btn.setEnabled(True)
        self.replay_btn.setEnabled(True)
        primary(self.make_btn, False)
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(True)
        self._update_sounds()
        if listen:
            self._listen()

    def project(self):
        """Il progetto del brano composto, con gli strumenti campionati se la spunta c'e' (None senza brano)."""
        if not self.song:
            return None
        from core.stima_volumi import with_starting_volumes
        project = parse_project_text(with_starting_volumes(self.song["text"]), self.song["name"])      # equilibrato gia' nell'ascolto
        if self.sfz_check.isChecked() and self._advice is not None:
            from core.sound_advice import apply_sfz
            apply_sfz(project, self._advice)
        return project

    def _listen(self):
        if not self.song:
            return
        try:
            project = self.project()
        except Exception as e:                         # un brano che non si legge e' un errore nostro: lo si dice
            QMessageBox.critical(self, tr("Un brano in 60 secondi"), str(e))
            return
        self.position.listen(project, self.song)

    # ---- i suoni consigliati

    def _update_sounds(self):
        """Ricalcola i suoni consigliati per il brano composto (core.sound_advice) e li mostra."""
        from core.sound_advice import describe, sound_advice
        self._advice = None
        if self.song:
            try:
                self._advice = sound_advice(parse_project_text(self.song["text"], self.song["name"]))
            except Exception:                          # i consigli non devono mai impedire di comporre, ma si annota il perche'
                logging.getLogger(__name__).warning("Suoni consigliati non calcolati", exc_info=True)
                self._advice = None
        advice = self._advice
        self.sounds_label.setText("\n".join(describe(advice)) if advice else "")
        self.sounds_label.setVisible(advice is not None)
        self.sfz_check.setVisible(bool(advice and advice.usable))
        self.use_soundfont_btn.setVisible(bool(advice and advice.use_soundfont))
        if advice and advice.use_soundfont:
            import os
            self.use_soundfont_btn.setText(tr("Usa {name}", name=os.path.basename(advice.use_soundfont)))
        self.download_btn.setVisible(bool(advice and advice.download_keys)
                                     and hasattr(self.parent(), "open_download_dialog"))

    def _sfz_toggled(self, on: bool):
        from core.settings import set_quick_song_sfz
        set_quick_song_sfz(on)

    def _use_soundfont(self):
        """Il SoundFont completo gia' scaricato diventa quello generale (come Suoni -> SoundFont)."""
        if not self._advice or not self._advice.use_soundfont:
            return
        self._playback.stop()
        from core.settings import set_soundfont_path
        set_soundfont_path(self._advice.use_soundfont)
        self._update_sounds()

    def _download(self):
        if not self._advice or not hasattr(self.parent(), "open_download_dialog"):
            return
        self._playback.stop()
        self.parent().open_download_dialog(preselect=list(self._advice.download_keys))
        from core.sound_advice import forget_installed, prefetch
        forget_installed()                 # quelli appena scaricati
        prefetch()
        self._update_sounds()

    def _recall(self):
        """Il codice del brano composto torna nei campi: il seme, i cinque numeri, e quello che a Dettagli chiusi aveva scelto il seme."""
        if self.song:
            made = self.song["choices"]
            self.density.setValue(round(made["density"] * 100))
            self._recalled_density = (self.density.value(), made["density"])
            self.modulation_check.setChecked(bool(made.get("modulation")))
            self.seed_spin.setValue(self.song["seed"])
            for spin, value in zip(self.variant_spins, self.song["variants"]):
                spin.setValue(value)

    def _another(self):
        self._seed = None
        self.seed_spin.setValue(0)
        self.compose(listen=True)

    def _daily(self):
        """Il brano del giorno (core.quicksong.quick_daily): genere, atmosfera, durata e seme di oggi, uguali per tutti."""
        from core.quicksong import quick_daily
        daily = quick_daily()
        self.genre_filter.clear()
        genres = self.choices["genres"]
        self.genre_list.setCurrentRow(next((i for i, g in enumerate(genres) if g["value"] == daily["genre"]), 0))
        self.mood_combo.setCurrentIndex(max(0, self.mood_combo.findData(daily["mood"])))
        self.duration_combo.setCurrentIndex(max(0, self.duration_combo.findData(daily["duration"])))
        self.seed_spin.setValue(0)
        self._seed = None
        self._daily_seed = daily["seed"]
        self.compose(listen=True)

    def _surprise(self):
        self.genre_filter.clear()
        genres = self.choices["genres"]
        data = random.choice(genres)
        self.genre_list.setCurrentRow(genres.index(data))
        self.mood_combo.setCurrentIndex(random.randrange(self.mood_combo.count()))
        self.duration_combo.setCurrentIndex(random.randrange(sum(d["value"] <= 240 for d in self.choices["durations"])))   # i brani lunghi solo a richiesta
        self._seed = None
        self.seed_spin.setValue(0)
        self.compose(listen=True)

    def done(self, result):
        self.position.clear()
        self._playback.stop()                          # l'ascolto non continua dopo Ok o Annulla
        super().done(result)
