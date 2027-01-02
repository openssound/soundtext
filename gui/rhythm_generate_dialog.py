"""
Dialoghi "Genera batteria", "Genera basso da accordi", "Genera
accompagnamento"/"Genera riff o melodia": generazione algoritmica (non
basata su IA, vedi core.rhythm_generate) di batteria, basso, accompagnamento
(strumenti polifonici) e riff/melodia (strumenti monofonici), istantanea e
senza dipendenze pesanti. L'anteprima e' sempre rigenerata dal vivo ad ogni
modifica dei controlli, modificabile a mano prima di confermare, come gli
altri dialoghi di importazione dell'app.

Metrica: si usa quella del progetto (Metrica iniziale). La batteria
propone solo gli stili scritti per quella metrica (vedi
core.rhythm_generate.drum_styles_for_meter) e lo segnala se non ce ne sono;
basso e accompagnamento ripetono il disegno su battute della durata giusta.
"""

import dataclasses
import random
import re
from typing import Optional

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QSpinBox, QDialogButtonBox, QMessageBox, QCheckBox, QSlider, QWidget,
)
from PySide6.QtCore import Qt

from core import section_track
from core.accidental_style import styled
from core.instruments import get_instrument
from core.key_detect import detect_key_of_text
from core.model import Project, copy_synth
from core.playback import PlaybackEngine

from core.rhythm_generate import (
    DRUM_STYLES, BASS_STYLES, COMPING_STYLES, RIFF_STYLES, PROGRESSION_STYLES, generate_drum_pattern,
    section_end_bars, track_end_beat, kick_beats_of_track, fit_register, part_registers,
    extract_chords_from_track, generate_bass_from_chords, generate_melodic_line, with_swing, split_swing,
    generate_chord_progression, parse_key, drum_styles_for_meter, INTENSITIES,
    Variability, splice_bars, MELODY_STYLES,
)
from core import user_styles
from core.notation import NotationError, validate_track_text
from .highlighter import NotationHighlighter
from .play_highlight import PlayHighlighter
from .selection_actions import handle_selection_context_menu
from .voicing_picker import NotationEditor
from core.i18n import tr
from core.generate_labels import generator_labels
from core.rhythm_generate import project_bar_beats  # noqa: F401  (lo importano altre finestre da qui)

def chord_source_tracks(project: Project, exclude_track_name: Optional[str] = None) -> list:
    """Le sorgenti di accordi per basso, accompagnamento e melodia:
    [(etichetta, sorgente)], dove la sorgente e' il testo di una traccia di
    note o, per una traccia audio con delle clip, un
    core.audio_track_notation.AudioChordSource (accordi riconosciuti dal
    suono, solo quando la si sceglie). Le tracce audio vengono dopo."""
    from core.audio_track_notation import AudioChordSource, audio_tracks_with_clips
    sources = [(t.name, t.text) for t in project.tracks if not t.is_audio and t.name != exclude_track_name]
    sources += [(tr("{name} (audio)", name=t.name), AudioChordSource(project, t))
                for t in audio_tracks_with_clips(project, exclude_track_name)]
    return sources


def _chords_of_source(dialog, name: str, source):
    """(accordi [ChordSpan], testo da cui stimare la tonalita') della
    sorgente scelta. Una traccia audio si analizza la prima volta (qualche
    secondo, con il cursore d'attesa), poi resta in memoria. ValueError con
    il motivo se non ci sono accordi da seguire."""
    if isinstance(source, str):
        chords = extract_chords_from_track(source, dialog.project.patterns, midi_dir=None)
        if not chords:
            raise ValueError(
                tr("La traccia '{source_name}' non contiene accordi da seguire: servono accordi scritti come simbolo (es. Cmaj7) o blocchi [...] di almeno due note; note singole (melodie, arpeggi) non bastano.", source_name=name)
            )
        return chords, source
    from .worker import run_with_wait
    try:
        if source.is_ready():
            chords = source.chords()
        else:                              # la prima volta: qualche secondo, senza bloccare la finestra
            chords = run_with_wait(dialog, tr("Riconosco gli accordi della traccia audio '{name}'...",
                                              name=source.name), source.chords)
        text = source.text()
    except (RuntimeError, OSError) as e:
        raise ValueError(tr("Non riesco ad analizzare la traccia audio '{name}': {error}", name=source.name, error=e))
    if not chords:
        raise ValueError(
            tr("Nella traccia audio '{name}' non ho riconosciuto accordi: serve una parte che suoni "
               "accordi (chitarra ritmica, pianoforte, un brano intero), non una melodia.", name=source.name))
    return chords, text


# Le etichette degli stili stanno in core/generate_labels.py, insieme a
# quelle di SoundText Mobile.
_LABELS = generator_labels()
DRUM_STYLE_LABELS = _LABELS["drums"]
BASS_STYLE_LABELS = _LABELS["bass"]
COMPING_STYLE_LABELS = _LABELS["comping"]
RIFF_STYLE_LABELS = _LABELS["riff"]
PROGRESSION_STYLE_LABELS = _LABELS["progression"]


def user_style_items(kind: str, meter: Optional[str] = None) -> list:
    """[(chiave, etichetta)] degli stili personali del tipo dato (vedi
    core.user_styles), solo quelli della metrica 'meter' se data."""
    items = []
    styles = user_styles.load_user_styles()[kind]
    for name in user_styles.user_style_names(kind):
        if meter is not None and styles[name].get("meter", "4/4") != meter.replace(" ", ""):
            continue
        items.append((user_styles.style_key(name), f"★ {name}"))
    return items


# Preset della variabilita': (chiave, etichetta, (generale, ritmo, note, dinamica) in %).
VARIABILITY_PRESETS = [
    ("faithful", tr("Fedele"), (15, 60, 30, 100)),
    ("musician", tr("Musicista"), (35, 100, 100, 100)),
    ("creative", tr("Creativo"), (75, 100, 100, 100)),
]
ASPECT_LABELS = {
    "rhythm": (tr("Ritmo:"), tr("Giri e ritmi alternativi, fill, anticipi, note o colpi che saltano, "
                         "si allungano o si aggiungono.")),
    "notes": (tr("Note e armonia:"), tr("Varianti del disegno, note di passaggio, salti d'ottava, note "
                                 "fantasma della batteria; nel giro armonico colori e sostituzioni "
                                 "degli accordi.")),
    "dynamics": (tr("Dinamica:"), tr("Velocity diverse colpo per colpo e nota per nota, con gli accenti "
                              "sui tempi forti.")),
}

INTENSITY_LABELS = [
    ("light", tr("Leggera (strofa, intro)")),
    ("normal", tr("Normale")),
    ("full", tr("Piena (ritornello)")),
    ("build", tr("In crescendo")),
]
assert [v for v, _ in INTENSITY_LABELS] == list(INTENSITIES)
KEY_CHOICES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B",
               "Cm", "C#m", "Dm", "Ebm", "Em", "Fm", "F#m", "Gm", "G#m", "Am", "Bbm", "Bm"]
CHORD_DURATION_CHOICES = [(tr("Mezza battuta"), 0.5), (tr("1 battuta"), 1.0), (tr("2 battute"), 2.0)]
assert {v for v, _ in DRUM_STYLE_LABELS} == set(DRUM_STYLES)
assert {v for v, _ in PROGRESSION_STYLE_LABELS} == set(PROGRESSION_STYLES)
assert {v for v, _ in BASS_STYLE_LABELS} == set(BASS_STYLES)
assert {v for v, _ in COMPING_STYLE_LABELS} == set(COMPING_STYLES)
assert {v for v, _ in RIFF_STYLE_LABELS} == set(RIFF_STYLES)


class _GeneratedTrackDialogBase(QDialog):
    """Comune a DrumGenerateDialog/BassGenerateDialog: riga di controlli (a
    cura della sottoclasse, vedi _build_controls) + anteprima con evidenziazione
    sintattica, rigenerata ad ogni modifica, e Ok/Annulla."""

    # Aspetti della variabilita' regolabili nei Dettagli (vedi core.rhythm_generate.Variability).
    VARIABILITY_ASPECTS = ("rhythm", "notes", "dynamics")

    def __init__(self, parent, project, instrument_name, context_label, title, track_name=None):
        super().__init__(parent)
        self.project = project
        self.bar_beats = project_bar_beats(project)
        # Traccia di destinazione (se nota): il suo contenuto attuale non si
        # ascolta nell'anteprima insieme alle altre tracce, per non suonarlo
        # due volte (il testo generato la affianca o la sostituisce).
        self.track_name = track_name
        self._playback = PlaybackEngine()
        self.instrument_name = instrument_name
        self.context_label = context_label
        self.setWindowTitle(title)
        self.resize(640, 480)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            tr("Destinazione: <b>{context_label}</b> (strumento: {instrument_name})", context_label=context_label, instrument_name=instrument_name)
        ))

        controls_row = QHBoxLayout()
        self._build_controls(controls_row)
        controls_row.addStretch(1)
        layout.addLayout(controls_row)
        # Seconda riga: struttura della parte (intensita', fill, finale).
        options_row = QHBoxLayout()
        self._build_options(options_row)
        options_row.addStretch(1)
        layout.addLayout(options_row)

        # Variabilita': 0 = sempre lo stesso risultato per lo stesso stile; piu'
        # in alto il generatore aggiunge variazioni (vedi core.rhythm_generate).
        # Il seme e' fisso finche' non si preme "Nuova variazione": cambiare
        # stile o parametri non fa "saltare" la variazione, e a parita' di
        # controlli il testo e' riproducibile.
        self._seed = random.randrange(2 ** 31)
        # Battute rigenerate a parte: [(prima, ultima, seme)], applicate in
        # ordine sopra il testo generato col seme principale (vedi _compose_text).
        self._overrides = []
        variability_row = QHBoxLayout()
        variability_row.addWidget(QLabel(tr("Variabilità:")))
        self.variability_slider = QSlider(Qt.Horizontal)
        self.variability_slider.setRange(0, 100)
        self.variability_slider.setValue(35)
        self.variability_slider.setFixedWidth(180)
        self.variability_slider.setToolTip(
            tr("0% = a parita' di stile il risultato e' sempre identico. Piu' alta: note fantasma, "
            "cassa extra, giri e fill diversi (batteria); ritmi alternativi battuta per battuta, "
            "note di passaggio verso l'accordo successivo, anticipi sincopati, pause, note tenute "
            "e salti d'ottava (basso, accompagnamento, riff). Il disegno di base dello stile "
            "resta riconoscibile.")
        )
        variability_row.addWidget(self.variability_slider)
        self.variability_label = QLabel("35%")
        self.variability_label.setFixedWidth(38)
        variability_row.addWidget(self.variability_label)
        self.preset_combo = QComboBox()
        for key, label, _values in VARIABILITY_PRESETS:
            self.preset_combo.addItem(label, key)
        self.preset_combo.addItem(tr("Personalizzata"), "custom")
        self.preset_combo.setToolTip(
            tr("Fedele: vicino al disegno dello stile, poche note cambiate.\n"
            "Musicista: variazioni come quelle di un turnista (predefinito).\n"
            "Creativo: molte variazioni, per cercare idee."))
        variability_row.addWidget(self.preset_combo)
        self.reroll_btn = QPushButton(tr("🎲 Nuova variazione"))
        self.reroll_btn.setToolTip(tr("Estrae una nuova variazione con gli stessi controlli."))
        variability_row.addWidget(self.reroll_btn)
        self.details_btn = QPushButton(tr("Dettagli ▸"))
        self.details_btn.setCheckable(True)
        self.details_btn.setProperty("disclosure", True)
        self.details_btn.setToolTip(tr("Quanto della variabilita' va al ritmo, alle note e alla dinamica."))
        variability_row.addWidget(self.details_btn)
        variability_row.addStretch(1)
        layout.addLayout(variability_row)

        # Dettagli: quota della variabilita' per aspetto (ritmo, note, dinamica).
        self.details_widget = QWidget()
        details_row = QHBoxLayout(self.details_widget)
        details_row.setContentsMargins(0, 0, 0, 0)
        self.aspect_sliders = {}
        self.aspect_labels = {}
        for aspect in self.VARIABILITY_ASPECTS:
            label, tooltip = ASPECT_LABELS[aspect]
            details_row.addWidget(QLabel(label))
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 100)
            slider.setValue(100)
            slider.setFixedWidth(110)
            slider.setToolTip(tooltip)
            details_row.addWidget(slider)
            value_label = QLabel("100%")
            value_label.setFixedWidth(38)
            details_row.addWidget(value_label)
            self.aspect_sliders[aspect] = slider
            self.aspect_labels[aspect] = value_label
            slider.valueChanged.connect(self._on_aspect_changed)
        details_row.addStretch(1)
        self.details_widget.setVisible(False)
        layout.addWidget(self.details_widget)
        self.details_btn.toggled.connect(self._toggle_details)
        self.variability_slider.valueChanged.connect(self._on_variability_changed)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_chosen)
        self.reroll_btn.clicked.connect(self._reroll)
        self._sync_preset_combo()

        unsupported = self._unsupported_reason()
        if unsupported:
            layout.addWidget(QLabel(f"<b style='color:#e05555'>{unsupported}</b>"))

        layout.addWidget(QLabel(tr("Anteprima (modificabile prima di confermare):")))
        self.compact_check = QCheckBox(tr("Testo compatto (battute, stanghette e pattern per le battute che si ripetono)"))
        self.compact_check.setChecked(True)
        self.compact_check.setToolTip(tr("Alla conferma il testo si scrive diviso in battute e, dove una battuta si ripete, "
                                         "con un pattern. Il suono resta identico. Togli la spunta per il testo esteso."))
        layout.addWidget(self.compact_check)
        self.preview_edit = NotationEditor()
        self.preview_edit.setFont(QFont("Monospace", 10))
        self.preview_edit.on_selection_context_menu = self._on_preview_selection_context_menu
        self._highlighter = NotationHighlighter(self.preview_edit.document())
        layout.addWidget(self.preview_edit)
        # Durante l'ascolto evidenzia nell'anteprima cio' che sta suonando.
        self._play_highlight = PlayHighlighter(self.preview_edit, self, "_playback")

        bars_row = QHBoxLayout()
        bars_row.addWidget(QLabel(tr("Rigenera solo le battute da")))
        self.regen_from_spin = QSpinBox()
        self.regen_from_spin.setRange(1, 1)
        bars_row.addWidget(self.regen_from_spin)
        bars_row.addWidget(QLabel(tr("a")))  # "da battuta ... a ..."
        self.regen_to_spin = QSpinBox()
        self.regen_to_spin.setRange(1, 1)
        bars_row.addWidget(self.regen_to_spin)
        self.regen_bars_btn = QPushButton(tr("🎲 Rigenera queste"))
        self.regen_bars_btn.setToolTip(
            tr("Estrae una nuova variazione solo per queste battute e tiene le altre come sono. "
            "Le battute rigenerate restano anche cambiando gli altri controlli; "
            "'Nuova variazione' rigenera tutto."))
        self.regen_bars_btn.clicked.connect(self._regenerate_bars)
        bars_row.addWidget(self.regen_bars_btn)
        self.undo_bars_btn = QPushButton(tr("↺ Annulla ritocchi"))
        self.undo_bars_btn.setToolTip(tr("Toglie le battute rigenerate a parte: torna alla variazione intera."))
        self.undo_bars_btn.clicked.connect(self._clear_overrides)
        bars_row.addWidget(self.undo_bars_btn)
        bars_row.addStretch(1)
        layout.addLayout(bars_row)

        play_row = QHBoxLayout()
        self.play_btn = QPushButton(tr("▶ Ascolta"))
        self.play_btn.setToolTip(tr("Riproduce l'anteprima qui sopra (com'e' scritta ora) prima di confermare."))
        self.play_btn.clicked.connect(self._play_preview)
        play_row.addWidget(self.play_btn)
        self.stop_btn = QPushButton(tr("■ Stop"))
        self.stop_btn.clicked.connect(self._stop_preview)
        play_row.addWidget(self.stop_btn)
        self.with_others_check = QCheckBox(tr("Con le altre tracce"))
        self.with_others_check.setChecked(True)
        self.with_others_check.setToolTip(
            tr("Ascolta l'anteprima insieme alle altre tracce del progetto (senza Solo: "
            "restano rispettati i Mute), per sentire come si inserisce. "
            "Senza la spunta suona da sola.")
        )
        play_row.addWidget(self.with_others_check)
        play_row.addStretch(1)
        layout.addLayout(play_row)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

        self.button_box.button(QDialogButtonBox.Ok).setEnabled(not unsupported)
        if not unsupported:
            self._regenerate_preview()

    def _unsupported_reason(self) -> str:
        """Messaggio se il generatore non puo' lavorare nella metrica del
        progetto ('' se puo'): di default basso e accompagnamento vanno bene
        per qualunque metrica."""
        return ""

    def _build_controls(self, controls_row):
        raise NotImplementedError

    def _build_options(self, options_row):
        """Controlli della seconda riga: di default nessuno."""

    def _add_intensity_combo(self, options_row, tooltip: str):
        options_row.addWidget(QLabel(tr("Intensità:")))
        self.intensity_combo = QComboBox()
        for value, label in INTENSITY_LABELS:
            self.intensity_combo.addItem(label, value)
        self.intensity_combo.setCurrentIndex(1)
        self.intensity_combo.setToolTip(tooltip)
        self.intensity_combo.currentIndexChanged.connect(self._regenerate_preview)
        options_row.addWidget(self.intensity_combo)

    def _intensity(self) -> str:
        combo = getattr(self, "intensity_combo", None)
        return combo.currentData() if combo is not None else "normal"

    def _generate_text(self, seed=None) -> str:
        """Il testo generato con i controlli attuali e il seme dato (None =
        il seme principale del dialogo)."""
        raise NotImplementedError

    def _variability(self) -> Variability:
        """Variabilita' per aspetto: quella generale per la quota di ciascuno."""
        slider = getattr(self, "variability_slider", None)
        main = (slider.value() / 100.0) if slider is not None else 0.0
        shares = {a: s.value() / 100.0 for a, s in getattr(self, "aspect_sliders", {}).items()}
        return Variability(*(main * shares.get(a, 1.0) for a in ("rhythm", "notes", "dynamics")))

    def _variation_kwargs(self, seed=None) -> dict:
        return {"variability": self._variability(),
                "seed": seed if seed is not None else getattr(self, "_seed", None)}

    def _on_variability_changed(self, value):
        self.variability_label.setText(f"{value}%")
        self._sync_preset_combo()
        self._regenerate_preview()

    def _on_aspect_changed(self):
        for aspect, slider in self.aspect_sliders.items():
            self.aspect_labels[aspect].setText(f"{slider.value()}%")
        self._sync_preset_combo()
        self._regenerate_preview()

    def _toggle_details(self, shown: bool):
        self.details_widget.setVisible(shown)
        self.details_btn.setText(tr("Dettagli ▾") if shown else tr("Dettagli ▸"))

    def _current_values(self) -> tuple:
        shares = tuple(self.aspect_sliders[a].value() if a in self.aspect_sliders else 100
                       for a in ("rhythm", "notes", "dynamics"))
        return (self.variability_slider.value(),) + shares

    def _sync_preset_combo(self):
        """Il preset che corrisponde ai cursori, o 'Personalizzata'."""
        if not hasattr(self, "preset_combo"):
            return
        values = self._current_values()
        key = next((k for k, _label, v in VARIABILITY_PRESETS if self._preset_values(v) == values), "custom")
        self.preset_combo.blockSignals(True)
        self.preset_combo.setCurrentIndex(self.preset_combo.findData(key))
        self.preset_combo.blockSignals(False)

    def _preset_values(self, values: tuple) -> tuple:
        """I valori di un preset visti da questo dialogo: gli aspetti che non
        ha (il giro armonico ha solo le note) restano al 100%."""
        main, rhythm, notes, dynamics = values
        shares = dict(zip(("rhythm", "notes", "dynamics"), (rhythm, notes, dynamics)))
        return (main,) + tuple(shares[a] if a in self.VARIABILITY_ASPECTS else 100
                               for a in ("rhythm", "notes", "dynamics"))

    def _on_preset_chosen(self):
        key = self.preset_combo.currentData()
        preset = next((v for k, _label, v in VARIABILITY_PRESETS if k == key), None)
        if preset is None:
            return
        main, *shares = self._preset_values(preset)
        widgets = [self.variability_slider] + list(self.aspect_sliders.values())
        for w in widgets:
            w.blockSignals(True)
        self.variability_slider.setValue(main)
        self.variability_label.setText(f"{main}%")
        for aspect, value in zip(("rhythm", "notes", "dynamics"), shares):
            if aspect in self.aspect_sliders:
                self.aspect_sliders[aspect].setValue(value)
                self.aspect_labels[aspect].setText(f"{value}%")
        for w in widgets:
            w.blockSignals(False)
        self._regenerate_preview()

    def _reroll(self):
        self._seed = random.randrange(2 ** 31)
        self._overrides = []
        self._regenerate_preview()

    def _compose_text(self) -> str:
        """Il testo col seme principale, con sopra le battute rigenerate a
        parte (vedi core.rhythm_generate.splice_bars)."""
        text = self._generate_text()
        for first, last, seed in self._overrides:
            text = splice_bars(text, self._generate_text(seed=seed), first, last, self.bar_beats)
        text = self._performed(text)
        spin = getattr(self, "swing_spin", None)
        return with_swing(text, spin.value()) if spin is not None else text

    def _add_swing(self, options_row):
        """«Swing»: le crome in ritardo (swing=N in testa al testo), per basso e accompagnamento."""
        options_row.addSpacing(12)
        options_row.addWidget(QLabel(tr("Swing:")))
        self.swing_spin = QSpinBox()
        self.swing_spin.setRange(50, 80)
        self.swing_spin.setValue(50)
        self.swing_spin.setAccessibleName(tr("Swing (50 = dritto, 66 = terzinato)"))
        self.swing_spin.setToolTip(tr("50 = crome dritte, 66 = terzinato."))
        self.swing_spin.valueChanged.connect(self._regenerate_preview)
        options_row.addWidget(self.swing_spin)

    def _add_performance_check(self, options_row):
        """"Esecuzione dello strumento" (core.performance_style) se lo
        strumento di destinazione ne ha una: chitarra, pianoforte, basso."""
        from core.instruments import get_instrument
        from core.performance_style import style_for
        try:
            self._performance_style = style_for(get_instrument(self.instrument_name))
        except ValueError:
            self._performance_style = None
        if self._performance_style is None:
            return
        tips = {"guitar": tr("Gli accordi si suonano a pennate: in giu' sui tempi, in su (piu' leggere) in levare, "
                             "con le corde che partono a pochi millisecondi l'una dall'altra."),
                "piano": tr("Pedale di risonanza, cambiato a ogni accordo nuovo."),
                "bass": tr("Note fantasma stoppate prima degli attacchi sul tempo e qualche slide verso la nota "
                           "dell'accordo dopo.")}
        options_row.addSpacing(12)
        self.performance_check = QCheckBox(tr("Esecuzione dello strumento"))
        self.performance_check.setToolTip(tips[self._performance_style])
        self.performance_check.toggled.connect(self._regenerate_preview)
        options_row.addWidget(self.performance_check)

    def _performed(self, text: str) -> str:
        check = getattr(self, "performance_check", None)
        if check is None or not check.isChecked():
            return text
        from core.performance_style import perform
        return perform(text, self._performance_style, seed=getattr(self, "_seed", None),
                       patterns=self.project.patterns)

    def _regenerate_bars(self):
        first, last = self.regen_from_spin.value(), self.regen_to_spin.value()
        if last < first:
            first, last = last, first
        self._overrides.append((first, last, random.randrange(2 ** 31)))
        self._regenerate_preview()

    def _clear_overrides(self):
        self._overrides = []
        self._regenerate_preview()

    def _update_bar_spins(self, text: str):
        """Battute selezionabili per 'Rigenera solo le battute': quelle del testo."""
        if not hasattr(self, "regen_from_spin"):
            return
        try:
            from core.notation import parse_track_text
            events = parse_track_text(text, self.project.patterns)
            total = max((e.start + e.duration for e in events), default=0.0)
        except (NotationError, ValueError):
            total = 0.0
        bars = max(1, int(-(-round(total, 6) // self.bar_beats)))
        for spin in (self.regen_from_spin, self.regen_to_spin):
            spin.blockSignals(True)
            spin.setRange(1, bars)
            spin.blockSignals(False)
        can = self._variability().any()
        self.regen_bars_btn.setEnabled(can and bool(text))
        self.undo_bars_btn.setEnabled(bool(self._overrides))

    def _build_preview_project(self, text: str) -> Project:
        """Progetto di sola riproduzione: la traccia generata (col testo
        dell'anteprima, anche se modificato a mano) e, con la spunta, una
        copia delle altre tracce del progetto (senza la traccia di
        destinazione e senza Solo, che silenzierebbe l'anteprima)."""
        src = self.project
        preview = Project(
            name="preview", tempo_bpm=src.tempo_bpm, time_sig=src.time_sig, key=src.key,
            patterns=src.patterns, tempo_changes=list(src.tempo_changes),
            metrica_changes=list(src.metrica_changes), master_volume=src.master_volume,
        )
        if self.with_others_check.isChecked():
            for track in src.tracks:
                if track.name != self.track_name:
                    preview.tracks.append(dataclasses.replace(track, solo=False))
        copy_synth(preview.add_track(tr("Anteprima generata"), self.instrument_name, text),
                   src.find_track(self.track_name))
        return preview

    def _play_preview(self):
        text = self.preview_edit.toPlainText().strip()
        if not text:
            QMessageBox.information(self, tr("Niente da ascoltare"), tr("L'anteprima e' vuota."))
            return
        preview = self._build_preview_project(text)
        track = preview.tracks[-1]
        ok, msg = validate_track_text(track.text, preview.patterns,
                                       default_octave=track.instrument.default_octave)
        if not ok:
            QMessageBox.critical(self, tr("Errore di sintassi"), tr("Impossibile riprodurre:\n{msg}", msg=msg))
            return
        self._play_highlight.play(preview, preview.patterns, track.instrument.default_octave)

    def _stop_preview(self):
        self._play_highlight.stop()

    def _on_preview_selection_context_menu(self, sel_start: int, sel_end: int, global_pos) -> bool:
        """Tasto destro su una selezione dell'anteprima: ▶ Play la ascolta."""
        return handle_selection_context_menu(
            self.preview_edit, self.preview_edit.toPlainText(), sel_start, sel_end,
            self.project.patterns, get_instrument(self.instrument_name), self.instrument_name,
            self.project.tempo_bpm, self._playback, global_pos,
            play_only=True, before_play=self._play_highlight.stop,
            synth_track=self.project.find_track(self.track_name),
        )

    def done(self, result):
        # accept(), reject() e la chiusura della finestra passano tutti da qui:
        # l'anteprima non deve continuare a suonare dopo Ok/Annulla.
        self._play_highlight.stop()
        super().done(result)

    def _regenerate_preview(self):
        if not hasattr(self, "preview_edit"):
            return   # costruzione del dialogo non ancora finita
        try:
            text = self._compose_text()
        except ValueError as e:
            self.preview_edit.setPlainText("")
            self.status_label.setText(f"✗ {e}")
            self.button_box.button(QDialogButtonBox.Ok).setEnabled(False)
            self._update_bar_spins("")
            return
        self.preview_edit.setPlainText(text)
        self._update_bar_spins(text)
        self.status_label.setText("")
        self.button_box.button(QDialogButtonBox.Ok).setEnabled(not self._unsupported_reason())

    def accept(self):
        text = self.preview_edit.toPlainText()
        ok, msg = validate_track_text(text, self.project.patterns)
        if not ok:
            QMessageBox.critical(self, tr("Errore di sintassi"), tr("Correggi l'anteprima prima di confermare:\n{msg}", msg=msg))
            return
        if self.compact_check.isChecked():
            from core.compact_text import compact_into_project
            word, plain = split_swing(text)                      # lo swing in testa resta fuori dai pattern
            text = compact_into_project(self.project, plain, self._compact_label())
            text = (word + " " if word else "") + text
            ok, msg = validate_track_text(text, self.project.patterns)
            if not ok:
                QMessageBox.critical(self, tr("Errore di sintassi"), msg)
                return
        self._result_text = text
        super().accept()

    def _compact_label(self) -> str:
        """Il nome da cui prendono il loro i pattern: lo stile scelto, se il dialogo ne ha uno."""
        combo = getattr(self, "style_combo", None)
        data = combo.currentData() if combo is not None else ""
        return data if isinstance(data, str) else ""

    def result_text(self):
        return styled(getattr(self, "_result_text", None))


class DrumGenerateDialog(_GeneratedTrackDialogBase):
    def __init__(self, parent, project, instrument_name, context_label, default_bars=8, track_name=None,
                 start_beat=None):
        # Dove andra' la parte generata (per i fill di fine sezione); None =
        # in coda al testo gia' scritto della traccia.
        if start_beat is None:
            start_beat = track_end_beat(project, project.find_track(track_name) if track_name else None)
        self.start_beat = start_beat
        # Preimpostato (dal chiamante, vedi gui.main_window_mixer) al numero
        # di battute che copre l'estensione delle altre tracce gia' scritte
        # nel progetto, cosi' la batteria generata le copre per intero di
        # default invece di fermarsi a meta' - resta comunque modificabile.
        self.default_bars = max(1, min(256, default_bars))
        super().__init__(parent, project, instrument_name, context_label, tr("Genera batteria"), track_name)

    def _unsupported_reason(self) -> str:
        if drum_styles_for_meter(self.project.time_sig) or user_style_items("drums", self.project.time_sig):
            return ""
        meters = sorted({spec.get("meter", "4/4") for spec in DRUM_STYLES.values()},
                        key=lambda m: (int(m.split("/")[1]), int(m.split("/")[0])))
        return (tr("Nessuno stile di batteria per la metrica del progetto ({time_sig}). Metriche disponibili: {0}.", ', '.join(meters), time_sig=self.project.time_sig))

    def _build_controls(self, controls_row):
        controls_row.addWidget(QLabel(tr("Stile:")))
        self.style_combo = QComboBox()
        allowed = set(drum_styles_for_meter(self.project.time_sig))
        for value, label in DRUM_STYLE_LABELS:
            if value in allowed:
                self.style_combo.addItem(label, value)
        for value, label in user_style_items("drums", self.project.time_sig):
            self.style_combo.addItem(label, value)
        self.style_combo.currentIndexChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.style_combo)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Battute:")))
        self.bars_spin = QSpinBox()
        self.bars_spin.setRange(1, 256)
        self.bars_spin.setValue(self.default_bars)
        self.bars_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.bars_spin)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Fill ogni N battute:")))
        self.fill_every_spin = QSpinBox()
        self.fill_every_spin.setRange(0, 64)
        self.fill_every_spin.setValue(4)
        self.fill_every_spin.setToolTip(
            tr("Ogni N battute inserisce un fill (con crash di rientro alla battuta successiva) "
            "invece di ripetere il giro base identico. 0 = nessun fill.")
        )
        self.fill_every_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.fill_every_spin)

    def _build_options(self, options_row):
        self._add_intensity_combo(
            options_row,
            tr("Leggera: niente colpi di charleston in levare ne' note fantasma, suono piu' morbido.\n"
            "Piena: ride al posto del charleston, crash all'inizio di ogni frase, suono piu' forte.\n"
            "In crescendo: leggera, poi normale, poi piena lungo le battute."))
        options_row.addSpacing(12)
        self.phrase_fills_check = QCheckBox(tr("Fill a frasi"))
        self.phrase_fills_check.setChecked(True)
        self.phrase_fills_check.setToolTip(
            tr("Fill piccolo (solo l'ultimo beat) ogni N battute e fill completo ogni 2N, "
            "come fa un batterista alla fine delle frasi. Senza spunta: sempre fill completi."))
        self.phrase_fills_check.toggled.connect(self._regenerate_preview)
        options_row.addWidget(self.phrase_fills_check)
        self.section_fills_check = QCheckBox(tr("Fill alla fine delle sezioni"))
        has_sections = bool(self._section_ends(256))
        self.section_fills_check.setChecked(has_sections)
        self.section_fills_check.setEnabled(has_sections)
        self.section_fills_check.setToolTip(
            tr("Un fill completo nell'ultima battuta prima di ogni box delle altre tracce (Strofa, "
               "Ritornello...) nella Struttura brano, e il crash quando la sezione nuova comincia.")
            if has_sections else tr("Le altre tracce non hanno box che dividano il brano in sezioni."))
        self.section_fills_check.toggled.connect(self._regenerate_preview)
        options_row.addWidget(self.section_fills_check)
        self.ending_check = QCheckBox(tr("Finale sull'ultima battuta"))
        self.ending_check.setToolTip(tr("Chiude la parte con un colpo di piatto e cassa sul primo tempo "
                                     "dell'ultima battuta, poi silenzio."))
        self.ending_check.toggled.connect(self._regenerate_preview)
        options_row.addWidget(self.ending_check)
        from core.audio_track_notation import audio_tracks_with_clips
        self._groove_tracks = audio_tracks_with_clips(self.project, self.track_name)
        if self._groove_tracks:
            options_row.addSpacing(12)
            options_row.addWidget(QLabel(tr("Segui la ripresa:")))
            self.groove_combo = QComboBox()
            self.groove_combo.addItem(tr("nessuna"), None)
            for track in self._groove_tracks:
                self.groove_combo.addItem(track.name, track.name)
            self.groove_combo.setToolTip(tr(
                "La cassa va anche dove la ripresa ha gli accenti forti e ricorrenti (il groove, sedicesimo "
                "per sedicesimo). Il tempo e' gia' quello del brano: per una ripresa suonata libera usa prima "
                "Ricava il tempo dalla ripresa."))
            self.groove_combo.currentIndexChanged.connect(self._regenerate_preview)
            options_row.addWidget(self.groove_combo)

    def _groove(self):
        """Il groove della ripresa scelta (core.groove), o None."""
        combo = getattr(self, "groove_combo", None)
        name = combo.currentData() if combo is not None else None
        if not name:
            return None
        from core import groove
        from .worker import run_with_wait
        track = self.project.get_track(name)
        try:
            if groove.is_cached(self.project, track):
                return groove.groove_of_track(self.project, track)
            return run_with_wait(self, tr("Ascolto il groove di '{name}'...", name=name),
                                 groove.groove_of_track, self.project, track)
        except (RuntimeError, OSError, ValueError) as e:
            raise ValueError(tr("Non riesco ad analizzare la traccia audio '{name}': {error}", name=name, error=e))

    def _section_ends(self, bars: int) -> list:
        return section_end_bars(self.project, self.start_beat, bars, project_bar_beats(self.project),
                                exclude_track_name=self.track_name)

    def _generate_text(self, seed=None) -> str:
        style = self.style_combo.currentData()
        bars = self.bars_spin.value()
        sections = self._section_ends(bars) if self.section_fills_check.isChecked() else []
        return generate_drum_pattern(style, bars=bars, fill_every=self.fill_every_spin.value(),
                                     intensity=self._intensity(),
                                     phrase_fills=self.phrase_fills_check.isChecked(),
                                     ending=self.ending_check.isChecked(), kick_accents=self._groove(),
                                     section_fill_bars=sections, **self._variation_kwargs(seed))


class BassGenerateDialog(_GeneratedTrackDialogBase):
    """other_tracks: [(nome, sorgente), ...] - le tracce da cui si puo'
    leggere la sequenza di accordi da seguire (tutte tranne quella di
    destinazione, vedi chord_source_tracks): la sorgente e' il testo di una
    traccia di note o una traccia audio (AudioChordSource)."""

    def __init__(self, parent, project, instrument_name, context_label, other_tracks,
                 min_total_beats=0.0, default_bars=None, track_name=None, start_beat=None):
        self.other_tracks = other_tracks
        if start_beat is None:
            start_beat = track_end_beat(project, project.find_track(track_name) if track_name else None)
        self.start_beat = start_beat
        # Le battute sono un controllo esplicito del dialogo (vedi
        # _build_controls, come in DrumGenerateDialog): il chiamante puo'
        # preimpostarle direttamente (default_bars, es. per un nuovo box
        # nella vista Struttura brano) oppure indirettamente passando quante
        # battute servono a coprire le altre tracce gia' scritte nel
        # progetto (min_total_beats, vedi gui.main_window_mixer/
        # core.rhythm_generate.tracks_duration_beats) - resta comunque
        # modificabile a mano prima di confermare.
        if default_bars is None:
            default_bars = max(1, round(min_total_beats / project_bar_beats(project))) if min_total_beats > 0 else 4
        self.default_bars = max(1, min(256, default_bars))
        super().__init__(parent, project, instrument_name, context_label, tr("Genera basso da accordi"), track_name)

    def _build_controls(self, controls_row):
        controls_row.addWidget(QLabel(tr("Accordi da:")))
        self.source_combo = QComboBox()
        for name, _text in self.other_tracks:
            self.source_combo.addItem(name)
        self.source_combo.currentIndexChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.source_combo)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Stile:")))
        self.style_combo = QComboBox()
        for value, label in BASS_STYLE_LABELS + user_style_items("bass"):
            self.style_combo.addItem(label, value)
        self.style_combo.currentIndexChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.style_combo)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Ottava:")))
        self.octave_spin = QSpinBox()
        self.octave_spin.setRange(0, 6)
        self.octave_spin.setValue(2)
        self.octave_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.octave_spin)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Battute:")))
        self.bars_spin = QSpinBox()
        self.bars_spin.setRange(1, 256)
        self.bars_spin.setValue(self.default_bars)
        self.bars_spin.setToolTip(
            tr("La progressione di accordi scelta sopra viene ripetuta ciclicamente finche' "
            "non copre queste battute.")
        )
        self.bars_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.bars_spin)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Variazione ogni N accordi:")))
        self.variation_every_spin = QSpinBox()
        self.variation_every_spin.setRange(0, 64)
        self.variation_every_spin.setValue(4)
        self.variation_every_spin.setToolTip(
            tr("Ogni N accordi usa un trattamento leggermente diverso dello stesso accordo "
            "(salto d'ottava, nota diversa...) invece di ripetere identico il disegno. "
            "0 = nessuna variazione.")
        )
        self.variation_every_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.variation_every_spin)

    def _generate_text(self, seed=None) -> str:
        chords, _text = _chords_of_source(self, *self.other_tracks[self.source_combo.currentIndex()])
        style = self.style_combo.currentData()
        return generate_bass_from_chords(
            chords, style, octave=self.octave_spin.value(),
            variation_every=self.variation_every_spin.value(),
            min_total_beats=self.bars_spin.value() * self.bar_beats, bar_beats=self.bar_beats,
            intensity=self._intensity(), kick_beats=self._kick_beats(), **self._variation_kwargs(seed),
        )

    def _kick_beats(self):
        """I colpi di cassa della traccia di batteria scelta, o None."""
        combo = getattr(self, "kick_combo", None)
        name = combo.currentData() if combo is not None else None
        if not name:
            return None
        return kick_beats_of_track(self.project, self.project.get_track(name), self.start_beat) or None

    def _build_options(self, options_row):
        self._add_intensity_combo(
            options_row,
            tr("Leggera: restano le note sul 1 e sul 3 (piu' lunghe), per strofe e intro.\n"
            "Piena: accordi con l'ottava sopra, basso che sale d'ottava a fine accordo.\n"
            "In crescendo: leggera, poi normale, poi piena lungo il brano."))
        self._add_performance_check(options_row)
        self._add_swing(options_row)
        drums = [t for t in self.project.tracks
                 if not t.is_audio and t.name != self.track_name and t.instrument.is_percussion and t.text.strip()]
        if drums:
            options_row.addSpacing(12)
            options_row.addWidget(QLabel(tr("Segui la cassa di:")))
            self.kick_combo = QComboBox()
            self.kick_combo.addItem(tr("nessuna"), None)
            for track in drums:
                self.kick_combo.addItem(track.name, track.name)
            self.kick_combo.setToolTip(tr(
                "Gli attacchi del basso cadono sui colpi di cassa della traccia di batteria scelta, con le note "
                "dello stile: basso e batteria suonano insieme. All'inizio di ogni accordo c'e' sempre una nota."))
            self.kick_combo.currentIndexChanged.connect(self._regenerate_preview)
            options_row.addWidget(self.kick_combo)


def voice_range_labels():
    return [("soprano", tr("Soprano")), ("contralto", tr("Contralto")), ("tenore", tr("Tenore")),
            ("basso", tr("Basso"))]


def add_voice_combo(dialog, controls_row):
    """La tessitura della melodia (core.melody_generate.VOICE_RANGES): quella
    dello strumento o di una voce; scegliere una voce porta l'ottava al
    centro della sua estensione."""
    from core.melody_generate import voice_octave
    controls_row.addSpacing(12)
    controls_row.addWidget(QLabel(tr("Tessitura:")))
    dialog.voice_combo = QComboBox()
    dialog.voice_combo.addItem(tr("dello strumento"), None)
    for value, label in voice_range_labels():
        dialog.voice_combo.addItem(label, value)
    dialog.voice_combo.setToolTip(tr(
        "Per una melodia da cantare: le note restano nell'estensione della voce scelta (soprano Do4-La5, "
        "contralto Fa3-Re5, tenore Do3-La4, basso Mi2-Re4) invece che in tutta quella dello strumento."))

    def chosen():
        voice = dialog.voice_combo.currentData()
        if voice:
            dialog.octave_spin.blockSignals(True)
            dialog.octave_spin.setValue(voice_octave(voice))
            dialog.octave_spin.blockSignals(False)
        dialog._regenerate_preview()
    dialog.voice_combo.currentIndexChanged.connect(chosen)
    controls_row.addWidget(dialog.voice_combo)


def voice_range(dialog):
    """(low, high) della tessitura scelta, o None (quella dello strumento)."""
    from core.melody_generate import VOICE_RANGES
    combo = getattr(dialog, "voice_combo", None)
    voice = combo.currentData() if combo is not None else None
    return VOICE_RANGES[voice] if voice else None


class MelodyGenerateDialog(_GeneratedTrackDialogBase):
    """Genera un accompagnamento (strumenti polifonici, vedi
    core.rhythm_generate.COMPING_STYLES) o una melodia/riff (strumenti
    monofonici, RIFF_STYLES) che segue gli accordi di un'altra traccia -
    stessa struttura di BassGenerateDialog, con lo stile e il registro
    (range_low/range_high, dall'InstrumentProfile dello strumento di
    destinazione) che dipendono da 'polyphonic' invece di essere fissi come
    per il basso."""

    def __init__(self, parent, project, instrument_name, context_label, other_tracks,
                 polyphonic, default_octave, range_low, range_high,
                 min_total_beats=0.0, default_bars=None, track_name=None):
        self.other_tracks = other_tracks
        self.polyphonic = polyphonic
        self.default_octave = default_octave
        self.range_low = range_low
        self.range_high = range_high
        if default_bars is None:
            default_bars = max(1, round(min_total_beats / project_bar_beats(project))) if min_total_beats > 0 else 4
        self.default_bars = max(1, min(256, default_bars))
        title = tr("Genera accompagnamento") if polyphonic else tr("Genera riff/melodia")
        super().__init__(parent, project, instrument_name, context_label, title, track_name)

    def _build_controls(self, controls_row):
        controls_row.addWidget(QLabel(tr("Accordi da:")))
        self.source_combo = QComboBox()
        for name, _text in self.other_tracks:
            self.source_combo.addItem(name)
        self.source_combo.currentIndexChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.source_combo)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Stile:")))
        self.style_combo = QComboBox()
        labels = (COMPING_STYLE_LABELS + user_style_items("comping") if self.polyphonic
                  else RIFF_STYLE_LABELS + user_style_items("riff"))
        for value, label in labels:
            self.style_combo.addItem(label, value)
        self.style_combo.currentIndexChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.style_combo)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Ottava:")))
        self.octave_spin = QSpinBox()
        self.octave_spin.setRange(0, 8)
        self.octave_spin.setValue(self.default_octave)
        self.octave_spin.setToolTip(
            tr("Punto di partenza: le note fuori dall'estensione dello strumento vengono comunque "
            "riportate dentro spostandole di ottava.")
        )
        self.octave_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.octave_spin)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Battute:")))
        self.bars_spin = QSpinBox()
        self.bars_spin.setRange(1, 256)
        self.bars_spin.setValue(self.default_bars)
        self.bars_spin.setToolTip(
            tr("La progressione di accordi scelta sopra viene ripetuta ciclicamente finche' "
            "non copre queste battute.")
        )
        self.bars_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.bars_spin)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Variazione ogni N accordi:")))
        self.variation_every_spin = QSpinBox()
        self.variation_every_spin.setRange(0, 64)
        self.variation_every_spin.setValue(4)
        self.variation_every_spin.setToolTip(
            tr("Ogni N accordi usa un trattamento leggermente diverso dello stesso accordo "
            "invece di ripetere identico il disegno. 0 = nessuna variazione.")
        )
        self.variation_every_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.variation_every_spin)
        if not self.polyphonic:
            add_voice_combo(self, controls_row)

    def _generate_text(self, seed=None) -> str:
        chords, source_text = _chords_of_source(self, *self.other_tracks[self.source_combo.currentIndex()])
        is_melody = self.style_combo.currentData() in MELODY_STYLES
        self.variation_every_spin.setEnabled(not is_melody)   # le melodie a frasi hanno la loro forma
        return self._line(chords, source_text, self.bars_spin.value() * self.bar_beats,
                          self._repeats() if is_melody else (), self._variation_kwargs(seed))

    def _line(self, chords, source_text, total_beats, repeats, variation, start_beat=0.0, intensity=None,
              role="", lift=0) -> str:
        """Il testo sugli accordi 'chords', lungo 'total_beats' e che comincia al beat 'start_beat' del brano."""
        style = self.style_combo.currentData()
        is_melody = style in MELODY_STYLES
        range_low, range_high = self._register()
        text = generate_melodic_line(
            chords, style, octave=self.octave_spin.value(),
            range_low=range_low, range_high=range_high, polyphonic=self.polyphonic,
            variation_every=self.variation_every_spin.value(),
            min_total_beats=total_beats, bar_beats=self.bar_beats,
            intensity=intensity or self._intensity(), voice_leading=self._voice_leading(),
            key=self._melody_key(source_text) if is_melody else None, meter=self.project.time_sig,
            repeats=repeats, role=role, lift=lift, **variation,
        )
        if self.polyphonic and not is_melody and self._as_symbols():
            from core.chord_symbols import chords_as_symbols, progression_symbols
            from core.rhythm_generate import _expand_chords_to_cover
            text = progression_symbols(text, _expand_chords_to_cover(chords, total_beats))
            try:
                text = chords_as_symbols(text, get_instrument(self.instrument_name))
            except ValueError:
                pass
        regions = [(a - start_beat, b - start_beat) for a, b in self._voice_regions()
                   if b > start_beat and a < start_beat + total_beats]
        if regions:
            from core.melody_generate import rest_where
            text = rest_where(text, regions, self.project.patterns)
        return text

    # ------------------------------------------------------------ tutto il brano, sezione per sezione

    def _destination_is_empty(self) -> bool:
        track = self.project.find_track(self.track_name) if self.track_name else None
        return track is None or (not track.clips and not track.text.strip())

    def _song_sections(self) -> list:
        """Le sezioni della sorgente scelta, se la traccia di destinazione e' vuota e ce ne sono almeno due."""
        name, source = self.other_tracks[self.source_combo.currentIndex()]
        if not isinstance(source, str) or not self._destination_is_empty():
            return []
        return section_track.sections_of(self.project, name)

    def _whole_song(self) -> list:
        sections = self._song_sections()
        self.song_check.setEnabled(bool(sections))
        whole = bool(sections) and self.song_check.isChecked()
        self.bars_spin.setEnabled(not whole)
        return sections if whole else []

    def _compose_text(self) -> str:
        sections = self._whole_song()
        self._parts = []
        if not sections:
            return super()._compose_text()
        source_text = self.other_tracks[self.source_combo.currentIndex()][1]
        is_melody = self.style_combo.currentData() in MELODY_STYLES
        self.variation_every_spin.setEnabled(not is_melody)
        if not self._swing_taken:                             # la prima volta: lo swing degli accordi
            self._swing_taken = True
            found = re.search(r"\bswing=(\d+)", " ".join(s.text for s in sections))
            if found:
                self.swing_spin.blockSignals(True)
                self.swing_spin.setValue(int(found.group(1)))
                self.swing_spin.blockSignals(False)
        chosen = self._intensity()

        def make(chords, section, role, lift, seed):
            level = chosen
            if chosen == "normal":                            # «Normale»: decide il nome della sezione
                level = {"full": "full", "intro": "light", "build": "build"}.get(section.intensity, "normal")
            variation = {**self._variation_kwargs(seed), "seed": seed}
            text = self._line(chords, source_text, section.length_beats, (), variation, section.start_beat,
                              level, role if is_melody else "", lift if is_melody else 0)
            return self._performed(text)

        self._parts = section_track.build(self.project, sections, make, self._seed,
                                          recognizable=not hasattr(self, "repeat_check")
                                          or self.repeat_check.isChecked())
        return with_swing(section_track.preview_text(self._parts), self.swing_spin.value())

    def _update_bar_spins(self, text: str):
        super()._update_bar_spins(text)
        if getattr(self, "_parts", None) and hasattr(self, "regen_bars_btn"):
            self.regen_bars_btn.setEnabled(False)             # le battute da rigenerare valgono per un pezzo solo
            self.undo_bars_btn.setEnabled(False)

    def accept(self):
        self.sections = None
        if not getattr(self, "_parts", None):
            return super().accept()
        word, plain = split_swing(self.preview_edit.toPlainText())
        split = section_track.split_preview(plain, self._parts)
        if split is None:                                     # righe aggiunte o tolte a mano: un box solo
            return super().accept()
        boxes = []
        for name, start, line in split:
            ok, msg = validate_track_text(line, self.project.patterns)
            if ok and self.compact_check.isChecked():
                from core.compact_text import compact_into_project
                line = compact_into_project(self.project, line, self._compact_label())
                ok, msg = validate_track_text(line, self.project.patterns)
            if not ok:
                QMessageBox.critical(self, tr("Errore di sintassi"),
                                     tr("Correggi l'anteprima prima di confermare:\n{msg}", msg=msg))
                return
            boxes.append((name, start, styled((word + " " if word else "") + line)))
        self.sections = boxes
        self._result_text = self.preview_edit.toPlainText()
        QDialog.accept(self)

    def _voice_regions(self):
        """Dove canta la traccia audio scelta in "Suona nei silenzi di"
        (core.melody_generate.voice_regions), o []."""
        combo = getattr(self, "gaps_combo", None)
        name = combo.currentData() if combo is not None else None
        if not name:
            return []
        cached = getattr(self, "_voice_cache", None)
        if cached is not None and cached[0] == name:
            return cached[1]
        from core.melody_generate import voice_regions
        from .worker import run_with_wait
        try:
            regions = run_with_wait(self, tr("Ascolto dove canta '{name}'...", name=name),
                                    voice_regions, self.project, self.project.get_track(name))
        except RuntimeError as e:
            raise ValueError(tr("Non riesco ad analizzare la traccia audio '{name}': {error}", name=name, error=e))
        self._voice_cache = (name, regions)
        return regions

    def _repeats(self):
        """Le sezioni che tornano nella traccia degli accordi scelta, dove la
        melodia si ripete (Ritornello riconoscibile)."""
        check = getattr(self, "repeat_check", None)
        if check is not None:
            check.setEnabled(bool(self._source_repeats()))
        if check is None or not check.isChecked():
            return ()
        return self._source_repeats()

    def _source_repeats(self):
        from core.melody_generate import section_repeats
        name = self.other_tracks[self.source_combo.currentIndex()][0]
        return section_repeats(self.project, self.project.find_track(name), 0.0)

    def _register(self):
        """L'estensione usata: quella della voce scelta (Tessitura), quella
        dello strumento, o ristretta per non sovrapporsi alle altre parti
        (Lascia spazio alle altre parti)."""
        voice = voice_range(self)
        if voice:
            return voice
        check = getattr(self, "space_check", None)
        if check is None or not check.isChecked():
            return self.range_low, self.range_high
        return fit_register(self.range_low, self.range_high, self.polyphonic, self._registers)

    def _melody_key(self, source_text: str):
        """Tonalita' della melodia: quella del progetto, o quella riconosciuta
        dagli accordi della traccia sorgente (None: la stima il generatore)."""
        if (self.project.key or "").strip():
            return self.project.key
        try:
            return detect_key_of_text(source_text, self.project.patterns)
        except (NotationError, ValueError):
            return None

    def _as_symbols(self) -> bool:
        check = getattr(self, "symbols_check", None)
        return check is not None and check.isChecked()

    def _voice_leading(self) -> bool:
        check = getattr(self, "voice_leading_check", None)
        return check is not None and check.isChecked()

    def _build_options(self, options_row):
        self.sections = None
        self._parts = []
        self._swing_taken = False
        self.song_check = QCheckBox(tr("Tutto il brano, sezione per sezione"))
        self.song_check.setChecked(True)
        self.song_check.setToolTip(tr(
            "Un box per ogni sezione della traccia degli accordi (Strofa, Ritornello, Ponte...), con lo stesso "
            "nome: il ritornello pieno e piu' alto, le sezioni che tornano uguali. Vale su una traccia vuota."))
        self.song_check.toggled.connect(self._regenerate_preview)
        options_row.addWidget(self.song_check)
        options_row.addSpacing(12)
        if not self.polyphonic and self._song_sections():     # su tutto il brano: di partenza una melodia a frasi,
            self.style_combo.blockSignals(True)               # che distingue strofa e ritornello (un riff no)
            self.style_combo.setCurrentIndex(max(0, self.style_combo.findData("melody_period")))
            self.style_combo.blockSignals(False)
        self._add_intensity_combo(
            options_row,
            tr("Leggera: restano le note sul 1 e sul 3 (piu' lunghe), per strofe e intro.\n"
            "Piena: accordi con l'ottava sopra, basso che sale d'ottava a fine accordo.\n"
            "In crescendo: leggera, poi normale, poi piena lungo il brano."))
        if self.polyphonic:
            self._add_performance_check(options_row)
        self._add_swing(options_row)
        self._registers = part_registers(self.project, exclude_track_name=self.track_name)
        if fit_register(self.range_low, self.range_high, self.polyphonic, self._registers) != \
                (self.range_low, self.range_high):
            from core.chords import midi_to_token
            low, high = fit_register(self.range_low, self.range_high, self.polyphonic, self._registers)
            options_row.addSpacing(12)
            self.space_check = QCheckBox(tr("Lascia spazio alle altre parti"))
            self.space_check.setChecked(True)
            notes = {"low": midi_to_token(low), "high": midi_to_token(high)}
            self.space_check.setToolTip(
                tr("L'accompagnamento sta sopra il basso e sotto la melodia gia' scritti: note da {low} a "
                   "{high} invece di tutta l'estensione dello strumento.", **notes) if self.polyphonic else
                tr("La melodia sta sopra l'accompagnamento gia' scritto: note da {low} a {high} invece di "
                   "tutta l'estensione dello strumento.", **notes))
            self.space_check.toggled.connect(self._regenerate_preview)
            options_row.addWidget(self.space_check)
        from core.audio_track_notation import audio_tracks_with_clips
        voices = audio_tracks_with_clips(self.project, self.track_name) if not self.polyphonic else []
        if voices:
            options_row.addSpacing(12)
            options_row.addWidget(QLabel(tr("Suona nei silenzi di:")))
            self.gaps_combo = QComboBox()
            self.gaps_combo.addItem(tr("nessuna"), None)
            for track in voices:
                self.gaps_combo.addItem(track.name, track.name)
            self.gaps_combo.setToolTip(tr(
                "La melodia tace dove canta (o suona) la traccia audio scelta e riempie le sue pause, "
                "come un fiato che risponde alla voce. Le pause brevi (meno di mezzo secondo) non contano."))
            self.gaps_combo.currentIndexChanged.connect(self._regenerate_preview)
            options_row.addWidget(self.gaps_combo)
        if not self.polyphonic:
            options_row.addSpacing(12)
            self.repeat_check = QCheckBox(tr("Ritornello riconoscibile"))
            self.repeat_check.setChecked(True)
            self.repeat_check.setToolTip(tr(
                "Solo per le melodie a frasi: dove la traccia degli accordi ripete una sezione (box con lo "
                "stesso nome, come due Ritornelli, o con lo stesso contenuto) la melodia torna uguale."))
            self.repeat_check.toggled.connect(self._regenerate_preview)
            options_row.addWidget(self.repeat_check)
        if self.polyphonic:
            options_row.addSpacing(12)
            self.voice_leading_check = QCheckBox(tr("Rivolti vicini"))
            self.voice_leading_check.setChecked(True)
            self.voice_leading_check.setToolTip(
                tr("Ogni accordo sceglie il rivolto piu' vicino al precedente (condotta delle voci), "
                "come farebbe un pianista, invece di stare sempre in posizione fondamentale "
                "e saltare da una posizione all'altra."))
            self.voice_leading_check.toggled.connect(self._regenerate_preview)
            options_row.addWidget(self.voice_leading_check)
            options_row.addSpacing(12)
            self.symbols_check = QCheckBox(tr("Accordi come simboli"))
            self.symbols_check.setChecked(True)
            self.symbols_check.setToolTip(
                tr("Scrive gli accordi come simboli maiuscoli («Am7», «G») invece che come blocchi di note tra parentesi quadre: "
                "il testo e' piu' corto e si modifica piu' facilmente, l'armonia e' la stessa."))
            self.symbols_check.toggled.connect(self._regenerate_preview)
            options_row.addWidget(self.symbols_check)


class LyricsMelodyDialog(_GeneratedTrackDialogBase):
    """Melodia dal testo (core.lyrics_melody): le parole, una riga per
    frase, diventano una melodia con una nota per sillaba sugli accordi di
    un'altra traccia, con le sillabe gia' scritte sotto le note."""

    def __init__(self, parent, project, instrument_name, context_label, other_tracks,
                 default_octave, range_low, range_high, track_name=None):
        self.other_tracks = other_tracks
        self.default_octave = default_octave
        self.range_low, self.range_high = range_low, range_high
        super().__init__(parent, project, instrument_name, context_label, tr("Melodia dal testo"), track_name)

    def _build_controls(self, controls_row):
        controls_row.addWidget(QLabel(tr("Accordi da:")))
        self.source_combo = QComboBox()
        for name, _text in self.other_tracks:
            self.source_combo.addItem(name)
        self.source_combo.currentIndexChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.source_combo)
        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Ottava:")))
        self.octave_spin = QSpinBox()
        self.octave_spin.setRange(0, 8)
        self.octave_spin.setValue(self.default_octave)
        self.octave_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.octave_spin)
        add_voice_combo(self, controls_row)

    def _build_options(self, options_row):
        from PySide6.QtWidgets import QPlainTextEdit
        self.lyrics_edit = QPlainTextEdit()
        self.lyrics_edit.setPlaceholderText(tr("Le parole, una riga per frase. Per dividere una parola "
                                               "a modo tuo usa i trattini: Ma-ri-a."))
        self.lyrics_edit.setMaximumHeight(110)
        self.lyrics_edit.setToolTip(tr(
            "Una nota per sillaba, con gli accenti delle parole sui tempi forti; ogni riga e' una frase di due "
            "battute (quattro se e' lunga). Le sillabe si dividono con le regole dell'italiano e l'accento cade "
            "sulla penultima, salvo una vocale accentata (citta')."))
        self.lyrics_edit.textChanged.connect(self._regenerate_preview)
        options_row.addWidget(self.lyrics_edit, 1)

    def _generate_text(self, seed=None) -> str:
        from core.lyrics_melody import lyrics_to_melody
        chords, source_text = _chords_of_source(self, *self.other_tracks[self.source_combo.currentIndex()])
        key = self.project.key or None
        if not key:
            try:
                key = detect_key_of_text(source_text, self.project.patterns)
            except (NotationError, ValueError):
                key = None
        low, high = voice_range(self) or (self.range_low, self.range_high)
        return lyrics_to_melody(self.lyrics_edit.toPlainText(), chords, key, self.octave_spin.value(),
                                low, high, bar_beats=self.bar_beats,
                                seed=seed if seed is not None else getattr(self, "_seed", None))


def last_box_key(project, track) -> Optional[str]:
    """Tonalita' (formato di Project.key) dell'ultimo box della traccia, o
    del suo testo se non usa i box: quella da proporre per il giro armonico
    che gli verra' accodato. None se non c'e' niente da cui ricavarla."""
    text = max(track.clips, key=lambda c: c.start_beat).text if track.clips else track.text
    if not text.strip():
        return None
    try:
        return detect_key_of_text(text, project.patterns, track.instrument.default_octave)
    except (NotationError, ValueError):
        return None   # testo con errori di sintassi: si ripiega sulla tonalita' del progetto


class ChordProgressionDialog(_GeneratedTrackDialogBase):
    """Genera un giro armonico (simboli di accordo, vedi
    core.rhythm_generate.generate_chord_progression) per una traccia
    polifonica: il punto di partenza quando il brano non ha ancora accordi
    da far seguire a basso e accompagnamento. Gli stili proposti sono quelli
    del modo (maggiore/minore) della tonalita' scelta."""

    VARIABILITY_ASPECTS = ("notes",)   # nel giro armonico contano solo note e armonia

    def __init__(self, parent, project, instrument_name, context_label, default_bars=0, track_name=None,
                 default_key=None):
        """Propone la tonalita' del progetto se impostata, altrimenti
        default_key (es. quella del box dopo cui va il giro, vedi
        last_box_key), altrimenti Do maggiore."""
        self.default_bars = max(0, min(256, default_bars))
        tonic, mode, _flats = parse_key((project.key or "").strip() or default_key or "")
        self.default_key = next(k for k in KEY_CHOICES if parse_key(k)[:2] == (tonic, mode))
        super().__init__(parent, project, instrument_name, context_label, tr("Genera giro armonico"), track_name)
        self.variability_slider.setToolTip(
            tr("0% = gli accordi dello stile cosi' come sono. Piu' alta: accordi arricchiti "
            "(settime, none, sus), dominanti secondarie e II-V verso l'accordo successivo, "
            "sostituti di tritono, IV minore prima della tonica; con la cadenza finale, "
            "cadenze diverse (plagale, iv minore, bVII7...).")
        )

    def _build_controls(self, controls_row):
        controls_row.addWidget(QLabel(tr("Tonalità:")))
        self.key_combo = QComboBox()
        for key in KEY_CHOICES:
            self.key_combo.addItem(key, key)
        self.key_combo.setCurrentIndex(KEY_CHOICES.index(self.default_key))
        self.key_combo.currentIndexChanged.connect(self._on_key_changed)
        controls_row.addWidget(self.key_combo)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Stile:")))
        self.style_combo = QComboBox()
        self._fill_styles()
        self.style_combo.currentIndexChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.style_combo)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Durata di ogni accordo:")))
        self.chord_duration_combo = QComboBox()
        for label, value in CHORD_DURATION_CHOICES:
            self.chord_duration_combo.addItem(label, value)
        self.chord_duration_combo.setCurrentIndex(1)
        self.chord_duration_combo.setToolTip(
            tr("Moltiplica la durata prevista dallo stile (di solito una battuta per accordo; "
            "nel blues alcuni accordi durano di piu').")
        )
        self.chord_duration_combo.currentIndexChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.chord_duration_combo)

        controls_row.addSpacing(12)
        controls_row.addWidget(QLabel(tr("Battute:")))
        self.bars_spin = QSpinBox()
        self.bars_spin.setRange(0, 256)
        self.bars_spin.setSpecialValueText(tr("Giro intero"))
        self.bars_spin.setValue(self.default_bars)
        self.bars_spin.setToolTip(
            tr("Il giro viene ripetuto finche' non copre queste battute. "
            "'Giro intero' = il giro una volta sola.")
        )
        self.bars_spin.valueChanged.connect(self._regenerate_preview)
        controls_row.addWidget(self.bars_spin)

    def _fill_styles(self):
        """Riempie la combo degli stili con quelli del modo della tonalita'
        scelta, mantenendo lo stile corrente se e' ancora fra quelli."""
        mode = parse_key(self.key_combo.currentData())[1]
        current = self.style_combo.currentData()
        self.style_combo.blockSignals(True)
        self.style_combo.clear()
        for value, label in PROGRESSION_STYLE_LABELS:
            if PROGRESSION_STYLES[value]["mode"] == mode:
                self.style_combo.addItem(label, value)
        index = self.style_combo.findData(current)
        self.style_combo.setCurrentIndex(max(0, index))
        self.style_combo.blockSignals(False)

    def _on_key_changed(self):
        self._fill_styles()
        self._regenerate_preview()

    def _generate_text(self, seed=None) -> str:
        return generate_chord_progression(
            self.key_combo.currentData(), self.style_combo.currentData(),
            bars=self.bars_spin.value(), chord_bars=self.chord_duration_combo.currentData(),
            bar_beats=self.bar_beats, ending=self.ending_check.isChecked(), **self._variation_kwargs(seed),
        )

    def _build_options(self, options_row):
        self.ending_check = QCheckBox(tr("Cadenza finale"))
        self.ending_check.setToolTip(
            tr("Chiude il giro sulla tonica: l'ultima battuta diventa l'accordo di tonica, preceduto "
            "da un accordo di cadenza (V7; con la variabilita' anche plagale, iv minore, bVII7...). "
            "Senza spunta il giro resta aperto, pronto a ripetersi."))
        self.ending_check.toggled.connect(self._regenerate_preview)
        options_row.addWidget(self.ending_check)
