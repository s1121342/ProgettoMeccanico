import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import unittest
from datetime import datetime, timedelta
from src.control.gestione_appuntamenti import GestioneAppuntamenti

class TestGestioneAppuntamenti(unittest.TestCase):

    def setUp(self):
        self.calendario = GestioneAppuntamenti()
        self.data_futura = datetime.now() + timedelta(days=2)
        self.data_passata = datetime.now() - timedelta(days=2)

    def test_blocco_date_passate(self):
        """Un meccanico non deve poter registrare un appuntamento nel passato."""
        succ, msg = self.calendario.inserisci_appuntamento(
            id_app=1, data_ora=self.data_passata, descrizione="Lavoro nel passato", durata=60
        )
        
        self.assertFalse(succ, "Il sistema ha permesso di prenotare nel passato!")
        self.assertIn("passata", msg.lower())

    def test_completamento_lavoro(self):
        """Verifica che la transizione a Completato avvenga correttamente."""
        # Inseriamo un appuntamento nel futuro
        self.calendario.inserisci_appuntamento(2, self.data_futura, "Tagliando", 120)
        
        # Completiamo il lavoro
        succ, msg = self.calendario.completa_appuntamento(2)
        
        self.assertTrue(succ)
        
        # Recuperiamo l'appuntamento e verifichiamo lo stato
        app = next((a for a in self.calendario._appuntamenti_db if a.id == 2), None)
        stato_attuale = getattr(app, 'stato', getattr(app, '_stato', ''))
        self.assertEqual(stato_attuale, "Completato")

if __name__ == '__main__':
    unittest.main()