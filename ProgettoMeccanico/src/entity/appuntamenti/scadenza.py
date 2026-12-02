from datetime import datetime

class Scadenza:
    def __init__(self, id: int, data_scadenza: datetime, descrizione: str, tipo: str, avviso_inviato: bool = False, id_veicolo_rif: int = 0, targa_rif: str = ""):
        self._id = id
        self._data_scadenza = data_scadenza
        self._descrizione = descrizione
        self._tipo = tipo
        self._avviso_inviato = avviso_inviato
        self._id_veicolo_rif = id_veicolo_rif
        self._targa_rif = targa_rif

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def data_scadenza(self) -> datetime: return self._data_scadenza
    @data_scadenza.setter
    def data_scadenza(self, value: datetime): self._data_scadenza = value

    @property
    def descrizione(self) -> str: return self._descrizione
    @descrizione.setter
    def descrizione(self, value: str): self._descrizione = value

    @property
    def tipo(self) -> str: return self._tipo
    @tipo.setter
    def tipo(self, value: str): self._tipo = value

    @property
    def avviso_inviato(self) -> bool: return self._avviso_inviato
    @avviso_inviato.setter
    def avviso_inviato(self, value: bool): self._avviso_inviato = value

    @property
    def id_veicolo_rif(self) -> int: return self._id_veicolo_rif
    @id_veicolo_rif.setter
    def id_veicolo_rif(self, value: int): self._id_veicolo_rif = value

    @property
    def targa_rif(self) -> str: return self._targa_rif
    @targa_rif.setter
    def targa_rif(self, value: str): self._targa_rif = value