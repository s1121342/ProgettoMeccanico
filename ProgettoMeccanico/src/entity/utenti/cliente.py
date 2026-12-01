class Cliente:
    def __init__(self, id_cliente: int, nome: str, cognome: str, codice_fiscale: str, email: str, telefono: str):
        self._id = id_cliente
        self._nome = nome
        self._cognome = cognome
        self._codice_fiscale = codice_fiscale
        self._email = email
        self._telefono = telefono
        self._saldo_debito= 0.0

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def nome(self) -> str: return self._nome
    @nome.setter
    def nome(self, value: str): self._nome = value

    @property
    def cognome(self) -> str: return self._cognome
    @cognome.setter
    def cognome(self, value: str): self._cognome = value

    @property
    def codice_fiscale(self) -> str: return self._codice_fiscale
    @codice_fiscale.setter
    def codice_fiscale(self, value: str): self._codice_fiscale = value

    @property
    def email(self) -> str: return self._email
    @email.setter
    def email(self, value: str): self._email = value

    @property
    def telefono(self) -> str: return self._telefono
    @telefono.setter
    def telefono(self, value: str): self._telefono = value

    @property
    def saldo_debito(self) -> float: return self._saldo_debito
    @saldo_debito.setter
    def saldo_debito(self, value: float): self._saldo_debito= value

    