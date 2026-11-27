"""Fachliche Fehler, die die API in verständliche HTTP-Antworten übersetzt."""


class NichtGefunden(LookupError):
    """Angefragtes Objekt existiert nicht (HTTP 404)."""


class UngueltigeDatei(ValueError):
    """Hochgeladene Datei erfüllt das erwartete Format nicht (HTTP 400)."""


class DateiZuGross(ValueError):
    """Hochgeladene Datei überschreitet die erlaubte Größe (HTTP 413)."""
