class Fornitore:
    def __init__(self, id_f: int, nome: str, indirizzo: str, telefono: str, email: str):
        self._id = id_f
        self._nome = nome
        self._indirizzo = indirizzo
        self._telefono = telefono
        self._email = email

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
    def indirizzo(self) -> str: return self._indirizzo
    @indirizzo.setter
    def indirizzo(self, value: str): self._indirizzo = value

    @property
    def telefono(self) -> str: return self._telefono
    @telefono.setter
    def telefono(self, value: str): self._telefono = value

    @property
    def email(self) -> str: return self._email
    @email.setter
    def email(self, value: str): self._email = value