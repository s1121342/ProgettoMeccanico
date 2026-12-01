from datetime import datetime
from typing import Tuple
from src.entity.amministrazione.documento_fiscale import DocumentoFiscale
from src.entity.amministrazione.fattura import Fattura


class Preventivo(DocumentoFiscale):
    def __init__(self, id_doc: int, numero: str, data_emissione: datetime, totale: float, data_valida: datetime):
        super().__init__(id_doc, numero, data_emissione, totale)
        self._data_valida = data_valida
        self._stato = "Bozza"

    # --- GETTER & SETTER ---
    @property
    def data_valida(self) -> datetime:
        return self._data_valida

    @data_valida.setter
    def data_valida(self, value: datetime):
        self._data_valida = value

    # --- MACCHINA A STATI UML: Bozza -> Emesso -> Accettato/Rifiutato -> Convertito ---
    def emetti(self) -> Tuple[bool, str]:
        if self._stato == "Bozza":
            self._stato = "Emesso"
            return True, "Preventivo emesso con successo."
        return False, f"Impossibile emettere il preventivo in stato '{self._stato}'."

    def accetta(self) -> Tuple[bool, str]:
        if self._stato == "Emesso":
            self._stato = "Accettato"
            return True, "Preventivo accettato dal cliente."
        return False, f"Impossibile accettare il preventivo in stato '{self._stato}'."

    def rifiuta(self) -> Tuple[bool, str]:
        if self._stato == "Emesso":
            self._stato = "Rifiutato"
            return True, "Preventivo rifiutato dal cliente."
        return False, f"Impossibile rifiutare il preventivo in stato '{self._stato}'."

    def annulla(self) -> Tuple[bool, str]:
        if self._stato in ("Bozza", "Emesso", "Accettato"):
            self._stato = "Annullato"
            return True, "Preventivo annullato con successo."
        return False, f"Impossibile annullare il preventivo in stato '{self._stato}'."
