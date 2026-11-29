"""Segna in core/build_info.py il commit e la data di questa costruzione, da lanciare prima di impacchettare (PyInstaller):

    python tools/stampa_build.py

Legge il commit da git (o da GITHUB_SHA nei workflow) e lo scrive nel modulo che la finestra Informazioni mostra. Non va
committato: nel repository core/build_info.py resta vuoto."""
import datetime
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    commit = os.environ.get("GITHUB_SHA", "")[:7]
    day = ""
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%h %cs"], capture_output=True, text=True, timeout=10).stdout.split()
        if len(out) == 2:
            commit, day = commit or out[0], out[1]
    except (OSError, subprocess.SubprocessError):
        pass
    day = day or datetime.date.today().isoformat()
    path = os.path.join(ROOT, "core", "build_info.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'"""Scritto da tools/stampa_build.py: la costruzione di questa copia."""\nCOMMIT = "{commit}"\nBUILT = "{day}"\n')
    print(f"costruzione {commit} del {day}")


if __name__ == "__main__":
    main()
