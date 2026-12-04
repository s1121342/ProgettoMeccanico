class RigaOrdine:
    def __init__(self, id_riga: int, quantita: int, prezzo_applicato: float, totaleRiga: float):
        self._id = id_riga
        self._quantita = quantita
        self._prezzo_applicato = prezzo_applicato
        self._totaleRiga = totaleRiga

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def quantita(self) -> int: return self._quantita
    @quantita.setter
    def quantita(self, value: int): self._quantita = value

    @property
    def prezzo_applicato(self) -> float: return self._prezzo_applicato
    @prezzo_applicato.setter
    def prezzo_applicato(self, value: float): self._prezzo_applicato = value

    @property
    def totaleRiga(self) -> float: return self._totaleRiga
    @totaleRiga.setter
    def totaleRiga(self, value: float): self._totaleRiga = value