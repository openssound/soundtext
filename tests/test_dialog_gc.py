"""
I dialoghi, una volta abbandonati, devono poter essere raccolti dal garbage
collector di Python senza mandare in crash il processo: un widget che tiene
un riferimento forte a un metodo del dialogo che lo possiede crea un ciclo
che, raccolto, fa andare in segmentation fault shiboken (PySide6). Vedi
gui.weak_callback.WeakCallback.

Ogni caso gira in un processo separato: un crash non si puo' intercettare
dall'interno.

Esecuzione:
    python3 -m pytest tests/test_dialog_gc.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import subprocess
import sys
import textwrap
import weakref

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gui.weak_callback import WeakCallback

DIALOGS = {
    "box": "from gui.box_edit_dialog import BoxEditDialog as D; D(None, Project(name='t'), 'Piano', 120)",
    "pattern": "from gui.pattern_editor_dialog import PatternEditorDialog as D; D(Project(name='t'))",
    "tastiera": ("from gui.keyboard_play_dialog import KeyboardPlayDialog as D; "
                 "D(None, project=Project(name='t'), instrument_name='Piano', context_label='t')"),
    "audio": "from gui.audio_import_dialog import AudioImportDialog as D; D(None, Project(name='t'), 'Piano', 't')",
    "da_audio_a_brano": "from gui.audio_song_dialog import AudioSongDialog as D; D(None)",
    "correggi_accordo": ("from gui.audio_song_dialog import SongChordDialog as D; from core.audio_song import SongChord; "
                         "D(None, SongChord(0, ''), 'Battuta 1', True)"),
    "libreria_midi": "from gui.midi_library_dialog import MidiLibraryDialog as D; D(None)",
    "giro_armonico": ("from gui.rhythm_generate_dialog import ChordProgressionDialog as D; "
                      "D(None, Project(name='t'), 'Piano', 't')"),
    "batteria": ("from gui.rhythm_generate_dialog import DrumGenerateDialog as D; "
                 "D(None, Project(name='t'), 'Drums', 't')"),
    "sessanta_secondi": "from gui.quick_song_dialog import QuickSongDialog as D; D(None)",
    "arrangia": ("from gui.arrange_dialog import ArrangeDialog as D; p = Project(name='t'); "
                 "p.add_track('Piano', 'Piano', '4: 4C'); D(None, p)"),
    "registra": ("from gui.audio_record_dialog import AudioRecordDialog as D; p = Project(name='t'); "
                 "D(None, p, p.add_audio_track('Voce'), [('x', 0.0)], '.', devices=[])"),
    "armonizza": ("from gui.harmonize_dialog import HarmonizeDialog as D; "
                  "D(None, Project(name='t'), '4: e d c d | e e e r', 'Tema')"),
    "riarmonizza": ("from gui.reharmonize_dialog import ReharmonizeDialog as D; "
                    "D(None, Project(name='t'), '1: 1C 1Am 1F 1G', 'Giro')"),
    "trasponi": "from gui.box_transpose_dialog import BoxTransposeDialog as D; D(None, '4: c d e f', {}, 4)",
    "strumenti": "from gui.instrument_dialog import InstrumentManagerDialog as D; D()",
    "nuovo_strumento": "from gui.instrument_dialog import NewInstrumentDialog as D; D()",
    "cartelle_plugin": "from gui.plugin_dialogs import PluginDirsDialog as D; D()",
    "converti_traccia": ("from gui.audio_track_convert_dialog import AudioTrackConvertDialog as D; p = Project(name='t'); "
                         "D(None, p, p.add_audio_track('Voce'))"),
    "informazioni": "from gui.about_dialog import AboutDialog as D; D()",
    "aiuto": "from gui.help_dialog import HelpDialog as D; D()",
    "nota_da_audio": "from gui.audio_pitch_dialog import AudioPitchDialog as D; D()",
    "quantizza_audio": "from gui.audio_quantize_dialog import AudioQuantizeDialog as D; D(None, 'Voce', 12)",
    "scarica_suoni": "from gui.download_sources_dialog import DownloadSourcesDialog as D; D()",
    "silenzi": "from gui.remove_silences_dialog import RemoveSilencesDialog as D; D(None, 'Voce', [-60.0, -10.0] * 20, 4.0)",
    "salva_stile": ("from gui.save_style_dialog import SaveStyleDialog as D, StyleSource; "
                    "D(None, [StyleSource('t', '4: c d e f', False)], [], {})"),
    "stili": "from gui.save_style_dialog import UserStylesDialog as D; D(None)",
    "tonalita": ("from gui.song_key_dialog import SongKeyDialog as D; p = Project(name='t'); "
                 "p.add_track('Piano', 'Piano', '4: c d e f'); D(None, p, type('P', (), {'is_playing': lambda self: False})())"),
    "prova_sul_brano": ("from gui.song_trial_dialog import SongTrialDialog as D; p = Project(name='t'); "
                        "p.add_track('Piano', 'Piano', '4: c d e f'); D(None, p)"),
    "ottava": ("from gui.track_octave_dialog import TrackOctaveDialog as D; p = Project(name='t'); "
               "p.add_track('Piano', 'Piano', '4: c d e f'); D(None, p, p.get_track('Piano'))"),
}


@pytest.mark.parametrize("name", sorted(DIALOGS))
def test_a_dialog_in_a_cycle_survives_collections_during_its_construction(name):
    """PySide6 6.11: una riga riempita prima di essere messa nella finestra manda in crash il garbage collector, se passa
    in quel momento. Nelle finestre a riquadri le righe si attaccano appena create: qui il collector passa di continuo."""
    script = textwrap.dedent(f"""
        import faulthandler, gc, sys
        faulthandler.dump_traceback_later(110, exit=True)
        sys.path.insert(0, {os.path.join(ROOT, 'tests')!r})
        sys.path.insert(0, {ROOT!r})
        import _config_isolation
        from PySide6.QtWidgets import QApplication
        app = QApplication([])
        from core.model import Project
        import core.sound_advice
        core.sound_advice.prefetch = lambda *a: None

        def make(loose):
            gc.set_threshold(60 if loose else 700, 3, 100000)
            {DIALOGS[name].replace("; D(", "; d = D(")}
            gc.set_threshold(700, 10, 10)
            d.me = d.show                # il ciclo

        for loose in (False, True):
            make(loose)
            gc.collect()
        print("ok", flush=True)
    """)
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    # Conta arrivare a «ok»: dopo, il processo si chiude da fuori. Su Windows, con la libreria audio caricata, os._exit puo' restare
    # bloccato mentre il sistema la scarica. Se invece si ferma prima, faulthandler scrive dove.
    with subprocess.Popen([sys.executable, "-c", script], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as process:
        lines = []
        for line in process.stdout:
            lines.append(line)
            if line.strip() == "ok":
                process.kill()
                break
    assert lines and lines[-1].strip() == "ok", (process.returncode, "".join(lines)[-3000:])


@pytest.mark.parametrize("name", sorted(DIALOGS))
def test_abandoned_dialog_is_garbage_collected_without_crashing(name):
    script = textwrap.dedent(f"""
        import gc, sys
        sys.path.insert(0, {os.path.join(ROOT, 'tests')!r})
        sys.path.insert(0, {ROOT!r})
        import _config_isolation
        from PySide6.QtWidgets import QApplication
        app = QApplication([])
        from core.model import Project

        def make():
            {DIALOGS[name]}

        make()
        for _ in range(3):
            gc.collect()
        print("ok")
    """)
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    result = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0 and "ok" in result.stdout, (result.returncode, result.stderr[-2000:])


def test_weak_callback_does_not_keep_the_owner_alive():
    class Widget:
        callback = WeakCallback()

    class Owner:
        def __init__(self):
            self.widget = Widget()
            self.widget.callback = self.handle

        def handle(self):
            return "gestito"

    owner = Owner()
    widget = owner.widget
    assert widget.callback() == "gestito"
    ref = weakref.ref(owner)
    del owner
    assert ref() is None                    # nessun ciclo: liberato subito
    assert widget.callback is None


def test_weak_callback_keeps_plain_functions():
    class Widget:
        callback = WeakCallback()

    w = Widget()
    w.callback = lambda: 42
    assert w.callback() == 42
    w.callback = None
    assert w.callback is None
