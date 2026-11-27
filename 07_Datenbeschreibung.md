# Datenbeschreibung

## Lieferungen

August bildet die historische Referenz. September wird in drei chronologischen, nicht überlappenden Wellen geliefert.

## Schema

22 Felder zu Produktionszeitpunkt, Batch, pseudonymisiertem Produkt, Variante, Werkstückträger, Schraubstelle, Versuch/Status, Drehmoment und Winkel.

## Fachliche Definitionen

- Schraubfall: `product_id + screw_point_id`
- Status 10: erster Versuch
- Status 00: finales Ergebnis
- Nacharbeit: Status 10 mit `attempt_count > 1`
- FTTQ: Status 10 mit `attempt_count == 1`

## CSV
Semikolon, Dezimalkomma, UTF-8 mit BOM, ISO-8601-Zeitstempel.
