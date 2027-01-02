"""I nomi degli strumenti come si leggono: «Acoustic Guitar Steel», non «Acoustic_Guitar_Steel» (il nome nel testo del brano)."""


def readable_name(name: str) -> str:
    return name.replace("_", " ")
