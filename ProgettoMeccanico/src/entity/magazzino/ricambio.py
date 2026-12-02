class Ricambio:
    def __init__(self, id_ricambio: int, codice: str, nome: str, desc: str, prezzo: float, giacenza: int, sogliaMinima: int):
        self._id = id_ricambio
        self._codice = codice
        self._nome = nome
        self._desc = desc
        self._prezzo = prezzo
        self._giacenza = giacenza
        self._soglia_minima = sogliaMinima

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def codice(self) -> str: return self._codice
    @codice.setter
    def codice(self, value: str): self._codice = value

    @property
    def nome(self) -> str: return self._nome
    @nome.setter
    def nome(self, value: str): self._nome = value
    
    @property
    def desc(self) -> str: return self._desc
    @desc.setter
    def desc(self, value: str): self._desc = value

    @property
    def prezzo(self) -> float: return self._prezzo
    @prezzo.setter
    def prezzo(self, value: float): self._prezzo = value

    @property
    def giacenza(self) -> int: return self._giacenza
    @giacenza.setter
    def giacenza(self, value: int): self._giacenza = value

    @property
    def soglia_minima(self) -> int: return self._soglia_minima
    @soglia_minima.setter
    def soglia_minima(self, value: int): self._soglia_minima = value

    # --- METODI UML ---
    def aggiorna_giacenze(self, qta_variazione: int) -> None:
        """Aggiunge o rimuove pezzi. Evita che il magazzino vada in negativo."""
        self._giacenza += qta_variazione
        if self._giacenza < 0:
            self._giacenza = 0 

    