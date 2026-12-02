from datetime import datetime
from typing import List
from src.entity.appuntamenti.appuntamento import Appuntamento

class Calendario:
    def __init__(self, id_cal: int, vista_corrente: str):
        self._id = id_cal
        self._vista_corrente = vista_corrente
        self._appuntamenti: List[Appuntamento] = []

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def vista_corrente(self) -> str: return self._vista_corrente
    @vista_corrente.setter
    def vista_corrente(self, value: str): self._vista_corrente = value
