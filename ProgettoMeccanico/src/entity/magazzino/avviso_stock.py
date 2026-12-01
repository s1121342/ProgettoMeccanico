from datetime import datetime

class AvvisoStock:
    def __init__(self, id_avviso: int, data_creazione: datetime, messaggio: str, risolto: bool = False):
        self._id = id_avviso
        self._data_creazione = data_creazione
        self._messaggio = messaggio
        self._risolto = risolto

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def data_creazione(self) -> datetime: return self._data_creazione
    @data_creazione.setter
    def data_creazione(self, value: datetime): self._data_creazione = value

    @property
    def messaggio(self) -> str: return self._messaggio
    @messaggio.setter
    def messaggio(self, value: str): self._messaggio = value

    @property
    def risolto(self) -> bool: return self._risolto
    @risolto.setter
    def risolto(self, value: bool): self._risolto = value
