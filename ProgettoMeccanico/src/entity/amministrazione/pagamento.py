from datetime import datetime

class Pagamento:
    def __init__(self, id_pag: int, data_pagamento: datetime, importo: float, metodo: str, riferimento: str):
        self._id = id_pag
        self._data_pagamento = data_pagamento
        self._importo = importo
        self._metodo = metodo
        self._riferimento = riferimento

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def data_pagamento(self) -> datetime: return self._data_pagamento
    @data_pagamento.setter
    def data_pagamento(self, value: datetime): self._data_pagamento = value

    @property
    def importo(self) -> float: return self._importo
    @importo.setter
    def importo(self, value: float): self._importo = value

    @property
    def metodo(self) -> str: return self._metodo
    @metodo.setter
    def metodo(self, value: str): self._metodo = value

    @property
    def riferimento(self) -> str: return self._riferimento
    @riferimento.setter
    def riferimento(self, value: str): self._riferimento = value