# Hypothesen – „gut" / „schlecht" im Schraubprozess

**Erstellt:** 2026-11-27
**Auftrag (Bezug):** `docs/04_Finale_Hackathon_Aufgabe.md` – „Wann ist eine Verschraubung gut, wann schlecht?" → Grundlage für (später) **live** verfolgbare Prozessbewertung, Referenzvergleich und persistente Alarme.
**Datenbasis:** `docs/Hackathon_Schraubstellen.csv` (A = `historical_2026_08`, 58.520 Zeilen) und `docs/Hackathon_Wave_1_Schraubstellen.csv` (B = `wave_01_2026_09_01_14`, 29.960 Zeilen). Gesamt 44.240 Schraubfälle.
**Status:** Hypothesen datenbasiert geprüft. **Alle Aussagen sind Beobachtungen/Korrelationen – keine Ursachen.** Validierung erfolgte über vier unabhängige Analyse-Agenten (Drehmoment-Modus, Winkel↔Drehmoment, Prozessfaktoren, Sonderfälle).

---

## TL;DR

- **Grundmechanik bestätigt:** „Schlecht" (NOK/Nacharbeit) tritt praktisch nur beim **Erstversuch (status 10)** auf und ist **fast immer eine Drehmoment-Unterschreitung** (Sollmoment nicht erreicht) – oft einhergehend mit **Weglaufen des Winkels** (Schraube zieht nicht an / dreht durch).
- **Ein Überschreitungs-Modus existiert nicht:** `torque_actual > torque_max` kommt **0×** vor; falsch freigegebene Zeilen (außerhalb Grenzen, aber OK) ebenfalls **0×**. Die Bewertung ist in dieser Richtung konsistent.
- **Kein einzelnes Merkmal reicht:** Drehmoment allein erklärt NOK **nicht vollständig** (A 82,7 % / B 82,5 % der NOK sind Unterschreitungen; Rest = Sonderwerte bzw. innerbandige NOK-Zeilen).
- **Winkel ist informativ, aber verrauscht:** Global positive Torque↔Winkel-Korrelation (A +0,60 / B +0,44) ist ein **Aggregationsartefakt (Simpson-Paradox)**; **innerhalb** einer Schraubstelle ist die Kopplung **invers** (FS-9/10/11 ≈ −0,95). Der eigentliche Befund: **NOK = „kleines Drehmoment + großer Winkel"**.
- **Robuste „Wann schlecht"-Treiber:** **Schraubstelle** (χ²≈368) und **Produkt-Clustering** (Fehler eines Produkts hängen zusammen: 232 Produkte mit ≥2 NOK vs. 60 erwartet, Faktor 3,9). **Träger** moderat (Träger `230` in beiden Batches auffällig). **Zeit** stark nur in A (Anlauf), in B flach. **Variante** nicht belastbar.

**Kurzformel (vorläufig):** `gut` = Erstversuch, Drehmoment **und** Winkel im Band, keine Überlauf-/Nullmarke, `plc_status=I`. `schlecht` = Nacharbeit (`attempt_count>1`) bzw. NOK; im Regelfall **Drehmoment < min**, häufig mit Winkel-Überlauf.

---

## 1. Ziel und Bezug zur Aufgabenstellung

Die Aufgabenstellung verlangt: FTTQ/Nacharbeit/NOK berechnen, Drehmoment und Winkel **zeitlich** analysieren, **Veränderungen gegenüber Referenz** erkennen, **persistente Alarme** erzeugen. Dafür muss zuerst geklärt werden, **welche beobachtbaren Größen** eine gute/schlechte Verschraubung anzeigen und **welche Hypothesen** den Daten standhalten. Dieses Dokument sammelt genau das.

---

## 2. Datenbasis, Definitionen, Methodik

- Schraubfall = `product_id + screw_point_id`; je Fall 2 Zeilen: `status=10` (Erstversuch), `status=00` (finales Ergebnis).
- **NOK** = `plc_status=N` (beobachtet äquivalent `torque_status=01`); **Nacharbeit** = `status=10` & `attempt_count>1`; **FTTQ** = `status=10` & `attempt_count=1`.
- Überlauf-/Sonderwerte (nur Erstversuch): `angle_actual=999,99` bzw. 200–999°, `torque_actual=99,99` bzw. `0,0`.
- Auswertung auf Status-10-Basis; Überlaufwerte bei Korrelations-/Mittelwertrechnung ausgeschlossen. Pearson selbst berechnet; Unabhängigkeitstest χ².
- **43.422 Erstversuche** gesamt, davon **818 Nacharbeit (1,85 %)** und **806 NOK (1,82 %)**.

---

## 3. Hypothesenkatalog (Überblick)

| ID            | Hypothese                                                                   | Status                                                          | Kern-Evidenz                                                            |
| ------------- | --------------------------------------------------------------------------- | --------------------------------------------------------------- | ----------------------------------------------------------------------- |
| **H1**  | NOK ⇔ Sollmoment nicht erreicht (Drehmoment **unter** min)           | **bestätigt (als Hauptpfad)**                            | 82,7 % (A) / 82,5 % (B) der NOK sind `< min`; Rest Sonderwerte/Inband |
| **H2**  | NOK durch Drehmoment-**Überschreitung** (> max)                      | **verworfen**                                             | 0 Zeilen `> max` in A und B                                           |
| **H3**  | Falsch freigegeben (außerhalb Grenzen, aber OK)                            | **verworfen**                                             | 0 Zeilen                                                                |
| **H4**  | Inverse Kopplung: Drehmoment↔Winkel (großer Winkel bei kleinem Moment)    | **bestätigt innerhalb Stelle; global Scheinkorrelation** | r je Stelle FS-9/10/11 ≈ −0,95; global +0,60 (Simpson)                |
| **H5**  | Winkel-Überlauf (999,99) ⇔ Drehmoment-Unterschreitung (durchgedreht)      | **bestätigt**                                            | 88,8 % (A) / 94,5 % (B) der Überläufe mit `torque<min`              |
| **H6**  | NOK ist stellenabhängig (Hotspots)                                         | **bestätigt**                                            | χ²≈368 (df 9); A-FS-7 3,4 %, FS-9/10/11 = 0 %                        |
| **H7**  | NOK ist variantenabhängig                                                  | **nicht belastbar**                                       | Spitzen nur bei n≤250; nicht batchübergreifend                        |
| **H8**  | NOK clustert auf Werkstückträger                                          | **schwach bestätigt**                                    | Spanne 0–3,7 %; Träger `230` in A **und** B auffällig        |
| **H9**  | NOK hat Zeitabhängigkeit (Tag/Stunde)                                      | **nur in A bestätigt**                                   | A früh im Monat hoch (bis 6,7 %), spät 0,4 %; B flach                 |
| **H10** | Fehler innerhalb eines Produkts korrelieren (gemeinsame Ursache)            | **bestätigt**                                            | 232 Produkte mit ≥2 NOK vs. 60 erwartet (×3,9); Überdispersion 1,64  |
| **H11** | „Nacharbeit ohne Mess-Grund" ist ein eigener Modus                         | **bestätigt (selten)**                                   | A 12, B 0                                                               |
| **H12** | Winkel-NOK ohne Drehmoment-NOK ist ein eigener Modus                        | **bestätigt (selten)**                                   | A 39 (nur A-FS-7), B 0                                                  |
| **H13** | Überlauf-`999,99`/`99,99`/`0,0` sind **Überlaufcodes**, kein Datenmüll | **bestätigt** | nur Erstversuch, immer NOK, Partnerzeile immer Normalwert |

---

## 4. Detailbefunde je Hypothese

### H1/H2/H3 – Drehmoment-Fehlermodus

Klassifikation aller Erstversuche (Status 10):

| Klasse              |     A (n=29.260) |     B (n=14.980) |
| ------------------- | ---------------: | ---------------: |
| `torque < min`    |     506 (1,73 %) |     160 (1,07 %) |
| innerhalb           | 28.710 (98,12 %) | 14.792 (98,74 %) |
| `torque > max`    |      **0** |      **0** |
| Überlauf `99,99` |               14 |               15 |
| Null `0,0`        |               30 |               13 |

Crosstab `torque_status` × Richtung (NOK gesamt A=612, B=194):

- A NOK = 506 (unter min) + 14 (99,99) + 30 (0,0) + **62 (innerhalb!)**
- B NOK = 160 + 15 + 13 + **6 (innerhalb)**
- Defizit `min − actual` bei NOK: A Median **54,7 Nm**, B Median **10,16 Nm** → in B sind die Drehmoment-Fehler milder.
- **Kein Über-Modus** (0 Zeilen), **keine falsch freigegebenen Zeilen** (0).

**Bewertung:** H1 ist der **Hauptpfad**, aber nicht die alleinige Erklärung. Die 62/6 „NOK trotz Drehmoment im Band" sind erklärungsbedürftig (teils winkelgetrieben; siehe H12/Überlauf).

### H4/H5 – Winkel ↔ Drehmoment

- **Pearson r (global, gültige Werte):** A **+0,604**, B **+0,443**.
- **Je Schraubstelle:** durchweg **negativ oder ≈0** – FS-9/10/11 ≈ **−0,95**, FS-7 −0,47/−0,29, FS-13/21/22/23/24 ≈ −0,3…0.
- Kovarianz-Zerlegung: **zwischen** Stellen +832/+543, **innerhalb** Stellen −3,6/−3,8 → die positive Gesamtkorrelation ist ein **Simpson-Artefakt**.
- **Bei `torque<min`:** Winkel-Median **999,99** (A); Anteil `angle>angle_max` **79,3 %** (A) / 69,9 % (B); ohne Überlaufwerte bleibt der Winkel erhöht (Median A 100,9° vs. 79,7° bei OK).
- **Winkel-Überlauf (≥999,99):** A 418, B 73 – **100 % NOK**, Drehmoment-Median 10,7 (A) / 30,2 (B); 88,8 %/94,5 % mit `torque<min`.
- **NOK-Quadranten** (Drehmoment vs. min × Winkel vs. max):

|         | `t<min & a>max` | `t<min & a≤max` | `t≥min & a>max` | `t≥min & a≤max` |
| ------- | ----------------: | -----------------: | -----------------: | ------------------: |
| A (612) |     **425** |                111 |                 52 |                  24 |
| B (194) |     **121** |                 52 |                  9 |                  12 |

**Bewertung:** H5 bestätigt. H4 gilt **innerhalb** einer Stelle (inverse Kopplung), global nur scheinbar positiv. Dominanter Fehlerpfad: **„nicht gefasst / durchgedreht" = kleines Drehmoment + großer/überlaufender Winkel**.

### H6–H10 – Prozessfaktoren

- **Stelle (H6, bestätigt):** kombiniert A+B NOK-Rate: A-FS-7 **3,4 %**, A-FS-23/24 je 2,6 %; **A-FS-9/10/11 = 0 %**; χ²≈368,5.
- **Variante (H7, unsicher):** Spitzen (z. B. 8–10 %) nur bei n≤250 und fast nur in A → nicht belastbar.
- **Träger (H8, schwach):** Spanne 0–3,7 %, Median 1,8 %; **Träger `230` in A (3,0 %) und B (5,0 %) konsistent auffällig**.
- **Zeit (H9, nur A):** A je Tag 0,4 %–6,7 % (früh hoch, spät niedrig), Stunde Peak 08–12 h; B flach 1,0–1,9 %. Konfundiert mit Losgröße/Batch.
- **Produkt-Clustering (H10, bestätigt):** #NOK je Produkt beobachtet {0:3887, 1:305, 2:205, 3:19, 4:6, 5:2} vs. Binomial-Erwartung {0:3681, 1:683, 2:57, 3:2,8}. **≥2 NOK: 232 vs. 60 erwartet (×3,9)**, Überdispersion 1,64.
- **Nacharbeit (H6-Variante):** spiegelt H1 – Top-Stellen = NOK-Top-Stellen; A-FS-9/10/11 = 0.

### H11/H12/H13 – Sonderfälle

- **Winkel-NOK ohne Drehmoment-NOK (H12):** A **39**, B **0**; **ausschließlich `A-FS-7`** (Station 50), `plc_status=I`, Winkel **unter** `angle_min` (Abstand 0,02–3,33°, Median 0,47°). Formal **kein NOK** (weil `plc_status=I`).
- **Nacharbeit ohne Mess-NOK (H11):** A **12**, B **0**; `attempt_count=2`, Torque **und** Winkel im Band (A-FS-7/8/13). Grund in den Spalten nicht sichtbar.
- **Überlaufwerte (H13):** `999,99` (A 418 / B 73), 200–999° (47/51), `99,99` (14/15), `0,0` (30/13). **Alle nur Erstversuch, alle NOK, Partnerzeile (status 00) in 100 % Normalwert.** Laut Auftraggeber (2026-11-27) sind `999,99`/`99,99` **Überlaufcodes** (größte darstellbare Zahl = „sehr weit gedreht", `0,0` = kein Moment) → als **eigene Fehlermodi** führen, nicht verwerfen.
- **Doppelte Sequenz:** A 30 (3 Produkte × 10 Stellen, `sequence_number=3`), B **0**.

**Batch-Vorkommen:** Nur H13 (Überlauf) tritt in **beiden** Lieferungen auf; H11/H12/Doppelsequenz **nur in A**.

---

## 5. Abgeleitetes Fehlermodell (beobachtete „Modi")

| Modus                                   | Kennzeichen                                           |      A |      B | Deutung (Hypothese)                          |
| --------------------------------------- | ----------------------------------------------------- | -----: | -----: | -------------------------------------------- |
| **M0 OK**                         | `attempt=1`, Drehmoment+Winkel im Band, keine Marke | 28.648 | 14.786 | gut                                          |
| **M1 Durchgedreht**               | `torque<min` **und** `angle>angle_max`      |    425 |    121 | Gewinde nicht gefasst / Schraube dreht durch |
| **M2 Unterschreitung**            | `torque<min`, Winkel ≤ max                         |    111 |     52 | zu wenig Anzug ohne Weglaufen                |
| **M3 Sensor-/Überlauf**          | `torque=0,0` oder `99,99`                         |     44 |     28 | Messausfall/Überlauf-Marke                  |
| **M4 Winkel-getrieben**           | `torque≥min`, `angle>angle_max`                  |     52 |      9 | Winkelverletzung bei ok Drehmoment           |
| **M5 Winkel-Unterschreitung** | `angle<angle_min`, `plc_status=I` | 39 | 0 | Grenzwert knapp verfehlt, formal kein NOK → **Warnung** (kein Alarm) |
| **M6 Nacharbeit ohne Mess-Grund** | `attempt=2`, alles im Band                          |     12 |      0 | manueller/fremder Auslöser                  |
| **M7 Doppelsequenz**              | `sequence=3/4`                                      |     30 |      0 | zweiter Durchlauf/Artefakt                   |

---

## 6. Live-Monitoring: messbare Indikatoren (Vorschlag)

Damit „gut/schlecht" **live** verfolgbar wird, auf den **Erstversuch** abzielen und je Stelle/Zeitfenster verdichten:

1. **Drehmoment-Indikator:** `torque_actual − torque_min` (<0 = Unterschreitung) und `torque_actual / torque_max`.
2. **Winkel-Indikator:** `angle_actual` gegen `[angle_min, angle_max]`, plus **Überlauf-Flag** (`≥999,99` / 200–999°).
3. **Kombinierter Modus-Klassifikator** M0–M4 (siehe §5) → direkt „gut/schlecht" je Zeile.
4. **Kennzahl je Stelle/Zeitraum:** NOKfalls-Rate, Nacharbeit-Rate, FTTQ vs. **rollierende Referenz**; **Mindestfallzahl** beachten.
5. **Produkt-Cluster-Warnung (H10):** steigt die NOK-Zahl innerhalb eines Produkts, ist das ein stärkeres Signal als eine Einzelzeile.
6. **Träger-Monitor (H8):** NOK-Rate je Träger, verdächtige Träger gezielt beobachten.
7. **Winkel-Drift (aus `Second_Analysis.md`):** Median-Winkel je Stelle über Zeit – Frühsignal für Prozessverschiebung ohne NOK.

**Achtung Alarm-Hygiene:** Wegen Produkt-Clustering und Stellen-Hotspots **nicht je Zeile** alarmieren, sondern **gebündelt** je Stelle/Träger/Zeitfenster (Design-Guideline §12).

---

## 7. Widersprüche und Überraschungen

- **Global + stumpf irreführend:** die positive Gesamt-Korrelation Torque↔Winkel ist ein Simpson-Artefakt; **immer je Stelle** auswerten.
- **NOK, obwohl Drehmoment im Band (A 62 / B 6):** widerspricht dem reinen „Sollmoment nicht erreicht"-Bild → Winkel- bzw. Überlauf-getrieben.
- **B-Defizite viel kleiner (Median 10,2 vs. 54,7 Nm):** der NOK-Charakter unterscheidet sich zwischen den Batches.
- **Mehrere A-Sonderfälle fehlen in B** (Winkel-NOK ohne Torque-NOK, Nacharbeit ohne Mess-Grund, Doppelsequenz) → nicht als feste Regel kodieren.

---

## 8. Offene Hypothesen (mit diesen Daten nicht entscheidbar)

1. ~~Sind **999,99 / 99,99 / 0,0** definierte Sensor-/Überlaufcodes?~~ **Geklärt (2026-11-27):** ja, Überlaufcodes (größte darstellbare Zahl), nicht Sensorfehler.
2. Ist der **Produkt-Cluster-Effekt (H10)** ursächlich bauteil-/trägerbezogen oder ein Nachbearbeitungs-Artefakt (mehrere Stellen desselben Teils werden nacheinander nachgezogen)?
3. Erklärt die **Losgröße** den A-Zeit-Trend (H9)?
4. Ist **Träger `230`** (H8) ein realer Werkzeug-/Aufnahmeeffekt?
5. Ist die **Winkelverschiebung** zwischen A und B (siehe `Second_Analysis.md`) gewollter Prozesseingriff?

---

## 9. Rückfragen an den Auftraggeber

1. **Verständnis „live":** Meint „live verfolgen" **inkrementelle** Auswertung je Welle/Los mit Referenzvergleich und Alarmen (Aufgabenstellung), oder echten **Sensor-Stream** in Echtzeit? Bisher deckt das Gerüst nur Ersteres ab.
2. **Ziel der Klassifikation:** Soll „gut/schlecht" **je Einzelverschraubung** (Zeile) oder **je Stelle/Zeitfenster** (Kennzahl) beurteilt werden? Wir schlagen beides vor – verbindliche Leitgröße wäre hilfreich.
3. **Sind die Daten synthetisch?** Das beeinflusst, wie stark Muster (z. B. Träger `230`) generalisierbar sind.
4. ~~**Sentinel-Bedeutung:** Sind `999,99`/`99,99`/`0,0` offiziell als Fehl-/Überlaufcodes bestätigt?~~ **Geklärt:** ja, Überlaufcodes.
5. ~~**Winkel bei `plc_status=I`:** Soll ein Winkel-Grenzwertverstoß (M5, 39 Fälle) **alarmrelevant** sein?~~ **Geklärt:** als **Warnung** darstellen, kein Alarm.
6. **Gewichtung produktintern:** Soll ein Produkt mit ≥2 NOK automatisch einen **Alarm** auslösen (Clusterregel, H10)?
7. **Wellen 2/3:** Kommen sie, damit die Hypothesen kreuzvalidiert werden können?
