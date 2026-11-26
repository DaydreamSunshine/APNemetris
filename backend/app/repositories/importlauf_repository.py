from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.importlauf import Importlauf


class ImportlaufRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def alle(self) -> Sequence[Importlauf]:
        abfrage = select(Importlauf).order_by(Importlauf.importiert_am.desc(), Importlauf.id.desc())
        return self._session.scalars(abfrage).all()

    def bekannte_pruefsummen(self) -> set[str]:
        return set(self._session.scalars(select(Importlauf.pruefsumme)).all())

    def hinzufuegen(self, importlauf: Importlauf) -> None:
        self._session.add(importlauf)
