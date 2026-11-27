from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from app.models.alarm import AlarmStatus, Schweregrad


class AlarmLesen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titel: str
    schweregrad: Schweregrad
    status: AlarmStatus
    erkannt_am: datetime
    beginn: datetime
    ende: datetime | None
    fenster: str
    kontext_typ: str
    kontext_bezeichnung: str
    betroffene: list[str]
    kennzahl: str
    einheit: str
    aktueller_wert: float
    referenzwert: float | None
    fallzahl: int
    referenz_fallzahl: int | None
    pruefgroesse: float | None
    beobachtung: str
    interpretation: str | None
    moegliche_einflussfaktoren: str | None
    begruendung: str
    regel_id: str
    regelwerk_version: str

    @field_validator("betroffene", mode="before")
    @classmethod
    def _liste(cls, wert: object) -> object:
        if wert is None:
            return []
        if isinstance(wert, str):
            return [teil for teil in wert.split(",") if teil]
        return wert


class AlarmStatusSetzen(BaseModel):
    status: AlarmStatus


class AlarmauswertungErgebnis(BaseModel):
    regelwerk_version: str
    fenster: list[str]
    anzahl_treffer: int
    neu: int
    aktualisiert: int
    unveraendert: int
