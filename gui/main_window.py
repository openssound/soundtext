import os
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QFont, QKeySequence
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QSplitter, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QScrollArea, QToolBar, QStatusBar, QComboBox, QApplication, QStackedWidget, QMessageBox, QToolButton, QButtonGroup, QFrame,
    QSizePolicy, QMenu, QDialog, QDoubleSpinBox, QCheckBox,
)
from core.i18n import tr

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.model import Project
from core.instruments import set_session_instruments
from core.history import ProjectHistory
from core.playback import PlaybackEngine
from core import settings as app_settings

from . import questions
from .welcome import Welcome
from .voicing_picker import NotationEditor
from .tempo_spin import TempoSpinBox
from .highlighter import NotationHighlighter
from .theme import (ACCENT, ACCENT_DIM, BAD, VALIDATION_STYLE, dim, get_active_theme, palette_for, stylesheet_for,
                    set_active_theme)
from .icons import icon
from .main_window_mixer import MixerMixin
from .main_window_project import ProjectMixin
from .main_window_access import AccessibilityMixin
from .main_window_playback import PlaybackMixin
from .metronome_engine import MetronomeEngine
from .level_monitor import LevelMonitor
from .wav_export import WavExport
from .track_generators import TrackGenerators
from .soundfont_menu import SoundFontMenu
from .loop_region import LoopRegion
from .play_highlight import TrackPlayHighlight
from .project_autosave import ProjectAutosave
from .arrangement_view import HEADER_WIDTH, ROW_GAP, RULER_HEIGHT, ArrangementView
from .track_header import make_add_track_button, refresh_add_track_icon
from .effects_panel import EffectsPanel

# Velocita' d'ascolto in percento (tendina della barra e Riproduzione -> Velocita' d'ascolto)
LISTENING_SPEEDS = (100, 90, 80, 75, 70, 60, 50)


class MainWindow(AccessibilityMixin, MixerMixin, ProjectMixin, PlaybackMixin, QMainWindow):
    def __init__(self):
        super().__init__()
        self.levels = LevelMonitor(self)   # vu-meter, spia di clipping, Analizza livelli
        self.wav_export = WavExport(self)  # mix, tracce e stem in WAV, congelamento
        self.soundfont = SoundFontMenu(self)   # menu Suoni -> SoundFont
        self.generators = TrackGenerators(self)  # batteria, basso, giro, accompagnamento, tastiera
        # Va fatto prima di costruire qualunque testata di traccia (vedi
        # refresh_mixer): quelle testate leggono il tema attivo per colorarsi,
        # non seguono automaticamente lo QSS globale (vedi
        # theme.track_card_colors/_apply_theme).
        set_active_theme(app_settings.get_theme())
        self.setWindowTitle(self.APP_TITLE)
        self.resize(*self._initial_size())

        self.project = Project(name=tr("Nuovo progetto"))
        self.current_path = None
        self._file_has_skipped_lines = False    # vedi _show_file_warnings
        self.current_track_name = None
        self._reorganize_workers = set()        # vedi _run_reorganize
        # Modifiche non ancora salvate (vedi _mark_dirty/closeEvent in
        # gui.main_window_project): azzerato da _replace_project (nuovo/apri/
        # importa - il progetto appena caricato e' per definizione "a
        # riposo") e da save_project/save_project_as.
        self._dirty = False
        self._audio_song_dialog = None     # «Da audio a brano», anche chiusa: riaprendola si ritrova il lavoro (vedi audio_song)
        self._song_trial_dialog = None     # «Prova sul brano», se e' aperta (vedi song_trial)
        # Copia di recupero delle modifiche non salvate (vedi
        # gui.project_autosave e core.autosave).
        self.autosave = ProjectAutosave(self)
        self.playback = PlaybackEngine()
        # Cronologia di Annulla/Ripeti dell'intero progetto (vedi _mark_dirty)
        self.history = ProjectHistory()
        self._restoring_history = False
        self.track_headers = {}

        # Stato di riproduzione (barra di avanzamento + evidenziazione token)
        self._playback_start_wall = None       # time.time() dell'inizio riproduzione corrente
        self._playback_offset_beats = 0.0        # da quale beat e' partito questo "segmento" di playback
        self._playback_duration_beats = 0.0
        # Beat a cui e' stata messa in pausa la riproduzione (vedi pause()),
        # None se non e' in pausa: distinto da uno Stop vero e proprio (che
        # invece azzera la posizione), permette al pulsante Play/Pausa in
        # toolbar di farla ripartire da dove si era interrotta.
        self._playback_paused_beat = None
        self._playback_timer = QTimer(self)
        self._playback_timer.setInterval(100)
        self._playback_timer.timeout.connect(self._update_playback_progress)
        self.track_highlight = TrackPlayHighlight(self)   # il token che si sta ascoltando nell'editor
        # Debounce del riavvio playback su modifica Mute/Solo/Volume/Pan/Master:
        # ogni modifica riarma questo timer invece di riavviare subito, cosi'
        # un trascinamento rapido di uno slider (molti valueChanged ravvicinati)
        # produce UN SOLO riavvio (con re-render/re-play) quando l'interazione
        # si ferma, invece di uno per ogni tick — che altrimenti si accodano
        # tutti sul lock del synth condiviso, facendo crescere enormemente
        # l'attesa prima che si senta l'ultima impostazione scelta.
        self._mixer_restart_timer = QTimer(self)
        self._mixer_restart_timer.setSingleShot(True)
        self._mixer_restart_timer.setInterval(150)
        self._mixer_restart_timer.timeout.connect(self._perform_pending_mixer_restart)
        self._mixer_restart_pending = False

        # Preparazione dell'ascolto in sottofondo (precaricamento dei plugin
        # e pre-rendering delle tracce con plugin/effetti, vedi
        # _prepare_playback_now) dopo l'apertura del progetto o una modifica:
        # una sola quando le modifiche si fermano, non una per ogni tasto
        # premuto o tick di una manopola.
        self._playback_prepare_timer = QTimer(self)
        self._playback_prepare_timer.setSingleShot(True)
        self._playback_prepare_timer.setInterval(1000)
        self._playback_prepare_timer.timeout.connect(self._prepare_playback_now)

        # Mappa (beat -> bpm/metrica) del brano in riproduzione: calcolata da
        # play() (vedi core.tempo_map) e usata per tenere sincronizzati barra
        # di avanzamento, campi Tempo/Metrica e metronomo con eventuali cambi
        # dichiarati nel progetto, invece di assumere un tempo/metrica
        # costante per tutto il brano.
        self._playback_tempo_map = []
        self._playback_metrica_map = []

        # Metronomo della riproduzione ensemble (gui.metronome_engine): il
        # checkbox in toolbar parte SEMPRE deselezionato all'avvio del
        # programma (non e' un'impostazione persistente tra sessioni).
        self.metronome_engine = MetronomeEngine(self)
        self.metronome_engine.set_position_source(self._stream_position_beats)
        self.loop = LoopRegion(self)       # la sezione A-B da ripetere (menu Riproduzione -> Loop)

        self._build_ui()
        self._build_menu()
        self._setup_accessibility()        # annunci della barra di stato (creata dal menu); errori per F8
        self.refresh_mixer()
        self.refresh_master_fx_button()
        # Vista di default all'avvio: Struttura brano (vedi
        # _toggle_arrangement_view), utile per farsi un'idea d'insieme del
        # brano appena aperto invece del testo di una singola traccia.
        self.arrangement_action.setChecked(True)

    # ------------------------------------------------------------------ UI

    @staticmethod
    def _initial_size():
        """All'apertura: l'85% dello schermo disponibile, almeno 1200 x 720
        (e mai piu' dello schermo), cosi' la barra dei comandi ha spazio."""
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if screen is None:
            return 1200, 720
        area = screen.availableGeometry()
        width = min(area.width(), max(1200, int(area.width() * 0.85)))
        height = min(area.height(), max(720, int(area.height() * 0.85)))
        return width, height

    def _build_ui(self):
        splitter = QSplitter(Qt.Horizontal)

        # --- Colonna sinistra: tracce (solo vista Testo) -----------------
        # Le stesse testate (gui.track_header: nome, strumento, M/S/●, ⋯,
        # manopole Vol e Pan) che nella vista Struttura brano stanno a
        # sinistra di ogni riga: qui una sotto l'altra, per scegliere la
        # traccia di cui modificare il testo.
        left = QWidget()
        self.mixer_panel = left
        # Stesse posizioni e dimensioni della colonna delle testate nella
        # vista Struttura: passando da una vista all'altra le tracce non si
        # spostano. Il titolo sta dove la' c'e' il righello (sotto il bordo di
        # 1 px della tela), le testate sono larghe HEADER_WIDTH e, come la',
        # la colonna non ha una sua barra di scorrimento (si scorre con la
        # rotella).
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(1, 1, 0, 0)
        left_layout.setSpacing(0)
        title = QLabel(tr("Tracce"))
        title.setFixedHeight(RULER_HEIGHT)
        title.setStyleSheet("font-size: 13px; font-weight: bold; padding: 0 6px;")
        left_layout.addWidget(title)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.mixer_container = QWidget()
        self.mixer_layout = QVBoxLayout(self.mixer_container)
        self.mixer_layout.setContentsMargins(0, 0, 0, 0)
        self.mixer_layout.setSpacing(ROW_GAP)
        # Come nella vista Struttura: un solo pulsante, subito sotto l'ultima
        # testata (refresh_mixer inserisce le testate prima di lui); le
        # azioni sulle singole tracce stanno nel menu ⋯ di ogni testata.
        self.mixer_add_track_btn = make_add_track_button(self.populate_add_track_menu, HEADER_WIDTH - 20)
        self.mixer_layout.addWidget(self.mixer_add_track_btn, 0, Qt.AlignHCenter)
        self.mixer_layout.addStretch()
        self.scroll.setWidget(self.mixer_container)
        left_layout.addWidget(self.scroll)
        # Larga quanto le testate (piu' il bordo): il resto della finestra va
        # all'editor.
        self._tracks_column_width = HEADER_WIDTH
        left.setFixedWidth(HEADER_WIDTH + 1)

        # --- Colonna destra: editor notazione ---------------------------
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setSpacing(8)

        self.track_title = QLabel(tr("Nessuna traccia selezionata"))
        self.track_title.setStyleSheet("font-size: 16px; font-weight: bold; padding: 2px 0;")
        # Con word-wrap un titolo lungo non fa crescere il minimumSizeHint
        # della finestra oltre la sua larghezza (che il window manager
        # sarebbe costretto ad allargare).
        self.track_title.setWordWrap(True)
        title_row = QHBoxLayout()
        right_layout.addLayout(title_row)
        title_row.addWidget(self.track_title, 1)
        # Strumenti sul testo della traccia: pulsanti piccoli in alto, della
        # loro larghezza (prima erano una fila larga quanto la finestra sotto l'editor)
        freeze_btn = QToolButton()
        freeze_btn.setText(tr("Congela accordi"))
        freeze_btn.setToolTip(
            tr("Sostituisce ogni accordo astratto (es. Cmaj7) con il blocco di note concrete\n"
            "generato dal motore di voicing per lo strumento di questa traccia.")
        )
        freeze_btn.clicked.connect(self.freeze_chords)
        relative_btn = QToolButton()
        relative_btn.setText(tr("Altezze relative e tonalità"))
        relative_btn.setToolTip(
            tr("Riscrive le note della traccia con le ottave relative (rel:) e, se il brano ha una\n"
               "tonalità, con le sue alterazioni (key=): stesse note, testo più corto.")
        )
        relative_btn.clicked.connect(self.rewrite_relative)
        self.text_tool_buttons = (freeze_btn, relative_btn)
        # i comandi sul testo stanno in un contenitore: nella vista Partitura
        # spariscono tutti insieme (vedi _apply_text_page)
        self.text_tools = QWidget()
        tools_layout = QHBoxLayout(self.text_tools)
        tools_layout.setContentsMargins(0, 0, 0, 0)
        for button in self.text_tool_buttons:
            button.setObjectName("textTool")
            tools_layout.addWidget(button, 0, Qt.AlignTop)
        title_row.addWidget(self.text_tools, 0, Qt.AlignTop)
        # Come nel dialogo del box: la traccia con il contenuto dei pattern al
        # posto dei %Nome, in sola lettura, in un secondo editor (quello vero
        # resta com'e'). Visibile solo se la traccia usa dei pattern.
        self.expand_patterns_check = QCheckBox(tr("Espandi i pattern"))
        self.expand_patterns_check.setToolTip(tr("Mostra il contenuto dei pattern usati nella traccia "
                                                 "(in sola lettura)"))
        self.expand_patterns_check.toggled.connect(self._on_expand_patterns_toggled)
        self.expand_patterns_check.hide()
        tools_layout.addWidget(self.expand_patterns_check, 0, Qt.AlignTop)

        # Sotto il titolo, il testo della traccia oppure la sua partitura
        # (pulsante Partitura, vedi _apply_text_page): due pagine
        text_page = QWidget()
        text_layout = QVBoxLayout(text_page)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(8)
        self.text_stack = QStackedWidget()
        self.text_stack.addWidget(text_page)
        self.score_panel = None             # gui.score_view.ScoreView, creata la prima volta che serve
        self._score_mode = False
        right_layout.addWidget(self.text_stack, 1)

        # Traccia fatta di box: qui si legge il testo completo, ma si modifica
        # aprendo un box (prima lo diceva il titolo, in una frase lunga)
        self.boxes_banner = QFrame()
        self.boxes_banner.setObjectName("boxesBanner")
        banner_layout = QHBoxLayout(self.boxes_banner)
        banner_layout.setContentsMargins(10, 4, 6, 4)
        self.boxes_banner_label = QLabel(tr("Questa traccia è fatta di box: qui si legge il testo completo, "
                                            "per modificarlo apri un box nella vista Struttura."))
        self.boxes_banner_label.setWordWrap(True)
        banner_layout.addWidget(self.boxes_banner_label, 1)
        to_structure = QToolButton()
        to_structure.setText(tr("Vai alla vista Struttura"))
        to_structure.setObjectName("textTool")
        to_structure.clicked.connect(lambda: self.arrangement_action.setChecked(True))
        banner_layout.addWidget(to_structure)
        self.boxes_banner.setStyleSheet(
            f"QFrame#boxesBanner {{ border-left: 3px solid {ACCENT}; border-radius: 4px; "
            "background-color: rgba(90,169,230,28); }")
        self.boxes_banner.hide()
        text_layout.addWidget(self.boxes_banner)

        self.editor = NotationEditor()
        # Ctrl+Z/Ctrl+Y dell'editor vanno alla cronologia unica del progetto
        # (menu Modifica), che raggruppa la digitazione per pause.
        self.editor.use_window_undo()
        self.editor.setFont(QFont("Monospace", 11))
        self.editor.setToolTip(
            tr("Notazione della traccia corrente. Colori: note (azzurro), accordi (ambra), "
            "percussioni (viola), comandi di stato N: N@ (verde), riferimenti %pattern e &midi "
            "(corallo), blocchi [...] (giallo), pause (grigio). Doppio click su un accordo per "
            "scegliere un voicing alternativo. Seleziona una sequenza e tasto destro per "
            "Play / Raggruppa / Trasforma in pattern. Durante la digitazione compare un "
            "autocompletamento per qualità d'accordo, stili di voicing, percussioni/dinamiche "
            "e riferimenti %pattern/&midi: frecce per scorrere, Invio/Tab per confermare, Esc per chiudere.")
        )
        self.editor.setPlaceholderText(
            tr("Seleziona o crea una traccia per scrivere la notazione, es:\n"
            "16: 100@ c*4 e*4 g*4 e*4 [c*4 e*4 g*4]")
        )
        self.editor.textChanged.connect(self.on_editor_changed)
        self.editor.on_double_click_token = self._on_editor_double_click
        self.editor.on_selection_context_menu = self._on_editor_selection_context_menu
        self.editor.on_completion_request = self._editor_completions
        self.editor.on_token_context_menu = self._on_editor_token_context_menu
        self.editor.enable_reference_preview(self._on_editor_reference_preview)
        self.highlighter = NotationHighlighter(self.editor.document())
        self.editor.enable_line_numbers()
        text_layout.addWidget(self.editor)

        self.expanded_editor = NotationEditor()
        self.expanded_editor.setAccessibleName(tr("Testo con i pattern espansi"))
        self.expanded_editor.setFont(QFont("Monospace", 11))
        self.expanded_editor.setReadOnly(True)
        self._expanded_highlighter = NotationHighlighter(self.expanded_editor.document())
        self.expanded_editor.hide()
        text_layout.addWidget(self.expanded_editor)

        # Riga sottile in fondo all'editor: sintassi valida, avvisi sulle
        # battute (un clic porta al primo) o errore (vedi _validate_current)
        self.validation_label = QLabel("")
        self.validation_label.setStyleSheet(VALIDATION_STYLE)
        self.validation_label.installEventFilter(self)
        text_layout.addWidget(self.validation_label)

        # Area centrale: due pagine intercambiabili (vedi
        # _toggle_arrangement_view) - l'editor di testo classico (sopra) e la
        # vista "Struttura brano" ad arrangiamento a box (gui.arrangement_view),
        # alternativa per lavorare sulla struttura del brano su piu' tracce
        # invece che nota per nota su una traccia alla volta. La colonna
        # mixer a sinistra resta invariata in entrambe le modalita'.
        self.center_stack = QStackedWidget()
        self.center_stack.addWidget(right)
        self.arrangement_view = ArrangementView(self)
        self.center_stack.addWidget(self.arrangement_view)
        self.welcome = Welcome(self.center_stack, self)     # col brano vuoto (refresh_mixer)

        splitter.addWidget(left)
        splitter.addWidget(self.center_stack)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        # Pannello Effetti in fondo (gui.effects_panel), nascosto finche' non
        # si preme FX su una traccia.
        self.effects_panel = EffectsPanel(self)
        outer_splitter = QSplitter(Qt.Vertical)
        # Sotto le due viste, la riga del Master (allineata alla colonna delle
        # tracce) con la barra di avanzamento accanto: vedi _build_bottom_row.
        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(splitter, 1)
        self._bottom_row = QHBoxLayout()
        self._bottom_row.setContentsMargins(0, 0, 0, 0)
        self._bottom_row.setSpacing(0)
        main_layout.addLayout(self._bottom_row)
        outer_splitter.addWidget(main_area)
        outer_splitter.addWidget(self.effects_panel)
        outer_splitter.setStretchFactor(0, 3)
        outer_splitter.setStretchFactor(1, 1)
        outer_splitter.setChildrenCollapsible(False)
        self.central_splitter = outer_splitter

        self.setCentralWidget(outer_splitter)
        self.setStatusBar(QStatusBar())
        # La barra di stato e' solo per i messaggi: le scorciatoie della vista
        # Struttura stanno in "? Come si usa" (gui.arrangement_view.HELP_TEXT),
        # nei suggerimenti dei pulsanti e nella ricerca dei comandi (Ctrl+K).

    def _build_menu(self):
        menubar = self.menuBar()

        self._build_file_menu(menubar)
        self._build_edit_menu(menubar)
        self._build_view_menu(menubar)
        self._build_track_menu(menubar)
        self._build_compose_menu(menubar)
        self._build_playback_menu(menubar)
        self._build_sounds_menu(menubar)
        self._build_options_menu(menubar)
        self._build_help_menu(menubar)
        self._build_toolbar()

    def _build_file_menu(self, menubar):
        # Ordine: Progetto, Modifica, Vista, Traccia, Componi, Riproduzione,
        # Suoni, Opzioni, Aiuto. Import ed export stanno in sottomenu (del
        # progetto e della traccia): la palette dei comandi (Ctrl+K) li
        # trova comunque per nome, col percorso "Progetto › Esporta".
        file_menu = menubar.addMenu(tr("&Progetto"))
        file_menu.addAction(self._action(tr("Nuovo"), self.new_project, "Ctrl+N", tr("Crea un nuovo progetto vuoto.")))
        file_menu.addAction(self._action(tr("Nuovo brano in 60 secondi..."), self.new_quick_song, None, tr(
            "Un brano completo da un genere, un'atmosfera e una durata, in sezioni (box) da modificare.")))
        file_menu.addAction(self._action(tr("Da audio a brano..."), self.audio_song, None, tr(
            "Da una registrazione con più strumenti ricava melodia, accompagnamento, accordi, basso e batteria, da "
            "correggere ascoltando e da aprire come brano nuovo.")))
        file_menu.addAction(self._action(tr("Apri..."), self.open_project, "Ctrl+O", tr("Apri un progetto .st esistente.")))
        file_menu.addAction(self._action(tr("Apri esempio..."), self.open_example, None,
                                          tr("Apri uno dei brani d'esempio .st, per studiarlo o partire da lì: "
                                             "l'originale non viene modificato, Salva chiede dove salvare la copia.")))
        file_menu.addAction(self._action(tr("Salva"), self.save_project, "Ctrl+S", tr("Salva il progetto corrente.")))
        file_menu.addAction(self._action(tr("Salva con nome..."), self.save_project_as, "Ctrl+Shift+S",
                                          tr("Salva il progetto corrente con un nuovo nome/percorso.")))
        file_menu.addSeparator()
        import_menu = file_menu.addMenu(tr("Importa"))
        import_menu.addAction(self._action(tr("MIDI..."), self.import_midi, "Ctrl+Shift+I",
                                            tr("Crea un nuovo progetto da un file MIDI (una traccia per canale).")))
        import_menu.addAction(self._action(tr("MusicXML..."), self.import_musicxml, None,
                                            tr("Crea un nuovo progetto da una partitura MusicXML (MuseScore, Finale, "
                                               "Sibelius, Dorico...): una traccia per parte, con le sigle degli accordi.")))
        import_menu.addAction(self._action(tr("ABC..."), self.import_abc, None,
                                            tr("Crea un nuovo progetto da un brano in notazione ABC (.abc: abcjs, "
                                               "EasyABC, raccolte di musica tradizionale): una traccia per voce.")))
        import_menu.addAction(self._action(tr("MTXT..."), self.import_mtxt, None,
                                            tr("Crea un nuovo progetto da un file MTXT (.mtxt, un evento per riga "
                                               "con i tempi in quarti): una traccia per canale, come un MIDI.")))
        export_menu = file_menu.addMenu(tr("Esporta"))
        export_menu.addAction(self._action(
            tr("Mix audio (WAV, MP3, FLAC, OGG)..."), self.wav_export.mix,
            tooltip=tr("Esporta il brano come si sente (tracce udibili, comprese le tracce audio) "
            "in un file WAV (48 kHz / 24 bit), MP3, FLAC o OGG: il formato si sceglie nel dialogo.")))
        export_menu.addAction(self._action(
            tr("Tutte le tracce, una per file (stem)..."), self.wav_export.stems,
            tooltip=tr("Un file audio per traccia (quelle non silenziate; WAV, MP3, FLAC o OGG), tutti dall'inizio del brano e lunghi "
                       "uguale: per mixare in un altro programma o mandare le parti a un altro musicista.")))
        export_menu.addAction(self._action(tr("MIDI..."), self.export_midi, "Ctrl+Shift+E",
                                            tr("Esporta l'intero ensemble (tracce udibili) in un file MIDI.")))
        export_menu.addSeparator()
        export_menu.addAction(self._action(
            tr("Partitura PDF..."), self.export_score_pdf,
            tooltip=tr("Esporta le tracce udibili come partitura in PDF, pronta da stampare.")))
        export_menu.addAction(self._action(
            tr("Partitura MusicXML..."), self.export_musicxml,
            tooltip=tr("Esporta le tracce udibili come partitura MusicXML, da aprire e stampare "
            "con MuseScore, Finale, Sibelius o Dorico: note, sigle degli accordi, tonalità e metrica.")))
        export_menu.addAction(self._action(
            tr("Partitura ABC..."), self.export_abc,
            tooltip=tr("Esporta le tracce udibili in notazione ABC (testo), da aprire con abcjs, "
            "EasyABC o abcm2ps: note, sigle degli accordi, tonalità, metrica e testo cantato.")))
        export_menu.addSeparator()
        export_menu.addAction(self._action(
            tr("MTXT..."), self.export_mtxt,
            tooltip=tr("Esporta le tracce udibili in MTXT (testo, un evento per riga): note, strumenti, "
            "automazioni, tempo e metrica, come nel MIDI.")))
        file_menu.addAction(self._action(
            tr("Copia il link del brano"), self.copy_share_link,
            tooltip=tr("Copia negli appunti un link che apre il brano nell'app web di SoundText (telefono o browser): "
                       "chi lo riceve lo ascolta e lo salva senza installare niente.")))
        file_menu.addSeparator()
        file_menu.addAction(self._action(
            tr("Cache su disco..."), self.manage_disk_cache,
            tooltip=tr("Quanto spazio occupano i rendering salvati accanto ai progetti, e i pulsanti per "
                       "svuotarli.")))
        file_menu.addSeparator()
        file_menu.addAction(self._action(tr("Esci"), self.close, "Ctrl+Q"))

    def _build_edit_menu(self, menubar):
        edit_menu = menubar.addMenu(tr("&Modifica"))
        self.undo_action = self._action(tr("Annulla"), self.undo, tooltip=tr("Annulla l'ultima modifica al progetto."))
        self.undo_action.setShortcuts([QKeySequence(QKeySequence.Undo)])
        self.redo_action = self._action(tr("Ripeti"), self.redo, tooltip=tr("Ripete la modifica appena annullata."))
        self.redo_action.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        edit_menu.addAction(self.undo_action)
        edit_menu.addAction(self.redo_action)
        self._update_undo_actions()
        # Azioni sul box selezionato: le scorciatoie valgono nella vista
        # Struttura (Canc, S nell'editor di testo restano tasti normali).
        edit_menu.addSeparator()
        edit_menu.addAction(self._view_action(tr("Elimina il box selezionato"), self.arrangement_view.delete_selected_box,
                                              [QKeySequence.Delete]))
        edit_menu.addAction(self._view_action(tr("Duplica il box selezionato"),
                                              self.arrangement_view.duplicate_selected_box, ["Ctrl+D"]))
        edit_menu.addAction(self._view_action(tr("Dividi la clip audio alla testina"),
                                              self.arrangement_view.split_selected_at_playhead, ["S"]))
        # Accessibilita': errori e posizione si leggono, non solo si vedono
        edit_menu.addSeparator()
        edit_menu.addAction(self._action(tr("Vai all'errore successivo"), lambda: self.go_to_issue(1), "F8",
                                         tr("Porta il cursore al prossimo errore o avviso della traccia e ne annuncia il messaggio.")))
        edit_menu.addAction(self._action(tr("Vai all'errore precedente"), lambda: self.go_to_issue(-1), "Shift+F8",
                                         tr("Porta il cursore all'errore o all'avviso precedente e ne annuncia il messaggio.")))
        edit_menu.addAction(self._action(tr("Dove sono?"), self.where_am_i, "Ctrl+Shift+W",
                                         tr("Dice dove sta il cursore: traccia, battuta, tempo, nota o accordo e box.")))

    def _build_view_menu(self, menubar):
        view_menu = menubar.addMenu(tr("&Vista"))
        self.arrangement_action = QAction(tr("Struttura brano (a box)"), self, checkable=True)
        self.arrangement_action.setShortcut(QKeySequence("Ctrl+Shift+B"))
        self.arrangement_action.setToolTip(
            tr("Passa alla vista ad arrangiamento a box (tutte le tracce sullo stesso asse tempo) "
            "per lavorare sulla struttura del brano invece che sul testo di una traccia alla volta.")
        )
        self.arrangement_action.toggled.connect(self._toggle_arrangement_view)
        view_menu.addAction(self.arrangement_action)
        view_menu.addAction(self._action(
            tr("Partitura..."), self.show_score_view, "Ctrl+Shift+P",
            tr("Mostra le tracce su pentagramma, aggiornate mentre scrivi; da lì esporti in PDF e stampi.")))
        view_menu.addSeparator()
        view_menu.addAction(self._view_action(tr("Ingrandisci (zoom)"), self.arrangement_view.zoom_in,
                                              ["Ctrl+=", "Ctrl++"]))
        view_menu.addAction(self._view_action(tr("Riduci (zoom)"), self.arrangement_view.zoom_out, ["Ctrl+-"]))
        view_menu.addAction(self._view_action(tr("Zoom normale"), self.arrangement_view.zoom_reset, ["Ctrl+0"]))
        row_height_menu = view_menu.addMenu(tr("Altezza delle tracce"))
        row_height_menu.setToolTip(tr("Nella vista Struttura brano: righe più alte mostrano meglio le note "
                                      "dentro i box (anche Ctrl+Maiusc+rotellina)."))
        self._row_height_group = QActionGroup(self)
        self._row_height_actions = {}
        from .arrangement_view import ROW_HEIGHTS
        for height, label in zip(ROW_HEIGHTS, (tr("Normale"), tr("Alta"), tr("Molto alta"))):
            act = QAction(label, self, checkable=True)
            act.triggered.connect(lambda _checked=False, h=height: self.arrangement_view.set_row_height(h))
            self._row_height_group.addAction(act)
            row_height_menu.addAction(act)
            self._row_height_actions[height] = act
        self.sync_row_height_actions()
        view_menu.addSeparator()
        # dimensione del testo: scorciatoie valide col fuoco nell'editor (vedi gui.text_zoom)
        view_menu.addActions(self.editor.text_zoom_actions)
        # Spazio e R: tasti singoli, solo nella vista Struttura (nell'editor
        # di testo servono a scrivere); nei menu restano F5 e Ctrl+R.
        self._view_action("Play/Pausa", self.toggle_play_pause, ["Space"])
        self._view_action(tr("Registra nella traccia audio"), lambda: self.record_into_audio_track(), ["R"])

    def _build_track_menu(self, menubar):
        track_menu = menubar.addMenu(tr("&Traccia"))
        add_menu = track_menu.addMenu(tr("Aggiungi"))
        add_menu.addAction(self._action(tr("Traccia..."), self.add_track, "Ctrl+T"))
        add_menu.addAction(self._action(
            tr("Traccia con strumento virtuale (VST3/LV2)..."), self.add_plugin_track,
            tooltip=tr("Traccia le cui note le suona un plugin VST3 (o LV2) invece del SoundFont.")))
        add_menu.addAction(self._action(
            tr("Traccia audio..."), self.add_audio_track,
            tooltip=tr("Traccia per file audio registrati (voce, chitarra, tastiera...).")))
        track_menu.addAction(self._action(tr("Modifica nome/strumento..."), self.edit_track, "Ctrl+E"))
        synth_menu = track_menu.addMenu(tr("Strumento plugin"))
        synth_menu.addAction(self._action(
            tr("Scegli (VST3/LV2)..."), self.choose_track_synth,
            tooltip=tr("Fa suonare le note della traccia a uno strumento virtuale installato (VST3, o LV2 "
                    "su Linux) invece che al SoundFont.")))
        synth_menu.addAction(self._action(
            tr("Parametri..."), self.edit_track_synth,
            tooltip=tr("Riapre i parametri (e l'interfaccia grafica) dello strumento plugin della traccia selezionata.")))
        track_menu.addAction(self._action(tr("Rimuovi traccia selezionata"), self.remove_track))
        track_menu.addSeparator()
        track_import_menu = track_menu.addMenu(tr("Importa in questa traccia"))
        track_import_menu.addAction(self._action(tr("MIDI..."), self.import_midi_into_selected_track))
        track_import_menu.addAction(self._action(
            tr("Audio → notazione (microfono o file)..."), self.import_audio_into_selected_track,
            tooltip=tr("Registra dal microfono o carica un file audio (.wav/.mp3/.m4a) e lo converte in notazione.")
        ))
        track_import_menu.addAction(self._action(
            tr("File audio come clip (traccia audio)..."), self.import_audio_clip_into_selected_track,
            tooltip=tr("Aggiunge un file audio (.wav, mp3, flac, m4a, ogg...) come clip in coda "
            "alla traccia audio selezionata.")
        ))
        track_export_menu = track_menu.addMenu(tr("Esporta questa traccia"))
        track_export_menu.addAction(self._action(tr("MIDI..."), self.export_selected_track_midi))
        track_export_menu.addAction(self._action(
            tr("Audio (WAV, MP3, FLAC, OGG)..."), self.export_selected_track_wav,
            tooltip=tr("Esporta in un file audio solo la traccia selezionata, come si sente in Solo (con i suoi effetti).")
        ))
        track_export_menu.addAction(self._action(
            tr("WAV asciutto (per il re-amping)..."), lambda: self.export_selected_track_wav(dry=True),
            tooltip=tr("Esporta la traccia senza effetti, riverbero/chorus e pan, da far passare "
            "in un simulatore di amplificatore esterno.")
        ))
        track_menu.addAction(self._action(
            tr("Congela tutte le trasformazioni"), self.freeze_all_transforms,
            tooltip=tr("Scrive per esteso le note di tutti i richiami con funzioni della traccia.")
        ))
        track_menu.addSeparator()
        track_menu.addAction(self._action(
            tr("Registra nella traccia audio..."), self.record_into_audio_track, "Ctrl+R",
            tooltip=tr("Registra voce, chitarra o tastiera dalla scheda audio mentre suona il resto del brano.")
        ))
        track_menu.addAction(self._action(
            tr("Suona con la tastiera in questa traccia..."), self.generators.play_keyboard,
            tooltip=tr("Registra una performance suonata con la tastiera del computer e la converte in notazione.")
        ))

    def _build_compose_menu(self, menubar):
        compose_menu = menubar.addMenu(tr("&Componi"))
        generate_menu = compose_menu.addMenu(tr("Genera nella traccia selezionata"))
        generate_menu.addAction(self._action(
            tr("Batteria..."), self.generators.drums,
            tooltip=tr("Genera un giro di batteria per genere (rock, funk, disco, reggae, punk, soul, bossa nova, rock'n'roll, shuffle, swing), senza IA: "
            "istantaneo, con variabilità regolabile, nessun modello. Richiede una traccia percussiva.")
        ))
        generate_menu.addAction(self._action(
            tr("Basso da accordi..."), self.generators.bass,
            tooltip=tr("Genera una linea di basso che segue gli accordi già scritti in un'altra traccia "
            "del progetto (fondamentale, walking, blues, ottavi, reggae, bossa, shuffle...), senza IA.")
        ))
        generate_menu.addAction(self._action(
            tr("Giro armonico..."), self.generators.progression,
            tooltip=tr("Genera una progressione di accordi (pop, rock, blues, jazz, cadenza andalusa...) "
            "nella tonalità scelta, da cui far derivare poi basso e accompagnamento, senza IA. "
            "Richiede uno strumento polifonico.")
        ))
        generate_menu.addAction(self._action(
            tr("Accompagnamento o riff..."), self.generators.melody,
            tooltip=tr("Genera un accompagnamento (strumenti polifonici: accordi battuti, arpeggio, "
            "accordo spezzato, sostenuto, montuno) o un riff/melodia (strumenti monofonici: riff, "
            "botta e risposta, note guida, passaggio scalare, lick blues) che segue gli accordi già "
            "scritti in un'altra traccia del progetto, senza IA. Non per tracce percussive.")
        ))
        compose_menu.addAction(self._action(
            tr("Tonalità del brano..."), self.change_song_key,
            tooltip=tr("Alza o abbassa tutto il brano di semitoni, con l'ascolto: per trovare la tonalità "
                       "giusta per chi canta.")
        ))
        compose_menu.addAction(self._action(
            tr("Arrangia il brano..."), self.arrange_song,
            tooltip=tr("Dalle sezioni della traccia degli accordi (i box Intro, Strofa, Ritornello...) batteria, "
                       "basso e accompagnamento in un passaggio, con l'intensità di ogni sezione, i fill a fine "
                       "sezione e il finale.")))
        compose_menu.addAction(self._action(
            tr("Prova sul brano..."), self.song_trial,
            tooltip=tr("Mette un riff, un ritmo o una melodia (da un pattern o da un file .mid o .st) su un brano e fa "
                       "sentire subito come sta. Il brano non cambia: la prova scelta diventa un brano nuovo.")))
        styles_menu = compose_menu.addMenu(tr("Stili dei generatori"))
        styles_menu.addAction(self._action(
            tr("Salva la traccia come stile..."), self.generators.save_as_style,
            tooltip=tr("Ricava dalla traccia selezionata un nuovo stile per Genera batteria/basso/"
            "accompagnamento/riff (giro base, alternative, fill; note come gradi dell'accordo).")
        ))
        styles_menu.addAction(self._action(
            tr("Stili personali..."), self.generators.manage_styles,
            tooltip=tr("Rinomina o elimina gli stili salvati dai tuoi box, tracce o file MIDI.")
        ))
        compose_menu.addSeparator()
        compose_menu.addAction(self._action(tr("Gestisci libreria pattern (%Nome)..."), self.manage_patterns))
        compose_menu.addAction(self._action(tr("Gestisci libreria MIDI (&Nome)..."), self.manage_midi_library))
        compose_menu.addAction(self._action(
            tr("Trasforma..."), self.transform_reference,
            tooltip=tr("Sceglie una funzione per un pattern (.invert, .retro, .sequence...), con l'ascolto "
                       "prima e dopo.")
        ))
        freeze_comment = QAction(tr("Congela con il commento d'origine"), self)
        freeze_comment.setCheckable(True)
        freeze_comment.setChecked(app_settings.get_freeze_comment())
        freeze_comment.setToolTip(tr("Congela la trasformazione scrive sopra le note da quale richiamo vengono."))
        freeze_comment.toggled.connect(app_settings.set_freeze_comment)
        compose_menu.addAction(freeze_comment)
        compose_menu.addAction(self._action(
            tr("Estrai pattern dalle tracce..."), self.extract_patterns_action,
            tooltip=tr("Individua blocchi ripetuti in tutte le tracce e li converte in pattern riutilizzabili.")
        ))
        compose_menu.addAction(self._action(
            tr("Espandi pattern nelle tracce..."), self.expand_patterns_action,
            tooltip=tr("Sostituisce ogni riferimento %pattern e &midi con i token letterali corrispondenti.")
        ))
        compose_menu.addAction(self._action(
            tr("Converti le tracce in box"), self.convert_to_boxes_action,
            tooltip=tr("Divide in box (vista Struttura brano) le tracce scritte come testo libero, "
                       "dove ci sono pause lunghe. Il brano suona esattamente come prima.")
        ))
        compose_menu.addSeparator()
        compose_menu.addAction(self._action(
            tr("Analizza tonalità..."), self.analyze_key_action,
            tooltip=tr("Analizza le note di tutte le tracce non percussive del progetto e stima la "
            "tonalità (algoritmo di Krumhansl-Schmuckler), impostandola nel campo Tonalità.")))

        compose_menu.addSeparator()
        compose_menu.addAction(self._action(
            tr("Alterazioni con i simboli"), self.accidentals_with_symbols_action,
            tooltip=tr("Riscrive bemolli e diesis con ♭ e ♯ (eb diventa e♭, F#m7 diventa F♯m7): sulla selezione, "
                       "se c'è, altrimenti su tutto il brano. Il suono non cambia.")))
        compose_menu.addAction(self._action(
            tr("Alterazioni come b e #"), self.accidentals_as_letters_action,
            tooltip=tr("Riscrive ♭ e ♯ con le lettere b e #, per i file letti da altri programmi: sulla "
                       "selezione, se c'è, altrimenti su tutto il brano.")))
        compose_menu.addAction(self._action(
            tr("Percussioni con le abbreviazioni"), self.percussion_abbreviations_action,
            tooltip=tr("Scrive le percussioni con le abbreviazioni (kick diventa bd, hihat diventa hh): sulla "
                       "selezione, se c'è, altrimenti su tutto il brano.")))
        compose_menu.addAction(self._action(
            tr("Percussioni con i nomi lunghi"), self.percussion_long_names_action,
            tooltip=tr("Scrive per intero le abbreviazioni delle percussioni (bd diventa kick): sulla "
                       "selezione, se c'è, altrimenti su tutto il brano.")))

    def _build_playback_menu(self, menubar):
        playback_menu = menubar.addMenu(tr("&Riproduzione"))
        self.play_pause_action = self._action(tr("Play ensemble"), self.toggle_play_pause, "F5")
        playback_menu.addAction(self.play_pause_action)
        playback_menu.addAction(self._action(tr("Stop"), self.stop, "F6"))
        playback_menu.addAction(self._action(tr("Suona la nota o l'accordo sotto il cursore"), self.play_token_at_cursor,
                                             "Ctrl+Alt+1", tr("Per controllare quello che si è appena scritto.")))
        playback_menu.addAction(self._action(tr("Suona la battuta corrente"), self.play_bar_at_cursor, "Ctrl+Alt+2",
                                             tr("Il testo fra due stanghette |, intorno al cursore.")))
        playback_menu.addAction(self._action(tr("Suona dal cursore"), self.play_from_cursor, "Ctrl+Alt+3",
                                             tr("Dal cursore alla fine del testo della traccia.")))
        playback_menu.addAction(self._action(
            tr("Analizza livelli..."), self.analyze_levels,
            tooltip=tr("Misura il picco di ogni traccia suonata da sola e del mix, e dove clippano.")))
        # Shift+Spazio vale nella vista Struttura (vedi ArrangementView.preview_action).
        playback_menu.addAction(self.arrangement_view.preview_action)
        playback_menu.addSeparator()
        loop_menu = playback_menu.addMenu(tr("Loop"))
        loop_menu.addAction(self._action(
            tr("Loop: inizio (A) qui"), self.set_loop_start, tr("Ctrl+["),
            tooltip=tr("Imposta l'inizio della sezione da ripetere sul beat in riproduzione "
                    "(o sul punto di pausa).")
        ))
        loop_menu.addAction(self._action(
            tr("Loop: fine (B) qui"), self.set_loop_end, tr("Ctrl+]"),
            tooltip=tr("Imposta la fine della sezione da ripetere sul beat in riproduzione "
                    "(o sul punto di pausa).")
        ))
        self.loop_action = self._action(tr("Ripeti la sezione A-B"), self.toggle_loop, "Ctrl+L",
                                        tooltip=tr("Riproduce in loop la sezione tra A e B."))
        self.loop_action.setCheckable(True)
        self.loop_action.setEnabled(False)
        loop_menu.addAction(self.loop_action)
        loop_menu.addAction(self._action(tr("Cancella loop"), self.clear_loop))
        # Le stesse velocita' della tendina della barra (vedi speed_combo):
        # scegliere qui cambia la tendina, e la tendina spunta la voce qui.
        speed_menu = playback_menu.addMenu(tr("Velocità d'ascolto"))
        speed_menu.setToolTipsVisible(True)
        self.speed_actions = QActionGroup(self)
        for percent in LISTENING_SPEEDS:
            action = QAction(f"{percent}%", self, checkable=True)
            action.setData(percent / 100.0)
            action.setChecked(percent == 100)
            action.setToolTip(tr("Rallenta il brano senza cambiarne l'intonazione, per esercitarsi (anche con "
                                 "il loop A-B). Non cambia il brano né l'esportazione."))
            action.triggered.connect(lambda _checked=False, i=len(self.speed_actions.actions()):
                                     self.speed_combo.setCurrentIndex(i))
            self.speed_actions.addAction(action)
            speed_menu.addAction(action)
        # Nome storico (era una casella nella barra dei comandi): e' un'azione
        # spuntabile con la stessa interfaccia (isChecked/setChecked/toggled).
        self.humanize_checkbox = QAction(tr("Umanizza"), self, checkable=True)
        self.humanize_checkbox.setChecked(app_settings.get_humanize_enabled())
        self.humanize_checkbox.setToolTip(
            tr("Aggiunge una piccola variazione casuale a timing e velocity delle note "
            "(non alla batteria, che riceve solo la variazione di velocity), diversa "
            "ad ogni riproduzione. Intensità regolabile in Opzioni → Umanizza.")
        )
        self.humanize_checkbox.toggled.connect(self._on_humanize_toggled)
        playback_menu.addAction(self.humanize_checkbox)

    def _build_sounds_menu(self, menubar):
        # Suoni: tutto cio' che decide come suonano le tracce.
        sounds_menu = menubar.addMenu(tr("&Suoni"))
        sounds_menu.addAction(self._action(tr("Gestisci strumenti..."), self.manage_instruments,
                                           tooltip=tr("Crea o rimuovi strumenti personalizzati.")))
        soundfont_menu = sounds_menu.addMenu(tr("SoundFont"))
        soundfont_menu.addAction(self._action(tr("Scegli SoundFont (.sf2/.sf3)..."), self.soundfont.choose))
        soundfont_menu.addAction(self._action(tr("Usa rilevamento automatico del SoundFont"), self.soundfont.reset))
        soundfont_menu.addAction(self._action(tr("Mostra SoundFont in uso"), self.soundfont.show_info))
        sounds_menu.addAction(self._action(
            tr("Bilancia i volumi"), lambda: self.balance_volumes(),
            tooltip=tr("Ogni traccia al livello del suo ruolo rispetto alla melodia, misurato col suono vero del brano.")))
        sounds_menu.addAction(self._action(
            tr("Volume di sintesi (gain)..."), self.show_playback_gain_settings,
            tooltip=tr("Regola il guadagno del sintetizzatore: troppo alto può causare "
                    "crepitii/distorsione nei passaggi più densi.")
        ))
        sounds_menu.addAction(self._action(
            tr("Cartelle dei plugin VST3 e AU...") if sys.platform == "darwin" else tr("Cartelle dei plugin VST3..."),
            self.show_plugin_dirs,
            tooltip=tr("Le cartelle in cui cercare i plugin VST3, oltre a quelle standard del sistema.")))
        from core import jack_output
        if jack_output.jack_supported():
            # Uscita audio: il dispositivo del sistema (PortAudio) o SoundText
            # come client JACK, con le sue porte (vedi core.jack_output).
            output_menu = sounds_menu.addMenu(tr("Uscita audio"))
            output_group = QActionGroup(self)
            output_group.setExclusive(True)
            current_output = app_settings.get_audio_output()
            for value, label, tip in (
                    (jack_output.OUTPUT_SYSTEM, tr("Dispositivo del sistema"),
                     tr("L'audio esce dal dispositivo predefinito del sistema (PipeWire, PulseAudio o ALSA).")),
                    (jack_output.OUTPUT_JACK, tr("JACK"),
                     tr("SoundText diventa un client JACK con le sue porte, da collegare con "
                        "qjackctl, Carla o Ardour. Serve un server JACK in funzione."))):
                act = QAction(label, self, checkable=True)
                act.setChecked(current_output == value)
                act.setToolTip(tip)
                act.triggered.connect(lambda _checked=False, v=value: self.set_audio_output(v))
                output_group.addAction(act)
                output_menu.addAction(act)
            output_menu.setToolTipsVisible(True)
        sounds_menu.addSeparator()
        sounds_menu.addAction(self._action(
            tr("Scarica e installa..."), self.open_download_dialog,
            tooltip=tr("Strumenti campionati SFZ, plugin VST3, profili e casse NAM, il motore NAM veloce e "
                    "il motore SFZ interno, in un'unica finestra.")))

    def _build_options_menu(self, menubar):
        options_menu = menubar.addMenu(tr("&Opzioni"))
        options_menu.addAction(self._action(
            tr("Metronomo..."), self.show_metronome_settings,
            tooltip=tr("Imposta il suono e il volume del click del metronomo.")
        ))
        options_menu.addAction(self._action(
            tr("Umanizza..."), self.show_humanize_settings,
            tooltip=tr("Imposta l'intensità della variazione casuale di timing/velocity.")
        ))
        options_menu.addAction(self._action(
            tr("Sorgenti dei download..."), self.edit_download_sources,
            tooltip=tr("Gli indirizzi da cui \"Scarica e installa\" prende strumenti, plugin e SoundFont.")
        ))

        symbols_action = QAction(tr("Scrivi ♭ e ♯ con i simboli"), self, checkable=True)
        symbols_action.setChecked(app_settings.get_accidental_symbols())
        symbols_action.setToolTip(
            tr("Acceso: scrivendo, eb diventa e♭ e F# diventa F♯ appena chiudi la nota o l'accordo, e il testo "
               "che i generatori scrivono usa gli stessi simboli. Spento: restano b e #. Chi usa uno screen "
               "reader che legge male i simboli può spegnerlo."))
        symbols_action.toggled.connect(app_settings.set_accidental_symbols)
        options_menu.addAction(symbols_action)
        abbreviations_action = QAction(tr("Abbreviazioni nelle percussioni generate"), self, checkable=True)
        abbreviations_action.setChecked(app_settings.get_percussion_abbreviations())
        abbreviations_action.setToolTip(
            tr("Acceso: i generatori scrivono le percussioni con le abbreviazioni (bd hh sn). Spento: con i "
               "nomi lunghi (kick hihat snare), che si leggono meglio per chi comincia."))
        abbreviations_action.toggled.connect(app_settings.set_percussion_abbreviations)
        options_menu.addAction(abbreviations_action)

        midi_import_menu = options_menu.addMenu(tr("Import MIDI"))
        recognize_chords_action = QAction(tr("Riconosci accordi nell'import MIDI"), self, checkable=True)
        recognize_chords_action.setChecked(app_settings.get_midi_import_recognize_chords())
        recognize_chords_action.setToolTip(
            tr("Se spuntato, un gruppo di note simultanee riconosciuto come accordo standard "
            "viene importato in forma implicita (es. 'Cmaj7') invece che come blocco "
            "esplicito '[...]'. L'accordo verrà però ri-vocalizzato automaticamente dal "
            "motore per lo strumento di destinazione al prossimo export, invece di "
            "riprodurre esattamente il voicing/registro originale del MIDI importato.")
        )
        recognize_chords_action.toggled.connect(app_settings.set_midi_import_recognize_chords)
        midi_import_menu.addAction(recognize_chords_action)
        midi_import_menu.addAction(self._action(
            tr("Slide nell'import MIDI..."), self.show_midi_import_slide_settings,
            tooltip=tr("Spunta 'Slide' per riconoscere anche i bend più piccoli come slide "
                    "(slide guitar) e regolare la soglia.")
        ))

        audio_import_menu = options_menu.addMenu(tr("Import audio"))
        audio_import_menu.addAction(self._action(
            tr("Parametri avanzati del pitch tracking..."), self.show_audio_pitch_settings,
            tooltip=tr("Frequenza minima, finestra e passo di analisi, soglie dell'import audio in "
                       "modalità melodica. Di solito non servono.")
        ))

        theme_menu = options_menu.addMenu(tr("Tema"))
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        current_theme = app_settings.get_theme()
        dark_action = QAction(tr("Scuro"), self, checkable=True)
        light_action = QAction(tr("Chiaro"), self, checkable=True)
        dark_action.setChecked(current_theme != "light")
        light_action.setChecked(current_theme == "light")
        dark_action.triggered.connect(lambda: self._apply_theme("dark"))
        light_action.triggered.connect(lambda: self._apply_theme("light"))
        for act in (dark_action, light_action):
            theme_group.addAction(act)
            theme_menu.addAction(act)

        language_menu = options_menu.addMenu(tr("Lingua"))
        language_group = QActionGroup(self)
        language_group.setExclusive(True)
        from core.i18n import LANGUAGES, current_language
        for code, name in LANGUAGES.items():
            act = QAction(name, self, checkable=True)
            act.setChecked(code == current_language())
            act.triggered.connect(lambda _checked=False, c=code: self._choose_language(c))
            language_group.addAction(act)
            language_menu.addAction(act)

    def _build_help_menu(self, menubar):
        help_menu = menubar.addMenu(tr("&Aiuto"))
        self.command_palette_action = self._action(
            tr("Cerca un comando..."), self.open_command_palette, "Ctrl+K",
            tooltip=tr("Trova qualsiasi funzione scrivendone il nome (esporta, registra, genera...)."))
        help_menu.addAction(self.command_palette_action)
        help_menu.addAction(self._action(tr("Guida utente..."), self.show_help, "F1"))
        palette_btn = QPushButton(tr("Cerca un comando…   Ctrl+K"))
        palette_btn.setObjectName("paletteButton")
        palette_btn.setToolTip(tr("Trova qualsiasi funzione scrivendone il nome (Ctrl+K)"))
        dim(palette_btn, "QPushButton#paletteButton { padding: 2px 14px; text-align: left; min-width: 220px; }")
        palette_btn.clicked.connect(self.open_command_palette)
        menubar.setCornerWidget(palette_btn, Qt.TopRightCorner)
        self.palette_btn = palette_btn
        help_menu.addAction(self._action(
            tr("Apri il file di log"), self.open_log_file,
            tooltip=tr("Errori e problemi registrati dall'app (utile per capire perché qualcosa non funziona).")
        ))
        from core.version import SUPPORT_URL
        self.support_action = None
        if SUPPORT_URL:
            self.support_action = self._action(
                tr("Sostieni SoundText..."), self.open_support_page,
                tooltip=tr("SoundText è gratuito e libero: se ti è utile puoi sostenerne lo sviluppo "
                           "(si apre la pagina nel browser)."))
            help_menu.addAction(self.support_action)
        help_menu.addSeparator()
        help_menu.addAction(self._action(tr("Informazioni su SoundText..."), self.show_about))

    def _build_toolbar(self):
        self._toolbar_icons = []   # (pulsante, icona, colore o None = colore del testo): vedi _refresh_toolbar_icons
        toolbar = QToolBar("Comandi")
        toolbar.setMovable(False)
        toolbar.setObjectName("mainToolbar")
        self.addToolBar(toolbar)

        # --- Master: effetti e volume (il livello e' nella riga sotto) -----
        # Il Master non sta piu' qui: e' la riga in fondo alla colonna delle
        # tracce (gui.master_strip, vedi _build_bottom_row).

        # --- Trasporto ---------------------------------------------------
        self.rewind_btn = self._tool_button("rewind", tr("Torna all'inizio del brano"), lambda: self.seek_to_beat(0.0))
        toolbar.addWidget(self.rewind_btn)

        self.play_pause_btn = QPushButton(tr("Play"))
        self.play_pause_btn.setObjectName("playButton")
        self.play_pause_btn.setToolTip(tr("Riproduce l'ensemble, o riprende dal punto di pausa (F5)"))
        self.play_pause_btn.setStyleSheet(
            f"QPushButton#playButton {{ font-weight: bold; color: #10151a; background: {ACCENT}; "
            f"border: 1px solid {ACCENT}; border-radius: 6px; padding: 5px 10px; }}")
        self.play_pause_btn.clicked.connect(self.toggle_play_pause)
        toolbar.addWidget(self.play_pause_btn)
        self._toolbar_icons.append((self.play_pause_btn, "play", "#10151a"))

        stop_btn = self._tool_button("stop", tr("Interrompe la riproduzione (F6)"), self.stop)
        toolbar.addWidget(stop_btn)
        self.record_btn = self._tool_button(
            "record", tr("Registra nella traccia audio selezionata (Ctrl+R)"),
            lambda: self.record_into_audio_track(), color=BAD)
        toolbar.addWidget(self.record_btn)

        toolbar.addSeparator()
        self.loop_btn = QToolButton()
        self.loop_btn.setDefaultAction(self.loop_action)
        self.loop_btn.setToolTip(tr("Ripeti la sezione A-B (Ctrl+L). A e B si impostano dal menu Playback "
                                 "(Ctrl+[ e Ctrl+]) o dal righello."))
        self._toolbar_icons.append((self.loop_btn, "loop", None))
        toolbar.addWidget(self.loop_btn)

        # Nome storico: ora e' un pulsante a icona, con la stessa interfaccia
        # di una casella (isChecked/setChecked/toggled).
        self.metronome_checkbox = self._tool_button(
            "metronome", tr("Metronomo: click a tempo durante la riproduzione.\n"
            "Suono e volume in Opzioni → Metronomo."), None, checkable=True)
        self.metronome_checkbox.setChecked(False)
        self.metronome_checkbox.toggled.connect(self._on_metronome_toggled)
        toolbar.addWidget(self.metronome_checkbox)

        # Rallenta l'ascolto (per esercitarsi, anche con il loop A-B)
        self.speed_combo = QComboBox()
        for percent in LISTENING_SPEEDS:
            self.speed_combo.addItem(f"{percent}%", percent / 100.0)
        self.speed_combo.setToolTip(tr("Velocità d'ascolto: rallenta il brano senza cambiarne l'intonazione, "
                                       "per esercitarsi (anche con il loop A-B). Non cambia il brano né "
                                       "l'esportazione."))
        self.speed_combo.currentIndexChanged.connect(self._on_speed_changed)
        toolbar.addWidget(self.speed_combo)

        toolbar.addSeparator()

        # --- Display del tempo (gui.time_display) ------------------------
        from .time_display import TimeDisplay
        self.time_display = TimeDisplay()
        toolbar.addWidget(self.time_display)
        toolbar.addSeparator()

        # --- Brano: tempo, metrica, tonalita' ------------------------------
        song_box = QFrame()
        song_box.setObjectName("songBox")
        song_box.setStyleSheet("QFrame#songBox { border: 1px solid palette(mid); border-radius: 6px; }")
        song_layout = QHBoxLayout(song_box)
        song_layout.setContentsMargins(4, 2, 4, 2)
        song_layout.setSpacing(6)        # stretti: la barra deve stare in 1200 px (test_main_layout_gui)

        self.tempo_spin = TempoSpinBox()               # con un decimale (101,4), vedi gui.tempo_spin
        self.tempo_spin.setValue(self.project.tempo_bpm)
        self.tempo_spin.setToolTip(tr("Tempo del progetto in battiti al minuto."))
        self.tempo_spin.valueChanged.connect(self._on_tempo_changed)

        self.metrica_combo = QComboBox()
        self.metrica_combo.setEditable(True)
        self.metrica_combo.addItems(["2/4", "3/4", "4/4", "5/4", "6/8", "7/8", "9/8", "12/8"])
        self.metrica_combo.setCurrentText(self.project.time_sig)
        self.metrica_combo.setFixedWidth(64)
        self.metrica_combo.setToolTip(
            tr("Metrica (indicazione di tempo) del progetto, es. 4/4, 3/4, 6/8.\n"
            "Durante la riproduzione mostra la metrica in vigore in quel punto, "
            "se il brano contiene cambi di metrica.")
        )
        self.metrica_combo.currentTextChanged.connect(self._on_metrica_changed)

        self.key_combo = QComboBox()
        self.key_combo.setEditable(True)
        self.key_combo.addItems([
            "", "C", "G", "D", "A", "E", "B", "F#", "Db", "Ab", "Eb", "Bb", "F",
            "Am", "Em", "Bm", "F#m", "C#m", "G#m", "Ebm", "Bbm", "Fm", "Cm", "Gm", "Dm",
        ])
        self.key_combo.setCurrentText(self.project.key)
        self.key_combo.setFixedWidth(64)
        self.key_combo.setToolTip(
            tr("Tonalità del brano, es. C, Am, G, Em... (vuota = non impostata).\n"
            "Importando un file MIDI viene riconosciuta e impostata automaticamente, se presente.\n"
            "In 'Suona con la tastiera' può essere usata per limitare i tasti alle sole note della scala.")
        )
        self.key_combo.currentTextChanged.connect(self._on_key_changed)

        self.pickup_spin = QDoubleSpinBox()
        self.pickup_spin.setRange(0.0, 16.0)
        self.pickup_spin.setSingleStep(0.5)
        self.pickup_spin.setDecimals(2)
        self.pickup_spin.setSpecialValueText(tr("no"))
        self.pickup_spin.setValue(self.project.pickup)
        self.pickup_spin.setFixedWidth(70)
        self.pickup_spin.setToolTip(
            tr("Battuta in levare, in quarti (0 = nessuna): la battuta 1 è la prima intera "
               "e comincia dopo il levare. Conta per i controlli di battuta '|', le ancore bar=N, "
               "i cambi di tempo e di metrica per battuta, il metronomo e la partitura.")
        )
        self.pickup_spin.valueChanged.connect(self._on_pickup_changed)

        for caption, widget in ((tr("Tempo"), self.tempo_spin), (tr("Metrica"), self.metrica_combo),
                                (tr("Levare"), self.pickup_spin), (tr("Tonalità"), self.key_combo)):
            column = QVBoxLayout()
            song_layout.addLayout(column)
            column.setSpacing(0)
            label = QLabel(caption.upper())
            dim(label, "font-size: 10px; letter-spacing: 1px;")
            column.addWidget(label)
            column.addWidget(widget)
        # Il riquadro Brano sta in uno "slot" della prima riga o, se la
        # prima riga non entra nella finestra, in uno della seconda (vedi
        # _place_song_box): Struttura/Testo/Partitura non finiscono mai nel
        # menu ». Se non basta, scendono anche loro (stesso metodo).
        self._song_box = song_box
        self._main_toolbar = toolbar
        self._song_slot_top = QWidget()
        top_layout = QHBoxLayout(self._song_slot_top)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.addWidget(song_box)
        self._song_top_action = toolbar.addWidget(self._song_slot_top)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        toolbar.addWidget(spacer)

        # --- Vista: Struttura / Testo / Partitura -------------------------
        self.view_structure_btn = QToolButton()
        self.view_structure_btn.setText(tr("Struttura"))
        self.view_structure_btn.setToolTip(tr("Vista Struttura brano: tutte le tracce a box sullo stesso "
                                           "asse del tempo (Ctrl+Shift+B)"))
        self.view_text_btn = QToolButton()
        self.view_text_btn.setText(tr("Testo"))
        self.view_text_btn.setToolTip(tr("Vista Testo: la notazione della traccia selezionata (Ctrl+Shift+B)"))
        self.view_score_btn = QToolButton()
        self.view_score_btn.setText(tr("Partitura"))
        self.view_score_btn.setToolTip(tr("Vista Partitura: la traccia selezionata su pentagramma, al posto "
                                          "del testo; durante l'ascolto le note che suonano diventano rosse"))
        self._view_group = QButtonGroup(self)
        self._view_group.setExclusive(True)
        self._view_box = QWidget()
        view_layout = QHBoxLayout(self._view_box)
        view_layout.setContentsMargins(0, 0, 0, 0)
        view_layout.setSpacing(toolbar.layout().spacing())
        for b in (self.view_structure_btn, self.view_text_btn, self.view_score_btn):
            b.setCheckable(True)
            b.setObjectName("viewToggle")
            self._view_group.addButton(b)
            view_layout.addWidget(b)
        self._view_slot_top = QWidget()
        view_top_layout = QHBoxLayout(self._view_slot_top)
        view_top_layout.setContentsMargins(0, 0, 0, 0)
        view_top_layout.addWidget(self._view_box)
        self._view_top_action = toolbar.addWidget(self._view_slot_top)
        self.view_structure_btn.clicked.connect(lambda: self.arrangement_action.setChecked(True))
        self.view_text_btn.clicked.connect(lambda: self.show_score_page(False))
        self.view_score_btn.clicked.connect(lambda: self.show_score_page(True))
        self.view_text_btn.setChecked(True)

        self._build_bottom_row()
        self._refresh_toolbar_icons()


    def _build_bottom_row(self):
        """In fondo, sotto le due viste: la riga del Master (gui.master_strip),
        larga quanto la colonna delle tracce, e la barra di avanzamento
        sottile, cliccabile per saltare (vedi eventFilter). Il tempo in cifre
        lo mostra il display nella barra dei comandi."""
        from .master_strip import MASTER_STRIP_HEIGHT, MasterStrip
        from .time_display import PlaybackProgress
        strip = MasterStrip(self._tracks_column_width + 1, self.project.master_volume,
                            self._on_master_volume_changed, lambda: self.effects_panel.open_master(),
                            on_balance=lambda: self.balance_volumes())
        self.master_strip = strip
        self.master_fx_btn = strip.fx_btn
        self.master_vol_slider = strip.vol_slider
        self.master_vol_value_label = strip.vol_label
        self.level_meter = strip.meter
        self._bottom_row.addWidget(strip)

        self.playback_progress = PlaybackProgress()
        self.playback_progress.setRange(0, 100)
        self.playback_progress.setValue(0)
        self.playback_progress.setTextVisible(False)
        self.playback_progress.setFixedHeight(8)
        self.playback_progress.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.playback_progress.setToolTip(tr("Avanzamento della riproduzione: clicca per saltare in quel punto."))
        self.playback_progress.installEventFilter(self)
        self.playback_progress.textChanged.connect(self.time_display.set_time_text)
        self.playback_progress.setFormat("00:00 / 00:00")
        progress_box = QWidget()
        progress_box.setFixedHeight(MASTER_STRIP_HEIGHT)
        progress_layout = QVBoxLayout(progress_box)
        progress_layout.setContentsMargins(12, 0, 12, 0)
        progress_layout.addWidget(self.playback_progress, 0, Qt.AlignVCenter)
        self._bottom_row.addWidget(progress_box, 1)
        # qui scende il riquadro Brano se la barra dei comandi non entra (_place_song_box)
        self._song_slot_bottom = QWidget()
        bottom_layout = QHBoxLayout(self._song_slot_bottom)
        bottom_layout.setContentsMargins(0, 0, 8, 0)
        self._song_slot_bottom.setVisible(False)
        self._bottom_row.addWidget(self._song_slot_bottom, 0, Qt.AlignVCenter)
        # e, se non basta, anche i pulsanti Struttura/Testo/Partitura
        self._view_slot_bottom = QWidget()
        view_bottom_layout = QHBoxLayout(self._view_slot_bottom)
        view_bottom_layout.setContentsMargins(0, 0, 8, 0)
        self._view_slot_bottom.setVisible(False)
        self._bottom_row.addWidget(self._view_slot_bottom, 0, Qt.AlignVCenter)

    def _tool_button(self, icon_name, tooltip, slot, color=None, checkable=False):
        """Pulsante a icona della barra dei comandi (vedi gui.icons)."""
        button = QToolButton()
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip.split("\n")[0].split(" (")[0])
        button.setCheckable(checkable)
        button.setAutoRaise(True)
        if slot is not None:
            button.clicked.connect(slot)
        self._toolbar_icons.append((button, icon_name, color))
        return button

    def _refresh_toolbar_icons(self):
        """Ridisegna le icone nel colore del tema attivo (vedi _apply_theme)."""
        text_color = "#333333" if get_active_theme() == "light" else "#e0e0e0"
        for button, name, color in self._toolbar_icons:
            if button is self.play_pause_btn:
                name = "pause" if self.play_pause_btn.text() == tr("Pausa") else "play"
            ic = icon(name, color or text_color)
            # Pulsanti legati a un'azione checkable (loop): a ogni toggle
            # QToolButton ricopia l'icona dall'azione, e se questa ne e'
            # priva mostra il testo dell'azione al posto dell'icona.
            action = button.defaultAction() if isinstance(button, QToolButton) else None
            if action is not None:
                action.setIcon(ic)
            button.setIcon(ic)
        self._fit_play_button()

    def _fit_play_button(self):
        """Play e Pausa larghi uguali: altrimenti, partendo l'ascolto, la
        barra dei comandi si allarga e Struttura/Testo finiscono nel menu »
        (la barra deve stare in 1200 px, vedi test_main_layout_gui)."""
        button = self.play_pause_btn
        current = button.text()
        button.setMinimumWidth(0)
        widths = []
        for text in (tr("Play"), tr("Pausa")):
            button.setText(text)
            widths.append(button.sizeHint().width())
        button.setText(current)
        button.setMinimumWidth(max(widths))
        self._place_song_box()

    def song_box_in_first_row(self) -> bool:
        return self._song_box.parent() is self._song_slot_top

    def view_buttons_in_first_row(self) -> bool:
        return self._view_box.parent() is self._view_slot_top

    def _moved_width(self, widget) -> int:
        return widget.sizeHint().width() + self._main_toolbar.layout().spacing()

    def first_row_full_width(self) -> int:
        """La larghezza che chiede la prima riga della barra con dentro il
        riquadro Brano e i pulsanti di vista."""
        need = self._main_toolbar.sizeHint().width()
        if not self.song_box_in_first_row():
            need += self._moved_width(self._song_box)
        if not self.view_buttons_in_first_row():
            need += self._moved_width(self._view_box)
        return need

    def _place_song_box(self):
        """Il riquadro Brano nella barra dei comandi se la barra intera entra
        nella finestra, altrimenti nella riga in fondo, accanto alla barra di
        avanzamento (con caratteri larghi, come quello di sistema di macOS, o
        una finestra stretta). Se senza il riquadro la barra ancora non entra
        (i controlli di Windows sono piu' larghi), in fondo scendono anche i
        pulsanti Struttura/Testo/Partitura, che cosi' non finiscono mai nel
        menu ». Il conto si fa sempre sulla barra completa, cosi' non si
        ribalta avanti e indietro."""
        if not hasattr(self, "_view_slot_bottom"):
            return
        # Spostare un pezzo cambia il conto dell'altro (i pulsanti di vista che
        # risalgono fanno posto al riquadro Brano): si rifa' finche' non cambia
        # piu' niente, al massimo qualche volta
        for _ in range(3):
            if not self._place_toolbar_parts_once():
                break

    def _place_toolbar_parts_once(self) -> bool:
        """Un passo di _place_song_box: True se ha spostato qualcosa."""
        full = self.first_row_full_width()
        song_top = full <= self.width()
        view_top = full - self._moved_width(self._song_box) <= self.width()
        moved = False
        for widget, top_now, want_top, top_slot, bottom_slot, action in (
                (self._song_box, self.song_box_in_first_row(), song_top,
                 self._song_slot_top, self._song_slot_bottom, self._song_top_action),
                (self._view_box, self.view_buttons_in_first_row(), view_top,
                 self._view_slot_top, self._view_slot_bottom, self._view_top_action)):
            if want_top == top_now:
                continue
            source, target = (bottom_slot, top_slot) if want_top else (top_slot, bottom_slot)
            source.layout().removeWidget(widget)
            target.layout().addWidget(widget)
            widget.show()
            action.setVisible(want_top)
            bottom_slot.setVisible(not want_top)
            moved = True
        if moved:
            # le misure della barra si aggiornano con il suo layout
            self._main_toolbar.layout().activate()
        return moved

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place_song_box()
        # e di nuovo a layout assestato: subito dopo un ridimensionamento la
        # barra puo' riportare ancora le misure di prima
        QTimer.singleShot(0, self, self._place_song_box)

    def _apply_theme(self, name: str):
        app_settings.set_theme(name)
        set_active_theme(name)
        QApplication.instance().setPalette(palette_for(name))
        QApplication.instance().setStyleSheet(stylesheet_for(name))
        # Le testate delle tracce si disegnano con un QSS per-istanza
        # indipendente dal foglio di stile globale (vedi
        # theme.track_card_colors): senza ridisegnarle esplicitamente qui
        # resterebbero nei colori del tema precedente, illeggibili se il
        # nuovo tema ha un contrasto testo/sfondo opposto. (Quelle della
        # vista Struttura le ricrea arrangement_view.refresh() piu' sotto.)
        for header in self.track_headers.values():
            header.sync_from_track()
        refresh_add_track_icon(self.mixer_add_track_btn)
        self.effects_panel.theme_changed()
        self.master_strip.refresh_style()
        # I colori dell'evidenziazione sintattica (es. [ ... ] in giallo/ambra,
        # vedi highlighter.py) dipendono dal tema attivo ma i QTextCharFormat
        # vengono creati solo alla costruzione del NotationHighlighter: un
        # semplice rehighlight() riuserebbe gli stessi oggetti e i colori del
        # tema precedente, quindi va rigenerata anche la palette.
        self.highlighter.update_theme()
        # Il canvas a box ha uno sfondo esplicito (vedi ArrangementView.refresh).
        self.arrangement_view.refresh()
        self._refresh_toolbar_icons()

    def sync_row_height_actions(self):
        from . import arrangement_view
        for height, act in self._row_height_actions.items():
            act.setChecked(height == arrangement_view.view_scale.row_height)

    def _view_action(self, label, slot, shortcuts, tooltip=None):
        """Azione le cui scorciatoie valgono solo con la vista Struttura
        brano attiva (e il fuoco dentro di essa)."""
        act = QAction(label, self)
        act.setShortcuts([QKeySequence(k) for k in shortcuts])
        act.setShortcutContext(Qt.WidgetWithChildrenShortcut)
        act.triggered.connect(lambda _checked=False: slot())
        if tooltip:
            act.setToolTip(tooltip)
        self.arrangement_view.addAction(act)
        return act

    def open_command_palette(self, *_):
        from .command_palette import CommandPalette, collect_commands
        # Il menu "+ Aggiungi traccia" si costruisce al volo: se ne tiene una
        # copia viva finche' la voce scelta non e' stata eseguita.
        if not hasattr(self, "_palette_add_menu"):
            self._palette_add_menu = QMenu(self)
        self.populate_add_track_menu(self._palette_add_menu)
        commands = [c for c in collect_commands(self.menuBar(), [(tr("+ Aggiungi traccia"), self._palette_add_menu)])
                    if c.action is not self.command_palette_action]
        self._command_palette = CommandPalette(self, commands)
        self._command_palette.exec()

    def _toggle_arrangement_view(self, checked):
        # Le testate stanno negli stessi punti nelle due viste: anche lo
        # scorrimento della colonna passa da una vista all'altra.
        canvas_bar = self.arrangement_view.canvas.verticalScrollBar()
        text_bar = self.scroll.verticalScrollBar()
        offset = (text_bar if checked else canvas_bar).value()
        target = canvas_bar if checked else text_bar
        QTimer.singleShot(0, target, lambda: target.setValue(offset))
        self.center_stack.setCurrentIndex(1 if checked else 0)
        if checked:
            self._sync_view_buttons()
        else:
            self._apply_text_page()
        # Colonna delle tracce solo nella vista Testo: nella Struttura le
        # stesse testate stanno gia' a sinistra delle righe.
        self.mixer_panel.setVisible(not checked)
        if checked:
            self.arrangement_view.refresh()
        else:
            # L'anteprima di un box usa un motore di riproduzione dedicato,
            # separato dal trasporto principale: uscendo dalla vista va
            # fermata esplicitamente, altrimenti resterebbe a suonare in
            # sottofondo senza alcun controllo piu' raggiungibile.
            self.arrangement_view._preview_playback.stop()

    # ------------------------------------------------------- vista Partitura

    def show_score_page(self, on: bool):
        """Pulsanti Testo e Partitura: la traccia selezionata come testo o
        come partitura (gui.score_view.ScoreView), nello stesso posto. Dalla
        Struttura si passa prima alla vista Testo."""
        if on and self._score_unavailable():       # manca Verovio: resta dov'era
            self._sync_view_buttons()
            return
        self._score_mode = on
        if self.arrangement_action.isChecked():
            self.arrangement_action.setChecked(False)   # _toggle_arrangement_view -> _apply_text_page
        else:
            self._apply_text_page()

    def _apply_text_page(self):
        score = self._score_mode
        if score and self.score_panel is None:
            from .score_view import ScoreView
            self.score_panel = ScoreView(self, only_current=True)
            self.text_stack.addWidget(self.score_panel)
        self.text_stack.setCurrentIndex(1 if score else 0)
        self.text_tools.setVisible(not score)
        self._sync_view_buttons()

    def _sync_view_buttons(self):
        if self.arrangement_action.isChecked():
            self.view_structure_btn.setChecked(True)
        else:
            (self.view_score_btn if self._score_mode else self.view_text_btn).setChecked(True)

    def refresh_master_fx_button(self):
        """Pulsante FX accanto al Master: acceso con la catena del master
        attiva, con il numero di effetti accesi."""
        from core.effects import active_effects
        from .effects_panel import master_fx_summary
        count = len(active_effects(self.project.master_effects))
        self.master_fx_btn.setText(f"FX {count}" if count else "FX")
        self.master_fx_btn.setToolTip(master_fx_summary(self.project))
        # Padding ridotto: quello globale dei pulsanti non lascia spazio a "FX 3".
        self.master_fx_btn.setStyleSheet(
            "QPushButton { padding: 3px 6px; "
            + (f"background-color: {ACCENT_DIM}; color: white; border-color: {ACCENT}; " if count else "")
            + "}")

    def _mark_dirty(self, *_args, merge_key=None):
        """Segna il progetto come modificato dall'ultimo salvataggio/
        caricamento: connesso direttamente a molti segnali Qt (accetta e
        ignora qualunque argomento passato, es. valueChanged/toggled), oltre
        che chiamato a mano ovunque il codice modifichi self.project senza
        passare da uno di quei segnali. Letto da closeEvent (vedi
        gui.main_window_project) per chiedere conferma prima di uscire con
        modifiche non salvate.

        E' anche il punto in cui ogni modifica entra nella cronologia di
        Annulla/Ripeti (core.history): merge_key raggruppa in un solo passo
        le modifiche a raffica dello stesso tipo (digitazione in una
        traccia, trascinamento di uno slider)."""
        self._dirty = True
        self.autosave.changed()
        if not self._restoring_history:
            # le clip audio che seguono il tempo del brano si riadattano
            # (time-stretch) prima che la modifica entri nella cronologia
            from core.audio_tracks import adapt_clips_to_tempo
            if adapt_clips_to_tempo(self.project) and hasattr(self, "arrangement_view"):
                # al giro dopo, come in ArrangementView.on_clip_changed: un box puo'
                # essere ancora in mezzo alla gestione di un evento
                QTimer.singleShot(0, self.arrangement_view, self.arrangement_view.refresh)
        self.levels.forget_track_peaks()
        self.schedule_playback_prepare()
        if not self._restoring_history:
            self.history.record(self.project, self.current_track_name, merge_key)
            self._update_undo_actions()

    def _choose_language(self, code):
        """Opzioni -> Lingua: la scelta vale dal prossimo avvio (i testi
        si traducono quando le finestre vengono create, vedi core.i18n)."""
        from core.i18n import LANGUAGES, current_language
        app_settings.set_language(code)
        if code == current_language():
            return
        if questions.confirm(
            self, tr("Lingua"),
            tr("La lingua dell'interfaccia sarà {language} dal prossimo avvio di SoundText.\n\n"
               "Riavviare SoundText adesso?", language=LANGUAGES[code]),
            tr("Riavvia adesso"), tr("Più tardi"), safe=True):
            self._restart_requested = True
            if not self.close():          # chiusura annullata (modifiche da salvare)
                self._restart_requested = False

    def set_audio_output(self, value: str):
        """Suoni > Uscita audio: vale dalla prossima riproduzione."""
        from core import jack_output
        app_settings.set_audio_output(value)
        if value == jack_output.OUTPUT_JACK and not jack_output.jack_available():
            QMessageBox.information(
                self, tr("Uscita audio"),
                tr("Nessun server JACK risponde: finché non ne parte uno (jackd, o PipeWire con "
                   "pipewire-jack) l'audio continua a uscire dal dispositivo del sistema."))
            return
        self.statusBar().showMessage(
            tr("Uscita audio su JACK: client «SoundText», dalla prossima riproduzione.")
            if value == jack_output.OUTPUT_JACK
            else tr("Uscita audio sul dispositivo del sistema, dalla prossima riproduzione."), 5000)

    def show_plugin_dirs(self, *_):
        from .plugin_dialogs import PluginDirsDialog
        if PluginDirsDialog(self).exec() == QDialog.Accepted:
            from core import plugins
            plugins.forget_scan()
            self.statusBar().showMessage(tr("Cartelle dei plugin aggiornate: l'elenco si rifà alla prossima scelta."),
                                         5000)

    def open_support_page(self, *_):
        """Apre nel browser la pagina per sostenere il progetto (SUPPORT_URL)."""
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from core.version import SUPPORT_URL
        if not QDesktopServices.openUrl(QUrl(SUPPORT_URL)):
            QMessageBox.information(self, tr("Sostieni SoundText"),
                                    tr("Puoi sostenere SoundText da questa pagina:\n{url}", url=SUPPORT_URL))

    def open_log_file(self, *_):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from core.log import LOG_FILE
        if not os.path.exists(LOG_FILE):
            QMessageBox.information(self, tr("File di log"), tr("Nessun problema registrato finora.\n\n({LOG_FILE})", LOG_FILE=LOG_FILE))
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(LOG_FILE)):
            QMessageBox.information(self, tr("File di log"), tr("Il file di log si trova in:\n{LOG_FILE}", LOG_FILE=LOG_FILE))

    # ------------------------------------------------------------ annulla/ripeti

    def _update_undo_actions(self):
        if hasattr(self, "undo_action"):
            self.undo_action.setEnabled(self.history.can_undo())
            self.redo_action.setEnabled(self.history.can_redo())

    def undo(self, *_):
        state = self.history.undo()
        if state is not None:
            self._restore_history_state(state, tr("Modifica annullata."))

    def redo(self, *_):
        state = self.history.redo()
        if state is not None:
            self._restore_history_state(state, tr("Modifica ripetuta."))

    def _restore_history_state(self, state, message):
        project, track_name = state
        self._restoring_history = True
        try:
            self.project = project
            set_session_instruments(project.instruments)
            if track_name is not None and any(t.name == track_name for t in project.tracks):
                self.current_track_name = track_name
            self.arrangement_view.select_box(None, None)
            self._sync_tempo_metrica_fields()
            self._sync_master_volume_slider()
            self.refresh_mixer()
            if self.current_track_name in self.track_headers:
                self.select_track(self.current_track_name)
            # una modifica come le altre (copia di recupero, Partitura, ascolto preparato), ma non un nuovo passo
            self._mark_dirty()
        finally:
            self._restoring_history = False
        self._update_undo_actions()
        self.statusBar().showMessage(message, 3000)

    def _action(self, label, slot, shortcut=None, tooltip=None):
        act = QAction(label, self)
        act.triggered.connect(slot)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        if tooltip:
            act.setToolTip(tooltip)
            act.setStatusTip(tooltip)
        return act
