from src.entity.utenti.utente import Utente 

class Titolare(Utente):
    def __init__(self, id_utente: int, nome: str, cognome: str, email: str, telefono: str, data_nascita, livello_accesso: str = "Amministratore", partita_iva: str = ""):
        super().__init__(id_utente, nome, cognome, email, telefono, data_nascita)
        self._livello_accesso = livello_accesso
        self._partita_iva = partita_iva
        
    # --- GETTER & SETTER ---
    @property
    def livello_accesso(self) -> str: return self._livello_accesso
    @livello_accesso.setter
    def livello_accesso(self, value: str): self._livello_accesso = value

    @property
    def partita_iva(self) -> str: return self._partita_iva
    @partita_iva.setter
    def partita_iva(self, value: str): self._partita_iva = value