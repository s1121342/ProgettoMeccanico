import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import unittest
from src.control.gestione_sistema import GestoreSistema
from src.entity.utenti.cliente import Cliente

class TestGestioneSistema(unittest.TestCase):

    def setUp(self):
        self.sistema = GestoreSistema()
        # Inizializziamo il dizionario vuoto per isolare il test dalla lettura dei file CSV
        self.sistema._clienti = {} 
        
        # Creiamo un cliente di test già in RAM
        cliente_esistente = Cliente(1, "Mario", "Rossi", "RSSMRA80A01H501K", "mario@email.it", "3331234567")
        self.sistema._clienti[1] = cliente_esistente

    def test_riconoscimento_tramite_cf(self):
        """Se inserisco un CF esistente, non deve creare duplicati (Livello 1 dell'imbuto)."""
        # Simuliamo l'inserimento dello stesso utente dalla GUI, magari con un numero nuovo
        cliente_trovato, appena_creato = self.sistema._gestisci_anagrafica_cliente(
            nome="Mario", cognome="Rossi", telefono="3339999999", codice_fiscale="RSSMRA80A01H501K"
        )
        
        self.assertFalse(appena_creato, "Non doveva creare un nuovo cliente!")
        self.assertEqual(cliente_trovato.id, 1)
        self.assertEqual(cliente_trovato.telefono, "3339999999", "Il telefono doveva aggiornarsi")

    def test_omonimia_crea_nuovo_record(self):
        """Se manca il CF e il telefono è diverso, deve creare un omonimo separato (Livello 3)."""
        # Inseriamo un Mario Rossi, senza CF, ma con telefono diverso
        cliente_trovato, appena_creato = self.sistema._gestisci_anagrafica_cliente(
            nome="Mario", cognome="Rossi", telefono="3330000000", codice_fiscale=""
        )
        
        self.assertTrue(appena_creato, "Doveva creare un nuovo cliente (omonimo)!")
        self.assertNotEqual(cliente_trovato.id, 1, "L'ID doveva essere nuovo")
        self.assertEqual(len(self.sistema._clienti), 2, "I clienti in RAM devono ora essere 2")

if __name__ == '__main__':
    unittest.main()