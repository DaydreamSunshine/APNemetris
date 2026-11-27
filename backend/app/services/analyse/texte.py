"""Deutsche Zahlenformatierung für Beobachtungs- und Begründungstexte."""

from datetime import datetime


def zahl(wert: float | None, stellen: int = 2) -> str:
    if wert is None:
        return "–"
    text = f"{wert:,.{stellen}f}"
    return text.replace(",", " ").replace(".", ",").replace(" ", ".")


def prozent(anteil: float | None, stellen: int = 2) -> str:
    return "–" if anteil is None else f"{zahl(anteil * 100, stellen)} %"


def prozentpunkte(differenz: float | None) -> str:
    if differenz is None:
        return "–"
    vorzeichen = "+" if differenz > 0 else ""
    return f"{vorzeichen}{zahl(differenz * 100, 2)} Prozentpunkte"


def ganzzahl(wert: int) -> str:
    return f"{wert:,}".replace(",", ".")


def datum(zeitpunkt: datetime | None) -> str:
    return "–" if zeitpunkt is None else zeitpunkt.strftime("%d.%m.%Y")
