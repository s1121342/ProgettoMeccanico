from datetime import datetime
from typing import List, Tuple
from src.entity.amministrazione.report import Report

class DocumentoFiscale:
    def __init__(self, id_doc: int, numero: str, data_emissione: datetime, totale: float):
        self._id = id_doc
        self._numero = numero
        self._data_emissione = data_emissione
        self._totale = totale
        self._stato = "Bozza" 
        
        # Manteniamo solo i report, perché entrambi i documenti possono essere messi a report
        self._report: List[Report] = []

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int: return self._id
    @id.setter
    def id(self, value: int): self._id = value

    @property
    def numero(self) -> str: return self._numero
    @numero.setter
    def numero(self, value: str): self._numero = value

    @property
    def data_emissione(self) -> datetime: return self._data_emissione
    @data_emissione.setter
    def data_emissione(self, value: datetime): self._data_emissione = value

    @property
    def totale(self) -> float: return self._totale
    @totale.setter
    def totale(self, value: float): self._totale = value

    @property
    def stato(self) -> str: return self._stato
    @stato.setter
    def stato(self, value: str): self._stato = value
    
    @property
    def report(self) -> List[Report]: return self._report

    def aggiungi_report(self, report: Report) -> None:
        self._report.append(report)

    # --- METODI COMUNI ---
    def emetti(self) -> Tuple[bool, str]:
        if self._stato == "Bozza":
            self._stato = "Emesso"
            return True, "Documento emesso ufficialmente."
        return False, "Il documento è già stato emesso o annullato."

    def annulla(self) -> Tuple[bool, str]:
        # ⚠️ TRUCCO OOP: Uso getattr come scudo. Se la classe figlia (Fattura) ha 
        # l'importo pagato, lo controlla. Se è un Preventivo, assume 0.0 di default e non crasha!
        importo_versato = float(getattr(self, '_importo_pagato', 0.0))
        if self._stato in ["Pagato", "Parziale pagato"] or importo_versato > 0:
            return False, f"Impossibile annullare: documento pagato (Stato: {self._stato})."
        
        self._stato = "Annullato"
        return True, "Documento annullato con successo."