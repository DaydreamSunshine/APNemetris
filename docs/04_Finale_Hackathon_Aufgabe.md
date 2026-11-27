# Finale Hackathon-Aufgabe

Entwickeln Sie einen präsentationsfähigen Prototyp für das Qualitäts- und Prozessmonitoring von Drehmomentverschraubungen in einer Vorderachsmontage. Historische Daten bilden die Referenz; neue Daten sind inkrementell zu verarbeiten.

## Technischer Rahmen

- Python-Backend ist verpflichtend.
- Eine echte persistente Datenbank ist verpflichtend; aufgrund der Datenstruktur wird eine **relationale Datenbank** empfohlen, z. B. PostgreSQL oder SQLite.
- Eine spezialisierte Zeitreihendatenbank ist nicht erforderlich.
- Die Teams entwickeln eine eigene browserbasierte Web-Oberfläche.
- SvelteKit + TypeScript wird empfohlen, optional Tailwind CSS.
- Frontend und Backend kommunizieren über HTTP/JSON; der konkrete API-Vertrag ist Teamleistung und zu dokumentieren.
- nemetris stellt keine Frontend-Codebasis, Komponentenbibliothek und keinen fertigen Detail-API-Vertrag bereit.

## Pflichtumfang

- historische Daten persistent importieren
- drei Datenwellen inkrementell und ohne unkontrollierte Duplikate übernehmen
- FTTQ, Nacharbeit, NOK und Fallzahlen berechnen
- Drehmoment und Winkel zeitlich analysieren
- Schraubstellen, Prozessgruppen, Varianten und Werkstückträger vergleichen
- Veränderungen gegenüber einer Referenz erkennen
- persistente Alarme mit Kontext, Schweregrad, Referenz und Begründung erzeugen
- Datenbank, Python-Backend, dokumentierte API und eigene Web-Oberfläche integriert demonstrieren
