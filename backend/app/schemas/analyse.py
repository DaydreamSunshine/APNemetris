"""Antwortmodelle der Analyse-Endpunkte (getrennt von den ORM-Modellen)."""

from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.alarm import Schweregrad
from app.schemas.importlauf import ImportlaufLesen
from app.services.analyse.datensatz import Basis, Dimension
from app.services.analyse.kennzahlen import Intervall, Kennzahl
from app.services.analyse.merkmale import Richtung
from app.services.analyse.regelwerk import Bewertung, Qualitaetsklasse


class Zeitraum(BaseModel):
    von: datetime | None
    bis: datetime | None


class Analysekontext(BaseModel):
    """Nachvollziehbarkeit: womit, worüber und wogegen gerechnet wurde."""

    regelwerk_version: str
    datenstand: str
    filter: dict[str, str]
    basis: Basis
    basis_beschreibung: str
    zeitraum: Zeitraum
    referenz_zeitraum: Zeitraum
    fallzahl: int = Field(description="Erstversuche (= Schraubfälle) im Analysefenster")
    referenz_fallzahl: int = Field(description="Erstversuche in der Vergleichsbasis")


class Anteilskennzahl(BaseModel):
    kennzahl: Kennzahl
    bezeichnung: str
    definition: str
    wert: float | None = Field(description="Anteil 0…1; leer, wenn keine Fälle")
    zaehler: int
    fallzahl: int
    zeitraum: Zeitraum
    referenzwert: float | None
    referenz_zaehler: int
    referenz_fallzahl: int
    differenz: float | None = Field(description="wert − referenzwert (Anteil)")
    z_wert: float | None
    p_wert: float | None
    belastbar: bool
    schweregrad: Schweregrad
    hoeher_ist_schlechter: bool


class Verteilungswerte(BaseModel):
    einheit: str
    anzahl: int
    anzahl_ausgeschlossen: int = Field(description="Überlaufcodes, nicht in der Statistik")
    mittelwert: float | None
    standardabweichung: float | None
    minimum: float | None
    p25: float | None
    median: float | None
    p75: float | None
    maximum: float | None


class Modusanteil(BaseModel):
    klasse: Qualitaetsklasse
    modus: str
    bezeichnung: str
    bewertung: Bewertung
    regel: str
    anzahl: int
    anteil: float | None
    referenz_anzahl: int
    referenzanteil: float | None


class Grenzwertversion(BaseModel):
    konfiguration_id: int
    schraubstelle: str
    station: str
    station_sps: str
    positionsnummer: int
    beschreibung: str
    drehmoment_min: float
    drehmoment_max: float
    winkel_min: float
    winkel_max: float
    erstmals_gesehen: datetime
    zuletzt_gesehen: datetime
    anzahl_vorgaenge: int


class KennzahlenAntwort(BaseModel):
    kontext: Analysekontext
    kennzahlen: list[Anteilskennzahl]
    modi: list[Modusanteil]
    endergebnis_nok: int = Field(description="Schraubfälle, deren Endergebnis NOK ist")
    drehmoment: Verteilungswerte | None
    winkel: Verteilungswerte | None
    grenzwerte: list[Grenzwertversion]
    hinweise: list[str]


class Gruppenvergleich(BaseModel):
    """NOK-Rate der Gruppe gegen alle übrigen Gruppen desselben Fensters."""

    wert: float | None
    rest_wert: float | None
    rest_fallzahl: int
    differenz: float | None
    z_wert: float | None
    belastbar: bool
    schweregrad: Schweregrad


class Gruppenzeile(BaseModel):
    kennung: str
    bezeichnung: str
    fallzahl: int
    zeitraum: Zeitraum
    fttq: Anteilskennzahl
    nacharbeitsquote: Anteilskennzahl
    nok_rate: Anteilskennzahl
    ueberlaufquote: Anteilskennzahl
    vergleich_rest: Gruppenvergleich
    status: Schweregrad
    status_begruendung: str
    anzahl_warnungen: int = Field(description="Winkelgrenze ohne NOK (A-05)")
    modi: list[Modusanteil]
    drehmoment: Verteilungswerte | None
    winkel: Verteilungswerte | None
    grenzwerte: list[Grenzwertversion]


class GruppenAntwort(BaseModel):
    kontext: Analysekontext
    dimension: Dimension
    gruppen: list[Gruppenzeile]
    hinweise: list[str]


class Verlaufspunkt(BaseModel):
    beginn: date
    ende: date = Field(description="Letzter Tag des Fensters (einschließlich)")
    bezeichnung: str
    fallzahl: int
    nok: int
    nacharbeit: int
    ueberlauf: int
    fttq: float | None
    nacharbeitsquote: float | None
    nok_rate: float | None
    ueberlaufquote: float | None
    drehmoment: Verteilungswerte | None
    winkel: Verteilungswerte | None


class Referenzlinien(BaseModel):
    fallzahl: int
    fttq: float | None
    nacharbeitsquote: float | None
    nok_rate: float | None
    ueberlaufquote: float | None
    drehmoment_median: float | None
    winkel_median: float | None


class VerlaufAntwort(BaseModel):
    kontext: Analysekontext
    intervall: Intervall
    punkte: list[Verlaufspunkt]
    referenz: Referenzlinien
    grenzwerte: list[Grenzwertversion]
    hinweise: list[str]


class Auffaelligkeit(BaseModel):
    id: str
    regel_id: str
    titel: str
    schweregrad: Schweregrad
    kennzahl: str
    einheit: str
    kontext_typ: Dimension
    kontext_kennung: str
    kontext_bezeichnung: str
    betroffene: list[str]
    richtung: str
    aktueller_wert: float
    referenzwert: float | None
    fallzahl: int
    referenz_fallzahl: int | None
    pruefgroesse: float | None
    beginn: datetime
    ende: datetime
    fenster: str
    beobachtung: str
    interpretation: str
    moegliche_einflussfaktoren: str
    begruendung: str
    regelwerk_version: str


class AuffaelligkeitenAntwort(BaseModel):
    kontext: Analysekontext
    anzahl_je_schweregrad: dict[str, int]
    auffaelligkeiten: list[Auffaelligkeit]


class Tabellendaten(BaseModel):
    spalten: list[str]
    zeilen: list[list[str | float | int | None]]


class Korrelation(BaseModel):
    katalog_id: str
    titel: str
    verfahren: str
    guardrail: str
    koeffizient: float | None
    koeffizient_art: str
    pruefgroesse: float | None
    p_wert: float | None
    freiheitsgrade: int | None
    fallzahl: int
    aussage: str
    hinweise: list[str]
    tabelle: Tabellendaten | None


class KorrelationenAntwort(BaseModel):
    kontext: Analysekontext
    hinweis_kausalitaet: str
    korrelationen: list[Korrelation]


class Schraubfallzeile(BaseModel):
    schraubfall_id: int
    produkt_kennung: str
    produktionszeitpunkt: datetime
    ingestion_batch: str
    schraubstelle: str
    station: str
    station_sps: str
    produktvariante: str
    werkstuecktraeger: str
    klasse: Qualitaetsklasse
    modus: str
    bewertung: Bewertung
    sps_status: str
    versuchsanzahl: int
    sequenznummer: int
    drehmoment_ist: float
    drehmoment_min: float
    drehmoment_max: float
    drehmoment_richtung: Richtung
    winkel_ist: float
    winkel_min: float
    winkel_max: float
    winkel_richtung: Richtung
    ist_ueberlauf: bool
    endergebnis_sps_status: str | None


class SchraubfaelleAntwort(BaseModel):
    filter: dict[str, str]
    gesamt: int
    seite: int
    seitengroesse: int
    eintraege: list[Schraubfallzeile]


class Batchuebersicht(BaseModel):
    ingestion_batch: str
    ist_historisch: bool
    anzahl_vorgaenge: int
    anzahl_produkte: int
    erster_zeitpunkt: datetime
    letzter_zeitpunkt: datetime
    anzahl_produktionstage: int


class DatenstandAntwort(BaseModel):
    version: str
    regelwerk_version: str
    anzahl_schraubfaelle: int
    anzahl_vorgaenge: int
    batches: list[Batchuebersicht]
    importlaeufe: list[ImportlaufLesen]
    konfigurationen: list[Grenzwertversion]


class Auswahlwerte(BaseModel):
    """Werte für Filterlisten im Frontend (aus den Daten, nicht vorgegeben)."""

    batches: list[str]
    schraubstellen: list[str]
    prozessgruppen: list[str]
    produktvarianten: list[str]
    werkstuecktraeger: list[str]
    erster_tag: date | None
    letzter_tag: date | None


class RegelwerkParameter(BaseModel):
    name: str
    wert: float
    beschreibung: str


class Klassendefinition(BaseModel):
    klasse: Qualitaetsklasse
    modus: str
    bezeichnung: str
    bewertung: Bewertung
    regel: str


class Regeldefinition(BaseModel):
    id: str
    titel: str
    typ: str
    eingaben: str
    verfahren: str
    schweregrad: str


class Korrelationsdefinition(BaseModel):
    id: str
    titel: str
    verfahren: str
    guardrail: str


class Kennzahldefinition(BaseModel):
    kennzahl: Kennzahl
    bezeichnung: str
    definition: str


class Basisdefinition(BaseModel):
    basis: Basis
    beschreibung: str


class RegelwerkAntwort(BaseModel):
    version: str
    grundsatz: str
    parameter: list[RegelwerkParameter]
    kennzahlen: list[Kennzahldefinition]
    klassen: list[Klassendefinition]
    regeln: list[Regeldefinition]
    korrelationen: list[Korrelationsdefinition]
    basen: list[Basisdefinition]
