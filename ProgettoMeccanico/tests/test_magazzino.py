import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import unittest
from src.control.gestione_magazzino import GestioneMagazzino

class TestGestioneMagazzino(unittest.TestCase):

    def setUp(self):
        """Inizializza un magazzino vuoto prima di ogni test."""
        self.magazzino = GestioneMagazzino()
        
        # 🚀 FIX: Passiamo gli argomenti in modo posizionale per ignorare i nomi delle variabili interne
        # Ordine: ID, Codice, Nome, Descrizione, Prezzo, Giacenza, Soglia
        self.magazzino.registra_ricambio(
            1, "OLIO-5W30", "Olio Motore", "", 10.0, 20, 5
        )

    def test_scarico_ricambi_regolare(self):
        """Verifica che la sottrazione dei pezzi aggiorni correttamente il totale."""
        # 🚀 FIX: Argomenti posizionali
        successo, msg, msg_allarme = self.magazzino.aggiorna_giacenza(1, -5)
        
        self.assertTrue(successo)
        
        # Recupera il ricambio e controlla la matematica (20 - 5 = 15)
        ricambio = self.magazzino._catalogo_ricambi[1]
        giacenza_attuale = getattr(ricambio, 'giacenza_attuale', getattr(ricambio, '_giacenza', 0))
        
        self.assertEqual(giacenza_attuale, 15)
        self.assertIsNone(msg_allarme, "Non deve esserci allarme se siamo sopra la soglia (15 > 5)")

    def test_scarico_sotto_soglia_attiva_allarme(self):
        """Verifica l'Edge Case: se scendo sotto la soglia, il sistema deve accorgersene."""
        # Ne togliamo 16, la giacenza andrà a 4 (sotto la soglia di 5)
        successo, msg, msg_allarme = self.magazzino.aggiorna_giacenza(1, -16)
        
        self.assertTrue(successo)
        self.assertIsNotNone(msg_allarme, "Il sistema DOVEVA lanciare un avviso di sottoscorta!")
        self.assertIn("SOTTO SCORTA", msg_allarme.upper())

    def test_prevenzione_giacenza_negativa(self):
        """Verifica il blocco di sicurezza se un meccanico tenta di usare pezzi inesistenti."""
        # Abbiamo 20 pezzi, proviamo a toglierne 25
        successo, msg, msg_allarme = self.magazzino.aggiorna_giacenza(1, -25)
        
        self.assertFalse(successo, "Il sistema non deve permettere giacenze negative!")
        
        # La giacenza deve essere rimasta intatta a 20
        ricambio = self.magazzino._catalogo_ricambi[1]
        giacenza_attuale = getattr(ricambio, 'giacenza_attuale', getattr(ricambio, '_giacenza', 0))
        self.assertEqual(giacenza_attuale, 20)

if __name__ == '__main__':
    unittest.main()