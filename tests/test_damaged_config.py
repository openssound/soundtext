"""
Test dei file di configurazione rovinati (core.settings, core.instruments):
SoundText parte lo stesso, tiene una copia del file e lo dice.

Esecuzione:
    python3 -m pytest tests/test_damaged_config.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import json
import os
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pytest

from core import instruments, settings


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "SETTINGS_FILE", str(tmp_path / "settings.json"))
    monkeypatch.setattr(instruments, "CUSTOM_INSTRUMENTS_FILE", str(tmp_path / "instruments.json"))
    monkeypatch.setattr(settings, "_cache", None)
    monkeypatch.setattr(instruments, "_custom_cache", None)
    monkeypatch.setattr(settings, "config_problems", [])
    monkeypatch.setattr(settings, "_unreadable", set())
    return tmp_path


DAMAGED = [b"[]", b"", b"\x00" * 40, b'{"theme": "dar', b"\xff\xfe\x00{", b"null", b'{"theme": "\xe8"}']


@pytest.mark.parametrize("content", DAMAGED)
def test_damaged_settings_start_from_defaults_and_keep_a_copy(config, content):
    (config / "settings.json").write_bytes(content)
    assert settings.get_theme() == "dark"
    settings.set_theme("light")
    assert json.loads((config / "settings.json").read_text(encoding="utf-8")) == {"theme": "light"}
    assert (config / "settings.json.rovinato").read_bytes() == content
    assert settings.config_problems == [(str(config / "settings.json"), str(config / "settings.json.rovinato"))]


@pytest.mark.parametrize("content", DAMAGED)
def test_damaged_instruments_do_not_stop_the_program(config, content):
    (config / "instruments.json").write_bytes(content)
    assert "Piano" in instruments.all_instruments()
    assert (config / "instruments.json.rovinato").read_bytes() == content


def test_good_or_missing_files_leave_no_trace(config):
    assert settings.get_theme() == "dark" and instruments.all_instruments()
    settings._cache = None
    (config / "settings.json").write_bytes(b'\xef\xbb\xbf{"theme": "light", "plugin_dirs": ["/x"]}')     # BOM del Blocco note
    assert settings.get_theme() == "light" and settings.get_plugin_dirs() == ["/x"]
    assert settings.config_problems == [] and os.listdir(config) == ["settings.json"]


def test_a_setting_of_the_wrong_kind_does_not_lose_the_others(config):
    (config / "settings.json").write_text('{"theme": "light", "instrument_soundfonts": [1], "plugin_dirs": null}')
    assert settings.get_theme() == "light"
    assert settings.get_instrument_soundfont("Piano") is None and settings.get_plugin_dirs() == []
    assert (config / "settings.json.rovinato").exists()


def test_one_bad_instrument_does_not_lose_the_others(config):
    (config / "instruments.json").write_text(json.dumps({
        "Buono": {"name": "Buono", "gm_program": 5}, "Senza programma": {"name": "x"}, "Testo": "x",
        "Nuovo": {"name": "Nuovo", "gm_program": 6, "campo_futuro": 1}}))
    custom = instruments._load_custom_instruments()
    assert {name: p.gm_program for name, p in custom.items()} == {"Buono": 5, "Nuovo": 6}
    assert (config / "instruments.json.rovinato").exists()


def test_the_same_damaged_file_is_copied_once_and_another_one_beside_it(config):
    for content, copies in ((b"[]", 1), (b"[]", 1), (b"[1]", 2)):
        settings._cache = None
        (config / "settings.json").write_bytes(content)
        settings.get_theme()
        assert len(list(config.glob("settings.json.rovinato*"))) == copies


def test_a_file_that_cannot_be_opened_is_set_aside_before_writing(config, monkeypatch):
    (config / "settings.json").write_text('{"theme": "light"}')
    real_open = open

    def denied(path, mode="r", *a, **k):
        if str(path).endswith("settings.json") and mode == "r":
            raise PermissionError(13, "negato")
        return real_open(path, mode, *a, **k)

    monkeypatch.setattr(settings, "open", denied, raising=False)
    assert settings.get_theme() == "dark"
    settings.set_soundfont_path("/x.sf2")
    assert (config / "settings.json.rovinato").read_text() == '{"theme": "light"}'
    assert json.loads((config / "settings.json").read_text()) == {"soundfont_path": "/x.sf2"}


def test_the_window_opens_and_says_it_once(tmp_path):
    """In un processo nuovo, come all'avvio vero."""
    for name in ("settings.json", "instruments.json"):
        (tmp_path / name).write_bytes(b"[]")
    code = ("from PySide6.QtWidgets import QApplication, QMessageBox\n"
            "app = QApplication([])\n"
            "QMessageBox.exec = lambda self: print('AVVISO', self.text().replace(chr(10), ' '), flush=True)\n"
            "from gui.main_window import MainWindow\n"
            "w = MainWindow()\n"
            "w.offer_instrument_fixes()\n"
            "w.show_config_problems(); w.show_config_problems(); w.autosave.close()\n")
    env = {**os.environ, "SOUNDTEXT_CONFIG_DIR": str(tmp_path), "PYTHONIOENCODING": "utf-8", "PYTHONPATH": ROOT}
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, encoding="utf-8", timeout=90)
    assert result.returncode == 0, result.stderr
    notices = [line for line in result.stdout.splitlines() if line.startswith("AVVISO")]
    assert len(notices) == 1 and "settings.json" in notices[0] and "instruments.json" in notices[0]
