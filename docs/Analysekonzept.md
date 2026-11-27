# Analysekonzept – deterministische, request-getriebene Auswertung

**Erstellt:** 2026-11-27
**Bezug:** `docs/04_Finale_Hackathon_Aufgabe.md` (Kennzahlen, Zeitanalyse, Referenzvergleich, persistente Alarme), `docs/Hypothesen.md` (Fehlermodell M0–M7)
**Status:** Konzept/Architektur – **bewusst ohne Implementierung**. Beschreibt, wie das Backend die vorhandenen bzw. neu hochgeladenen Daten bei Frontend-Anfragen **deterministisch** analysiert.

---

## TL;DR

- **Grundprinzip:** Das Frontend **rechnet nicht** – es fragt an. Das Backend wertet **bei jeder Anfrage deterministisch** aus den persistierten Tabellen (`schraubvorgaenge`, `schraubfaelle`, `produkte`, `…konfigurationen`) aus. Gleiche Daten + gleiche Parameter + gleiche Regelwerk-Version ⇒ **gleiches Ergebnis**.
- **Kein ML/LLM in der Entscheidung:** „gut/schlecht" und „Korrelation" entstehen aus einem **festen, versionierten Regel- und Korrelationskatalog** (reine Funktionen), nicht aus gelernten Modellen.
- **4 Stufen:** (1) Merkmale/Plausibilisierung → (2) Klassifikation gut/schlecht (Modi M0–M7) → (3) Kennzahlen je Gruppe/Zeit → (4) Auffälligkeits- und Korrelationsregeln mit daten-interner Vergleichsbasis.
- **Datenumfang/„Referenz":** Standard = **alle vorhandenen Daten**; „Referenzwert" = dieselbe Kennzahl über diesen Datenbestand (keine extra August-Baseline). Zeitraum-Filter optional später. Überlaufwerte (`999,99`/`99,99`/`0,0`) sind **echte Überlaufcodes**.
- **Zwei Pfade:** **Lesepfad** (Analyse on-the-fly für die Anzeige) und **Schreibpfad** (Regelwerk → persistente Alarme, ausgelöst durch Import/Button, gebündelt & dedupliziert).
- **Schichten bleiben sauber:** `api/` (Router, nur Parameter) → `services/analyse/` (Regelwerk, pure Logik) → `repositories/` (SQL-Aggregate) → `schemas/` (Pydantic `response_model`).

---

## 1. Ziel und Leitprinzipien

1. **Deterministisch:** reproduzierbare, erklärbare Entscheidungen; identische Eingabe ⇒ identische Ausgabe. Keine Zufallsquellen, keine implizite „Jetzt"-Zeit, keine lernenden Modelle.
2. **Request-getrieben:** Auswertung erfolgt bei der Anfrage; die DB ist die einzige Wahrheit.
3. **Fachlogik nur im Backend** (AGENTS): Frontend filtert/zeigt nur, entscheidet nichts.
4. **Nachvollziehbarkeit:** Jede Kennzahl liefert Wert, Fallzahl, Zeitraum, Referenz (AGENTS). Jede Auffälligkeit nennt Regel-ID, Beobachtung, Referenz, Begründung – **Beobachtung und Interpretation getrennt**.
5. **Verlustfrei/unkorrigiert:** Widersprüche und Sonderwerte werden nicht „geglättet", nur markiert (vgl. Import).
6. **Übersichtlichkeit:** Ergebnisse aggregiert je Dimension (Stelle/Station/Variante/Träger/Zeit/Produkt), mit verdichtbaren Detail-Drilldowns.

---

## 2. Ist-Zustand (bereits vorhanden)

| Baustein | Vorhanden | Relevanz für Analyse |
|---|---|---|
| `schraubvorgaenge` (status, sps_status, versuchsanzahl, drehmoment_ist_nm, drehmoment_status, winkel_ist_grad, winkel_status, konfiguration_id, ingestion_batch) | ✅ | Rohwerte je Zeile |
| `schraubstellen_konfigurationen` (drehmoment_min/max, winkel_min/max, station, position, beschreibung) | ✅ | **Grenzwerte je Stelle** für Merkmale/Regeln |
| `schraubfaelle` (ist_fttq, ist_nacharbeit, ist_nok_erstversuch) | ✅ | bereits abgeleitete Kennzahl-Flags |
| `produkte` (variante, träger, produktionszeitpunkt) | ✅ | Zeit- und Gruppendimensionen |
| `alarme` (kontext, kennzahl, aktueller_wert, referenzwert, fallzahl, beobachtung, interpretation, mögliche_einflussfaktoren) | ✅ | Zielschreibe für den Regelkatalog |
| `importlaeufe` | ✅ | Datenstand/Wellen über Zeit |
| **Analyse-Services / -Endpunkte** | ❌ | **Gegenstand dieses Konzepts** |

---

## 3. Zielarchitektur (Schichten)

```
backend/app/
├── api/                      # Router: nur Parameter + response_model, KEINE Logik/Queries
│   ├── kennzahlen.py   ├── verlauf.py      ├── auffaelligkeiten.py
│   ├── korrelationen.py ├── schraubstellen.py ├── gruppen.py
│   ├── datenstand.py   ├── schraubfaelle.py └── regelwerk.py
├── services/
│   └── analyse/
│       ├── merkmale.py         # Stufe 1: Fehler-/Plausibilisierungsmerkmale
│       ├── klassifikation.py   # Stufe 2: Modi M0–M7 (gut/schlecht)
│       ├── kennzahlen.py       # Stufe 3: FTTQ/NOK/Nacharbeit/Verteilungen
│       ├── referenz.py         # Referenzfenster + Vergleich (Delta, z-Test)
│       ├── auffaelligkeiten.py # Stufe 4a: Anomalie-Regelkatalog
│       ├── korrelationen.py    # Stufe 4b: fester Korrelationskatalog
│       └── regelwerk.py        # Version, Parameter, Schweregrad-Mapping
├── repositories/
│   ├── schraubdaten_repository.py (vorhanden, Import)
│   └── analyse_repository.py      # SQL-Aggregate/Filter (nur lesend)
├── schemas/analyse.py          # Pydantic-Modelle aller Antworten
└── models/ (vorhanden + alarm.py)
```

- **Router** nehmen nur Filter/Parameter entgegen, rufen **einen** Analyse-Service und geben `response_model` zurück.
- **Services/analyse** sind **reine Funktionen** (Eingabe: Datenzeilen/Aggregate + Parameter + Regelwerk-Version; Ausgabe: Ergebnisobjekte). Kein DB-Zugriff in der Regel-Logik → direkt unit-testbar.
- **Repositories** kapseln alle SQL-Aggregate (Filter, GROUP BY, Fensterfunktionen).

---

## 4. Das deterministische Modell (4 Stufen)

### Stufe 0 – Datenumfang und „Referenz" (Vergleichsbasis)
- **Standard-Umfang = der gesamte vorhandene Datenbestand** (alle importierten Wellen/Batches). Es gibt **keine künstliche August-Baseline**.
- **Optionaler Zeitraum-Filter** (Frontend → API-Parameter) grenzt den Umfang ein; das ist der einzige „Scope"-Schalter.
- **„Referenzwert"** (AGENTS-Pflicht in jeder Kennzahl) = dieselbe Kennzahl über **den gewählten Datenumfang** (bzw. dessen Komplement, wenn ein Teilfenster gegen den Rest gestellt wird). Er ist damit **datenselbst-berechnet**, nicht vorgegeben.
- **Veränderungs-/Auffälligkeitserkennung** = Teilfenster/Gruppe gegen diese daten-interne Vergleichsbasis (Delta + Signifikanz), rein deterministisch.

### Stufe 1 – Merkmale und Plausibilisierung *(pure, je Schraubvorgang)*
Aus beiden Zeilen eines Schraubfalls + Konfiguration werden feste Merkmale gebildet:
- `drehmoment_abweichung = drehmoment_ist − drehmoment_min` (negativ = Unterschreitung).
- `drehmoment_richtung ∈ {unter, innerhalb, ueber}`; `winkel_richtung ∈ {unter, innerhalb, ueber}`.
- **Überlaufmarken** deterministisch erkannt (Grenzen konfigurierbar, z. B. 3 Vorkommastellen → max. 999,99): `ist_ueberlauf_winkel` (999,99 = „sehr weit gedreht / Messbereich überschritten"), `ist_ueberlauf_drehmoment` (99,99 analog), `ist_kein_moment` (0,0). Sie werden **markiert, nicht entfernt**.
- `versuchsanzahl`, `sps_status`, `drehmoment_status`, `winkel_status`, `sequenznummer`.

### Stufe 2 – Klassifikation „gut/schlecht" *(pure)*
Eine **reine Funktion** `klassifiziere(merkmale) → Qualitaetsklasse` bildet die in `docs/Hypothesen.md` belegten Modi ab:

| Klasse | Regel (deterministisch) |
|---|---|
| `OK` | Drehmoment **und** Winkel innerhalb, keine Marke, `versuchsanzahl=1`, `sps_status=I` |
| `NOK_DREHMOMENT_UNTEN` | `drehmoment_ist < min`, kein Überlauf |
| `NOK_DURCHGEDREHT` | `drehmoment_ist < min` **und** `winkel_ist > max` |
| `NOK_WINKEL` | Drehmoment ok, `winkel_ist` außerhalb |
| `NOK_UEBERLAUF` | Überlaufmarke (`999,99` Winkel bzw. `99,99` Drehmoment) bzw. `0,0` (kein Moment) |
| `NACHARBEIT_OHNE_MESSNOK` | `versuchsanzahl>1`, alles im Band |
| `WINKELGRENZE_OHNE_NOK` | Winkel außerhalb, aber `sps_status=I` (M5) → **Schweregrad „Warnung"**, kein Alarm |

Die Klasse ist **rein regelbasiert**, gibt es pro Zeile genau einmal → keine Ambiguität. Priorisierte Regelreihenfolge fest definieren (deterministische Auswertung).

**Bewertungsebene (beides, bestätigt):** Die Zeilenklasse liefert „gut/schlecht **je Verschraubung**"; die Kennzahlen/Regeln liefern „gut/schlecht **je Stelle/Zeitfenster**" (Alarmbasis).

### Stufe 3 – Kennzahlen *(pure + SQL-Aggregat)*
Je Gruppe (Stelle/Station/Variante/Träger/Zeitfenster/Produkt):
- **FTTQ, Nacharbeit-, NOK-Rate** (Basis Erstversuche), Fallzahl `n`.
- **Verteilungen** Drehmoment/Winkel: Mittel, Median, Streuung, Min/Max – **Sentinelwerte ausgeschlossen** (per Merkmals-Flag).
- **Modus-Verteilung** (Anteile M0–M7).
- Jede Kennzahl trägt **Wert, Fallzahl, Zeitraum, Referenzwert** (AGENTS-Pflicht); der Referenzwert kommt aus dem **gesamten Datenumfang/Zeitfenster** (siehe Stufe 0).

### Stufe 4a – Auffälligkeits-Regelkatalog *(pure, versioniert)*
Das **Regelwerk ist fachlich vorgegeben und datengetrieben**: Die Anwendung kodiert nur die **Methodik**, keine eigenen Schwellen. **Grenzwerte stammen aus den Daten** (`schraubstellen_konfigurationen`), **Referenzwerte werden aus dem Datenbestand berechnet** (Stufe 0/3). Fester Satz deterministischer Detektoren, jeder mit `id`, `eingaben`, `verfahren`, `schweregrad-mapping`:

| Regel | Typ | Beispielhafte deterministische Bedingung |
|---|---|---|
| R-SCHWELLE | Absolutschwelle | NOK-Rate einer Stelle über daten-interner Vergleichsbasis |
| R-REFERENZ | Delta vs. Vergleichsbasis | Gruppen-/Bereichs-Kennzahl weicht von der daten-internen Vergleichsbasis ab (Δ relativ & absolut) |
| R-SIGNIFIKANZ | Zweiproportionstest | z > 1,96 **und** n ≥ n_min |
| R-TREND | Zeitreihe | Steigung der NOK-Rate über K Fenster ungleich 0 (Vorzeichen + Größe) |
| R-CLUSTER | Überdispersion | Produkte mit ≥2 NOK > Erwartung × Faktor (Hypothese H10) |
| R-HOTSPOT | Stellenvergleich | Stelle signifikant über Gesamt-NOK-Rate |
| R-UEBERLAUF | Überlaufhäufung | Anteil Überlaufzeilen (999,99/99,99/0,0) einer Stelle > Schwelle |

Jeder Treffer liefert **Beobachtung (Zahlen), Referenzwert, Fallzahl, Begründungstext, mögliche Einflussfaktoren** und ein **deterministisches Schweregrad-Mapping** (`Normal/Information/Warnung/Kritisch/Unbekannt`); z. B. ein Winkel-Grenzverstoß ohne NOK (M5) → **Warnung**.

### Stufe 4b – Korrelations-Katalog *(fix, vordefiniert)*
**Keine freie Korrelationssuche** (sonst Daten-Dredging, nicht deterministisch/erklärbar). Stattdessen ein **geschlossener Katalog** aus `docs/Hypothesen.md`:

| ID | Verfahren | Guardrail |
|---|---|---|
| K1 | Torque↔Winkel **je Schraubstelle** (Pearson/Spearman) | Sentinel ausschließen; **Simpson-Hinweis** (nie über Stellen mitteln) |
| K2 | NOK-Rate ↔ Zeit (Trend) | Mindestfensterzahl |
| K3 | NOK ↔ Stelle (χ² gegen Gleichverteilung) | n_min je Zelle |
| K4 | NOK ↔ Träger (χ²) | n_min je Träger |
| K5 | Fehler-Clustering je Produkt (Überdispersion) | Binomial-Vergleich |
| K6 | Winkel-/Drehmoment-Drift je Stelle über Zeit | Median je Fenster |

Jede Korrelationsantwort enthält Koeffizient, Fallzahl und den festen Hinweis **„Korrelation ≠ Kausalität"**.

---

## 5. Request-getriebener Ablauf (Datenfluss)

```mermaid
flowchart LR
  F[Frontend-Anfrage\nFilter + Zeitraum] --> API[api/-Router\nPydantic-Validierung]
  API --> SV[services/analyse\nOrchestrierung]
  SV --> REPO[analyse_repository\nSQL-Filter & Aggregation]
  REPO --> DB[(SQLite\ndatabase.db)]
  DB --> REPO --> SV
  SV --> ST1[Stufe1 Merkmale\n+ Plausibilisierung]
  ST1 --> ST2[Stufe2 Klassifikation M0-M7]
  ST2 --> ST3[Stufe3 Kennzahlen\n+ Referenzvergleich]
  ST3 --> ST4[Stufe4a Regeln\n+ 4b Korrelationen]
  ST4 --> SCHEMA[Pydantic response_model]
  SCHEMA --> F
  RW[Regelwerk-Version] -. stempelt .-> ST3
  RW -. stempelt .-> ST4
```

**Schreibpfad (Alarme) getrennt:** Auslöser = Import („Eingang verarbeiten") oder expliziter Button. Ablauf: Regelkatalog ausführen → Treffer **bündeln/deduplizieren** (AGENTS: keine Alarm-Flut) → `alarme`-Zeilen persistieren. Die UI **liest** Alarme aus der Tabelle, statt sie pro Anfrage neu zu erzeugen.

---

## 6. API-Kontrakt (Vorschlag, deutsch, plural, nur lesend)

| Endpunkt | Zweck | Wesentliche Parameter |
|---|---|---|
| `GET /kennzahlen` | FTTQ/NOK/Nacharbeit + Verteilungen | `zeitraum`, `schraubstelle`, `variante`, `traeger`, `batch`, `gruppe_nach` |
| `GET /verlauf` | Zeitreihen je Kennzahl/Stelle | `kennzahl`, `schraubstelle`, `intervall` (Tag/Woche), `zeitraum` |
| `GET /auffaelligkeiten` | Liste (on-the-fly Regelkatalog) | Filter wie oben, `schweregrad`, `regel_id` |
| `GET /auffaelligkeiten/{id}` | Detail (Beobachtung/Referenz/Begründung) | — |
| `GET /korrelationen` | fester Katalog K1–K6 | `katalog_id`, Filter |
| `GET /schraubstellen`, `/stationen`, `/varianten`, `/werkstuecktraeger`, `/prozessgruppen` | Gruppenvergleich | Filter |
| `GET /schraubfaelle` | Drilldown (paginiert) | Filter, `seite`, `sortierung` |
| `GET /datenstand` | Wellen/Importe **über Zeit** | — |
| `GET /regelwerk` | Methodik-/Regelkatalog (datengetrieben) + Version (Transparenz) | — |

Jeder Endpunkt: `response_model`, leere Ergebnismenge → definierte **Leerantwort** (kein Fehler), Fehler → verständliche Meldung ohne Stacktrace (Design-Guideline §14).

### „Schema über Zeit" = **Kennzahlen-Verlauf** (geklärt)
Maßgeblich ist **`GET /verlauf`**: Kennzahlen über die Zeit, z. B. FTTQ/NOK-Rate einer Stelle/Variante bzw. **über alle Bauteile**, je Intervall (Tag/Woche). `GET /datenstand` (welche Wellen wann importiert) und `GET /regelwerk` (Methodik-Version) bleiben ergänzend für Nachvollziehbarkeit.

### Alarme im Frontend (geklärt)
Alarme werden **beim Import** erzeugt und persistiert; die UI zeigt sie als **Alarmübersicht-Tabelle** (Titel, Schweregrad, Status, erkannt_am, Kontext, Kennzahl, Wert/Referenz, Fallzahl) + Detailseite – exakt das `alarme`-Schema und Design-Guideline §12.

---

## 7. Persistenz vs. On-the-fly und Caching

- **Lesepfad = on-the-fly** aus der DB (Determinismus vorausgesetzt). Bei ~88 k Zeilen ist das unkritisch.
- **Cache-Schlüssel** = Hash aus `(Filter-Parameter, Datenstand-Version, Regelwerk-Version)`. Die Analyse ist damit **cachebar** (z. B. HTTP `ETag`), ohne die Determinismusgarantie zu brechen.
- **Invalidierung** ausschließlich bei Datenänderung (Import) oder Regelwerk-Versionswechsel.
- **Optional materialisieren:** `analyse_snapshots` (verdichtete Kennzahlen je Import) nur, falls Performance es später verlangt. **Kein Muss**, da Neuberechnung deterministisch ist.
- **Alarme** bleiben **persistent** (Aufgabenstellung) – sie sind der einzige Schreibpfad der Analyse.

---

## 8. Determinismus und Reproduzierbarkeit

1. **Keine Zufallsquellen**, kein `random`, kein implizites „jetzt": Zeit nur über expliziten `zeitraum`/`as_of`.
2. **Feste Reihenfolge** bei Sortierung/Ties (z. B. sekundär nach `id`).
3. **Rundungs-/Vergleichsregeln** zentral definiert (z. B. auf 2 Dezimalstellen, konsistente Operatoren `<`/`≤`).
4. **Regelwerk-Version** (SemVer) stempelt jede Analyseantwort und jeden Alarm → alte Ergebnisse bleiben erklärbar.
5. **Golden-Tests:** feste Fixture-Daten + fester Param → erwartetes Ergebnis; Regressionsschutz.
6. Gleiches Ergebnis für identische `(DB-Stand, Parameter, Regelwerk-Version)`.

---

## 9. Umgang mit Überlaufwerten

- **Bestätigt (Auftraggeber):** `999,99` (Winkel) und `99,99` (Drehmoment) sind **Überlaufcodes** – die größte darstellbare Zahl bei begrenzter Stellenzahl. `999,99` bedeutet faktisch „sehr weit gedreht / Messbereich überschritten", `99,99` analog beim Drehmoment; `0,0` = **kein Moment aufgebaut**. Es sind damit **echte Überlauf-Anzeigen**, keine Sensorfehler.
- Sie werden in Stufe 1 **markiert**, **nicht entfernt**, und als **eigene Klasse `NOK_UEBERLAUF` / Regel R-UEBERLAUF** geführt.
- Für Kennzahlen der „Normalpopulation" (Mittel/Median/Streuung) bleiben sie **außen vor**; die Überlauf-*Häufigkeit* je Stelle ist zugleich eine eigene Auffälligkeit.
- **Nie verwerfen** – Rohzeilen bleiben vollständig in `schraubdaten_rohzeilen`.

---

## 10. Performance

- **Push-down:** Filter und Aggregation (COUNT/GROUP BY/MIN/MAX) in SQL (`analyse_repository`), nicht in Python über alle Zeilen.
- Nutzung vorhandener Indizes (`produktionszeitpunkt`, FK-Indizes); ggf. zusätzlicher Index auf (`schraubstelle_id`, `produktionszeitpunkt`).
- Klassifikation/Regeln (Stufe 2/4) laufen in Python – aber nur über die bereits gefilterte Ergebnismenge.
- Pagination für Drilldowns; Aggregat-Endpunkte liefern verdichtete Werte.

---

## 11. Erweiterbarkeit

- **Neue Datenwelle:** kein Codeänderung – Import ergänzt `ingestion_batch`; Referenz-/Zeitfenster-Logik greift automatisch.
- **Neue Regel/Korrelation:** Eintrag im versionierten Katalog (id, Parameter, Schweregrad-Mapping) – kein Umbau der Architektur.
- **Neue Dimension:** neue Gruppierung im Repository + Schema.

---

## 12. Bewusste Nicht-Entscheidungen

- **Kein ML/LLM** als Entscheider (nur deterministisches Regelwerk). LLM maximal zur **Textformulierung** von Begründungen – nicht zur Bewertung (optional, kennzeichnen).
- **Keine Fachlogik im Frontend** (Filter ersetzen keine Backend-Logik).
- **Keine app-eigenen Schwellen/Grenzwerte:** Grenzwerte kommen aus den Daten (`schraubstellen_konfigurationen`), Vergleichswerte werden aus den Daten berechnet.
- **Keine freie Korrelationssuche** (Erklärbarkeit/Konsistenz).
- **Keine nachträgliche Datenkorrektur** an Widersprüchen/Sentinels.

---

## 13. Entscheidungen (aus Rückmeldung) und Rest-Offenes

**Geklärt:**
1. **„Schema über Zeit"** = **Kennzahlen-Verlauf** (`GET /verlauf`: FTTQ/NOK einer Stelle/Variante bzw. aller Bauteile über die Zeit).
2. **Bewertungsebene** = **beides** (je Verschraubung **und** je Stelle/Zeitfenster).
3. **Datenumfang/„Referenz"** = **alle vorhandenen Daten**; Referenzwert daten-intern berechnet; Zeitraum-Filter optional später (Frontend → API).
4. **Alarm-Auslösung** = **beim Import**; Anzeige als **Alarmübersicht-Tabelle** + Detail.
5. **Regelwerk** = **fachlich vorgegeben & datengetrieben**; App kodiert nur die Methodik.
6. **Überlaufwerte** = `999,99`/`99,99` sind **Überlaufcodes**, `0,0` = kein Moment.
7. **Winkelverstoß bei `sps_status=I` (M5)** = **Warnung**, kein Alarm.

**Rest-Offenes:**
- **Alarm-Tabelle Spalten**: Vorschlag = Titel, Schweregrad, Status, erkannt_am, Kontext, Kennzahl, aktueller Wert, Referenzwert, Fallzahl, Begründung (= `alarme`-Schema/Design-Guideline §12) – passt das?
- **Wellen 2/3**: sobald vorhanden, werden Regeln/Referenz automatisch neu über alle Daten berechnet – keine Konfiguration nötig.

---

## 14. Umsetzungsstand (2026-11-27)

Das Konzept ist in Backend und Frontend umgesetzt. Abweichungen und Präzisierungen gegenüber §§ 4–7:

| Thema | Umsetzung |
|---|---|
| Schichten | `api/` (nur Parameter) → `services/analyse_service.py`, `services/alarm_service.py` → `services/analyse/` (reine Funktionen: `merkmale`, `klassifikation`, `kennzahlen`, `referenz`, `auffaelligkeiten`, `korrelationen`, `statistik`, `regelwerk`) → `repositories/analyse_repository.py`, `alarm_repository.py` |
| Cache (§7) | Stufe 1+2 werden je Datenstand einmal berechnet und im Speicher gehalten (Schlüssel: Datenbank, Datenstand-Version, Regelwerk-Version); Stufe 3+4 je Anfrage neu. Statt SQL-Push-down je Anfrage wird im Speicher gefiltert (~44 k Erstversuche). |
| Vergleichsbasis | Parameter `basis`: `gesamt` (Standard laut §13), `rest` (Komplement), `vorher` (alle Daten vor dem Fenster, rollierend), `historisch` (August). |
| Überlauf 99,99 | Nur Überlaufcode, wenn der Wert über dem Maximum der Stelle liegt (an Stellen mit Band um 100 Nm ist 99,99 ein Messwert). |
| Klassen | Ergänzt um `NOK_DREHMOMENT_OBEN`, `NOK_OHNE_MESSGRUND`, `DOPPELSEQUENZ` (M7), damit jede Zeile genau eine Klasse erhält. |
| Signifikanz | p < 0,05 → Warnung, p < 0,001 → Kritisch; für Varianten und Werkstückträger Bonferroni-korrigiert (viele kleine Gruppen); Verbesserungen dort ohne Alarm. Mindestfallzahl 100 und ≥ 5 erwartete Ereignisse, sonst `Unbekannt`. |
| Regeln | R-SIGNIFIKANZ ist Prüfverfahren innerhalb von R-REFERENZ/R-HOTSPOT/R-UEBERLAUF. R-SCHWELLE = Grenzwertverletzung ohne NOK (M5, Warnung). Neu: **R-DRIFT** (Median-Verschiebung Winkel/Drehmoment, Mann-Whitney, relevant ab 5 % der Toleranzbreite) und **R-KONFIG** (Konfigurations-/Grenzwertwechsel). R-TREND nutzt den Cochran-Armitage-Test über Kalenderwochen. |
| Prozessgruppen | Prozessgruppe = logische Station; die Tabelle `prozessgruppen` wird beim Auswerten der Alarme daraus synchronisiert. |
| Alarme (Schreibpfad) | Fenster = je Datenwelle (`ingestion_batch`), Basis = alle Daten davor. Gleichgerichtete Treffer mehrerer Stellen einer Station werden zu einem Prozessgruppen-Alarm gebündelt; NOK und Nacharbeit gleicher Richtung zu einem Alarm. Deduplizierung über Fingerabdruck; Status und Erkennungszeitpunkt bleiben bei erneuter Auswertung erhalten. Migration `cbe75896cf67` ergänzt die Spalten. |
| API | Alle Endpunkte unter `/api`, dokumentiert per OpenAPI (`/docs`). Zusätzlich: `GET /auswahlwerte`, `POST /alarme/auswerten`, `PATCH /alarme/{id}` (Status). |
| Frontend | Seiten: Qualitätsübersicht, Schraubstellen, Prozessgruppen, Zeitverlauf, Varianten, Werkstückträger, Auffälligkeiten, Korrelationen, Alarme + Detail, Datenstand, Regelwerk. Gemeinsamer Analysefilter; Diagramme als eigenes SVG ohne zusätzliche Abhängigkeit. |
