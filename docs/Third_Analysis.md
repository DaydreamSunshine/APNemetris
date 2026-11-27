# Third_Analysis – Schraubprozessdaten, Welle 2 (September)

**Erstellt:** 2026-11-27
**Neue Datengrundlage:** `docs/Hackathon_Wave_2_Schraubstellen.csv` – Batch `wave_02_2026_09_15_20`, 25.160 Zeilen, Zeitraum **2026-09-15 … 2026-09-20**
**Vergleichsbasis:** `docs/Hackathon_Schraubstellen.csv` (A, `historical_2026_08`) und `docs/Hackathon_Wave_1_Schraubstellen.csv` (B, `wave_01_2026_09_01_14`) – siehe `First_Analysis.md`, `Second_Analysis.md`.
**Status:** deskriptive Analyse + Vergleich/Veränderung. Beobachtung und Interpretation getrennt. Zahlen unabhängig verifiziert (ein Verifikations-Agent; eine dortige Fehldeutung „Produkt-Überlappung" wurde geprüft und korrigiert – siehe §2).

---

## TL;DR

- **Dritte Lieferung vorhanden:** `wave_02_2026_09_15_20` (15.–20.09.), 25.160 Zeilen, 1.258 Produkte. Formal konform, 0 Duplikate, Grenzwerte je Stelle unverändert.
- **Die Wellen sind disjunkt:** A `PRODUCT-000001…002926`, B `002927…004434`, C `004348…005691`. C füllt **genau die 10 in B fehlenden IDs** (B-Lücken = C-Start) und läuft dann weiter → Produktnummern insgesamt **lückenlos `000001…005691`**, **keine** ID doppelt. (Eine „Überlappung" lag nur als *Bereichs*-Überlappung vor, nicht als echte Schnittmenge.)
- **Kennzahlen (Basis Erstversuche):**

| Kennzahl | A (n=29.260) | B (n=14.980) | **C (n=12.580)** |
|---|---:|---:|---:|
| FTTQ | 97,87 % | 98,70 % | **97,66 %** |
| Nacharbeit | 2,13 % | 1,30 % | **2,34 %** |
| NOK | 2,09 % | 1,30 % | **2,33 %** (z=+3,64 vs. A+B, signifikant) |

- **Neu und dominant: NOK-Hotspot bei `A-FS-21` und `A-FS-22`.** Beide springen von 1,74 % (B) auf **8,43 %** (C), **z = +9,66**. Sie erklären 212 von 293 NOK-Wellen-2-Zeilen.
- **Der Hotspot ist zeitlich fortschreitend:** innerhalb der Welle steigt die NOK-Rate von A-FS-21/22 **stetig** (15.09. 1,5 % → 19.09. 18,6 %), während alle übrigen Stellen flach bei ~0,5–1,5 % bleiben. → **progressive Störung einer Stelle**, kein globaler Effekt. ≥ perfektes Alarmszenario.
- **Gegenläufig weiter entspannt:** `A-FS-7` fällt auf **0,79 %** (Trend aus A→B→C), `A-FS-23/24` auf 0,95 %. `A-FS-9/10/11` bleiben **0 %**.
- **Muster kehren zurück:** doppelte Sequenz (`sequence_number` 3/4) ist in C **wieder da** (40 Zeilen; in B 0). Nacharbeit-ohne-Mess-NOK fast weg (C 1). Winkel-NOK ohne Torque-NOK und `station_plc` 070 bleiben **weg** (C 0).
- **Überlaufwerte bestehen systemisch** (nur Erstversuch, immer NOK, Partnerzeile stets normal): `999,99` 219 · 200–999° 30 · `99,99` 1 · `0,0` 5 – die 999,99-Überläufe konzentrieren sich erneut auf **A-FS-21/22** (192 der 212 dortigen NOK).

---

## 1. Ziel und Vorgehen

Dritte Runde in derselben Systematik (`First_/Second_Analysis.md`): zweite Septemberwelle gegen Schema-/Fachnormen prüfen und **gegen die vorherigen Lieferungen** vergleichen. Schwerpunkte: neue vs. verschwundene Auffälligkeiten, Verschiebung der NOK-Verteilung, zeitliche Entwicklung. Methodik identisch (UTF-8-BOM, `;`, Dezimalkomma; Kennzahlen Status-10-Basis; Zweiproportionstest |z|>1,96 ≈ signifikant).

---

## 2. Datengrundlage und Konsistenz

| Merkmal | A (August) | B (Welle 1) | C (Welle 2) |
|---|---|---|---|
| Batch | `historical_2026_08` | `wave_01_2026_09_01_14` | `wave_02_2026_09_15_20` |
| Zeitraum | 03.–31.08. | 01.–14.09. | **15.–20.09.** |
| Zeilen | 58.520 | 29.960 | 25.160 |
| Fälle (Status 10) | 29.260 | 14.980 | 12.580 |
| Produkte | 2.926 | 1.498 | 1.258 |
| Produkt-IDs | 000001–002926 | 002927–004434 | **004348–005691** |
| Variante | FS-260729-029 (-7) | 22 Varianten | 30 Varianten |

- **Disjunktheit geprüft:** echte ID-Schnittmenge B∩C = **0**. B hat im Bereich 002927–004434 genau 10 Lücken (`4348,4349,4350,4405–4410,4413`); C beginnt mit **exakt diesen 10 IDs** und läuft danach 4435–5691 weiter. Ergebnis: **ein lückenloses Produktband `000001–005691`** über alle drei Lieferungen – sauber für inkrementellen Import.
- **Fertigungstage C:** 15.–20.09. (jeder Tag belegt; 20.09. nur Teilmenge).

---

## 3. Schema- und Formatkonformität (Welle 2)

| Prüfung | Ergebnis |
|---|---|
| Feldanzahl | exakt **22** bei allen 25.160 Zeilen |
| Format (BOM, `;`, Dezimalkomma, CRLF) | konform |
| Zeitstempel | ISO-8601, 1.258 distinct (1 je Produkt) |
| Vollständige Duplikate / Schlüssel-Duplikate | **0 / 0** |
| Fehlende Werte | **0** |
| Grenzwerte je Stelle | **identisch** zu A/B |

---

## 4. Struktur (Welle 2)

- 1.258 Produkte × 10 Stellen × 2 Statuszeilen = **25.160 Zeilen, 12.580 Fälle**.
- Fallstruktur: 12.246 normal + **294 Nacharbeit** + **40 doppelte Sequenz** (Muster `10 seq=3` / `00 seq=4`, `attempt_count=1`).
- Kategorial: `status` 12.580/12.580 · `plc_status` I=24.867 / N=293 · `torque_status` 00=24.867 / 01=293 · `angle_status` 00=24.867 / 01=293 · `attempt_count` 24.572×1 / 588×2.
- `station_plc`: 050/060/080/120/130 (**kein 070**, wie B).

---

## 5. Kennzahlenvergleich (drei Wellen)

| Kennzahl | A | B | C | Trend |
|---|---:|---:|---:|---|
| FTTQ | 97,87 % | 98,70 % | 97,66 % | B gut, C wieder schlechter |
| Nacharbeit | 2,13 % | 1,30 % | 2,34 % | gleich |
| NOK | 2,09 % | 1,30 % | 2,33 % | **C signifikant über A+B (z=+3,64)** |
| Angle-NOK | 2,22 % | 1,22 % | 2,33 % | C = NOK (alle NOK auch angle-NOK) |
| Nacharbeit ohne Mess-NOK | 12 | 0 | 1 | ~weg |
| Winkel-NOK ohne Torque-NOK | 39 | 0 | 0 | weg |
| Doppelte Sequenz (3/4) | 30 | 0 | **40** | **wieder da** |
| `station_plc` 070 | 102 | 0 | 0 | weg |

**Kombiniert (A+B+C):** 56.820 Fälle, **1.099 NOK = 1,93 %**.

---

## 6. Veränderung gegenüber der Referenz (Kern): NOK je Schraubstelle

| Stelle | A | B | **C** | z (C vs. A+B) | Bewertung |
|---|---:|---:|---:|---:|---|
| A-FS-7 | 4,10 % | 2,07 % | **0,79 %** | −4,94 | weiter verbessert |
| A-FS-8 | 1,98 % | 3,34 % | 2,46 % | +0,05 | unauffällig |
| A-FS-9/10/11 | 0 % | 0 % | **0 %** | 0 | stabil null |
| A-FS-13 | 2,12 % | 2,07 % | 1,27 % | −1,89 | leicht besser (grenzwertig) |
| **A-FS-21** | 2,90 % | 1,74 % | **8,43 %** | **+9,66** | **neuer, starker Hotspot** |
| **A-FS-22** | 2,90 % | 1,74 % | **8,43 %** | **+9,66** | **neuer, starker Hotspot** |
| A-FS-23 | 3,45 % | 1,00 % | 0,95 % | −3,52 | verbessert |
| A-FS-24 | 3,45 % | 1,00 % | 0,95 % | −3,52 | verbessert |

**Beobachtung:** Welle 2 hat einen **neuen, hochsignifikanten Einzelstellen-Hotspot** (A-FS-21/22) und setzt gleichzeitig den Abwärtstrend bei A-FS-7/23/24 fort. Die NOK-Konzentration wandert damit über die Wellen: **A: A-FS-7 & A-FS-23/24 → B: A-FS-8 → C: A-FS-21/22**.

---

## 7. Der neue Hotspot A-FS-21/22 – zeitliche Entwicklung

Der NOK-Anstieg ist **fast vollständig A-FS-21/22** und **verstärkt sich innerhalb der Welle**:

| Tag | Fälle A-FS-21/22 | NOK | Rate | übrige Stellen |
|---|---:|---:|---:|---:|
| 15.09. | 402 | 6 | 1,5 % | 0,6 % |
| 16.09. | 554 | 8 | 1,4 % | 0,6 % |
| 17.09. | 502 | 38 | **7,6 %** | 0,8 % |
| 18.09. | 526 | 68 | **12,9 %** | 0,5 % |
| 19.09. | 408 | 76 | **18,6 %** | 1,5 % |
| 20.09. | 124 | 16 | 12,9 % | 1,2 % |

**Charakter der A-FS-21/22-NOK (n=212):** 209× Drehmoment unter min, 192× zugleich Winkel-Überlauf `999,99` → klar der Modus **„durchgedreht / nicht gefasst" (M1)** aus `Hypothesen.md`, hier lokal konzentriert und **progressiv zunehmend**.

**Interpretation (Vorsicht):** Muster passt zu einer **fortschreitenden Störung an genau diesen Stellen** (z. B. Werkzeug-/Programm-/Werkstückträger-Thema). Ursache aus den Daten **nicht belegbar** – als Beobachtung + Hypothesengrundlage für Alarme führen.

---

## 8. Auffälligkeiten: neu / persistierend / verschwunden

| ID | Status | Auffälligkeit | Evidenz | Konsequenz |
|---|---|---|---|---|
| C-01 | **neu** | **Hotspot A-FS-21/22** | 8,43 % (z=+9,66), 212/293 NOK von C | höchste Alarmpriorität; Stelle/Zeitfenster-basiert |
| C-02 | **neu** | **Progressiver Anstieg innerhalb der Welle** | A-FS-21/22: 1,5 % → 18,6 % über 5 Tage | Trend-/Drift-Regel greift; Frühwarnung möglich |
| C-03 | **neu/wieder** | **Doppelte Sequenz (3/4) kehrt zurück** | C 40 (B 0, A 30) | nicht als „einmalig" behandeln |
| C-04 | **persistiert** | **Überlaufwerte** im Erstversuch | C: 999,99=219 (A-FS-21/22: 192), 200–999=30, 99,99=1, 0,0=5 | eigene Klasse/Regel |
| C-05 | **persistiert** | **A-FS-9/10/11 = 0 % NOK** | alle Wellen 0 % | stabile Referenzstellen |
| C-06 | **persistiert** | **`plc_status=N` = `torque_status=01` = alle NOK** | C 293/293; angle_status=01 = 293 | klare, konsistente Bewertung |
| C-07 | **verschwunden** | Winkel-NOK ohne Torque-NOK | A 39 → B 0 → C 0 | nur August-Spezifikum |
| C-08 | **verschwunden** | `station_plc` 070 | A 102 → B 0 → C 0 | nur August-Spezifikum |
| C-09 | **nahezu weg** | Nacharbeit ohne Mess-NOK | A 12 → B 0 → C 1 | selten |

---

## 9. Überlaufwerte (Status wie bestätigt)

- `999,99` (Winkel): C **219** – schwerpunkt **A-FS-21 (95) / A-FS-22 (97)**; restliche 27 auf A-FS-23/24/8/7/13. Alle Status 10, alle NOK, Partnerzeile Normalwert.
- `200 < Winkel < 999`: 30; Drehmoment `99,99`: 1; Drehmoment `0,0`: 5.
- Bestätigt die Deutung aus `First_/Second_Analysis.md`: **echte Überlaufcodes**, kein Datenmüll → eigene Klasse `NOK_UEBERLAUF`.

---

## 10. Prozesswert-Drift (Winkel-Median, gültige Erstversuche)

| Stelle | A | B | C |
|---|---:|---:|---:|
| A-FS-7 | 15,8° | 35,0° | 32,3° |
| A-FS-8 | 47,5° | 49,2° | 51,9° |
| A-FS-13 | 80,2° | 99,5° | **101,7°** |
| A-FS-21 | 78,1° | 82,0° | 80,1° |
| A-FS-22 | 83,2° | 88,3° | 84,1° |
| A-FS-23 | 58,4° | 76,7° | 77,9° |
| A-FS-24 | 59,1° | 76,4° | 78,0° |
| A-FS-9/10/11 | ~89,7° | ~89,7° | ~89,7° |

- Meist stabil gegenüber B; **A-FS-13 steigt weiter** (99,5°→101,7°). Der Winkel erklärt den C-NOK-Sprung **nicht** (die NOK-Ursache ist Drehmoment-Unterschreitung + Überlauf bei A-FS-21/22).

---

## 11. Implikationen für den Prototyp

1. **Referenz rollierend & je Stelle:** Der Hotspot wandert; ein statischer Wert verschleiert A-FS-21/22. Referenz = alle verfügbaren Daten (je Stelle) mit Mindestfallzahl.
2. **Drift-/Trend-Regel ist Pflicht:** Der progressiv steigende A-FS-21/22-Verlauf ist der Kernfall – Schwellwert allein hätte erst spät ausgelöst.
3. **Alarm-Bündelung je Stelle:** 212 A-FS-21/22-NOK dürfen **nicht** 212 Einzelalarme erzeugen → ein gebündelter Stellen-Alarm mit Zeitraum/Fallzahl/Begründung.
4. **Wellen inkrementell:** Disjunkte IDs (C füllt B-Lücken) → Import bleibt duplikatfrei; Kennzahlen über alle Daten neu berechnen.
5. **Überlaufklasse beibehalten** (§9).
6. **August-Sonderfälle nicht kodieren** (C-07/C-08).

---

## 12. Offene Rückfragen

1. **A-FS-21/22:** Ursache der progressiven Verschlechterung bekannt (Werkzeug Wartung, Programm, Träger, Los)? Soll ein Alarm automatisch bei Trendanstieg auslösen?
2. **Rückkehr der Doppelsequenz (C-03):** fachlich gewollt (zweiter Durchlauf) oder Artefakt? Warum in B nicht?
3. **Überlaufcode `0,0`** weiterhin als „kein Moment" bestätigt (C nur 5 Fälle)?
4. **Wellen 3** (9/…): folgt sie erneut disjunkt (IDs > 005691) und im selben Schema?
5. **Mindestfallzahl/Schwellen** für Trend- und Stellen-Alarme – datengetrieben oder vorzugeben?

---

## 13. Zusammenfassung

Welle 2 (`wave_02_2026_09_15_20`) ist **formal konform**, **disjunkt** zu A/B (füllt sogar B-Lücken → lückenloses Produktband) und bestätigt Schema und Grenzwerte. Gesamt-NOK steigt gegenüber Welle 1 signifikant auf **2,33 %** – und zwar **fast ausschließlich durch einen neuen Hotspot an `A-FS-21`/`A-FS-22` (8,43 %, z=+9,66), der sich innerhalb der Welle progressiv verschlechtert (1,5 % → 18,6 %)**. Gegenläufig setzen A-FS-7 und A-FS-23/24 ihren Abwärtstrend fort. Die Überlaufwerte bleiben systemisch; einige August-Sonderfälle fehlen weiter, die Doppelsequenz kehrt zurück. Für die Alarm-/Referenzlogik folgt: **je Stelle, rollierend über alle Daten, mit Trend-/Drift-Erkennung und gebündelten Stellen-Alarmen** – genau der Fall A-FS-21/22.
