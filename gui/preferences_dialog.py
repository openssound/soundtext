"""«Preferenze»: le regolazioni generali, ognuna in una scheda. Ogni voce di menu apre la sua: Umanizza, Metronomo,
Volume di sintesi, Slide nell'import MIDI, Cache su disco. Tutto vale subito, senza un OK: il pulsante e' solo «Chiudi»."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QTabWidget, QVBoxLayout, QWidget,
)

from core import disk_cache
from core import settings as app_settings
from core.i18n import tr
from core.metronome_sounds import SOUND_PRESETS
from core.playback import set_shared_synth_gain
from .dialog_style import MARGIN, SPACING, explain


def format_size(size: int) -> str:
    if size >= 1024 ** 3:
        return f"{size / 1024 ** 3:.1f} GB"
    if size >= 1024 ** 2:
        return f"{size / 1024 ** 2:.0f} MB"
    if size >= 1024:
        return f"{size / 1024:.0f} kB"
    return f"{size} B"


class _Page(QWidget):
    """Una scheda: la frase in cima, poi i controlli. 'owner' e' la finestra principale."""

    def __init__(self, owner, text: str, more: str = ""):
        super().__init__()
        self.owner = owner
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        self.column.setSpacing(SPACING)
        self.column.addWidget(explain(text, more))
        self.form = QFormLayout()
        self.form.setVerticalSpacing(SPACING)
        self.column.addLayout(self.form)

    def _slider(self, name: str, low: int, high: int, value: int, changed):
        """Un cursore con il suo valore scritto accanto: ritorna (cursore, etichetta)."""
        row = QHBoxLayout()
        self.form.addRow(name, row)
        slider = QSlider(Qt.Horizontal)
        slider.setRange(low, high)
        slider.setValue(value)
        slider.setAccessibleName(name.rstrip(": "))
        label = QLabel()
        label.setFixedWidth(44)
        row.addWidget(slider)
        row.addWidget(label)
        slider.valueChanged.connect(changed)
        return slider, label


class HumanizePage(_Page):
    """L'intensita' della variazione casuale di tempo e forza in riproduzione (core.midi_export). Se sta suonando con
    Umanizza acceso, l'ascolto riparte con il valore nuovo, come per un volume (owner._on_mixer_changed)."""

    def __init__(self, owner):
        super().__init__(
            owner, tr("A ogni ascolto cambia di poco il tempo e la forza delle note, come un musicista vero."),
            tr("Aggiunge una piccola variazione casuale a timing e velocity delle note "
               "(solo velocity per la batteria), diversa ad ogni riproduzione — nessuna "
               "impostazione fissa da riprodurre identica ogni volta, come un musicista "
               "vero. Si attiva/disattiva con la casella \"Umanizza\" in toolbar."))
        value = app_settings.get_humanize_amount()
        self.amount_slider, self.amount_value_label = self._slider(tr("Intensità:"), 0, 100, value, self._changed)
        self.amount_value_label.setText(f"{value}%")
        self.column.addStretch(1)

    def _changed(self, value):
        app_settings.set_humanize_amount(value)
        self.amount_value_label.setText(f"{value}%")
        if self.owner.humanize_checkbox.isChecked():
            self.owner._on_mixer_changed(None)


class MetronomePage(_Page):
    """Suono e volume del click, aggiornati subito nel motore di chi apre la finestra (owner.metronome_engine)."""

    def __init__(self, owner):
        super().__init__(owner, tr("Il click che batte il tempo mentre suoni o registri."))
        self.sound_combo = QComboBox()
        for name in sorted(SOUND_PRESETS.keys()):
            self.sound_combo.addItem(tr(name), name)      # testo tradotto, dato = nome salvato
        self.sound_combo.setCurrentIndex(max(0, self.sound_combo.findData(app_settings.get_metronome_sound())))
        self.sound_combo.currentIndexChanged.connect(self._sound_changed)
        self.form.addRow(tr("Suono:"), self.sound_combo)
        value = app_settings.get_metronome_volume()
        self.volume_slider, self.volume_value_label = self._slider(tr("Volume:"), 0, 100, value, self._volume_changed)
        self.volume_value_label.setText(f"{value}%")
        self.test_btn = QPushButton(tr("▶ Prova"))
        self.test_btn.setAutoDefault(False)
        self.test_btn.setToolTip(tr("Riproduce un click di accento seguito da un click normale, "
                                    "con le impostazioni correnti."))
        self.test_btn.clicked.connect(self._test)
        self.column.addWidget(self.test_btn, 0, Qt.AlignLeft)
        self.column.addStretch(1)

    def _sound_changed(self, _index):
        app_settings.set_metronome_sound(self.sound_combo.currentData())
        self.owner.metronome_engine.reload_sounds()

    def _volume_changed(self, value):
        app_settings.set_metronome_volume(value)
        self.volume_value_label.setText(f"{value}%")
        self.owner.metronome_engine.reload_sounds()

    def _test(self):
        self.owner.metronome_engine.preview()


class SynthVolumePage(_Page):
    """Il guadagno che fluidsynth applica PRIMA di scrivere il WAV (core.playback): troppo alto, un brano denso satura."""

    def __init__(self, owner):
        super().__init__(
            owner, tr("Abbassalo se nei passaggi più densi senti crepitii o distorsione. Il valore predefinito è 0.90."),
            tr("Guadagno applicato dal sintetizzatore prima del rendering. Troppo alto "
               "può saturare il segnale nei passaggi più densi (più strumenti/percussioni "
               "insieme), sentito come un crepitio/distorsione anche con un impianto audio "
               "perfettamente funzionante — non è un problema di driver audio. Predefinito: 0.90."))
        value = round(app_settings.get_playback_gain() * 100)
        self.gain_slider, self.gain_value_label = self._slider(tr("Volume:"), 10, 200, value, self._changed)
        self.gain_value_label.setText(f"{value / 100:.2f}")
        self.column.addStretch(1)

    def _changed(self, value):
        gain = value / 100
        app_settings.set_playback_gain(gain)
        self.gain_value_label.setText(f"{gain:.2f}")
        set_shared_synth_gain(gain)


class MidiImportPage(_Page):
    """Con "Slide" spuntato l'import usa una soglia piu' sensibile per riconoscere i pitch bend come slide
    (core.midi_convert.analyze_midi, min_bend_semitones): utile per la slide guitar, i cui bend brevi restano appena
    sopra il semitono."""

    def __init__(self, owner):
        super().__init__(owner, tr("Come si leggono i file MIDI: vale dal prossimo che importi."))
        self.slide_check = QCheckBox(tr("Riconosci anche gli slide più piccoli"))
        self.slide_check.setToolTip(
            tr("Se spuntato, l'import MIDI riconosce come slide anche i pitch bend più piccoli "
               "(tipici della slide guitar) e permette di regolare la soglia."))
        self.slide_check.setChecked(app_settings.get_midi_import_slide_sensitive())
        self.form.addRow(self.slide_check)
        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(app_settings.MIDI_IMPORT_SLIDE_THRESHOLD_MIN,
                                     app_settings.MIDI_IMPORT_SLIDE_THRESHOLD_MAX)
        self.threshold_spin.setSingleStep(0.05)
        self.threshold_spin.setDecimals(2)
        self.threshold_spin.setSuffix(" " + tr("semitoni"))
        self.threshold_spin.setValue(app_settings.get_midi_import_slide_threshold())
        self.threshold_spin.setToolTip(
            tr("Ampiezza minima del bend per diventare uno slide. Più bassa = più slide "
               "(ma anche più rischio di scambiare per slide un'espressione del pitch wheel). "
               "Vale solo per i canali con sensibilità del pitch bend ampia; su quelli stretti "
               "la soglia di sempre è già più bassa."))
        self.threshold_spin.setEnabled(self.slide_check.isChecked())
        self.form.addRow(tr("Soglia:"), self.threshold_spin)
        self.curve_check = QCheckBox(tr("Bottleneck: curva esatta del pitch bend"))
        self.curve_check.setToolTip(
            tr("Le note si importano senza slide e il pitch bend diventa la sua curva vera, con "
               "un'automazione bend= in una voce parallela: segue anche i movimenti fra due semitoni "
               "e quelli dentro la stessa nota (bottleneck, slide guitar). Il testo è più lungo."))
        self.curve_check.setChecked(app_settings.get_midi_import_bend_curve())
        self.form.addRow(self.curve_check)
        self.rhythm_check = QCheckBox(tr("Ritmo fedele all'esecuzione (trentaduesimi)"))
        self.rhythm_check.setToolTip(
            tr("Usa i trentaduesimi in ogni battito in cui spiegano gli attacchi meglio dei "
               "sedicesimi: un brano suonato dal vivo resta più vicino all'esecuzione, ma il testo "
               "cambia griglia più spesso."))
        self.rhythm_check.setChecked(app_settings.get_midi_import_fine_rhythm())
        self.form.addRow(self.rhythm_check)
        self.slide_check.toggled.connect(self.threshold_spin.setEnabled)
        self.slide_check.toggled.connect(app_settings.set_midi_import_slide_sensitive)
        self.threshold_spin.valueChanged.connect(app_settings.set_midi_import_slide_threshold)
        self.curve_check.toggled.connect(app_settings.set_midi_import_bend_curve)
        self.rhythm_check.toggled.connect(app_settings.set_midi_import_fine_rhythm)
        self.column.addStretch(1)


class DiskCachePage(_Page):
    """Lo spazio occupato dai rendering salvati (core.disk_cache), del progetto aperto e di tutti. Svuotarli non toglie
    niente del brano: si rifanno al prossimo ascolto."""

    def __init__(self, owner):
        super().__init__(
            owner, tr("Qui sta l'audio già calcolato, per riascoltarlo subito. Svuotare la cache non toglie niente dal brano."),
            tr("I rendering delle tracce con effetti, degli strumenti plugin e dei time-stretch si "
               "salvano accanto al progetto, per riascoltarlo senza ricalcolare. Svuotare la cache "
               "non toglie niente del brano: si ricalcola al prossimo ascolto."))
        self.project_label = QLabel()
        self.total_label = QLabel()
        self.limit_label = QLabel()
        self.form.addRow(tr("Questo progetto:"), self.project_label)
        self.form.addRow(tr("Tutti i progetti:"), self.total_label)
        self.form.addRow(tr("Limite complessivo:"), self.limit_label)
        row = QHBoxLayout()
        self.column.addLayout(row)
        self.clear_project_button = QPushButton(tr("Svuota la cache di questo progetto"))
        self.clear_project_button.clicked.connect(self._clear_project)
        self.clear_all_button = QPushButton(tr("Svuota tutte le cache"))
        self.clear_all_button.clicked.connect(self._clear_all)
        for button in (self.clear_project_button, self.clear_all_button):
            button.setAutoDefault(False)
            row.addWidget(button)
        row.addStretch(1)
        self.column.addStretch(1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()                         # si misura il disco solo quando la scheda si guarda

    def refresh(self):
        directory = disk_cache.cache_dir()
        self.project_label.setText(format_size(disk_cache.dir_size(directory)) if directory
                                   else tr("nessuna (progetto non salvato)"))
        self.clear_project_button.setEnabled(bool(directory))
        self.total_label.setText(format_size(disk_cache.total_size()))
        self.limit_label.setText(format_size(disk_cache.global_limit()))

    @staticmethod
    def _release_files():
        """Le cache in memoria tengono mappati i file letti dal disco: su
        Windows un file mappato non si cancella. Si lasciano prima."""
        import gc
        from core.memory import clear_memory_caches
        disk_cache.wait_writes(5.0)
        clear_memory_caches()
        gc.collect()

    def _clear_project(self):
        self._release_files()
        disk_cache.clear()
        self.refresh()

    def _clear_all(self):
        self._release_files()
        disk_cache.clear_all()
        self.refresh()


HUMANIZE, METRONOME, SYNTH_VOLUME, MIDI_IMPORT, DISK_CACHE = "humanize", "metronome", "volume", "midi", "cache"


class PreferencesDialog(QDialog):
    def __init__(self, owner, tab: str = HUMANIZE):
        super().__init__(owner)
        self.setWindowTitle(tr("Preferenze"))
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.tabs.setUsesScrollButtons(False)  # larga quanto serve: le schede si vedono tutte
        layout.addWidget(self.tabs, 1)
        self.pages = {}
        for key, name, page in (
                (HUMANIZE, tr("Umanizza"), HumanizePage), (METRONOME, tr("Metronomo"), MetronomePage),
                (SYNTH_VOLUME, tr("Volume di sintesi"), SynthVolumePage),
                (MIDI_IMPORT, tr("Import MIDI"), MidiImportPage), (DISK_CACHE, tr("Cache su disco"), DiskCachePage)):
            self.pages[key] = page(owner)
            self.tabs.addTab(self.pages[key], name)
        self.tabs.setCurrentWidget(self.pages[tab])
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.accept)
        layout.addWidget(buttons)
