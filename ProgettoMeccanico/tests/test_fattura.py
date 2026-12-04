import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import unittest
from datetime import datetime
from src.entity.amministrazione.fattura import Fattura
from src.entity.amministrazione.pagamento import Pagamento

class TestFattura(unittest.TestCase):
    
    def setUp(self):
        """Metodo eseguito automaticamente prima di OGNI test. 
        Prepara uno stato "pulito" da cui partire."""
        self.fattura = Fattura(id_doc=1, numero="F-001", data_emissione=datetime.now(), 
                               totale=100.0, data_scadenza=datetime.now(), aliquota_iva=0.22)

    def test_inizializzazione_fattura(self):
        """Verifica che lo stato iniziale sia corretto."""
        self.assertEqual(self.fattura.stato, "Bozza")
        self.assertEqual(self.fattura.importo_pagato, 0.0)
        self.assertEqual(len(self.fattura.pagamenti), 0)

    def test_aggiunta_pagamento_aggiorna_totale(self):
        """Verifica l'aggregazione corretta tra Fattura e Pagamento."""
        self.fattura.emetti()
        pagamento = Pagamento(id_pag=1, data_pagamento=datetime.now(), 
                              importo=50.0, metodo="Contanti", riferimento="Ricevuta 1")
        
        self.fattura.aggiungi_pagamento(pagamento)
        
        # Asserzioni: controlliamo che la logica matematica interna abbia funzionato
        self.assertEqual(len(self.fattura.pagamenti), 1)
        self.assertEqual(self.fattura.importo_pagato, 50.0)

    def test_transizione_stato_pagamento_parziale(self):
        """Verifica la macchina a stati per un pagamento parziale."""
        self.fattura.emetti()
        self.fattura.registra_pagamento_parziale()
        
        self.assertEqual(self.fattura.stato, "Parziale pagato")

    def test_annullamento_bloccato_se_pagato(self):
        """Verifica il blocco di sicurezza (L'eccezione di business)."""
        self.fattura.emetti()
        
        # Simuliamo un incasso
        pagamento = Pagamento(1, datetime.now(), 20.0, "POS", "Transazione X")
        self.fattura.aggiungi_pagamento(pagamento)
        self.fattura.registra_pagamento_parziale()
        
        # Tentiamo di annullare la fattura
        successo, messaggio = self.fattura.annulla()
        
        # Asserzioni: deve fallire e lo stato NON deve cambiare in "Annullato"
        self.assertFalse(successo)
        self.assertIn("Impossibile annullare", messaggio)
        self.assertEqual(self.fattura.stato, "Parziale pagato")

if __name__ == '__main__':
    unittest.main()