"""Lesepfad der Analyse: Orchestrierung der Stufen 1–4 je Anfrage.

Stufe 1 und 2 (Merkmale, Klassifikation) hängen nur vom Datenstand ab. Sie werden je
Datenstand einmal berechnet und im Speicher gehalten (Cache-Schlüssel: Datenbank,
Datenstand-Version, Regelwerk-Version; Analysekonzept §7). Jede Anfrage filtert diese
Zeilen und rechnet Stufe 3 und 4 deterministisch neu.
"""

import json
import threading
from collections.abc import Sequence
from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.alarm import Schweregrad
from app.repositories.analyse_repository import AnalyseRepository, Konfigurationsstand
from app.schemas.analyse import (
    Analysekontext,
    Anteilskennzahl,
    Auffaelligkeit,
    AuffaelligkeitenAntwort,
    Auswahlwerte,
    Basisdefinition,
    Batchuebersicht,
    DatenstandAntwort,
    Grenzwertversion,
    GruppenAntwort,
    Gruppenvergleich,
    Gruppenzeile,
    Kennzahldefinition,
    KennzahlenAntwort,
    Klassendefinition,
    Korrelation,
    KorrelationenAntwort,
    Korrelationsdefinition,
    Modusanteil,
    Referenzlinien,
    Regeldefinition,
    RegelwerkAntwort,
    RegelwerkParameter,
    SchraubfaelleAntwort,
    Schraubfallzeile,
    Tabellendaten,
    VerlaufAntwort,
    Verlaufspunkt,
    Verteilungswerte,
    Zeitraum,
)
from app.schemas.importlauf import ImportlaufLesen
from app.services.analyse import statistik
from app.services.analyse import texte as t
from app.services.analyse.auffaelligkeiten import (
    Analysefenster,
    Treffer,
    haeufigste_konfiguration,
    mehrfachvergleiche,
    regeln_ausfuehren,
)
from app.services.analyse.datensatz import (
    BASIS_BESCHREIBUNG,
    HISTORISCH_PRAEFIX,
    Analysezeile,
    Basis,
    Datenfilter,
    Dimension,
    analysezeilen_bilden,
    basis_waehlen,
    fenster_waehlen,
    gruppieren,
    natuerlicher_schluessel,
    zeitraum,
)
from app.services.analyse.kennzahlen import (
    KENNZAHLEN,
    Intervall,
    Kennzahl,
    Zaehlung,
    drehmomentwerte,
    fensterlaenge,
    modusverteilung,
    verteilung,
    winkelwerte,
    zaehlen,
    zeitfenster,
)
from app.services.analyse.korrelationen import KATALOG
from app.services.analyse.referenz import anteile_vergleichen
from app.services.analyse.regelwerk import (
    HINWEIS_KAUSALITAET,
    KLASSEN,
    KLASSEN_JE_ID,
    KORRELATIONEN,
    REGELN,
    REGELWERK_VERSION,
    SCHWEREGRAD_RANG,
    Qualitaetsklasse,
    parameter_liste,
    runden_anteil,
    runden_wert,
)
from app.services.fehler import NichtGefunden

_SPERRE = threading.Lock()
# id(Engine) → (Engine, Datenstand-Version, klassifizierte Zeilen)
_CACHE: dict[int, tuple[object, str, list[Analysezeile]]] = {}

HINWEIS_PROZESSWERTE = (
    "Drehmoment- und Winkelstatistik nur je Schraubstelle: die Stellen haben "
    "unterschiedliche Grenzwerte (Simpson-Paradox)."
)
HINWEIS_FENSTER_GLEICH_BASIS = (
    "Fenster und Vergleichsbasis sind identisch. Für Veränderungen eine Datenwelle oder "
    "einen Zeitraum wählen bzw. eine andere Vergleichsbasis einstellen."
)

SORTIERUNGEN = ("zeitpunkt_ab", "zeitpunkt_auf", "drehmoment_abweichung", "winkel_ab")


def _zeitraum(zeilen: Sequence[Analysezeile]) -> Zeitraum:
    von, bis = zeitraum(zeilen)
    return Zeitraum(von=von, bis=bis)


def _verteilung(
    werte_und_ausgeschlossen: tuple[list[float], int], einheit: str
) -> Verteilungswerte:
    werte, ausgeschlossen = werte_und_ausgeschlossen
    v = verteilung(werte, ausgeschlossen)
    return Verteilungswerte(
        einheit=einheit,
        anzahl=v.anzahl,
        anzahl_ausgeschlossen=v.anzahl_ausgeschlossen,
        mittelwert=runden_wert(v.mittelwert),
        standardabweichung=runden_wert(v.standardabweichung),
        minimum=runden_wert(v.minimum),
        p25=runden_wert(v.p25),
        median=runden_wert(v.median),
        p75=runden_wert(v.p75),
        maximum=runden_wert(v.maximum),
    )


def _anteilskennzahl(
    kennzahl: Kennzahl, zf: Zaehlung, zb: Zaehlung, bereich: Zeitraum, vergleiche: int = 1
) -> Anteilskennzahl:
    info = KENNZAHLEN[kennzahl]
    v = anteile_vergleichen(
        zf.zaehler(kennzahl),
        zf.fallzahl,
        zb.zaehler(kennzahl),
        zb.fallzahl,
        hoeher_ist_schlechter=info.hoeher_ist_schlechter,
        vergleiche=vergleiche,
    )
    return Anteilskennzahl(
        kennzahl=kennzahl,
        bezeichnung=info.bezeichnung,
        definition=info.definition,
        wert=runden_anteil(v.wert),
        zaehler=v.zaehler,
        fallzahl=v.fallzahl,
        zeitraum=bereich,
        referenzwert=runden_anteil(v.referenzwert),
        referenz_zaehler=v.referenz_zaehler,
        referenz_fallzahl=v.referenz_fallzahl,
        differenz=runden_anteil(v.differenz),
        z_wert=runden_wert(v.z_wert),
        p_wert=runden_anteil(v.p_wert),
        belastbar=v.belastbar,
        schweregrad=v.schweregrad,
        hoeher_ist_schlechter=info.hoeher_ist_schlechter,
    )


def _modi(fenster: Sequence[Analysezeile], basis: Sequence[Analysezeile]) -> list[Modusanteil]:
    anzahl_f = modusverteilung(fenster)
    anzahl_b = modusverteilung(basis)
    return [
        Modusanteil(
            klasse=k.klasse,
            modus=k.modus,
            bezeichnung=k.bezeichnung,
            bewertung=k.bewertung,
            regel=k.regel,
            anzahl=anzahl_f[k.klasse],
            anteil=runden_anteil(anzahl_f[k.klasse] / len(fenster)) if fenster else None,
            referenz_anzahl=anzahl_b[k.klasse],
            referenzanteil=runden_anteil(anzahl_b[k.klasse] / len(basis)) if basis else None,
        )
        for k in KLASSEN
    ]


def _grenzwertversion(k: Konfigurationsstand) -> Grenzwertversion:
    return Grenzwertversion(
        konfiguration_id=k.id,
        schraubstelle=k.schraubstelle,
        station=k.station,
        station_sps=k.station_sps,
        positionsnummer=k.positionsnummer,
        beschreibung=k.beschreibung,
        drehmoment_min=k.drehmoment_min,
        drehmoment_max=k.drehmoment_max,
        winkel_min=k.winkel_min,
        winkel_max=k.winkel_max,
        erstmals_gesehen=k.erstmals_gesehen,
        zuletzt_gesehen=k.zuletzt_gesehen,
        anzahl_vorgaenge=k.anzahl_vorgaenge,
    )


def _auffaelligkeit(tr: Treffer) -> Auffaelligkeit:
    ist_anteil = tr.einheit == "Anteil"
    runden = runden_anteil if ist_anteil else runden_wert
    return Auffaelligkeit(
        id=tr.fingerabdruck,
        regel_id=tr.regel_id,
        titel=tr.titel,
        schweregrad=tr.schweregrad,
        kennzahl=tr.kennzahl,
        einheit=tr.einheit,
        kontext_typ=tr.kontext_typ,
        kontext_kennung=tr.kontext_kennung,
        kontext_bezeichnung=tr.kontext_bezeichnung,
        betroffene=list(tr.betroffene),
        richtung=tr.richtung,
        aktueller_wert=runden(tr.aktueller_wert) or 0.0,
        referenzwert=runden(tr.referenzwert),
        fallzahl=tr.fallzahl,
        referenz_fallzahl=tr.referenz_fallzahl,
        pruefgroesse=runden_wert(tr.pruefgroesse),
        beginn=tr.beginn,
        ende=tr.ende,
        fenster=tr.fenster_id,
        beobachtung=tr.beobachtung,
        interpretation=tr.interpretation,
        moegliche_einflussfaktoren=tr.einflussfaktoren,
        begruendung=tr.begruendung,
        regelwerk_version=REGELWERK_VERSION,
    )


class AnalyseService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = AnalyseRepository(session)

    # ---- Stufe 1 + 2 (gecacht je Datenstand) ---------------------------------------------

    def zeilen(self) -> tuple[str, list[Analysezeile]]:
        version = f"{self._repository.datenstand_version()}/{REGELWERK_VERSION}"
        bindung = self._session.get_bind()
        schluessel = id(bindung)
        with _SPERRE:
            eintrag = _CACHE.get(schluessel)
            if eintrag is not None and eintrag[0] is bindung and eintrag[1] == version:
                return version, eintrag[2]
        zeilen = analysezeilen_bilden(self._repository.erstversuche())
        with _SPERRE:
            _CACHE[schluessel] = (bindung, version, zeilen)
        return version, zeilen

    def _auswahl(
        self, f: Datenfilter, basis: Basis
    ) -> tuple[list[Analysezeile], list[Analysezeile], Analysekontext]:
        version, alle = self.zeilen()
        fenster = fenster_waehlen(alle, f)
        vergleich = basis_waehlen(alle, f, basis, fenster)
        kontext = Analysekontext(
            regelwerk_version=REGELWERK_VERSION,
            datenstand=version,
            filter=f.beschreibung(),
            basis=basis,
            basis_beschreibung=BASIS_BESCHREIBUNG[basis],
            zeitraum=_zeitraum(fenster),
            referenz_zeitraum=_zeitraum(vergleich),
            fallzahl=len(fenster),
            referenz_fallzahl=len(vergleich),
        )
        return fenster, vergleich, kontext

    def _hinweise(self, f: Datenfilter, basis: Basis, fenster: Sequence[Analysezeile]) -> list[str]:
        hinweise: list[str] = []
        if not fenster:
            hinweise.append("Für den gewählten Kontext liegen keine Daten vor.")
        if basis is Basis.GESAMT and not f.hat_fenster:
            hinweise.append(HINWEIS_FENSTER_GLEICH_BASIS)
        return hinweise

    def _grenzwerte(self, schraubstelle: str | None) -> list[Grenzwertversion]:
        if schraubstelle is None:
            return []
        return [
            _grenzwertversion(k)
            for k in self._repository.konfigurationen()
            if k.schraubstelle == schraubstelle
        ]

    # ---- Kennzahlen ----------------------------------------------------------------------

    def kennzahlen(self, f: Datenfilter, basis: Basis) -> KennzahlenAntwort:
        fenster, vergleich, kontext = self._auswahl(f, basis)
        zf, zb = zaehlen(fenster), zaehlen(vergleich)
        hinweise = self._hinweise(f, basis, fenster)
        if f.schraubstelle is None:
            hinweise.append(HINWEIS_PROZESSWERTE)
        return KennzahlenAntwort(
            kontext=kontext,
            kennzahlen=[_anteilskennzahl(k, zf, zb, kontext.zeitraum) for k in Kennzahl],
            modi=_modi(fenster, vergleich),
            endergebnis_nok=zf.endergebnis_nok,
            drehmoment=_verteilung(drehmomentwerte(fenster), "Nm") if f.schraubstelle else None,
            winkel=_verteilung(winkelwerte(fenster), "°") if f.schraubstelle else None,
            grenzwerte=self._grenzwerte(f.schraubstelle),
            hinweise=hinweise,
        )

    # ---- Gruppenvergleich ----------------------------------------------------------------

    def gruppen(self, f: Datenfilter, basis: Basis, dimension: Dimension) -> GruppenAntwort:
        fenster, vergleich, kontext = self._auswahl(f, basis)
        gesamt = zaehlen(fenster)
        basisgruppen = gruppieren(vergleich, dimension)
        konfigurationen = (
            self._repository.konfigurationen() if dimension is Dimension.SCHRAUBSTELLE else []
        )
        zeilen: list[Gruppenzeile] = []
        fenstergruppen = gruppieren(fenster, dimension)
        k = mehrfachvergleiche(dimension, len(fenstergruppen))
        for kennung, gruppe in fenstergruppen.items():
            basisgruppe = basisgruppen.get(kennung, [])
            zf, zb = zaehlen(gruppe), zaehlen(basisgruppe)
            bereich = _zeitraum(gruppe)
            kennzahlen = {kz: _anteilskennzahl(kz, zf, zb, bereich, k) for kz in Kennzahl}
            rest = anteile_vergleichen(
                zf.nok,
                zf.fallzahl,
                gesamt.nok - zf.nok,
                gesamt.fallzahl - zf.fallzahl,
                vergleiche=k,
            )
            vergleich_rest = Gruppenvergleich(
                wert=runden_anteil(rest.wert),
                rest_wert=runden_anteil(rest.referenzwert),
                rest_fallzahl=rest.referenz_fallzahl,
                differenz=runden_anteil(rest.differenz),
                z_wert=runden_wert(rest.z_wert),
                belastbar=rest.belastbar,
                schweregrad=rest.schweregrad,
            )
            status, begruendung = self._gruppenstatus(kennzahlen[Kennzahl.NOK_RATE], vergleich_rest)
            ist_stelle = dimension is Dimension.SCHRAUBSTELLE
            zeilen.append(
                Gruppenzeile(
                    kennung=kennung,
                    bezeichnung=self._gruppenbezeichnung(dimension, gruppe),
                    fallzahl=zf.fallzahl,
                    zeitraum=bereich,
                    fttq=kennzahlen[Kennzahl.FTTQ],
                    nacharbeitsquote=kennzahlen[Kennzahl.NACHARBEITSQUOTE],
                    nok_rate=kennzahlen[Kennzahl.NOK_RATE],
                    ueberlaufquote=kennzahlen[Kennzahl.UEBERLAUFQUOTE],
                    vergleich_rest=vergleich_rest,
                    status=status,
                    status_begruendung=begruendung,
                    anzahl_warnungen=sum(
                        z.klasse is Qualitaetsklasse.WINKELGRENZE_OHNE_NOK for z in gruppe
                    ),
                    modi=_modi(gruppe, basisgruppe),
                    drehmoment=_verteilung(drehmomentwerte(gruppe), "Nm") if ist_stelle else None,
                    winkel=_verteilung(winkelwerte(gruppe), "°") if ist_stelle else None,
                    grenzwerte=[
                        _grenzwertversion(k) for k in konfigurationen if k.schraubstelle == kennung
                    ],
                )
            )
        hinweise = self._hinweise(f, basis, fenster)
        if dimension is Dimension.PROZESSGRUPPE:
            hinweise.append(
                "Prozessgruppe = logische Station (Spalte station), nicht die Steuerung (SPS)."
            )
        if k > 1:
            hinweise.append(
                f"Signifikanz Bonferroni-korrigiert für {k} Gruppen. Gruppen mit kleiner "
                "Fallzahl sind nicht belastbar und erhalten den Status Unbekannt."
            )
        return GruppenAntwort(
            kontext=kontext, dimension=dimension, gruppen=zeilen, hinweise=hinweise
        )

    @staticmethod
    def _gruppenstatus(nok: Anteilskennzahl, rest: Gruppenvergleich) -> tuple[Schweregrad, str]:
        if not nok.belastbar and not rest.belastbar:
            return Schweregrad.UNBEKANNT, "Fallzahl zu klein für eine belastbare Aussage."
        kandidaten: list[tuple[Schweregrad, str]] = []
        if nok.belastbar:
            kandidaten.append(
                (
                    nok.schweregrad,
                    f"NOK-Rate {t.prozent(nok.wert)} gegenüber Vergleichsbasis "
                    f"{t.prozent(nok.referenzwert)} (z = {t.zahl(nok.z_wert)})",
                )
            )
        if rest.belastbar:
            grad = rest.schweregrad
            # Gegen den Rest zählt nur eine Überschreitung als Auffälligkeit.
            if grad is Schweregrad.INFORMATION:
                grad = Schweregrad.NORMAL
            kandidaten.append(
                (
                    grad,
                    f"NOK-Rate {t.prozent(rest.wert)} gegenüber übrigen Gruppen "
                    f"{t.prozent(rest.rest_wert)} (z = {t.zahl(rest.z_wert)})",
                )
            )
        return max(kandidaten, key=lambda k: SCHWEREGRAD_RANG[k[0]])

    @staticmethod
    def _gruppenbezeichnung(dimension: Dimension, gruppe: Sequence[Analysezeile]) -> str:
        if dimension is Dimension.SCHRAUBSTELLE:
            haupt = haeufigste_konfiguration(gruppe)
            r = next(z.roh for z in gruppe if z.roh.konfiguration_id == haupt)
            return f"Station {r.station} · {r.beschreibung}"
        if dimension is Dimension.PROZESSGRUPPE:
            stellen = sorted({z.roh.schraubstelle for z in gruppe}, key=natuerlicher_schluessel)
            return ", ".join(stellen)
        produkte = len({z.roh.produkt_id for z in gruppe})
        return f"{t.ganzzahl(produkte)} Produkte"

    # ---- Verlauf -------------------------------------------------------------------------

    def verlauf(self, f: Datenfilter, basis: Basis, intervall: Intervall) -> VerlaufAntwort:
        fenster, vergleich, kontext = self._auswahl(f, basis)
        mit_prozesswerten = f.schraubstelle is not None
        punkte: list[Verlaufspunkt] = []
        for beginn, zeilen in zeitfenster(fenster, intervall).items():
            z = zaehlen(zeilen)
            if intervall is Intervall.WOCHE:
                jahr, woche, _ = beginn.isocalendar()
                bezeichnung = f"KW {woche}/{jahr}"
            else:
                bezeichnung = beginn.strftime("%d.%m.%Y")
            punkte.append(
                Verlaufspunkt(
                    beginn=beginn,
                    ende=beginn + fensterlaenge(intervall) - timedelta(days=1),
                    bezeichnung=bezeichnung,
                    fallzahl=z.fallzahl,
                    nok=z.nok,
                    nacharbeit=z.nacharbeit,
                    ueberlauf=z.ueberlauf,
                    fttq=runden_anteil(z.anteil(Kennzahl.FTTQ)),
                    nacharbeitsquote=runden_anteil(z.anteil(Kennzahl.NACHARBEITSQUOTE)),
                    nok_rate=runden_anteil(z.anteil(Kennzahl.NOK_RATE)),
                    ueberlaufquote=runden_anteil(z.anteil(Kennzahl.UEBERLAUFQUOTE)),
                    drehmoment=(
                        _verteilung(drehmomentwerte(zeilen), "Nm") if mit_prozesswerten else None
                    ),
                    winkel=_verteilung(winkelwerte(zeilen), "°") if mit_prozesswerten else None,
                )
            )
        zb = zaehlen(vergleich)
        dm_basis, _ = drehmomentwerte(vergleich)
        w_basis, _ = winkelwerte(vergleich)
        referenz = Referenzlinien(
            fallzahl=zb.fallzahl,
            fttq=runden_anteil(zb.anteil(Kennzahl.FTTQ)),
            nacharbeitsquote=runden_anteil(zb.anteil(Kennzahl.NACHARBEITSQUOTE)),
            nok_rate=runden_anteil(zb.anteil(Kennzahl.NOK_RATE)),
            ueberlaufquote=runden_anteil(zb.anteil(Kennzahl.UEBERLAUFQUOTE)),
            drehmoment_median=(
                runden_wert(statistik.quantil(sorted(dm_basis), 0.5)) if mit_prozesswerten else None
            ),
            winkel_median=(
                runden_wert(statistik.quantil(sorted(w_basis), 0.5)) if mit_prozesswerten else None
            ),
        )
        hinweise = self._hinweise(f, basis, fenster)
        hinweise.append("Zeitfenster ohne Produktion fehlen; sie gelten nicht als Ausfall.")
        if not mit_prozesswerten:
            hinweise.append(HINWEIS_PROZESSWERTE)
        return VerlaufAntwort(
            kontext=kontext,
            intervall=intervall,
            punkte=punkte,
            referenz=referenz,
            grenzwerte=self._grenzwerte(f.schraubstelle),
            hinweise=hinweise,
        )

    # ---- Auffälligkeiten (on-the-fly) ----------------------------------------------------

    def _treffer(self, f: Datenfilter, basis: Basis) -> tuple[Analysekontext, list[Treffer]]:
        fenster, vergleich, kontext = self._auswahl(f, basis)
        fenster_id = "anfrage:" + json.dumps(
            {"filter": f.beschreibung(), "basis": basis.value}, sort_keys=True
        )
        analysefenster = Analysefenster(
            id=fenster_id,
            bezeichnung=self._fensterbezeichnung(f, fenster),
            zeilen=fenster,
            basis=vergleich,
            basis_beschreibung=BASIS_BESCHREIBUNG[basis],
        )
        return kontext, regeln_ausfuehren(analysefenster)

    @staticmethod
    def _fensterbezeichnung(f: Datenfilter, fenster: Sequence[Analysezeile]) -> str:
        if f.batch:
            return f"Datenwelle {f.batch}"
        if f.von or f.bis:
            von, bis = zeitraum(fenster)
            return f"{t.datum(von)}–{t.datum(bis)}"
        return "Gesamtbestand"

    def auffaelligkeiten(
        self,
        f: Datenfilter,
        basis: Basis,
        schweregrad: Schweregrad | None = None,
        regel_id: str | None = None,
    ) -> AuffaelligkeitenAntwort:
        kontext, treffer = self._treffer(f, basis)
        anzahl: dict[str, int] = {g.value: 0 for g in Schweregrad}
        for tr in treffer:
            anzahl[tr.schweregrad.value] += 1
        gefiltert = [
            tr
            for tr in treffer
            if (schweregrad is None or tr.schweregrad is schweregrad)
            and (regel_id is None or tr.regel_id == regel_id)
        ]
        return AuffaelligkeitenAntwort(
            kontext=kontext,
            anzahl_je_schweregrad=anzahl,
            auffaelligkeiten=[_auffaelligkeit(tr) for tr in gefiltert],
        )

    def auffaelligkeit(
        self, auffaelligkeit_id: str, f: Datenfilter, basis: Basis
    ) -> Auffaelligkeit:
        _, treffer = self._treffer(f, basis)
        for tr in treffer:
            if tr.fingerabdruck == auffaelligkeit_id:
                return _auffaelligkeit(tr)
        raise NichtGefunden(
            "Auffälligkeit nicht gefunden. Sie gilt nur für denselben Filter und dieselbe "
            "Vergleichsbasis, mit denen sie ermittelt wurde."
        )

    # ---- Korrelationen -------------------------------------------------------------------

    def korrelationen(self, f: Datenfilter, katalog_id: str | None) -> KorrelationenAntwort:
        fenster, _, kontext = self._auswahl(f, Basis.GESAMT)
        if katalog_id is not None and katalog_id not in KATALOG:
            raise NichtGefunden(f"Unbekannte Katalog-ID {katalog_id}; erlaubt: K1–K6.")
        ids = [katalog_id] if katalog_id else list(KATALOG)
        ergebnisse: list[Korrelation] = []
        for kid in ids:
            e = KATALOG[kid](fenster)
            titel, verfahren, guardrail = e.definition
            ergebnisse.append(
                Korrelation(
                    katalog_id=kid,
                    titel=titel,
                    verfahren=verfahren,
                    guardrail=guardrail,
                    koeffizient=e.koeffizient,
                    koeffizient_art=e.koeffizient_art,
                    pruefgroesse=e.pruefgroesse,
                    p_wert=e.p_wert,
                    freiheitsgrade=e.freiheitsgrade,
                    fallzahl=e.fallzahl,
                    aussage=e.aussage,
                    hinweise=e.hinweise,
                    tabelle=(
                        Tabellendaten(
                            spalten=list(e.tabelle.spalten),
                            zeilen=[list(z) for z in e.tabelle.zeilen],
                        )
                        if e.tabelle
                        else None
                    ),
                )
            )
        return KorrelationenAntwort(
            kontext=kontext, hinweis_kausalitaet=HINWEIS_KAUSALITAET, korrelationen=ergebnisse
        )

    # ---- Drilldown -----------------------------------------------------------------------

    def schraubfaelle(
        self,
        f: Datenfilter,
        klasse: Qualitaetsklasse | None,
        nur_auffaellige: bool,
        seite: int,
        seitengroesse: int,
        sortierung: str,
    ) -> SchraubfaelleAntwort:
        _, alle = self.zeilen()
        zeilen = [
            z
            for z in fenster_waehlen(alle, f)
            if (klasse is None or z.klasse is klasse)
            and (not nur_auffaellige or z.klasse is not Qualitaetsklasse.OK)
        ]
        if sortierung == "zeitpunkt_auf":
            zeilen.sort(key=lambda z: (z.roh.produktionszeitpunkt, z.roh.schraubfall_id))
        elif sortierung == "drehmoment_abweichung":
            zeilen.sort(key=lambda z: (z.merkmale.drehmoment_abweichung, z.roh.schraubfall_id))
        elif sortierung == "winkel_ab":
            zeilen.sort(key=lambda z: (-z.roh.winkel_ist, z.roh.schraubfall_id))
        else:
            zeilen.sort(key=lambda z: (z.roh.produktionszeitpunkt, z.roh.schraubfall_id))
            zeilen.reverse()
        start = (seite - 1) * seitengroesse
        eintraege = [self._schraubfallzeile(z) for z in zeilen[start : start + seitengroesse]]
        return SchraubfaelleAntwort(
            filter=f.beschreibung(),
            gesamt=len(zeilen),
            seite=seite,
            seitengroesse=seitengroesse,
            eintraege=eintraege,
        )

    @staticmethod
    def _schraubfallzeile(z: Analysezeile) -> Schraubfallzeile:
        r, m = z.roh, z.merkmale
        definition = KLASSEN_JE_ID[z.klasse]
        return Schraubfallzeile(
            schraubfall_id=r.schraubfall_id,
            produkt_kennung=r.produkt_kennung,
            produktionszeitpunkt=r.produktionszeitpunkt,
            ingestion_batch=r.ingestion_batch,
            schraubstelle=r.schraubstelle,
            station=r.station,
            station_sps=r.station_sps,
            produktvariante=r.variante,
            werkstuecktraeger=r.traeger,
            klasse=z.klasse,
            modus=definition.modus,
            bewertung=definition.bewertung,
            sps_status=r.sps_status,
            versuchsanzahl=r.versuchsanzahl,
            sequenznummer=r.sequenznummer,
            drehmoment_ist=r.drehmoment_ist,
            drehmoment_min=r.drehmoment_min,
            drehmoment_max=r.drehmoment_max,
            drehmoment_richtung=m.drehmoment_richtung,
            winkel_ist=r.winkel_ist,
            winkel_min=r.winkel_min,
            winkel_max=r.winkel_max,
            winkel_richtung=m.winkel_richtung,
            ist_ueberlauf=m.ist_ueberlauf,
            endergebnis_sps_status=r.endergebnis_sps_status,
        )

    # ---- Datenstand, Auswahlwerte, Regelwerk ---------------------------------------------

    def datenstand(self) -> DatenstandAntwort:
        version, zeilen = self.zeilen()
        batches = self._repository.batchstaende()
        return DatenstandAntwort(
            version=version,
            regelwerk_version=REGELWERK_VERSION,
            anzahl_schraubfaelle=len(zeilen),
            anzahl_vorgaenge=sum(b.anzahl_vorgaenge for b in batches),
            batches=[
                Batchuebersicht(
                    ingestion_batch=b.ingestion_batch,
                    ist_historisch=b.ingestion_batch.startswith(HISTORISCH_PRAEFIX),
                    anzahl_vorgaenge=b.anzahl_vorgaenge,
                    anzahl_produkte=b.anzahl_produkte,
                    erster_zeitpunkt=b.erster_zeitpunkt,
                    letzter_zeitpunkt=b.letzter_zeitpunkt,
                    anzahl_produktionstage=b.anzahl_produktionstage,
                )
                for b in batches
            ],
            importlaeufe=[
                ImportlaufLesen.model_validate(lauf) for lauf in self._repository.importlaeufe()
            ],
            konfigurationen=[_grenzwertversion(k) for k in self._repository.konfigurationen()],
        )

    def auswahlwerte(self) -> Auswahlwerte:
        _, zeilen = self.zeilen()

        def werte(attribut: str) -> list[str]:
            return sorted({getattr(z.roh, attribut) for z in zeilen}, key=natuerlicher_schluessel)

        batches: list[str] = []
        for z in zeilen:  # chronologisch nach erstem Auftreten
            if z.roh.ingestion_batch not in batches:
                batches.append(z.roh.ingestion_batch)
        von, bis = zeitraum(zeilen)
        return Auswahlwerte(
            batches=batches,
            schraubstellen=werte("schraubstelle"),
            prozessgruppen=werte("station"),
            produktvarianten=werte("variante"),
            werkstuecktraeger=werte("traeger"),
            erster_tag=von.date() if von else None,
            letzter_tag=bis.date() if bis else None,
        )

    @staticmethod
    def regelwerk() -> RegelwerkAntwort:
        return RegelwerkAntwort(
            version=REGELWERK_VERSION,
            grundsatz=(
                "Deterministisch und datengetrieben: Grenzwerte stammen aus den gelieferten "
                "Konfigurationen, Referenzwerte werden aus dem Datenbestand berechnet. Die "
                "Anwendung kodiert nur die Methodik; kein maschinelles Lernen."
            ),
            parameter=[
                RegelwerkParameter(name=n, wert=w, beschreibung=b) for n, w, b in parameter_liste()
            ],
            kennzahlen=[
                Kennzahldefinition(kennzahl=k, bezeichnung=i.bezeichnung, definition=i.definition)
                for k, i in KENNZAHLEN.items()
            ],
            klassen=[
                Klassendefinition(
                    klasse=k.klasse,
                    modus=k.modus,
                    bezeichnung=k.bezeichnung,
                    bewertung=k.bewertung,
                    regel=k.regel,
                )
                for k in KLASSEN
            ],
            regeln=[
                Regeldefinition(
                    id=r.id,
                    titel=r.titel,
                    typ=r.typ,
                    eingaben=r.eingaben,
                    verfahren=r.verfahren,
                    schweregrad=r.schweregrad,
                )
                for r in REGELN
            ],
            korrelationen=[
                Korrelationsdefinition(
                    id=k.id, titel=k.titel, verfahren=k.verfahren, guardrail=k.guardrail
                )
                for k in KORRELATIONEN
            ],
            basen=[Basisdefinition(basis=b, beschreibung=BASIS_BESCHREIBUNG[b]) for b in Basis],
        )
