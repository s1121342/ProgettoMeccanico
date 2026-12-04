from datetime import datetime

class OrdineFornitura:
    def __init__(self, id_ordine: int, data_ordine: datetime):
        self._id = id_ordine 
        self._data_ordine = data_ordine

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def data_ordine(self) -> datetime: return self._data_ordine
    @data_ordine.setter
    def data_ordine(self, value: datetime): self._data_ordine = value
