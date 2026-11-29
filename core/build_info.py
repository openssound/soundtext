"""
Da quale costruzione viene questa copia di SoundText: il commit e la data.
Vuoto nel codice sorgente (quando si lancia dal repository lo legge git, vedi
core.version.build_label); lo riempie tools/stampa_build.py prima di impacchettare
(workflow build-release, build-*.sh), cosi' l'eseguibile dice da dove viene.
"""
COMMIT = ""
BUILT = ""
