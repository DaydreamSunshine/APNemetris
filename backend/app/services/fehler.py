"""Fachliche Fehler, die die API in verständliche HTTP-Antworten übersetzt."""


class NichtGefunden(LookupError):
    """Angefragtes Objekt existiert nicht (HTTP 404)."""
