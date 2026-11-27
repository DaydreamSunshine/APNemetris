# First_Analysis – Schraubprozessdaten (APNemetris / Hackathon)

**Erstellt:** 2026-11-27
**Datengrundlage:** `Hackathon_Schraubstellen.csv` (58.520 Datenzeilen, 22 Felder)
**Normative Grundlage:** `03_Studenten_Initialbriefing.md`, `04_Finale_Hackathon_Aufgabe.md`, `07_Datenbeschreibung.md`, `DESIGN_GUIDELINE_Studenten_V1_1.md`
**Status:** erste, rein deskriptive Analyse – keine Modellierung, keine Persistenz. Zahlen sind beobachtete Fakten; Interpretationen sind explizit als solche gekennzeichnet.

---

## TL;DR (für nachfolgende Agenten)

**Datenlage**

- Ein Datensatz: `Hackathon_Schraubstellen.csv` – **58.520 Zeilen / 22 Felder / UTF-8-BOM / Semikolon / Dezimalkomma / CRLF**. Formal vollständig konform, **0 Duplikate, 0 Leerzellen**.
- **Nur ein Batch:** `historical_2026_08` (2026-08-03 … 2026-08-31). **Die 3 Septemberwellen fehlen komplett.**

**Struktur (Schlüssel fürs Datenmodell)**

- Schraubfall = `product_id + screw_point_id`. **2.926 Produkte × 10 Schraubstellen = 29.260 Fälle**, je Fall **genau 2 Zeilen** (Status `10` = Erstversuch, Status `00` = finales Ergebnis).
- **Kennzahlen (Status-10-Basis):** FTTQ **97,87 %** · Nacharbeit **2,13 %** · NOK **2,09 %** (`plc_status=N`).
- Grenzwerte sind **je Schraubstelle** fest (6,8–205 Nm, 5–200°), **nicht global** – Drehmoment/Winkel nie über globalen Mittelwert vergleichen.
- `plc_status=N` ⇔ `torque_status=01` ⇔ immer Status `10` & `attempt_count=2`.

**Überlauf-/Sonderwerte im Erstversuch – NICHT vorschnell als „ungültig" verwerfen**

- Winkel `999,99`: **418** Zeilen · Winkel >Max, aber <999: **47** Zeilen (z. B. 505,16) · Drehmoment `99,99`: **14** Zeilen (Station 50/80) · Drehmoment `0,0`: **30** Zeilen.
- **Entscheidend:** Diese Werte treten **ausschließlich im Erstversuch (Status `10`)** auf, sind dort **bereits NOK geflaggt** (`*_status=01`) und haben **immer** eine reguläre **Partnerzeile (Status `00`) mit Normwert**. In Status `00` kommt **kein einziger** solcher Wert vor.
- **Deutung:** damit **plausibel die Ursache des NOK** (z. B. Schraube erreicht das Drehmoment nicht → Winkel läuft über die Messgrenze), **nicht** zwangsläufig Datenkorruption. `999,99`/`99,99` können definierte **Überlauf-/Ausfallmarken des Messsystems** sein, die den Fehlversuch abbilden.
- **Handling:** unverändert importieren, **nicht verwerfen** (vgl. `AGENTS.md`: Widersprüche sind gewollt, nicht korrigieren/verwerfen). Für Mittelwert/Median/Streuung der „Normal"-Grundgesamtheit **getrennt** führen (als eigene Kategorie bzw. aus der Populationsstatistik herausnehmen), zugleich aber als **eigenes NOK-/Auffälligkeitssignal** auswerten.

> **Normlücke im MD:** Keine der MD-Dateien definiert `999,99`/`99,99`/`0,0` oder deren Behandlung. `07_Datenbeschreibung.md` schweigt dazu; `AGENTS.md` sagt nur, Widersprüche seien gewollt und dürfen **nicht** korrigiert/verworfen werden. Die frühere Etikettierung als „ungültig" war daher eine **eigene Annahme** und ist hiermit korrigiert.

**Anomalien / Fallstricke (Details in Abschnitt 7)**

- **-39** Winkel-NOK (`angle_status=01`) **ohne** `plc_status=N` → Bewertungslücke.
- **12** Nacharbeitfälle **ohne** Mess-NOK (weder Torque noch Winkel verletzt).
- **30** Fälle mit `sequence_number` **3/4** (doppelte Prozesssequenz) statt 1/2.
- **`station` ≠ `station_plc`:** Station 50 → PLC `050`+`130`; Station 60 → `060`+`070` (102 Zeilen). Für Vergleiche `station`, nicht PLC gruppieren.
- **August driftet:** NOK 4,5 % (KW32) → 1,0 % (KW35) → **rollierendes Referenzfenster** statt starrem August-Mittel nötig (sonst Fehlalarme).
- Datei **nicht chronologisch sortiert** → beim Import immer nach `production_timestamp` sortieren.
- `description` ist **nicht eindeutig** je Schraubstelle (A-FS-7/8 je 2 Texte).

**Top-Risiken je Schraubstelle:** A-FS-7 = 4,10 % NOK (höchste); A-FS-9/10/11 = 0 % NOK.

**Offen vor Persistenz/Alarm-Engine:** 10 Rückfragen in Abschnitt 11. `database.db` ist **leer** (0 Tabellen). Wichtigste: Sind `999,99`/`99,99`/`0,0` definierte Überlauf-/Fehlercodes? · Referenz starr oder rollierend? · Wellen-Kanal/-Format? · Treiber von `plc_status=N`?

### Feld-Erklärung (einfach erklärt, für Nicht-Daten-Analysten)

**Grundbegriffe:** *Drehmoment (torque)* = Anziehkraft der Schraube in Newtonmeter (Nm). *Drehwinkel (angle)* = wie weit die Schraube gedreht wurde, in Grad (°), bis die Kraft erreicht ist. *PLC* = speicherprogrammierbare Steuerung, also der Rechner, der die Schraubstation steuert. Jede Zeile = **eine Verschraubung an einer Schraubstelle**.

| #  | Feld                     | Einfach erklärt                                                                                                    |
| -- | ------------------------ | ------------------------------------------------------------------------------------------------------------------- |
| 1  | `production_timestamp` | **Wann** verschraubt wurde (Datum + Uhrzeit).                                                                 |
| 2  | `ingestion_batch`      | **Welche Datenlieferung** (Charge), z. B. `historical_2026_08` = die August-Daten.                          |
| 3  | `product_id`           | **Welches Bauteil/Fahrzeugteil** (eindeutige Werkstück-Kennung).                                             |
| 4  | `product_variant`      | **Welche Bauart/Variante** des Bauteils (z. B. Lenkgetriebe-Typ).                                             |
| 5  | `fixture_carrier`      | **Werkstückträger** = die Aufnahme/Vorrichtung, die das Teil durchs Band führt (wird oft wiederverwendet). |
| 6  | `screw_point_id`       | **Welche Schraubstelle** (welcher Verschraubungspunkt, z. B. `A-FS-7`).                                     |
| 7  | `position_number`      | **Positionsnummer** der Schraubstelle in der Liste.                                                           |
| 8  | `sequence_number`      | **Laufnummer** des Verschraubungsdurchgangs (normal 1 und 2).                                                 |
| 9  | `station`              | **Arbeitsstation** (logische Gruppe im Band).                                                                 |
| 10 | `station_plc`          | **Steuerungsrechner der Station** (welche PLC die Stelle bedient).                                            |
| 11 | `description`          | **Klartextname** der Verbindung, z. B. „Steering Gear to Front Frame".                                       |
| 12 | `status`               | **Art der Zeile:** `10` = Erstversuch, `00` = finales Ergebnis.                                           |
| 13 | `plc_status`           | **Gesamturteil der Anlage:** `I` = in Ordnung (OK), `N` = nicht in Ordnung (NOK).                         |
| 14 | `attempt_count`        | **Versuchszähler:** `1` = gleich beim ersten Mal gut, `2` = es wurde nachgearbeitet.                     |
| 15 | `torque_min_nm`        | **Erlaubtes Minimum** Drehmoment (Nm).                                                                        |
| 16 | `torque_max_nm`        | **Erlaubtes Maximum** Drehmoment (Nm).                                                                        |
| 17 | `torque_actual_nm`     | **Tatsächlich gemessenes** Drehmoment (die reale Anziehkraft).                                               |
| 18 | `torque_status`        | **Bewertung Drehmoment:** `00` = im Toleranzbereich, `01` = außerhalb (NOK).                             |
| 19 | `angle_min_deg`        | **Erlaubter Mindest-Drehwinkel** (°).                                                                        |
| 20 | `angle_max_deg`        | **Erlaubter Maximal-Drehwinkel** (°).                                                                        |
| 21 | `angle_actual_deg`     | **Tatsächlich gemessener** Drehwinkel (°).                                                                  |
| 22 | `angle_status`         | **Bewertung Winkel:** `00` = ok, `01` = außerhalb/Sonderfall.                                            |

**Code-Merkhilfe:** `status` = welche Zeilenart (10 erst / 00 final) · `plc_status` = Anlagen-Urteil (I/N) · `torque_status` & `angle_status` = ob Drehmoment bzw. Winkel die Toleranz verletzt haben (00 = ok, 01 = nicht ok). In den Daten gilt: `plc_status=N` **genau dann**, wenn `torque_status=01` – also NOK wird immer durch das Drehmoment ausgelöst.

---

## 1. Ziel und Vorgehen

Diese First_Analysis prüft die gelieferten Daten gegen die in den MD-Dateien definierten **Soll-Normen** (Schema, Semantik, Kennzahlen, Grenzwerte, UI-Vorgaben) und dokumentiert **Auffälligkeiten** (Anomalien, Datenqualität, Konsistenz). Sie ist Grundlage für das Datenmodell, die Importlogik (inkrementell, duplikatfrei) und die Alarm-Engine.

Vorgehen: Zeilenweises Parsen (UTF-8-BOM, Semikolon, Dezimalkomma), Prüfung der Feld-/Wertkonsistenz, Kreuztabellen, Grenzwert- und Kennzahlenberechnung, Trendanalyse je Kalenderwoche.

---

## 2. Soll-Normen aus den MD-Dateien

### 2.1 Fachliche/data Definitionsnormen (`07_Datenbeschreibung.md`)

| Norm                     | Vorgabe                                                                                                                |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| Schema                   | 22 Felder zu Zeitpunkt, Batch, Produkt, Variante, Werkstückträger, Schraubstelle, Versuch/Status, Drehmoment, Winkel |
| Schraubfall (Schlüssel) | `product_id + screw_point_id`                                                                                        |
| Status 10                | erster Versuch                                                                                                         |
| Status 00                | finales Ergebnis                                                                                                       |
| FTTQ                     | Status 10 mit `attempt_count == 1`                                                                                   |
| Nacharbeit               | Status 10 mit `attempt_count > 1`                                                                                    |
| Lieferung                | August = historische Referenz; September in 3 chronologischen, nicht überlappenden Wellen                             |
| Format                   | Semikolon, Dezimalkomma, UTF-8 mit BOM, ISO-8601-Zeitstempel                                                           |

### 2.2 Funktionsnormen (`04_Finale_Hackathon_Aufgabe.md`)

- Historische Daten persistent importieren; **drei Wellen inkrementell und ohne unkontrollierte Duplikate** übernehmen.
- FTTQ, Nacharbeit, NOK und Fallzahlen berechnen.
- Drehmoment und Winkel **zeitlich** analysieren; Schraubstellen, Prozessgruppen, Varianten, Werkstückträger vergleichen.
- Veränderungen gegenüber einer **Referenz** erkennen; persistente Alarme mit Kontext, Schweregrad, Referenz und Begründung.

### 2.3 Technische Normen (`03_Studenten_Initialbriefing.md`)

- Python-Backend verpflichtend; **relationale, persistente Datenbank** verpflichtend (PostgreSQL/SQLite); keine Zeitreihen-DB nötig.

### 2.4 UI-/Darstellungsnormen (`DESIGN_GUIDELINE_Studenten_V1_1.md`)

- Statusstufen: Normal / Information / Warnung / Kritisch / Unbekannt; Status **nie nur über Farbe**.
- Kennzahlen mit Bezeichnung, Wert, Einheit, Zeitraum, Bezugsrahmen, Fallzahl, Vergleich/Referenz.
- Diagramme mit Titel, Achsen, Einheit, Zeitraum, Legende, Sample Count.
- Alarme: Beobachtung vs. Interpretation trennen; ähnliche Ereignisse bündeln; keine Alarm-Flut.

### 2.5 Normlücke: Umgang mit Überlauf-/Sonderwerten (nicht im MD geregelt)

- Die MD-Dateien definieren **keine** Überlauf- oder Sonderwerte. `999,99` (Winkel), `99,99` (Drehmoment) und `0,0` (Drehmoment) sind **nicht** dokumentiert.
- `07_Datenbeschreibung.md` enthält dazu keine Aussage; `03_Studenten_Initialbriefing.md` verweist nur allgemein auf „Sollwert, Toleranz und Grenzwert".
- `AGENTS.md` (Projektkonvention, kein Lieferanten-MD) verlangt: Widersprüche zwischen Status-Feldern, Grenzwerten und `attempt_count` sind **gewollt**; Zeilen **unverändert importieren, nicht korrigieren oder verwerfen**, Auswertung in der Analyselogik.
- **Konsequenz:** Ob `999,99` ein Fehlercode („keine Messung") oder ein echter Überlaufwert („Winkel außerhalb Messbereich") ist, ist **offen** (siehe Rückfrage 3). Bis zur Klärung: **nicht als „ungültig" verwerfen**, sondern als eigenes Signal führen.

---

## 3. Schema- und Formatkonformität (Ist)

| Prüfung                     | Ergebnis                                                                            | Bewertung |
| ---------------------------- | ----------------------------------------------------------------------------------- | --------- |
| Feldanzahl je Zeile          | exakt **22** bei allen 58.520 Zeilen                                          | konform   |
| Trennzeichen / Dezimal       | Semikolon, Dezimalkomma korrekt geparst                                             | konform   |
| Zeichenkodierung             | UTF-8 **mit BOM** vorhanden; Umlaute lesbar (z. B. „KBB EPS Primär")        | konform   |
| Zeilenenden                  | CRLF                                                                                | konform   |
| Zeitstempel                  | ISO-8601 (`2026-08-03T09:25:01` … `2026-08-31T23:14:39`), 2.926 distinct Werte | konform   |
| Vollständige Duplikatzeilen | **0**                                                                         | konform   |
| Fehlende Werte (`""`)      | **0** in allen 22 Feldern                                                     | konform   |

**Ergebnis:** Das gelieferte CSV entspricht formal exakt der Datenbeschreibung. Die Schemavorgabe „22 Felder" ist eins-zu-eins erfüllt.

---

## 4. Struktur und Verteilungen

### 4.1 Lieferwellen (Batch)

- Es existiert **genau ein** `ingestion_batch`: `historical_2026_08` mit **allen 58.520 Zeilen**.
- **Die drei September-Wellen fehlen vollständig.** Damit ist aktuell **kein** Referenz-vs.-Ist-Vergleich, **keine** inkrementelle Wellenlogik und **kein** Duplikat-Test real prüfbar. (Laut Datenbeschreibung für den Hackathon so vorgesehen – die Wellen folgen zeitversetzt.)

### 4.2 Schraubfall-Struktur (Kardinalität)

- **2.926** distinct `product_id`, je **10** Schraubstellen → **29.260 Schraubfälle**.
- Je Schraubfall **genau 2 Zeilen** (Status 10 + Status 00) → 58.520 Zeilen.
- Fallstruktur (Status, `attempt_count`, `sequence_number`) ist **hochkonstant**:
  - 28.606 Fälle: `10 (att=1, seq=1)` + `00 (att=1, seq=2)`
  - 624 Fälle: `10 (att=2, seq=1)` + `00 (att=2, seq=2)`
  - 30 Fälle: `10 (att=1, seq=3)` + `00 (att=1, seq=4)` ← Sonderfall (siehe A-07)

### 4.3 Kategorische Verteilungen

| Dimension           | Distinct | Anmerkung                                                    |
| ------------------- | -------- | ------------------------------------------------------------ |
| `status`          | 2        | exakt 29.260 × „10" und 29.260 × „00" (perfekte Balance) |
| `attempt_count`   | 2        | 57.272 × „1", 1.248 × „2"                                |
| `plc_status`      | 2        | 57.908 × „I", 612 × „N"                                  |
| `torque_status`   | 2        | 57.908 × „00", 612 × „01"                                |
| `angle_status`    | 2        | 57.869 × „00", 651 × „01"                                |
| `sequence_number` | 4        | 29.230 × „1"/„2", je 30 × „3"/„4"                      |
| `screw_point_id`  | 10       | A-FS-7/8/9/10/11/13/21/22/23/24                              |
| `station`         | 4        | 120, 60, 50, 80                                              |
| `station_plc`     | 6        | 120, 060, 050, 080, 130, 070                                 |
| `product_variant` | 37       | z. B. FS-260625-006 (11.720 Zeilen)                          |
| `fixture_carrier` | 36       | 203–237                                                     |

### 4.4 Beziehungen (wichtig für Vergleiche)

- **Produkt → genau 1 Variante**, **Produkt → genau 1 Werkstückträger** (1:1 je Produkt).
- **Variante → mehrere Werkstückträger**: 29 von 37 Varianten laufen über mehr als einen Träger.
- **Träger wird intensiv wiederverwendet**: je Träger ~35–86 Produkte (überwiegend ~80–86). Der Träger ist **nicht** produktspezifisch → Trägervergleiche sind als eigene Analyseachse sinnvoll, aber nicht als Produktproxy.

---

## 5. Kennzahlen (Ist, gesamter August)

| Kennzahl                  |              Wert | Berechnung                         |
| ------------------------- | ----------------: | ---------------------------------- |
| Schraubfälle (Status 10) |            29.260 | Basis                              |
| **FTTQ**            | **97,87 %** | 28.636 / 29.260 (att=1)            |
| **Nacharbeit**      |  **2,13 %** | 624 / 29.260 (att>1)               |
| **NOK-Rate (PLC)**  |  **2,09 %** | 612 / 29.260 (`plc_status=N`)    |
| Angle-NOK-Rate            |            2,22 % | 651 / 29.260 (`angle_status=01`) |

Interpretation: `plc_status=N` ⇔ `torque_status=01` ⇔ **immer** Status 10 ⇔ **immer** `attempt_count=2`. Die NOK-Zeile existiert nur als Erstversuch; das finale Ergebnis (Status 00) ist durchgängig `plc_status=I`. Das ist konsistent mit der Definition „NOK → Nacharbeit → finales OK".

---

## 6. Prozessnormen / Grenzwerte je Schraubstelle

Drehmoment- und Winkelgrenzen sind **fest je Schraubstelle** (nicht global):

| Schraubstelle | Station | T_min | T_max | A_min | A_max | Beschreibung                    |
| ------------- | ------- | ----: | ----: | ----: | ----: | ------------------------------- |
| A-FS-7        | 50      |  10,2 |  13,8 |    10 |   200 | Ground Strap EPS …             |
| A-FS-8        | 50      |  10,2 |  13,8 |    10 |   200 | Ground Strap EPS to Front Frame |
| A-FS-9        | 60      | 111,3 | 205,0 |    75 |   105 | Steering Gear to Front Frame    |
| A-FS-10       | 60      | 111,3 | 205,0 |    75 |   105 | Steering Gear to Front Frame    |
| A-FS-11       | 60      | 111,3 | 205,0 |    75 |   105 | Steering Gear to Front Frame    |
| A-FS-13       | 80      |   6,8 |   9,2 |     5 |   200 | KBB EPS Primär                 |
| A-FS-21…24   | 120     |  85,0 | 115,0 |     5 |   120 | ARB to Front Frame              |

**Konsequenz:** Schraubstellen dürfen bei Statistik/Vergleich **nicht** über einen globalen Mittelwert verglichen werden – es sind fachlich unterschiedliche Verbindungen (Kraftbereich 6,8 Nm bis 205 Nm, Winkel 5°–200°). Für FTTQ/NOK ist ein gemeinsamer Nenner zulässig, für Drehmoment-/Winkelvergleiche ist **je Schraubstelle** zu normieren.

---

## 7. Auffälligkeiten und Anomalien

Priorität: **H** = hoch (Analyse/Backend muss es behandeln), **M** = mittel, **L** = niedrig.

| ID   | Prio | Auffälligkeit                                         | Evidenz                                                                                                                                                       | Konsequenz                                                                                                                                                                                                                                                                                                                                           |
| ---- | ---- | ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A-01 | H    | **September-Wellen fehlen**                      | nur Batch `historical_2026_08`                                                                                                                              | Referenzvergleich/Alarme noch nicht real testbar; Import-Pipeline für 3 Wellen offen                                                                                                                                                                                                                                                                |
| A-02 | H    | **Winkel `999,99` (Überlauf-/Ausfallmarke?)** | **418 Zeilen** – **nur Status 10**, alle `angle_status=01`, **alle mit normaler Partnerzeile Status 00**                                 | **Nicht als „ungültig" verwerfen.** Deutung: Messsystem signalisiert „Winkel außerhalb Messbereich" (Schraube erreicht Drehmoment nicht). Als eigenes NOK-/Überlaufsignal führen; für Populationsstatistik getrennt halten. Würde ein solcher Wert in Status `00` auftreten → dann wäre es eher ein Datenfehler (kommt nicht vor). |
| A-03 | H    | **Winkel 200–999 (Überlaufwerte)**             | **47 Zeilen**, z. B. 505,16 / 849,68 / 200,39 / 506,23 – **nur Status 10**, alle `angle_status=01`, normale Partnerzeile                       | Abgestufte Überlaufwerte, inhaltlich verwandt mit A-02 (Erstversuch, NOK). **Nicht verwerfen**; mit A-02 als Kategorie „Winkel-Überlauf im Erstversuch" (insgesamt 465 Zeilen) führen.                                                                                                                                                     |
| A-04 | H    | **Drehmoment `99,99`**                         | **14 Zeilen** (Station 50: 9, Station 80: 5) – **nur Status 10**, `torque_status=01`, normale Partnerzeile; Norm dort 10,2–13,8 bzw. 6,8–9,2 | Wert liegt knapp über der Anzeige-Grenze dieser Niedrigmoment-Stellen → vermutlich **Überlaufmarke**, nicht Zufall. **Nicht verwerfen**, sondern als NOK-Signal behalten (Rückfrage 3).                                                                                                                                              |
| A-05 | H    | **Drehmoment `0,0` Nm**                        | **30 Zeilen** – **nur Status 10**, alle `torque_status=01`, normale Partnerzeile                                                               | Kein Drehmoment aufgebaut (Schraube nicht gefasst / Prozessabbruch) → plausibler NOK-Grund, **kein** reiner Messfehler. Als Sonderfall im Erstversuch führen.                                                                                                                                                                                |
| A-06 | M    | **6 % Nacharbeit ohne sichtbaren NOK-Grund**     | **12 Fälle** mit `attempt_count=2`, aber Torque **und** Winkel bei Status 10 innerhalb der Norm                                                | Nacharbeit wurde ausgelöst, obwohl keine Kennzahl verletzt ist → möglicher manueller/fremder Auslöser. Im Modell als eigene Kategorie „Nacharbeit ohne Mess-NOK" führen.                                                                                                                                                                       |
| A-07 | M    | **Doppelte Prozesssequenz**                      | **30 Fälle** mit `sequence_number` 3/4 statt 1/2, `attempt_count=1`                                                                                | Zweite vollständige Schraubsequenz für dasselbe Produkt → Herkunft klären (Doppelbearbeitung vs. Wellenartefakt).                                                                                                                                                                                                                                |
| A-08 | M    | **`station` ≠ `station_plc`**               | `station=50` → PLC `050` (6.052) **und** `130` (5.652); `station=60` → `060` (17.454) **und** `070` (102)                           | `station` ist logische Gruppe, `station_plc` der reale Controller. Gruppierung auf falscher Ebene verfälscht Vergleiche. 102 Zeilen auf PLC 070 (unter station 60) sind auffällig.                                                                                                                                                             |
| A-09 | M    | **Winkelnormen uneinheitlich breit**             | A-FS-7/8/13: 5/10–200°; A-FS-21…24: 5–120°; A-FS-9/10/11: 75–105° (eng)                                                                                | Sehr breite Fenster (200°) fangen fast alles → Grenzwertlogik je Stelle, nicht global.                                                                                                                                                                                                                                                             |
| A-10 | L    | **`description` mehrdeutig**                   | A-FS-7: 2 Varianten (5.520 / 332); A-FS-8: 2 Varianten (5.520 / 332) – Kombi-Text „…and Front Frame" tritt variantenabhängig auf                          | Beschreibung ist **nicht** eindeutig je Schraubstelle → nicht als Schlüssel/Anzeigename ohne Zusatz verwenden.                                                                                                                                                                                                                               |
| A-11 | L    | **Keine chronologische Sortierung**              | erste Zeile 2026-08-31, letzte 2026-08-03; nicht streng sortiert (gruppiert absteigend nach `product_id`)                                                   | Beim Inkrement-Import **immer** nach `production_timestamp` sortieren, nicht Dateireihenfolge vertrauen.                                                                                                                                                                                                                                     |

---

## 8. Trend / Drift (August, je Kalenderwoche, Basis Status 10)

| KW | Fälle | Nacharbeit | NOK |    FTTQ | NOK-Rate |
| -- | -----: | ---------: | --: | ------: | -------: |
| 32 |  2.360 |        112 | 106 | 95,25 % |   4,49 % |
| 33 |  4.490 |        190 | 187 | 95,77 % |   4,16 % |
| 34 |  7.890 |        146 | 145 | 98,15 % |   1,84 % |
| 35 | 11.900 |        123 | 121 | 98,97 % |   1,02 % |
| 36 |  2.620 |         53 |  53 | 97,98 % |   2,02 % |

Beobachtung: FTTQ steigt, NOK-Rate fällt von ~4,5 % (KW32/33) auf ~1 % (KW35). **Interpretation (Vorsicht):** systemischer Trend bzw. Anlaufkurve; kausal wäre das ohne Septemberdaten nicht belegbar. Für die Referenz-/Alarmlogik relevant: Da August selbst driften kann, braucht die Referenz ein **rollierendes/gleitendes Fenster** statt eines starren August-Mittelwerts – sonst entstehen Fehlalarme.

### NOK-Rate je Schraubstelle (Status 10)

| Stelle  | NOK |             Rate |
| ------- | --: | ---------------: |
| A-FS-7  | 120 | **4,10 %** |
| A-FS-8  |  58 |           1,98 % |
| A-FS-9  |   0 |           0,00 % |
| A-FS-10 |   0 |           0,00 % |
| A-FS-11 |   0 |           0,00 % |
| A-FS-13 |  62 |           2,12 % |
| A-FS-21 |  85 |           2,90 % |
| A-FS-22 |  85 |           2,90 % |
| A-FS-23 | 101 |           3,45 % |
| A-FS-24 | 101 |           3,45 % |

Auffällig: A-FS-9/10/11 haben **0 NOK** (hochmomentige, eng tolerierte Stellen stabil); A-FS-7 ist mit 4,10 % die kritischste Stelle. Die ARB-Stellen (A-FS-21…24) liegen gemeinsam bei ~3 % – paarweise gleiche Raten (21/22 und 23/24) deuten auf prozessgekoppelte Stellen.

---

## 9. Konsistenzprüfung Norm vs. Bewertung (Datenqualität der Labels)

- **Drehmoment außerhalb [min,max]: 550 Zeilen** → **alle** `torque_status=01` (keine falsch freigegebene Verschraubung). ✔
- **Winkel außerhalb [min,max] (ohne Überlaufwerte A-02/A-03): 135 Zeilen** → **alle** `angle_status=01`. ✔
- **Überlauf-/Sonderwerte (A-02…A-05, zusammen 486 Zeilen; 23 Zeilen mit beidem)** treten **ausschließlich in Status 10** auf und sind dort **ausnahmslos NOK geflaggt** – die Kennzeichnung ist damit **in sich konsistent** (kein freigegebener Überlaufwert). Ihre Partnerzeile (Status 00) liegt **immer** in der Norm.
- **`torque_status=01` trotz Wert innerhalb Norm: 62 Zeilen** – davon 62 mit `angle_status=01` (36 davon Winkel-Überlauf). D. h. NOK wird teilweise durch den **Winkel** getragen, während das Drehmoment im Fenster liegt. Fachlich prüfen: Ist `plc_status=N` rein drehmomentgetrieben oder auch winkelgetrieben? Beobachtet: `plc_status=N` = **genau** `torque_status=01` (612), Winkel-NOK ohne Drehmoment-NOK (39 Zeilen) setzt **nicht** `plc_status=N`.
- **Angle-NOK ohne PLC-NOK: 39 Zeilen** (`angle_status=01`, `plc_status=I`) → Bewertungslücke: Winkelverletzung ohne Statusfolge.

**Fazit Labels:** Die NOK-Kennzeichnung ist überwiegend konsistent und nachvollziehbar; die Winkel-/PLC-Verknüpfung ist die einzige erklärungsbedürftige Inkonsistenz (Auffälligkeit A-08-verwandt, hier als Label-Thema).

---

## 10. Implikationen für den Prototyp

1. **Importrobustheit:** Überlauf-/Sonderwerte (`999,99`, 200–999°, `99,99`, `0,0`) beim Import **erkannt, aber unverändert gespeichert** (nicht verwerfen/korrigieren). Sie im Erstversuch als **eigenständiges NOK-/Überlaufssignal** führen; nur für Populationsstatistiken (Mittel/Streuung) getrennt halten, nie stillschweigend löschen.
2. **Datenmodell:** Fälle = `product_id + screw_point_id`; je Fall 2 Statuszeilen. Referenzmatrix (Grenzwerte) **je Schraubstelle** ableiten.
3. **Referenz-/Alarmlogik:** wegen August-Drift (KW32→35) **rollierendes Referenzfenster** + Mindestfallzahl; sonst Fehlalarme (Design-Guideline §8, §12).
4. **Vergleichsebenen:** getrennt nach Schraubstelle, Station (nicht PLC), Variante und Träger; Träger ist wiederverwendet → nicht als Produktproxy.
5. **Wellen:** Pipeline für 3 nicht überlappende Septemberwellen mit Duplikaterkennung vorbereiten (aktuell ungetestet, weil Wellen fehlen).
6. **UI-Normen:** Status nie nur Farbe; Kennzahl mit Fallzahl + Referenz; Alarm mit Beobachtung vs. Interpretation (Design-Guideline).
7. **Technik:** `database.db` ist aktuell **leer** (0 Tabellen, 4 KiB) → Persistenzschicht noch nicht angelegt.

---

## 11. Offene Rückfragen

1. **Wellen:** Wann/über welchen Kanal kommen die drei Septemberwellen, und wie wird die chronologische, überlappungsfreie Grenze signalisiert (Zeitstempel, Batch-Name, Datei)? Aktuell fehlt jede Wellenspezifikation im Datenbestand.
2. **Dimensionierung der Wellen:** Sind die Septemberwellen so dimensioniert, dass Referenz- und Ist-Zeitraum statistisch vergleichbar sind (Mindestfallzahl je Schraubstelle)?
3. **Überlauf-/Sonderwerte:** Sind `999,99` (Winkel) und `99,99`/`0,0` (Drehmoment) **definierte** Überlauf- oder Fehlercodes des Schraubers/Messsystems? Gilt ein Winkel-Überlauf im Erstversuch als **legitime NOK-Ursache** („Drehmoment nicht erreicht")? Gibt es weitere definierte Marken (z. B. negative Werte, `-1`)? Bitte **nicht** als „ungültig" abtun – dafür fehlt jede MD-Grundlage.
4. **NOK-Treiber:** Ist `plc_status=N` ausschließlich drehmomentgetrieben? Warum setzt eine reine Winkelverletzung (`angle_status=01`, 39 Zeilen) **kein** `plc_status=N`?
5. **Nacharbeit ohne Mess-NOK (12 Fälle):** Ursache (manuell, Sichtprüfung, Ausschuss)? Soll dies als eigene Nacharbeitskategorie geführt werden?
6. **sequence 3/4 (30 Fälle):** Ist die doppelte Prozesssequenz fachlich gewollt (z. B. zweiter Durchlauf) oder ein Datenartefakt/Duplikatrisiko?
7. **`station` vs. `station_plc`:** Welche Ebene ist für Alarmierung/Vergleich maßgeblich? Warum laufen 102 Zeilen der Station 60 über PLC 070?
8. **Winkelnormen:** Sind die sehr breiten Fenster (5/10–200°) fachlich korrekt oder Platzhalter, die noch verfeinert werden?
9. **Referenzdefinition:** Soll die Referenz starr (August) oder rollierend sein? Die beobachtete August-Drift spricht für rollierend.
10. **Duplikatdefinition:** Was gilt als Duplikat beim Wellenimport – vollständige Zeile oder Schlüssel `product_id + screw_point_id + status`? (Im August: 0 Duplikate.)

---

## 12. Zusammenfassung

Das gelieferte CSV ist **formal vollständig konform** zur Datenbeschreibung (22 Felder, Format, keine Duplikate, keine Leerzellen). Die fachlichen Kernkennzahlen sind plausibel und konsistent berechenbar: **FTTQ 97,87 %, Nacharbeit 2,13 %, NOK 2,09 %**.

Die wesentlichen Risiken liegen in der **fehlenden September-Referenz**, in **Überlauf-/Sonderwerten** (`999,99`, 200–999°, `99,99`, `0,0`; zusammen 486 Zeilen – **ausschließlich im Erstversuch, dort bereits NOK**; daher als NOK-Ursache behalten, nicht als „ungültig" verwerfen), in **semantischen Inkonsistenzen** (`station`/`station_plc`, Winkel-NOK ohne PLC-Folge, Nacharbeit ohne Mess-NOK, doppelte Sequenzen) und im **Drift innerhalb August**. Diese Punkte sind vor der Alarm-Engine und dem Referenzvergleich verbindlich zu klären (siehe Rückfragen).
