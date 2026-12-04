from datetime import datetime
from typing import Tuple, List, Optional
from src.entity.amministrazione.documento_fiscale import DocumentoFiscale
from src.entity.amministrazione.pagamento import Pagamento


class Fattura(DocumentoFiscale):
    def __init__(
        self,
        id_doc: int,
        numero: str,
        data_emissione: datetime,
        totale: float,
        data_scadenza: datetime,
        aliquota_iva: float,
        id_cliente: Optional[int] = None
    ):
        super().__init__(id_doc, numero, data_emissione, totale)
        self._data_scadenza = data_scadenza
        self._aliquota_iva = aliquota_iva
        self._id_cliente: Optional[int] = id_cliente

        self._importo_pagato: float = 0.0
        self._pagamenti: List[Pagamento] = []

    # --- GETTER & SETTER SPECIFICI ---
    @property
    def data_scadenza(self) -> datetime:
        return self._data_scadenza

    @data_scadenza.setter
    def data_scadenza(self, value: datetime):
        self._data_scadenza = value

    @property
    def aliquota_iva(self) -> float:
        return self._aliquota_iva

    @aliquota_iva.setter
    def aliquota_iva(self, value: float):
        self._aliquota_iva = value

    @property
    def importo_pagato(self) -> float:
        return self._importo_pagato

    @importo_pagato.setter
    def importo_pagato(self, value: float):
        self._importo_pagato = value

    @property
    def residuo(self) -> float:
        return max(0.0, round(float(self._totale) - float(self._importo_pagato), 2))

    @property
    def id_cliente(self) -> Optional[int]:
        return self._id_cliente

    @id_cliente.setter
    def id_cliente(self, value: Optional[int]):
        self._id_cliente = value

    @property
    def pagamenti(self) -> List[Pagamento]:
        return self._pagamenti

    # --- METODI PER I PAGAMENTI ---
    def aggiungi_pagamento(self, pagamento: Pagamento) -> None:
        if pagamento is None:
            raise ValueError("Oggetto Pagamento non valido.")
        if self._stato == "Annullato":
            raise ValueError("Impossibile registrare un pagamento su una fattura annullata.")
        if self._stato == "Bozza":
            raise ValueError("Impossibile registrare un pagamento su una fattura in bozza.")
        if self._stato == "Pagato":
            raise ValueError("La fattura risulta già saldata completamente.")

        importo = float(pagamento.importo)
        if importo <= 0:
            raise ValueError("L'importo del pagamento deve essere maggiore di zero.")
        if importo > self.residuo + 1e-6:
            raise ValueError(
                f"L'importo del pagamento ({importo:.2f}€) supera il residuo ({self.residuo:.2f}€)."
            )

        self._pagamenti.append(pagamento)
        self._importo_pagato = round(float(self._importo_pagato) + importo, 2)

        if self._importo_pagato >= round(float(self._totale), 2) - 1e-6:
            self.registra_pagamento_completo()
        else:
            self.registra_pagamento_parziale()

    def registra_pagamento_parziale(self) -> Tuple[bool, str]:
        if self._stato in ["Emesso", "Parziale pagato"]:
            self._stato = "Parziale pagato"
            return True, "Pagamento parziale registrato."
        return False, f"Impossibile registrare pagamenti. Stato attuale: '{self._stato}'."

    def registra_pagamento_completo(self) -> Tuple[bool, str]:
        if self._stato in ["Emesso", "Parziale pagato"]:
            self._stato = "Pagato"
            return True, "Fattura saldata completamente."
        return False, f"Impossibile saldare fattura in stato '{self._stato}'."
