from datetime import datetime
from typing import Optional
from src.entity.utenti.meccanico import Meccanico


class OrdineLavoro:
    # Macchina a stati allineata al diagramma UML
    TRANSIZIONI_CONSENTITE = {
        "Creato": ["Assegnato", "Annullato"],
        "Assegnato": ["In lavorazione", "Annullato"],
        "In lavorazione": ["In pausa", "Completato", "Annullato"],
        "In pausa": ["In lavorazione", "Annullato"],
        "Completato": ["Fatturato"],
        "Fatturato": [],
        "Annullato": []
    }

    def __init__(
        self,
        id_ordine: int,
        data_creazione: datetime,
        descrizione: str,
        stato: str = "Creato",
        tempo_impiegato: float = 0.0
    ):
        self._id = id_ordine
        self._data_creazione = data_creazione
        self._descrizione = descrizione
        self._stato = stato
        self._tempo_impiegato = float(tempo_impiegato)
        self._note_lavoro = ""
        self._meccanico: Optional[Meccanico] = None

    # --- GETTER & SETTER (Incapsulamento UML) ---
    @property
    def id(self) -> int:
        return self._id

    @id.setter
    def id(self, value: int):
        self._id = value

    @property
    def data_creazione(self) -> datetime:
        return self._data_creazione

    @data_creazione.setter
    def data_creazione(self, value: datetime):
        self._data_creazione = value

    @property
    def descrizione(self) -> str:
        return self._descrizione

    @descrizione.setter
    def descrizione(self, value: str):
        self._descrizione = value

    @property
    def stato(self) -> str:
        return self._stato

    @stato.setter
    def stato(self, value: str):
        self._stato = value

    @property
    def tempo_impiegato(self) -> float:
        return self._tempo_impiegato

    @tempo_impiegato.setter
    def tempo_impiegato(self, value: float):
        self._tempo_impiegato = value

    @property
    def note_lavoro(self) -> str:
        return self._note_lavoro

    @note_lavoro.setter
    def note_lavoro(self, value: str):
        self._note_lavoro = value

    @property
    def meccanico(self) -> Optional[Meccanico]:
        return self._meccanico

    @meccanico.setter
    def meccanico(self, value: Optional[Meccanico]):
        self._meccanico = value

    # --- METODI UML E LOGICA DI BUSINESS ---
    def aggiungi_nota(self, note: str) -> tuple[bool, str]:
        """Accoda nuove annotazioni tecniche all'ordine di lavoro."""
        if self._note_lavoro:
            self._note_lavoro += f" | {note}"
        else:
            self._note_lavoro = note
        return True, "Nota aggiunta con successo."

    def imposta_stato(self, nuovo_stato: str) -> tuple[bool, str]:
        """Metodo di transizione di stato sicuro, come richiesto dal diagramma UML."""
        stati_possibili = self.TRANSIZIONI_CONSENTITE.get(self._stato, [])

        if nuovo_stato in stati_possibili:
            self._stato = nuovo_stato
            return True, f"Stato aggiornato a: {nuovo_stato}"

        return False, f"Transizione non consentita da '{self._stato}' a '{nuovo_stato}'."

    def assegna_meccanico(self, m: Meccanico) -> tuple[bool, str]:
        """Collega l'oggetto Meccanico solo se la transizione a 'Assegnato' è consentita."""
        ok, msg = self.imposta_stato("Assegnato")
        if not ok:
            return False, msg
        self._meccanico = m
        return True, msg

    def registra_tempo(self, tempo_impiegato: float) -> tuple[bool, str]:
        """Aggiunge ore di manodopera all'ordine di lavoro."""
        try:
            val = float(tempo_impiegato)
            if val < 0:
                return False, "Il tempo impiegato non può essere negativo."
            self._tempo_impiegato += val
            return True, f"Tempo aggiornato. Totale: {self._tempo_impiegato} ore."
        except (TypeError, ValueError):
            return False, "Il tempo inserito non è un numero valido."