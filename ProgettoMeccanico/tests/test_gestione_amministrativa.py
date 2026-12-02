import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import unittest
from datetime import datetime, timedelta
from src.control.gestione_amministrativa import GestioneAmministrativa

# Creiamo un "Falso Cliente" (Mock) per testare l'amministrazione senza dover caricare il database
class MockCliente:
    def __init__(self, id_c, nome, cognome):
        self.id = id_c
        self.nome = nome
        self.cognome = cognome
        self.saldo_debito = 0.0

class TestGestioneAmministrativa(unittest.TestCase):

    def setUp(self):
        """Prepara un ambiente pulito prima di ogni test."""
        self.cliente_mock = MockCliente(1, "Mario", "Rossi")
        self.db_clienti = {1: self.cliente_mock}
        self.admin = GestioneAmministrativa(self.db_clienti)

    def test_pipeline_preventivo_fattura(self):
        """Verifica che la conversione Prev->Fat trasferisca il debito al cliente."""
        # 1. Creiamo un preventivo di 500 euro
        scadenza = datetime.now() + timedelta(days=15)
        succ_prev, msg_prev, prev = self.admin.crea_preventivo(id_doc=100, numero="P-01", totale=500.0, data_valida=scadenza, id_cliente=1)
        
        self.assertTrue(succ_prev)
        self.assertEqual(prev._nome_cliente, "Mario")
        self.assertEqual(self.cliente_mock.saldo_debito, 0.0, "Il preventivo NON deve generare debito!")

        # Portiamo il preventivo allo stato Accettato prima della conversione
        prev.emetti()
        prev.accetta()

        # 2. Convertiamolo in fattura
        succ_conv, msg_conv = self.admin.converti_in_fattura(id_preventivo=100, id_cliente=1)
        
        self.assertTrue(succ_conv, msg_conv)
        self.assertEqual(len(self.admin._fatture), 1, "La fattura deve essere stata registrata")
        self.assertEqual(self.cliente_mock.saldo_debito, 500.0, "La fattura DEVE aver generato debito per il cliente!")

    def test_registrazione_pagamenti_abbatte_debito(self):
        """Verifica che il pagamento di una fattura riduca il debito del cliente."""
        # Setup rapido: creiamo un preventivo, lo accettiamo e lo convertiamo per avere una fattura attiva
        scadenza = datetime.now() + timedelta(days=15)
        _, _, prev = self.admin.crea_preventivo(101, "P-02", 1000.0, scadenza, 1)
        prev.emetti()
        prev.accetta()
        self.admin.converti_in_fattura(101, 1)
        
        # Recuperiamo l'ID della fattura appena generata (il primo e unico elemento)
        id_fattura = list(self.admin._fatture.keys())[0]
        
        # Effettuiamo un pagamento parziale di 300 euro
        succ_pag, msg_pag = self.admin.registra_pagamento(id_fattura=id_fattura, id_cliente=1, importo=300.0, metodo="Bonifico")
        
        self.assertTrue(succ_pag, msg_pag)
        self.assertEqual(self.cliente_mock.saldo_debito, 700.0, "Il debito doveva scendere da 1000 a 700")
        
        fattura = self.admin._fatture[id_fattura]
        stato_fattura = getattr(fattura, '_stato', getattr(fattura, 'stato', ''))
        self.assertEqual(stato_fattura, "Parziale pagato")

if __name__ == '__main__':
    unittest.main()