"""Import der Schraubdaten (historische Referenz und Datenwellen) in die Datenbank.

Der Importer legt kein Schema an: die Tabellen müssen per `alembic upgrade head`
existieren. Fehlen sie, bricht er mit `DatenbankNichtMigriert` ab.

Verlustfrei: Jede gelieferte Datenzeile wird unverändert in `schraubdaten_rohzeilen`
gespeichert – auch Duplikate und fehlerhafte Zeilen. Gültige Zeilen werden zusätzlich
typisiert als Schraubvorgang übernommen; Widersprüche werden nicht korrigiert.

Idempotenz: Schlüssel eines Schraubvorgangs ist `schraubfall_schluessel + status`.
Existiert er bereits, wird die Zeile als Duplikat gezählt und verweist auf den
vorhandenen Vorgang. Eine Datei mit identischem Inhalt wird nicht erneut verarbeitet;
eine nur registrierte Datei (Status `registriert`) wird dabei übernommen und gefüllt.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, TypeVar

from sqlalchemy.orm import Session

from app.models.importlauf import ImportFehler, Importlauf, ImportStatus, Verarbeitung
from app.models.produktion import Produkt, Schraubfall, schraubfall_schluessel_bilden
from app.models.stammdaten import (
    Produktvariante,
    Schraubstelle,
    SchraubstellenKonfiguration,
    Station,
    Werkstuecktraeger,
)
from app.repositories.schraubdaten_repository import SchraubdatenRepository, VorgangsSchluessel
from app.services.schraubdaten_csv import GeleseneZeile, SchraubdatenZeile, csv_einlesen

STATUS_ERSTVERSUCH = "10"
SPS_NOK = "N"

_T = TypeVar("_T")
KonfigurationsSchluessel = tuple[int, int, int, str, str, float, float, float, float]


class DatenbankNichtMigriert(RuntimeError):
    def __init__(self, fehlende_tabellen: list[str]) -> None:
        super().__init__(
            "Datenbankschema fehlt (Tabellen: "
            f"{', '.join(fehlende_tabellen)}). Bitte zuerst `alembic upgrade head` ausführen."
        )
        self.fehlende_tabellen = fehlende_tabellen


@dataclass(frozen=True)
class Meldung:
    zeilennummer: int
    grund: str
    rohzeile: str
    zeile_uebernommen: bool


@dataclass
class ImportErgebnis:
    importlauf: Importlauf
    # True: Datei mit identischem Inhalt war schon importiert; es wurde nichts geändert.
    bereits_importiert: bool = False
    meldungen: list[Meldung] = field(default_factory=list)


class SchraubdatenImportService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = SchraubdatenRepository(session)

    def datei_importieren(self, dateiname: str, inhalt: bytes) -> ImportErgebnis:
        fehlend = self._repository.fehlende_tabellen()
        if fehlend:
            raise DatenbankNichtMigriert(fehlend)

        pruefsumme = hashlib.sha256(inhalt).hexdigest()
        bekannt = self._repository.importlauf_zur_pruefsumme(pruefsumme)
        if bekannt is not None and bekannt.status != ImportStatus.REGISTRIERT.value:
            return ImportErgebnis(importlauf=bekannt, bereits_importiert=True)

        datei = csv_einlesen(inhalt)
        if bekannt is not None:
            # Platzhalter aus einem früheren Stand (Status registriert): derselbe Lauf
            # wird jetzt mit den Zeilen gefüllt, statt einen neuen anzulegen.
            importlauf = bekannt
            importlauf.dateiname = dateiname
            importlauf.anzahl_zeilen = len(datei.zeilen)
        else:
            importlauf = Importlauf(
                dateiname=dateiname,
                pruefsumme=pruefsumme,
                anzahl_zeilen=len(datei.zeilen),
                status=ImportStatus.REGISTRIERT.value,
            )
            self._repository.hinzufuegen(importlauf)
        self._repository.zwischenspeichern()

        meldungen: list[Meldung] = []
        if datei.dateifehler is not None:
            meldungen.append(Meldung(1, datei.dateifehler, "", zeile_uebernommen=False))

        gueltig = [z for z in datei.zeilen if z.daten is not None]
        lauf = _Importvorgang(self._repository, importlauf)
        meldungen += lauf.zeilen_uebernehmen(gueltig)
        meldungen += [
            Meldung(z.zeilennummer, "; ".join(z.fehler), z.rohtext, zeile_uebernommen=False)
            for z in datei.zeilen
            if z.daten is None
        ]
        self._rohzeilen_speichern(importlauf, datei.zeilen, lauf)

        batches = sorted({z.daten.ingestion_batch for z in gueltig if z.daten is not None})
        importlauf.ingestion_batch = ", ".join(batches)[:255] or None
        importlauf.anzahl_neu = lauf.anzahl_neu
        importlauf.anzahl_duplikate = lauf.anzahl_duplikate
        importlauf.anzahl_fehler = len(datei.zeilen) - len(gueltig)
        importlauf.status = (
            ImportStatus.FEHLERHAFT.value
            if datei.dateifehler is not None
            else ImportStatus.IMPORTIERT.value
        )

        meldungen.sort(key=lambda m: m.zeilennummer)
        for meldung in meldungen:
            self._repository.hinzufuegen(
                ImportFehler(
                    importlauf=importlauf,
                    zeilennummer=meldung.zeilennummer,
                    grund=meldung.grund,
                    rohzeile=meldung.rohzeile,
                    zeile_uebernommen=meldung.zeile_uebernommen,
                )
            )
        self._session.commit()
        return ImportErgebnis(importlauf=importlauf, meldungen=meldungen)

    def _rohzeilen_speichern(
        self, importlauf: Importlauf, zeilen: list[GeleseneZeile], lauf: _Importvorgang
    ) -> None:
        datensaetze: list[dict[str, Any]] = []
        for zeile in zeilen:
            produkt = (zeile.rohwerte["produkt_kennung"] or "").strip()
            stelle = (zeile.rohwerte["schraubstellen_kennung"] or "").strip()
            schluessel = (
                schraubfall_schluessel_bilden(produkt, stelle) if produkt and stelle else None
            )
            verarbeitung, vorgang_id = lauf.ergebnis_der_zeile(zeile.zeilennummer)
            datensaetze.append(
                {
                    "importlauf_id": importlauf.id,
                    "zeilennummer": zeile.zeilennummer,
                    "rohtext": zeile.rohtext,
                    "verarbeitung": verarbeitung.value,
                    "schraubfall_schluessel": schluessel,
                    "schraubvorgang_id": vorgang_id,
                    **zeile.rohwerte,
                }
            )
        self._repository.rohzeilen_einfuegen(datensaetze)


class _Importvorgang:
    """Zustand eines einzelnen Imports: Caches der Stammdaten, Zähler, Zeilenergebnisse."""

    def __init__(self, repository: SchraubdatenRepository, importlauf: Importlauf) -> None:
        self._repo = repository
        self._importlauf = importlauf
        self.anzahl_neu = 0
        self.anzahl_duplikate = 0
        self._zeilen_schluessel: dict[int, tuple[Verarbeitung, VorgangsSchluessel]] = {}
        self._vorgang_ids: dict[VorgangsSchluessel, int] = {}

    def ergebnis_der_zeile(self, zeilennummer: int) -> tuple[Verarbeitung, int | None]:
        eintrag = self._zeilen_schluessel.get(zeilennummer)
        if eintrag is None:
            return Verarbeitung.FEHLER, None
        verarbeitung, schluessel = eintrag
        return verarbeitung, self._vorgang_ids.get(schluessel)

    def zeilen_uebernehmen(self, zeilen: list[GeleseneZeile]) -> list[Meldung]:
        # Chronologisch verarbeiten; die Lieferung selbst ist nicht sortiert.
        paare = [(z, z.daten) for z in zeilen if z.daten is not None]
        paare.sort(key=lambda p: (p[1].produktionszeitpunkt, p[0].zeilennummer))
        self._caches_laden([d for _, d in paare])

        meldungen: list[Meldung] = []
        neue_vorgaenge: list[tuple[Schraubfall, dict[str, Any]]] = []
        for gelesen, daten in paare:
            schluessel = schraubfall_schluessel_bilden(
                daten.produkt_kennung, daten.schraubstellen_kennung
            )
            vorgangsschluessel = (schluessel, daten.status)
            if vorgangsschluessel in self._vorgang_ids or vorgangsschluessel in self._neu:
                self.anzahl_duplikate += 1
                self._zeilen_schluessel[gelesen.zeilennummer] = (
                    Verarbeitung.DUPLIKAT,
                    vorgangsschluessel,
                )
                continue

            produkt, hinweis = self._produkt(daten)
            if hinweis:
                meldungen.append(
                    Meldung(gelesen.zeilennummer, hinweis, gelesen.rohtext, zeile_uebernommen=True)
                )
            schraubfall = self._schraubfall(schluessel, produkt, daten)
            konfiguration = self._konfiguration(daten)
            self._neu.add(vorgangsschluessel)
            self._zeilen_schluessel[gelesen.zeilennummer] = (Verarbeitung.NEU, vorgangsschluessel)
            neue_vorgaenge.append(
                (schraubfall, self._vorgang_werte(schluessel, daten, konfiguration))
            )

        # Erst nach dem Flush kennen neue Schraubfälle ihre ID.
        self._repo.zwischenspeichern()
        datensaetze = [werte | {"schraubfall_id": fall.id} for fall, werte in neue_vorgaenge]
        self._vorgang_ids.update(self._repo.schraubvorgaenge_einfuegen(datensaetze))
        self.anzahl_neu = len(datensaetze)
        return meldungen

    def _caches_laden(self, zeilen: list[SchraubdatenZeile]) -> None:
        produkt_kennungen = sorted({z.produkt_kennung for z in zeilen})
        fall_schluessel = sorted(
            {
                schraubfall_schluessel_bilden(z.produkt_kennung, z.schraubstellen_kennung)
                for z in zeilen
            }
        )
        self._stationen = self._repo.stationen()
        self._schraubstellen = self._repo.schraubstellen()
        self._varianten = self._repo.produktvarianten()
        self._traeger = self._repo.werkstuecktraeger()
        self._konfigurationen: dict[KonfigurationsSchluessel, SchraubstellenKonfiguration] = {
            _konfigurations_schluessel(k): k for k in self._repo.konfigurationen()
        }
        self._produkte = self._repo.produkte(produkt_kennungen)
        self._schraubfaelle = self._repo.schraubfaelle(fall_schluessel)
        self._vorgang_ids = self._repo.vorhandene_vorgaenge(fall_schluessel)
        self._neu: set[VorgangsSchluessel] = set()

    def _neu_anlegen(self, cache: dict[str, _T], kennung: str, objekt: _T) -> _T:
        self._repo.hinzufuegen(objekt)
        self._repo.zwischenspeichern()  # ID wird sofort gebraucht; betrifft nur Stammdaten
        cache[kennung] = objekt
        return objekt

    def _station(self, nummer: str) -> Station:
        return self._stationen.get(nummer) or self._neu_anlegen(
            self._stationen, nummer, Station(stationsnummer=nummer)
        )

    def _schraubstelle(self, kennung: str) -> Schraubstelle:
        return self._schraubstellen.get(kennung) or self._neu_anlegen(
            self._schraubstellen, kennung, Schraubstelle(schraubstellen_kennung=kennung)
        )

    def _variante(self, kennung: str) -> Produktvariante:
        return self._varianten.get(kennung) or self._neu_anlegen(
            self._varianten, kennung, Produktvariante(variantenkennung=kennung)
        )

    def _werkstuecktraeger(self, kennung: str) -> Werkstuecktraeger:
        return self._traeger.get(kennung) or self._neu_anlegen(
            self._traeger, kennung, Werkstuecktraeger(traegerkennung=kennung)
        )

    def _produkt(self, daten: SchraubdatenZeile) -> tuple[Produkt, str | None]:
        """Liefert das Produkt und ggf. einen Hinweis auf widersprüchliche Produktdaten.

        Bei Widerspruch bleibt das Produkt wie zuerst gespeichert; die abweichenden Werte
        dieser Zeile stehen unverändert in `schraubdaten_rohzeilen`.
        """
        variante = self._variante(daten.variantenkennung)
        traeger = self._werkstuecktraeger(daten.traegerkennung)
        produkt = self._produkte.get(daten.produkt_kennung)
        if produkt is None:
            produkt = Produkt(
                produkt_kennung=daten.produkt_kennung,
                produktvariante_id=variante.id,
                werkstuecktraeger_id=traeger.id,
                produktionszeitpunkt=daten.produktionszeitpunkt,
                importlauf_id=self._importlauf.id,
            )
            self._repo.hinzufuegen(produkt)
            self._produkte[daten.produkt_kennung] = produkt
            return produkt, None

        abweichungen = []
        if produkt.produktvariante_id != variante.id:
            abweichungen.append("product_variant")
        if produkt.werkstuecktraeger_id != traeger.id:
            abweichungen.append("fixture_carrier")
        if produkt.produktionszeitpunkt != daten.produktionszeitpunkt:
            abweichungen.append("production_timestamp")
        if not abweichungen:
            return produkt, None
        hinweis = (
            f"Hinweis: {', '.join(abweichungen)} weicht von bereits gespeichertem Produkt "
            f"{daten.produkt_kennung} ab; Zeile übernommen, Rohwerte in schraubdaten_rohzeilen"
        )
        return produkt, hinweis

    def _schraubfall(
        self, schluessel: str, produkt: Produkt, daten: SchraubdatenZeile
    ) -> Schraubfall:
        schraubfall = self._schraubfaelle.get(schluessel)
        if schraubfall is None:
            schraubfall = Schraubfall(
                schraubfall_schluessel=schluessel,
                produkt=produkt,
                schraubstelle_id=self._schraubstelle(daten.schraubstellen_kennung).id,
            )
            self._repo.hinzufuegen(schraubfall)
            self._schraubfaelle[schluessel] = schraubfall
        if daten.status == STATUS_ERSTVERSUCH:
            schraubfall.ist_fttq = daten.versuchsanzahl == 1
            schraubfall.ist_nacharbeit = daten.versuchsanzahl > 1
            schraubfall.ist_nok_erstversuch = daten.sps_status == SPS_NOK
        return schraubfall

    def _konfiguration(self, daten: SchraubdatenZeile) -> SchraubstellenKonfiguration:
        schraubstelle = self._schraubstelle(daten.schraubstellen_kennung)
        station = self._station(daten.stationsnummer)
        schluessel: KonfigurationsSchluessel = (
            schraubstelle.id,
            daten.positionsnummer,
            station.id,
            daten.station_sps,
            daten.beschreibung,
            daten.drehmoment_min_nm,
            daten.drehmoment_max_nm,
            daten.winkel_min_grad,
            daten.winkel_max_grad,
        )
        konfiguration = self._konfigurationen.get(schluessel)
        zeitpunkt = daten.produktionszeitpunkt
        if konfiguration is None:
            konfiguration = SchraubstellenKonfiguration(
                schraubstelle_id=schraubstelle.id,
                positionsnummer=daten.positionsnummer,
                station_id=station.id,
                station_sps=daten.station_sps,
                beschreibung=daten.beschreibung,
                drehmoment_min_nm=daten.drehmoment_min_nm,
                drehmoment_max_nm=daten.drehmoment_max_nm,
                winkel_min_grad=daten.winkel_min_grad,
                winkel_max_grad=daten.winkel_max_grad,
                erstmals_gesehen=zeitpunkt,
                zuletzt_gesehen=zeitpunkt,
            )
            self._repo.hinzufuegen(konfiguration)
            self._repo.zwischenspeichern()
            self._konfigurationen[schluessel] = konfiguration
        else:
            konfiguration.erstmals_gesehen = min(konfiguration.erstmals_gesehen, zeitpunkt)
            konfiguration.zuletzt_gesehen = max(konfiguration.zuletzt_gesehen, zeitpunkt)
        return konfiguration

    def _vorgang_werte(
        self, schluessel: str, daten: SchraubdatenZeile, konfiguration: SchraubstellenKonfiguration
    ) -> dict[str, Any]:
        return {
            "schraubfall_schluessel": schluessel,
            "status": daten.status,
            "sequenznummer": daten.sequenznummer,
            "sps_status": daten.sps_status,
            "versuchsanzahl": daten.versuchsanzahl,
            "drehmoment_ist_nm": daten.drehmoment_ist_nm,
            "drehmoment_status": daten.drehmoment_status,
            "winkel_ist_grad": daten.winkel_ist_grad,
            "winkel_status": daten.winkel_status,
            "konfiguration_id": konfiguration.id,
            "ingestion_batch": daten.ingestion_batch,
            "importlauf_id": self._importlauf.id,
        }


def _konfigurations_schluessel(k: SchraubstellenKonfiguration) -> KonfigurationsSchluessel:
    return (
        k.schraubstelle_id,
        k.positionsnummer,
        k.station_id,
        k.station_sps,
        k.beschreibung,
        k.drehmoment_min_nm,
        k.drehmoment_max_nm,
        k.winkel_min_grad,
        k.winkel_max_grad,
    )
