# Initialbriefing für Studierende

## Die Challenge

Zwei Teams mit jeweils sechs Studierenden entwickeln innerhalb von acht Stunden einen integrierten Softwareprototyp auf Basis realer, neutralisierter Produktionsdaten. Der fachliche Themenbereich sind **industrielle Schraubprozessdaten**.

## Fachliche Vorbereitung

Bitte macht euch vorab mit folgenden Grundlagen vertraut:

### Schraubprozesse
- Drehmoment und Drehwinkel
- Sollwert, Toleranz und Grenzwert
- OK-/NOK-Bewertung
- Erstversuch, Wiederholversuch und Nacharbeit
- Prozesswert versus Qualitätsbewertung

### Qualitäts- und Datenanalyse
- First Time Through Quality (FTTQ)
- Nacharbeitsquote und NOK-Rate
- Mittelwert, Median und Streuung
- Ausreißer, Trends und Drift
- historische Baseline / Referenz
- Zeitreihenanalyse
- Gruppenvergleiche und Stichprobengröße
- Korrelation versus Kausalität

Überlegt euch außerdem, wie relevante Prozessveränderungen erkannt, Gruppen fair verglichen und unnötige Fehlalarme vermieden werden können.

## Technischer Rahmen

- Python-Backend ist verpflichtend.
- Eine echte persistente Datenbank ist verpflichtend; aufgrund der Datenstruktur wird eine **relationale Datenbank** empfohlen, z. B. PostgreSQL oder SQLite.
- Eine spezialisierte Zeitreihendatenbank ist nicht erforderlich.
- Die Teams entwickeln eine eigene browserbasierte Web-Oberfläche.
- SvelteKit + TypeScript wird empfohlen, optional Tailwind CSS.
- Frontend und Backend kommunizieren über HTTP/JSON; der konkrete API-Vertrag ist Teamleistung und zu dokumentieren.
- nemetris stellt keine Frontend-Codebasis, Komponentenbibliothek und keinen fertigen Detail-API-Vertrag bereit.

## Vorab bereitgestellt

- dieses Initialbriefing
- Präsentation zum Initialbriefing
- `DESIGN_GUIDELINE.md`

Die Design Guideline beschreibt das gewünschte Zielbild einer kompakten industriellen Desktop-Anwendung, enthält aber keine Codebasis oder fertigen Komponenten.

## Zum Kick-off

Erst beim Kick-off folgen finale Aufgabenstellung, Datenbeschreibung und historische Produktionsdaten. Weitere Daten werden während des Hackathons für beide Teams gleichzeitig bereitgestellt.

## Noch nicht vorab bekannt

Finales Datenschema, konkrete Schraubstellen, Datenmengen, Auffälligkeiten, Referenzfälle, spätere Zusatzanforderungen und interne Abnahmetests.
