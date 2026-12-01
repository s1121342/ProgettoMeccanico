import time
from datetime import datetime
from typing import Optional
from src.entity.utenti.utente import Utente


class SessioneUtilizzatore:
    def __init__(self, utente: Utente, id_sessione: Optional[int] = None):
        self._id = int(id_sessione) if id_sessione is not None else int(time.time())
        self._utente = utente
        self._data_inizio = datetime.now()
        self._attiva = True

    @property
    def id(self) -> int:
        return self._id

    @property
    def utente(self) -> Utente:
        return self._utente

    @property
    def data_inizio(self) -> datetime:
        return self._data_inizio

    @property
    def attiva(self) -> bool:
        return self._attiva

    def chiudi_sessione(self) -> None:
        self._attiva = False