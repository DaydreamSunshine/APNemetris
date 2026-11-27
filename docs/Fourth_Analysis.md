# Fourth_Analysis – Schraubprozessdaten, Welle 3 (September)

**Erstellt:** 2026-11-27
**Neue Datengrundlage:** `docs/Hackathon_Wave_3_Schraubstellen.csv` – Batch `wave_03_2026_09_21_29`, 47.040 Zeilen, Zeitraum **2026-09-21 … 2026-09-29**
**Vergleichsbasis:** A `historical_2026_08` · B `wave_01_2026_09_01_14` · C `wave_02_2026_09_15_20` (siehe `First_/Second_/Third_Analysis.md`)
**Status:** deskriptive Analyse + Vergleich/Veränderung. Beobachtung und Interpretation getrennt. Key-Zahlen unabhängig verifiziert (Verifikations-Agent); dessen erneute „Produkt-Überlappung" war wieder nur eine *Bereichs*-Überlappung – die echte Schnittmenge ist **0** (§2).

---

## TL;DR

- **Vierte Lieferung vorhanden:** `wave_03_2026_09_21_29` (21.–29.09.), **47.040 Zeilen**, 2.352 Produkte. Formal konform, 0 Duplikate, Grenzwerte unverändert.
- **Alle Lieferungen zusammen lückenlos:** A∪B∪C∪D ergeben die Produkt-IDs **`000001…008034` ohne Lücken und ohne Doppelungen** (D disjunkt zu A/B/C).
- **Kennzahlen – Verschlechterung setzt sich fort:**

| Kennzahl | A (n=29.260) | B (14.980) | C (12.580) | **D (23.520)** |
|---|---:|---:|---:|---:|
| FTTQ | 97,87 % | 98,70 % | 97,66 % | **96,52 %** |
| Nacharbeit | 2,13 % | 1,30 % | 2,34 % | **3,48 %** |
| NOK | 2,09 % | 1,30 % | 2,33 % | **3,48 %** (z=+13,11 vs. A+B+C) |

- **`A-FS-21`/`A-FS-22` sind jetzt der alles dominierende Hotspot: 13,78 %** (z=**+16,20**), 648 NOK = 79 % aller NOK in Welle 3. Der Trend aus Welle 2 (8,43 %) **verschärft sich**.
- **Innerhalb der Welle 3 klingt er ab, bleibt aber hoch:** A-FS-21/22 21.09. 22,9 % → Peak **22.09. 28,5 %** → danach ~8–9 %. Die Gesamt-NOK-Rate der Welle fällt von 6,43 % (22.09.) auf ~2,4 %.
- **Gegenläufig weiter entspannt:** `A-FS-23/24` auf **0,72 %** (Bestwert), `A-FS-9/10/11` bleiben **0 %**. `A-FS-7` steigt leicht auf 1,87 % (noch unter August).
- **Neuer Label-Bruch in Welle 3:** **2 Fälle (4 Zeilen) mit `torque_status=01`, aber `plc_status=I`** (A-FS-7, Drehmoment 0,0, Winkel 0,0) – teils sogar in der **Status-00-Zeile**. Bislang war „Status 00 immer OK" eine harte Invariante.
- **Überlaufwerte systemisch:** `999,99` = 646 (davon **604 auf A-FS-21/22**), 200–999° = 73, `0,0`/`99,99` = 39; nur Erstversuch, immer NOK.

---

## 1. Ziel und Vorgehen

Vierte Runde in gleicher Systematik: zweite September-Hälfte gegen Schema-/Fachnormen prüfen und **gegen alle vorherigen Lieferungen** vergleichen. Schwerpunkte: Fortschreibung des A-FS-21/22-Hotspots, neue vs. verschwundene Auffälligkeiten, Label-Konsistenz. Methodik identisch (UTF-8-BOM, `;`, Dezimalkomma; Kennzahlen Status-10-Basis; |z|>1,96 ≈ signifikant).

---

## 2. Datengrundlage und Konsistenz

| Merkmal | A | B | C | **D** |
|---|---|---|---|---|
| Batch | `historical_2026_08` | `wave_01_..._01_14` | `wave_02_..._15_20` | **`wave_03_..._21_29`** |
| Zeitraum | 03.–31.08. | 01.–14.09. | 15.–20.09. | **21.–29.09.** |
| Zeilen | 58.520 | 29.960 | 25.160 | **47.040** |
| Fälle (Status 10) | 29.260 | 14.980 | 12.580 | **23.520** |
| Produkte | 2.926 | 1.498 | 1.258 | **2.352** |
| Produkt-IDs | 000001–002926 | 002927–004434 | 004348–005691 | **005537–008034** |
| Varianten | 37 | 22 | 30 | 32 |

- **Disjunktheit / Kontinuum geprüft:** echte ID-Schnittmenge D∩(A∪B∪C) = **0**. Die drei Septemberwellen **durchdringen** sich (jede füllt die Lücken der vorigen): A∪B∪C∪D = **`000001…008034`, 8.034 IDs, 0 Lücken, 0 Doppelungen**. Ideal für inkrementellen, duplikatfreien Import.
- **Fertigungstage D:** 21.–29.09. (alle Tage belegt).

---

## 3. Schema- und Formatkonformität (Welle 3)

| Prüfung | Ergebnis |
|---|---|
| Feldanzahl | exakt **22** bei allen 47.040 Zeilen |
| Format (BOM, `;`, Dezimalkomma, CRLF) | konform |
| Zeitstempel | ISO-8601, 2.352 distinct (1 je Produkt) |
| Vollständige Duplikate / Schlüssel-Duplikate | **0 / 0** |
| Fehlende Werte | **0** |
| Grenzwerte je Stelle | identisch zu A/B/C |

---

## 4. Struktur (Welle 3)

- 2.352 Produkte × 10 Stellen × 2 Statuszeilen = **47.040 Zeilen, 23.520 Fälle**.
- Kategorial: `status` 23.520/23.520 · `attempt_count` 45.404×1 / 1.636×2 · `sequence_number` 1/2 = je 23.510 (+ je 10× 3/4).
- `station_plc`: 050/060/080/120/130 (kein 070).
- **Label-Abweichung:** `plc_status=N` = 818, aber `torque_status=01` = `angle_status=01` = **822** → **4 Zeilen Diskrepanz** (§8, D-01).

---

## 5. Kennzahlenvergleich (vier Wellen)

| Kennzahl | A | B | C | **D** |
|---|---:|---:|---:|---:|
| FTTQ | 97,87 % | 98,70 % | 97,66 % | **96,52 %** |
| Nacharbeit | 2,13 % | 1,30 % | 2,34 % | **3,48 %** |
| NOK | 2,09 % | 1,30 % | 2,33 % | **3,48 %** |
| Angle-NOK | 2,22 % | 1,22 % | 2,33 % | 3,50 % |

**Kombiniert (A+B+C+D):** 80.340 Fälle, **1.919 NOK = 2,39 %**.

**Interpretation (Vorsicht):** Der Trend ist über die Septemberwellen **monoton schlechter** (1,30 % → 2,33 % → 3,48 %) – getrieben fast vollständig von A-FS-21/22.

---

## 6. Veränderung gegenüber der Referenz (Kern): NOK je Schraubstelle

| Stelle | A | B | C | **D** | z (D vs. A+B+C) | Bewertung |
|---|---:|---:|---:|---:|---:|---|
| A-FS-7 | 4,10 % | 2,07 % | 0,79 % | 1,87 % | −2,49 | leicht rauf, unter August |
| A-FS-8 | 1,98 % | 3,34 % | 2,46 % | 2,51 % | +0,16 | unauffällig |
| A-FS-9 | 0 % | 0 % | 0 % | **0 %** | 0 | stabil null |
| A-FS-10 | 0 % | 0 % | 0 % | **0 %** | 0 | stabil null |
| A-FS-11 | 0 % | 0 % | 0 % | **0 %** | 0 | stabil null |
| A-FS-13 | 2,12 % | 2,07 % | 1,27 % | 1,49 % | −1,32 | leicht besser |
| **A-FS-21** | 2,90 % | 1,74 % | 8,43 % | **13,78 %** | **+16,20** | **Hotspot eskaliert** |
| **A-FS-22** | 2,90 % | 1,74 % | 8,43 % | **13,78 %** | **+16,20** | **Hotspot eskaliert** |
| A-FS-23 | 3,45 % | 1,00 % | 0,95 % | 0,72 % | −4,69 | Bestwert |
| A-FS-24 | 3,45 % | 1,00 % | 0,95 % | 0,72 % | −4,69 | Bestwert |

**Beobachtung:** Der Hotspot wandert nicht mehr – er **bleibt auf A-FS-21/22** und **wächst weiter** (2,90 → 1,74 → 8,43 → 13,78 %). A-FS-9/10/11 bleiben die stabilen Anker.

---

## 7. Hotspot A-FS-21/22 – Verlauf

**Über die Wellen:** A 2,90 % → B 1,74 % → C 8,43 % → **D 13,78 %**.
**Innerhalb Welle 3** (Gesamt / A-FS-21/22):

| Tag | Fälle | NOK ges. | Rate | A-FS-21/22 Rate |
|---|---:|---:|---:|---:|
| 21.09. | 2.880 | 161 | 5,59 % | **22,9 %** |
| 22.09. | 3.050 | 196 | **6,43 %** | **28,5 %** |
| 23.09. | 3.220 | 128 | 3,98 % | 15,5 % |
| 24.09. | 3.360 | 72 | 2,14 % | 8,0 % |
| 25.09. | 3.100 | 71 | 2,29 % | 8,4 % |
| 26.09. | 2.200 | 53 | 2,41 % | 8,2 % |
| 27.09. | 860 | 19 | 2,21 % | 9,3 % |
| 28.09. | 3.060 | 73 | 2,39 % | 9,2 % |
| 29.09. | 1.790 | 47 | 2,63 % | 7,8 % |

**Charakter (n=648 A-FS-21/22-NOK):** 635× Drehmoment unter min, **604× zugleich Winkel-Überlauf `999,99`** → Modus **M1 „durchgedreht"**. Nach dem Peak (22.09.) klingt die Rate ab, bleibt aber deutlich über dem Normalniveau (≈8–9 % vs. ~2,9 %).

**Interpretation (Vorsicht):** konsistent mit einer anhaltenden, sich zuspitzenden Störung dieser beiden Stellen (z. B. gemeinsames Werkzeug/Programm/Werkstückträger/Kinematik). Ursache aus den Daten nicht belegbar.

---

## 8. Auffälligkeiten: neu / persistierend / verschwunden

| ID | Status | Auffälligkeit | Evidenz | Konsequenz |
|---|---|---|---|---|
| D-01 | **neu** | **Label-Bruch `torque_status=01` bei `plc_status=I`** | 2 Fälle (PRODUCT-007621, PRODUCT-005936), je Status 10 **und** 00, Drehmoment 0,0 / Winkel 0,0 (4 Zeilen) | Invariante „Status 00 = OK" verletzt → Bewertungslogik prüfen; als Sonderfall führen |
| D-02 | **persistiert** | **Hotspot A-FS-21/22 eskaliert** | 13,78 % (z=+16,20), 648 NOK = 79 % der Wellen-NOK | höchste Alarmpriorität; Trend/Zeitfenster |
| D-03 | **neu** | **`999,99` jetzt extrem konzentriert** | 646 gesamt, **604 auf A-FS-21/22** | bestätigt M1 (durchgedreht) als Ursache des Hotspots |
| D-04 | **persistiert** | **Überlaufwerte** im Erstversuch | 999,99=646 · 200–999=73 · 0,0/99,99=39 | eigene Klasse/Regel |
| D-05 | **persistiert** | **A-FS-9/10/11 = 0 % NOK** | alle vier Wellen 0 % | stabile Referenzanker |
| D-06 | **persistiert** | **globaler NOK-Trend steigt** | 1,30 → 2,33 → 3,48 % über B→C→D | Referenz rollierend; Drift-Regel |
| D-07 | **weiter weg** | Winkel-NOK ohne Torque-NOK | A 39 → 0/0/0 | nur August-Spezifikum |
| D-08 | **weiter weg** | `station_plc` 070 | A 102 → 0/0/0 | nur August-Spezifikum |
| D-09 | **fast weg** | Doppelte Sequenz (3/4) | A 30 · B 0 · C 40 · **D 20** | sporadisch, klein |

---

## 9. Überlaufwerte

- `999,99` (Winkel): **646** – Konzentration **A-FS-21 (302) / A-FS-22 (302)**; Rest A-FS-13 (22), A-FS-23/24 (je 7), A-FS-7 (6). Alle Status 10, alle `torque_status=01`.
- `200 < Winkel < 999`: 73 – schwerpunkt **A-FS-8 (48)**.
- Drehmoment `0,0`/`99,99`: 39 – A-FS-7 (24), A-FS-8 (5), A-FS-22 (6), A-FS-24 (3), A-FS-13 (1).
- Deutung wie bestätigt: **echte Überlaufcodes**, kein Datenmüll → eigene Klasse `NOK_UEBERLAUF`.

---

## 10. Prozesswert-Drift (Winkel-Median, gültige Erstversuche)

| Stelle | A | B | C | **D** |
|---|---:|---:|---:|---:|
| A-FS-7 | 15,8° | 35,0° | 32,3° | 31,5° |
| A-FS-8 | 47,5° | 49,2° | 51,9° | 50,0° |
| A-FS-13 | 80,2° | 99,5° | 101,7° | **90,7°** (Rückgang) |
| A-FS-21 | 78,1° | 82,0° | 80,1° | 78,1° |
| A-FS-22 | 83,2° | 88,3° | 84,1° | 81,9° |
| A-FS-23 | 58,4° | 76,7° | 77,9° | 76,8° |
| A-FS-24 | 59,1° | 76,4° | 78,0° | 76,7° |
| A-FS-9/10/11 | ~89,7° | ~89,7° | ~89,7° | ~89,7° |

- Meist stabil; **A-FS-13 fällt zurück** (101,7° → 90,7°). Der A-FS-21/22-Hotspot ist **nicht** durch eine Median-Winkelverschiebung erklärbar, sondern durch **Weglaufen einzelner Fälle (Überlauf)**.

---

## 11. Implikationen für den Prototyp

1. **Hotspot ist anhaltend** → Stellen-/Trend-Alarm für A-FS-21/22 mit hoher Priority; gebündelt (648 NOK ≠ 648 Alarme).
2. **Referenz rollierend** über alle Daten; der September-Trend (aufsteigend) macht starre Werte unbrauchbar.
3. **Label-Bruch D-01 in der Bewertungslogik behandeln** (Widerspruch unverändert importieren, aber als Sonderfall markieren).
4. **Überlaufklasse beibehalten** – hier der Hauptindikator für „durchgedreht".
5. **August-/Welle-Sonderfälle nicht kodieren** (D-07, D-08).
6. **Inkrementeller Import** bleibt duplikatfrei (Lücken-Füll-Logik der Wellen).

---

## 12. Offene Rückfragen

1. **A-FS-21/22:** Ursache der Eskalation über C→D bekannt? Gab es 23.–29.09. eine Maßnahme (Rate fällt ab)?
2. **D-01 (Label-Bruch):** Ist `plc_status=I` bei `torque_status=01`/`0,0` beabsichtigt (z. B. „geprüft, i.O.") oder ein Fehler? Sollen solche Zeilen alarmieren?
3. **Überlaufcode `0,0`** in der **Status-00-Zeile** (D-01): wie bewerten?
4. **Doppelte Sequenz** (D 20): Artefakt oder fachlich?
5. **Welle 4?** Kommt noch eine Lieferung (IDs > 008034)?

---

## 13. Zusammenfassung

Welle 3 (`wave_03_2026_09_21_29`) ist formal konform, disjunkt und schließt das Produktkontinuum zu **`000001…008034`** lückenlos. Die Verschlechterung setzt sich fort: **NOK 3,48 %** (z=+13,11 vs. A+B+C), fast vollständig durch **`A-FS-21`/`A-FS-22` (13,78 %, z=+16,20)** – der Hotspot aus Welle 2 eskaliert weiter, **peak 22.09. bei 28,5 %** (Modus „durchgedreht", `999,99`), und bleibt danach bei ~8–9 %. Gegenläufig: A-FS-23/24 auf Bestwert (0,72 %), A-FS-9/10/11 stabil 0 %. **Neu** ist ein Label-Bruch (`torque_status=01` trotz `plc_status=I`, 2 Fälle, teils Status 00). Für die Alarm-/Referenzlogik: **rollierend, je Stelle, trend-fähig, gebündelt** – mit A-FS-21/22 als klarem Hauptalarm.
