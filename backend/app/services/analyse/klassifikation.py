"""Stufe 2: Klassifikation „gut/schlecht" je Erstversuch (rein, feste Prüfreihenfolge).

Jede Zeile erhält genau eine Klasse. Die Reihenfolge der Prüfungen entspricht
`regelwerk.KLASSEN`; die erste zutreffende Regel gewinnt.
"""

from app.services.analyse.merkmale import Merkmale, Richtung
from app.services.analyse.regelwerk import Qualitaetsklasse


def klassifiziere(m: Merkmale) -> Qualitaetsklasse:
    if m.ist_ueberlauf:
        return Qualitaetsklasse.NOK_UEBERLAUF
    if m.drehmoment_richtung is Richtung.UNTER:
        if m.winkel_richtung is Richtung.UEBER:
            return Qualitaetsklasse.NOK_DURCHGEDREHT
        return Qualitaetsklasse.NOK_DREHMOMENT_UNTEN
    if m.drehmoment_richtung is Richtung.UEBER:
        return Qualitaetsklasse.NOK_DREHMOMENT_OBEN
    if m.winkel_richtung is not Richtung.INNERHALB:
        return Qualitaetsklasse.NOK_WINKEL if m.ist_nok else Qualitaetsklasse.WINKELGRENZE_OHNE_NOK
    if m.ist_nok:
        return Qualitaetsklasse.NOK_OHNE_MESSGRUND
    if m.ist_nacharbeit:
        return Qualitaetsklasse.NACHARBEIT_OHNE_MESSNOK
    if m.ist_doppelsequenz:
        return Qualitaetsklasse.DOPPELSEQUENZ
    return Qualitaetsklasse.OK
