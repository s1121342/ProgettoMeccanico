import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import unittest
from src.control.gestione_autenticazione import GestioneAutenticazione

# Creiamo un "Falso Utente" per testare il login
class MockUtente:
    def __init__(self, email, password, nome):
        self.id = 1
        self.email = email
        self._password = password
        self.nome = nome
        self.loggato = False
        
    def login(self):
        self.loggato = True

    def verifica_password(self, password: str) -> bool:
        return self._password == password

class TestGestioneAutenticazione(unittest.TestCase):

    def setUp(self):
        self.utente_valido = MockUtente("titolare@officina.it", "segreta123", "Enrico")
        self.db_utenti = {1: self.utente_valido}
        self.auth = GestioneAutenticazione(self.db_utenti)

    def test_login_corretto(self):
        """Verifica che inserendo le credenziali giuste si crei la sessione."""
        succ, msg = self.auth.login("titolare@officina.it", "segreta123")
        
        self.assertTrue(succ, msg)
        self.assertIsNotNone(self.auth.utente_loggato)
        self.assertEqual(self.auth.utente_loggato.nome, "Enrico")

    def test_login_rifiutato_password_errata(self):
        """Verifica il blocco di sicurezza con password sbagliata."""
        succ, msg = self.auth.login("titolare@officina.it", "password_sbagliata")
        
        self.assertFalse(succ, "Il sistema ha permesso un accesso con password errata!")
        self.assertIsNone(self.auth.utente_loggato, "La sessione non doveva crearsi")

    def test_login_rifiutato_utente_inesistente(self):
        """Verifica il blocco di sicurezza con email inesistente."""
        succ, msg = self.auth.login("fantasma@officina.it", "segreta123")
        
        self.assertFalse(succ)
        self.assertIn("non valide", msg.lower())

if __name__ == '__main__':
    unittest.main()