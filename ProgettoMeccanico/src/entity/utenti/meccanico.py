from datetime import datetime
from src.entity.utenti.utente import Utente

class Meccanico(Utente):
    def __init__(self, id_utente: int, nome: str, cognome: str, email: str, telefono: str, data_nascita, specializzazione: str = "", prezzo_ora: float = 0.0, disponibile: bool = True):
        super().__init__(id_utente, nome, cognome, email, telefono, data_nascita)
        self._specializzazione = specializzazione
        self._prezzo_ora = prezzo_ora
        self._disponibile = disponibile

    # --- GETTER & SETTER ---
    @property
    def specializzazione(self) -> str: return self._specializzazione
    @specializzazione.setter
    def specializzazione(self, value: str): self._specializzazione = value

    @property
    def prezzo_ora(self) -> float: return self._prezzo_ora
    @prezzo_ora.setter
    def prezzo_ora(self, value: float): self._prezzo_ora = value

    @property
    def disponibile(self) -> bool: return self._disponibile
    @disponibile.setter
    def disponibile(self, value: bool): self._disponibile = value
