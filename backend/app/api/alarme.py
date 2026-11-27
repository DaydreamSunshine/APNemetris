from collections.abc import Sequence

from fastapi import APIRouter

from app.api.abhaengigkeiten import AlarmServiceAbh
from app.models.alarm import Alarm, AlarmStatus, Schweregrad
from app.schemas.alarm import AlarmauswertungErgebnis, AlarmLesen, AlarmStatusSetzen
from app.services.analyse.datensatz import Dimension

router = APIRouter(prefix="/alarme", tags=["Alarme"])


@router.get("", response_model=list[AlarmLesen])
def alarme_auflisten(
    service: AlarmServiceAbh,
    schweregrad: Schweregrad | None = None,
    status: AlarmStatus | None = None,
    regel_id: str | None = None,
    kontext_typ: Dimension | None = None,
    fenster: str | None = None,
) -> Sequence[Alarm]:
    return service.auflisten(
        schweregrad=schweregrad,
        status=status,
        regel_id=regel_id,
        kontext_typ=kontext_typ,
        fenster=fenster,
    )


@router.post("/auswerten", response_model=AlarmauswertungErgebnis)
def alarme_auswerten(service: AlarmServiceAbh) -> AlarmauswertungErgebnis:
    """Regelkatalog über alle Datenwellen ausführen und Alarme gebündelt persistieren."""
    return service.auswerten()


@router.get("/{alarm_id}", response_model=AlarmLesen)
def alarm_lesen(alarm_id: int, service: AlarmServiceAbh) -> Alarm:
    return service.lesen(alarm_id)


@router.patch("/{alarm_id}", response_model=AlarmLesen)
def alarm_status_setzen(
    alarm_id: int, aenderung: AlarmStatusSetzen, service: AlarmServiceAbh
) -> Alarm:
    return service.status_setzen(alarm_id, aenderung.status)
