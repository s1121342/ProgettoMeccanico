from datetime import datetime

class StoricoIntervento:
    def __init__(self, id_record: int, id_ordine: int, utente: str, tipo_record: str, dettaglio: str):
        self._id_record = id_record
        self._id_ordine = id_ordine
        self._utente = utente
        self._tipo_record = tipo_record  # Può essere "Stato", "Tempo" o "Nota"
        self._dettaglio = dettaglio
        self._data_ora = datetime.now()

    @property
    def id_record(self) -> int: return self._id_record
    @property
    def tipo_record(self) -> str: return self._tipo_record
    @property
    def dettaglio(self) -> str: return self._dettaglio
    @property
    def data_ora(self) -> datetime: return self._data_ora