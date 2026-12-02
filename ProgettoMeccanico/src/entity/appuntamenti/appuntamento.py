from datetime import datetime

class Appuntamento:
    def __init__(self, id_app: int, data_ora: datetime, descrizione: str, durata: int, stato: str = "Prenotato"):
        self._id = id_app
        self._data_ora = data_ora
        self._descrizione = descrizione
        self._durata = durata
        self._stato = stato

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def data_ora(self) -> datetime: return self._data_ora
    @data_ora.setter
    def data_ora(self, value: datetime): self._data_ora = value

    @property
    def descrizione(self) -> str: return self._descrizione
    @descrizione.setter
    def descrizione(self, value: str): self._descrizione = value

    @property
    def durata(self) -> int: return self._durata
    @durata.setter
    def durata(self, value: int): self._durata = value

    @property
    def stato(self) -> str: return self._stato
    @stato.setter
    def stato(self, value: str): self._stato = value

    # --- METODI UML E LOGICA DI BUSINESS ---
    def annulla_appuntamento(self) -> tuple[bool, str]:
        if self._stato != "Completato":
            self._stato = "Annullato"
            return True, "Appuntamento annullato con successo."
        return False, "Impossibile annullare un appuntamento già completato."

    def completa_appuntamento(self) -> tuple[bool, str]:
        if self._stato == "Prenotato":
            self._stato = "Completato"
            return True, "Appuntamento contrassegnato come Completato."
        return False, "Solo gli appuntamenti 'Prenotati' possono essere completati."

    
    def modifica_data_ora(self, nuova_data_ora: datetime) -> tuple[bool, str]:
        if self._stato == "Prenotato":
            self._data_ora = nuova_data_ora
            return True, "Data e ora modificate con successo."
        return False, f"Impossibile modificare un appuntamento in stato '{self._stato}'."
