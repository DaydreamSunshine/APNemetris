from pydantic import BaseModel


class StatusAntwort(BaseModel):
    status: str
    datenbank_erreichbar: bool
    version: str
