from datetime import datetime

class Report:
    def __init__(self, id_report: int, descrizione: str, tipo: str, data_generazione: datetime):
        self._id = id_report
        self._descrizione = descrizione
        self._tipo = tipo
        self._data_generazione = data_generazione

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def descrizione(self) -> str: return self._descrizione
    @descrizione.setter
    def descrizione(self, value: str): self._descrizione = value

    @property
    def tipo(self) -> str: return self._tipo
    @tipo.setter
    def tipo(self, value: str): self._tipo = value

    @property
    def data_generazione(self) -> datetime: return self._data_generazione
    @data_generazione.setter
    def data_generazione(self, value: datetime): self._data_generazione = value