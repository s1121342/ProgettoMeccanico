from datetime import datetime

class Notifica:
    def __init__(self, id_notifica: int, data_invio: datetime, messaggio: str, stato_invio: str, tipo: str):
        self._id = id_notifica
        self._data_invio = data_invio
        self._messaggio = messaggio
        self._stato_invio = stato_invio
        self._tipo = tipo

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def data_invio(self) -> datetime: return self._data_invio
    @data_invio.setter
    def data_invio(self, value: datetime): self._data_invio = value

    @property
    def messaggio(self) -> str: return self._messaggio
    @messaggio.setter
    def messaggio(self, value: str): self._messaggio = value

    @property
    def stato_invio(self) -> str: return self._stato_invio
    @stato_invio.setter
    def stato_invio(self, value: str): self._stato_invio = value
    
    @property
    def tipo(self) -> str: return self._tipo
    @tipo.setter
    def tipo(self, value: str): self._tipo = value