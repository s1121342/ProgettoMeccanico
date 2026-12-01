class Veicolo:
    def __init__(self, id_veicolo: int, targa: str, marca: str, modello: str, anno_immatricolazione: int, chilometraggio: int, note: str):
        self._id = id_veicolo
        self._targa = targa
        self._marca = marca
        self._modello = modello
        self._anno_immatricolazione = anno_immatricolazione
        self._chilometraggio = chilometraggio
        self._note = note

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def targa(self) -> str: return self._targa
    @targa.setter
    def targa(self, value: str): self._targa = value

    @property
    def marca(self) -> str: return self._marca
    @marca.setter
    def marca(self, value: str): self._marca = value

    @property
    def modello(self) -> str: return self._modello
    @modello.setter
    def modello(self, value: str): self._modello = value

    @property
    def anno_immatricolazione(self) -> int: return self._anno_immatricolazione
    @anno_immatricolazione.setter
    def anno_immatricolazione(self, value: int): self._anno_immatricolazione = value

    @property
    def chilometraggio(self) -> int: return self._chilometraggio
    @chilometraggio.setter
    def chilometraggio(self, value: int): self._chilometraggio = value

    @property
    def note(self) -> str: return self._note
    @note.setter
    def note(self, value: str): self._note = value