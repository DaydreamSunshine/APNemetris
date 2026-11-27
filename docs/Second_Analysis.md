# Second_Analysis – Schraubprozessdaten, Welle 1 (September)

**Erstellt:** 2026-11-27
**Neue Datengrundlage:** `docs/Hackathon_Wave_1_Schraubstellen.csv` – Batch `wave_01_2026_09_01_14`, 29.960 Zeilen, Zeitraum **2026-09-01 … 2026-09-14**
**Referenz (Vergleichsbasis):** `docs/Hackathon_Schraubstellen.csv` – Batch `historical_2026_08`, 58.520 Zeilen (siehe `docs/First_Analysis.md`)
**Status:** deskriptive Analyse der zweiten Lieferung inkl. Referenzvergleich. Beobachtung und Interpretation sind getrennt gekennzeichnet.

---

## TL;DR (für nachfolgende Agenten)

**Was neu ist**
- **Zweite Lieferung vorhanden:** `wave_01_2026_09_01_14` (Welle 1, 01.–14.09.). Kein Produkt-Overlap mit August (August `PRODUCT-000001…002926`, Welle 1 `PRODUCT-002927…004434`) → **keine Cross-Batch-Duplikate**.
- **Schema/Normen identisch zur Referenz:** 22 Felder, gleiche Formate, **Grenzwerte je Schraubstelle byte-gleich** (z. B. A-FS-7: 10,2–13,8 Nm / 10–200°). Die Referenzmatrix ist stabil.
- **Datenmenge:** 1.498 Produkte × 10 Stellen × 2 Statuszeilen = 29.960 Zeilen, 0 Duplikate, 0 Leerzellen.

**Kennzahlen Welle 1 vs. August (Basis Status 10)**

| Kennzahl | August (n=29.260) | Welle 1 (n=14.980) | Δ |
|---|---:|---:|---:|
| FTTQ | 97,87 % | **98,70 %** | +0,84 pp |
| Nacharbeit | 2,13 % | **1,30 %** | −0,83 pp |
| NOK (`plc_status=N`) | 2,09 % | **1,30 %** | −0,79 pp (z = −5,93, signifikant) |

**Größte Veränderung gegenüber Referenz: der NOK-Hotspot verschiebt sich.**

| Stelle | August NOK | Welle 1 NOK | z | Bewertung |
|---|---:|---:|---:|---|
| A-FS-7 | 4,10 % | 2,07 % | −3,52 | **verbessert (signifikant)** |
| A-FS-8 | 1,98 % | **3,34 %** | +2,76 | **verschlechtert (signifikant) – neuer Hotspot** |
| A-FS-21/22 | 2,90 % | 1,74 % | −2,35 | verbessert (signifikant) |
| A-FS-23/24 | 3,45 % | 1,00 % | −4,83 | **stark verbessert (signifikant)** |
| A-FS-13 | 2,12 % | 2,07 % | −0,11 | unverändert |
| A-FS-9/10/11 | 0,00 % | 0,00 % | 0 | stabil null |

**August-Anomalien, die in Welle 1 NICHT mehr auftreten (waren offenbar August-spezifisch):**
- `sequence_number` 3/4: 30 → **0**
- Nacharbeit **ohne** Mess-NOK: 12 → **0**
- Winkel-NOK **ohne** Drehmoment-NOK: 39 → **0**
- `station_plc` 070 unter Station 60: 102 Zeilen → **0** (Welle 1: Station 60 nur noch PLC 060)

→ **Alarm-/Vergleichslogik darf diese August-Eigenheiten nicht hart verdrahten.**

**August-Muster, die PERSISTIEREN (systemisch, bestätigt):**
- **Überlauf-/Sonderwerte** im Erstversuch (Status 10), immer mit regulärer Partnerzeile (Status 00): Winkel `999,99` (73), Winkel 200–999° (51), Drehmoment `99,99` (15), Drehmoment `0,0` (13). → Bestätigt die Deutung aus `First_Analysis.md`: **NOK-Signal, kein Datenmüll**. In Status 00 kommt kein solcher Wert vor.
- Grenzwerte: Drehmoment außerhalb 188 Zeilen, Winkel außerhalb (abs. Sentinel) 71 – alle korrekt NOK geflaggt.
- Datei **nicht chronologisch sortiert**.

**Neue prozessseitige Veränderung: Winkelwerte liegen systematisch höher** (Median, gültige Erstversuche):

| Stelle | Winkel-Median Aug | Welle 1 | Δ |
|---|---:|---:|---:|
| A-FS-7 | 15,8° | 35,0° | +19,2 |
| A-FS-13 | 80,3° | 99,5° | +19,2 |
| A-FS-23 | 58,4° | 76,7° | +18,3 |
| A-FS-24 | 59,1° | 76,4° | +17,3 |
| A-FS-21 | 78,1° | 82,0° | +3,9 |
| A-FS-22 | 83,2° | 88,3° | +5,1 |
| A-FS-9/10/11 | ~89,7° | ~89,7° | ~0 |

Alle noch innerhalb der Norm, aber **deutliche Prozessverschiebung**. Bei A-FS-7 ist sie über alle Varianten konsistent (je Variante Median ~33–38°) → **kein reiner Varianten-Mix-Effekt**.

**Kontext/Confounder:** Varianten-Mix hat sich verschoben (nur 14 von 22 Varianten aus August bekannt, 8 neu; August-Spitzenvariante FS-260625-006 stark reduziert, Welle-1-Spitze FS-260625-011). Für saubere Vergleiche **variantenbereinigt** auswerten.

**Offen (Details §12):** Wellen 2/3? Sind die Winkelverschiebungen und die NOK-Verschiebung gewollt (Prozessänderung)? Mindestfallzahl für Alarme? Warum verschwanden die August-Sonderfälle?

---

## 1. Ziel und Vorgehen

Zweite deskriptive Analyse in derselben Systematik wie `docs/First_Analysis.md`: Prüfung der zweiten Lieferung gegen Schema-/Fachnormen und **Vergleich gegenüber der August-Referenz**. Schwerpunkt: Veränderungen (NOK je Stelle, Prozesswerte), neue vs. verschwundene Auffälligkeiten, Implikationen für Referenz-/Alarmlogik.

Methodik: identisches Parsen (UTF-8-BOM, Semikolon, Dezimalkomma), Kreuztabellen, Kennzahlen auf Status-10-Basis, zweiseitiger Zweiproportionstest (|z| > 1,96 ≈ signifikant bei α = 0,05).

---

## 2. Datengrundlage und Vergleichsbasis

| Merkmal | August (Referenz) | Welle 1 |
|---|---|---|
| Batch | `historical_2026_08` | `wave_01_2026_09_01_14` |
| Zeitraum | 2026-08-03 … 08-31 | 2026-09-01 … 09-14 |
| Datenzeilen | 58.520 | 29.960 |
| Produkte | 2.926 | 1.498 |
| Produkt-ID-Bereich | PRODUCT-000001 … 002926 | PRODUCT-002927 … 004434 |
| **Produkt-Overlap** | – | **0** (disjunkt) |

- **Wellen-Zuordnung:** Welle 1 deckt Kalenderwochen 36–38 ab; sie ist chronologisch nach August und überlappt nicht.
- **Fertigungstage (Welle 1):** 01., 04., 08., 09., 10., 11., 12., 14.09. – dazwischen Lücken (02., 03., 05.–07., 13.09. keine Daten).

---

## 3. Schema- und Formatkonformität (Welle 1)

| Prüfung | Ergebnis |
|---|---|
| Feldanzahl je Zeile | exakt **22** bei allen 29.960 Zeilen |
| Trennzeichen / Dezimal / BOM / CRLF | konform (identisch zur Referenz) |
| Zeitstempel | ISO-8601, 1.498 distinct (ein Zeitpunkt je Produkt) |
| Vollständige Duplikatzeilen | **0** |
| Duplikate über Schlüssel `product_id+screw_point_id+status` | **0** |
| Fehlende Werte | **0** |

→ Formal vollständig konform.

---

## 4. Struktur (Welle 1)

- **1.498 Produkte × 10 Schraubstellen = 14.980 Schraubfälle**, je Fall genau 2 Zeilen (Status 10 + 00).
- Fallstruktur **nur zwei Formen** (keine Sequenz-3/4-Sonderfälle):
  - 14.786 Fälle: `10 (att=1, seq=1)` + `00 (att=1, seq=2)`
  - 194 Fälle: `10 (att=2, seq=1)` + `00 (att=2, seq=2)`
- Kategorial: `status` 14.980/14.980 · `plc_status` I=29.766 / N=194 · `torque_status` 00=29.766 / 01=194 · `angle_status` 00=29.777 / 01=183 · `attempt_count` 29.572×„1" / 388×„2".
- Schraubstellen, Stationen (50/60/80/120) und Grenzwerte **deckungsgleich** mit August; `station_plc` **ohne** 070.

---

## 5. Kennzahlen im Referenzvergleich

| Kennzahl | August | Welle 1 | Differenz |
|---|---:|---:|---:|
| FTTQ | 97,87 % | **98,70 %** | +0,84 pp |
| Nacharbeit | 2,13 % | **1,30 %** | −0,83 pp |
| NOK (`plc_status=N`) | 2,09 % | **1,30 %** | −0,79 pp |
| Angle-NOK (`angle_status=01`) | 2,22 % | 1,22 % | −1,00 pp |

**Konsistenz der Labels (Welle 1):** `plc_status=N` = `torque_status=01` = 194 = **genau** die Nacharbeitfälle. Kein angle-NOK ohne torque-NOK, keine Nacharbeit ohne Mess-NOK. Die Bewertung ist damit **sauberer** als im August.

---

## 6. Prozessnormen / Grenzwerte

Unverändert je Schraubstelle (identisch zur Referenz): A-FS-7/8: 10,2–13,8 Nm, 10–200°; A-FS-9/10/11: 111,3–205 Nm, 75–105°; A-FS-13: 6,8–9,2 Nm, 5–200°; A-FS-21…24: 85–115 Nm, 5–120°. **Keine Normänderung** → Grenzwerte taugen als stabile Referenz.

---

## 7. Veränderung gegenüber der Referenz (Kern)

### 7.1 NOK-Rate je Schraubstelle (Status 10) – mit Signifikanz
| Stelle | August | Welle 1 | z | Bewertung |
|---|---:|---:|---:|---|
| A-FS-7 | 4,10 % (120/2926) | 2,07 % (31/1498) | −3,52 | verbessert |
| A-FS-8 | 1,98 % (58/2926) | 3,34 % (50/1498) | +2,76 | verschlechtert |
| A-FS-9 | 0,00 % | 0,00 % | 0,00 | stabil |
| A-FS-10 | 0,00 % | 0,00 % | 0,00 | stabil |
| A-FS-11 | 0,00 % | 0,00 % | 0,00 | stabil |
| A-FS-13 | 2,12 % (62/2926) | 2,07 % (31/1498) | −0,11 | unverändert |
| A-FS-21 | 2,90 % (85/2926) | 1,74 % (26/1498) | −2,35 | verbessert |
| A-FS-22 | 2,90 % (85/2926) | 1,74 % (26/1498) | −2,35 | verbessert |
| A-FS-23 | 3,45 % (101/2926) | 1,00 % (15/1498) | −4,83 | stark verbessert |
| A-FS-24 | 3,45 % (101/2926) | 1,00 % (15/1498) | −4,83 | stark verbessert |

**Beobachtung:** Die drei August-Schwerpunkte (A-FS-7, A-FS-23/24) verbessern sich deutlich; **A-FS-8 wird zum neuen Hotspot**; die hochmomentigen Stellen A-FS-9/10/11 bleiben fehlerfrei. Gesamt-NOK sinkt signifikant (z = −5,93).

**Interpretation (Vorsicht):** Die NOK-Verbesserung könnte eine reale Prozessverbesserung/Anlaufkurve sein. Ohne Kontext (Prozessänderung? andere Varianten? andere Stationseinstellung?) ist **keine Kausalaussage** möglich – siehe Rückfragen.

### 7.2 Woher kommt die A-FS-8-Verschlechterung?
NOK der Stelle A-FS-8 verteilen sich über mehrere Varianten (2,7 %–6,9 %), **kein einzelner Variantentreiber** erkennbar → eher prozess-/stellenbezogen als variantenbezogen. (Beobachtung, keine Ursache.)

---

## 8. Auffälligkeiten: neu / persistierend / verschwunden

| ID | Status | Auffälligkeit | Evidenz | Konsequenz |
|---|---|---|---|---|
| B-01 | **neu** | **NOK-Hotspot verschoben** | A-FS-8 signifikant schlechter, A-FS-7/23/24 signifikant besser (§7) | Referenzvergleich muss **je Stelle** und rollierend arbeiten; statischer August-Mittelwert würde A-FS-8-Problem verschleiern |
| B-02 | **neu** | **Winkelwerte systematisch höher** | Median +17…19° bei A-FS-7/13/23/24, +4…5° bei A-FS-21/22; innerhalb Norm | Prozess-/Winkelverschiebung als eigenes Zeitreihen-Signal; variantenbereinigt prüfen |
| B-03 | **neu** | **Varianten-Mix gewechselt** | 14/22 Varianten aus August bekannt, 8 neu; Spitzenvarianten getauscht | Vergleiche variantenbereinigt; Varianteneffekt von Stelle trennen |
| B-04 | **neu** | **Träger-Wiederverwendung anders** | Welle 1: 1–45 (Median 42) Produkte/Träger vs. August 35–86 (Median 82) | Trägervergleich neu kalibrieren (Fallzahl je Träger kleiner) |
| B-05 | **neu** | **Fertigungstage mit Lücken** | nur 8 von 14 Tagen belegt | Zeitachsen-/Mindestfallzahl-Logik darf keine leeren Tage als „Ausfall" fehldeuten |
| B-06 | **verschwunden** | **`sequence_number` 3/4** | August 30 Fälle → Welle 1 **0** | August-Sonderfall war offenbar August-spezifisch; nicht als Regel übernehmen |
| B-07 | **verschwunden** | **Nacharbeit ohne Mess-NOK** | August 12 → Welle 1 **0** | dito |
| B-08 | **verschwunden** | **Winkel-NOK ohne Drehmoment-NOK** | August 39 → Welle 1 **0** | dito |
| B-09 | **verschwunden** | **`station_plc` 070 (Station 60)** | August 102 Zeilen → Welle 1 **0** | dito |
| B-10 | **persistiert** | **Überlauf-/Sonderwerte im Erstversuch** | Welle 1: 999,99=73 · 200–999=51 · 99,99=15 · 0,0=13 – alle Status 10, normale Partnerzeile | bestätigt „NOK-Signal, nicht ungültig"; konsistent führen |
| B-11 | **persistiert** | **Datei unsortiert** | weder auf- noch absteigend | Import immer sortieren |
| B-12 | **persistiert/weg** | **`description`-Mehrdeutigkeit A-FS-7/8** | August: 2 Texte je Stelle; Welle 1: **eindeutig** | war variantenabhängig, kein festes Merkmal |

---

## 9. Prozesswert-Drift (Drehmoment / Winkel)

### 9.1 Winkel (Median, gültige Erstversuche)
Siehe TL;DR-Tabelle: deutliche Erhöhung bei A-FS-7 (+19,2°), A-FS-13 (+19,2°), A-FS-23 (+18,3°), A-FS-24 (+17,3°), moderat bei A-FS-21/22; A-FS-9/10/11 unverändert. Auffällig: A-FS-23/24 haben **höhere Winkel UND weniger NOK** – gegenläufig zu einem naiven „mehr Winkel = schlechter"-Bild.

### 9.2 Drehmoment je Station (Status 10, ohne 0/99,99)
| Station | August mean / sd | Welle 1 mean / sd |
|---|---|---|
| 120 | 97,64 / 14,92 | 99,22 / 9,64 |
| 50 | 12,01 / 3,72 | 12,18 / 5,54 |
| 60 | 150,50 / 12,76 | 150,71 / 13,57 |
| 80 | 8,14 / 3,89 | 8,21 / 4,81 |

Mittelwerte **stabil**; Streuung teils verändert (Station 120 enger, 50/80 weiter). Kein Hinweis auf eine globale Drehmomentverschiebung – der Haupteffekt liegt im **Winkel** und in der **NOK-Verteilung**.

---

## 10. Überlauf-/Sonderwerte (Bestätigung aus erster Analyse)

- In **beiden** Lieferungen treten `999,99` (Winkel), Winkel 200–999°, `99,99` und `0,0` (Drehmoment) **ausschließlich im Erstversuch (Status 10)** auf, sind dort **ausnahmslos NOK geflaggt** und haben **immer** eine reguläre Partnerzeile (Status 00) mit Normwert.
- Verteilung je Stelle verschiebt sich (August schwer auf A-FS-23/24/21/22; Welle 1 stärker auf A-FS-21/22/13) – bleibt aber an fehleranfällige Stellen gekoppelt.
- **Schluss:** Das Handling aus `First_Analysis.md` (unverändert importieren, als eigenes NOK-/Überlaufsignal führen, nur für Populationsstatistik trennen) ist über zwei Lieferungen **bestätigt**.

---

## 11. Implikationen für den Prototyp

1. **Referenz rollierend + je Stelle:** Statischer August-Wert ist ungeeignet (Hotspot verschiebt sich, August-Sonderfälle verschwinden). Referenz je Schraubstelle mit Zeitfenster und Mindestfallzahl.
2. **Vergleiche variantenbereinigt:** Varianten-Mix-Wechsel verzerrt sonst Stellen-/Zeitvergleiche.
3. **Winkel als eigenes Prozesssignal:** Verschiebung ist real und groß; Zeitreihe je Stelle mit Grenzwerten darstellen.
4. **Alarm-Design:** nur statistisch belastbare Änderungen alarmieren (z. B. z-Test/Mindestfallzahl), sonst Fehlalarme bei kleinen Fallzahlen (Welle 1: 1.498/Stelle).
5. **Flexible Bewertung:** August-Eigenheiten (Sequenz 3/4, Winkel-NOK ohne PLC-Folge, PLC 070) nicht als Regel kodieren.
6. **Überlaufwerte:** konsistentes Handling über alle Wellen (siehe §10).
7. **Import:** sortieren nach `production_timestamp`, Duplikatschutz über `product_id+screw_point_id+status` (Welle 1 disjunkt → idempotent testbar).

---

## 12. Offene Rückfragen

1. **Wellen 2 und 3:** Wann und mit welcher Zeitabgrenzung folgen sie (dann Referenz-Aufbau über drei Wellen testbar)?
2. **Winkelverschiebung (B-02):** Gewollt (Prozess-/Programmänderung, anderer Sollwert) oder Dateneffekt? Soll sie alarmiert werden?
3. **NOK-Verschiebung (B-01):** Ist die A-FS-8-Verschlechterung und die A-FS-7/23/24-Verbesserung real? Ursache bekannt (Wartung, Anlaufkurve, Loswechsel)?
4. **August-Sonderfälle (B-06…B-09):** Waren Sequenz 3/4, Winkel-NOK ohne PLC-Folge und PLC 070 reine August-Artefakte? Warum fehlen sie in Welle 1?
5. **Überlauf-/Sonderwerte:** Sind `999,99`/`99,99`/`0,0` offiziell als Überlauf-/Fehlercodes bestätigt (jetzt über zwei Lieferungen konsistent)? Fehlen noch weitere Codes?
6. **Varianten-Mix (B-03):** Ist der Mixwechsel erwartet? Sollen Kennzahlen **variantenbereinigt** ausgewiesen werden?
7. **Fertigungstage (B-05):** Sind die Lücken (02./03./05.–07./13.09.) geplant? Wie soll die zeitliche Analyse Lücken behandeln?
8. **Mindestfallzahl/Signifikanz:** Welche Mindest-Fallzahl je Stelle/Zeitraum gilt für Alarme (Welle 1 hat nur 1.498 Fälle/Stelle)?
9. **Trägeranalyse (B-04):** Ändert die geringere Wiederverwendung die Träger-Vergleichbarkeit?

---

## 13. Zusammenfassung

Welle 1 (`wave_01_2026_09_01_14`) ist **formal konform**, **überschneidet sich nicht** mit August und bestätigt Schema und Grenzwerte. Die Kennzahlen verbessern sich gegenüber der Referenz (**FTTQ 97,87 % → 98,70 %; NOK 2,09 % → 1,30 %**, signifikant), aber **nicht gleichmäßig**: der NOK-Hotspot verlagert sich signifikant von A-FS-7/A-FS-23/24 zu **A-FS-8**. Zusätzlich liegen die **Winkelwerte systematisch höher** (+17…19° an mehreren Stellen) und der **Varianten-Mix** hat sich geändert.

Mehrere August-Sonderfälle (`sequence` 3/4, Winkel-NOK ohne PLC-Folge, Nacharbeit ohne Mess-NOK, `station_plc` 070) **verschwinden** in Welle 1, während die **Überlauf-/Sonderwerte im Erstversuch** systemisch **bestehen bleiben** und damit die Deutung aus `First_Analysis.md` bestätigen. Für die Alarm- und Referenzlogik folgt: **je Stelle, rollierend, variantenbereinigt und mit Mindestfallzahl** vergleichen und August-Eigenheiten nicht hart kodieren.
