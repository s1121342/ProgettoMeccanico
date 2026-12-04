import os
from cryptography.fernet import Fernet

class GestoreCrittografia:
    # ⚠️ 1. FORZIAMO la chiave nella cartella "data", così non si perde mai più!
    def __init__(self):
        import os, sys
        # ⚠️ Trova la cartella assoluta in cui sta girando il programma
        dir_base = os.path.abspath(os.path.dirname(sys.argv[0]))
        self.percorso_chiave = os.path.join(dir_base, "data", "secret.key")
        
        os.makedirs(os.path.dirname(self.percorso_chiave), exist_ok=True)
        self.chiave = self._carica_o_crea_chiave()
        self.fernet = Fernet(self.chiave)

    def _carica_o_crea_chiave(self):
        """Se la chiave esiste la legge, altrimenti ne crea una nuova."""
        if os.path.exists(self.percorso_chiave):
            with open(self.percorso_chiave, "rb") as file_chiave:
                return file_chiave.read()
        else:
            nuova_chiave = Fernet.generate_key()
            with open(self.percorso_chiave, "wb") as file_chiave:
                file_chiave.write(nuova_chiave)
            return nuova_chiave

    def cifra_testo(self, testo_in_chiaro: str) -> str:
        """Cifra il testo prevenendo doppie cifrature e falsi vuoti."""
        # Filtra i campi vuoti e i "nan" generati da Pandas
        if not testo_in_chiaro or str(testo_in_chiaro).strip().lower() == "nan": 
            return ""
            
        testo_str = str(testo_in_chiaro).strip()
        
        # ⚠️ SCUDO ANTI-DOPPIA CIFRATURA: 
        # I codici Fernet iniziano sempre con "gAAAAAB". Se inizia così, è GIÀ cifrato!
        if testo_str.startswith("gAAAAAB"):
            return testo_str
            
        testo_bytes = testo_str.encode('utf-8')
        cifrato = self.fernet.encrypt(testo_bytes)
        return cifrato.decode('utf-8')

    def decifra_testo(self, testo_cifrato: str) -> str:
        """Decifra il testo riconoscendo automaticamente se è in chiaro."""
        if not testo_cifrato or str(testo_cifrato).strip().lower() == "nan": 
            return ""
            
        testo_str = str(testo_cifrato).strip()
        
        # ⚠️ SCUDO DI LETTURA: Se NON inizia per gAAAAAB, significa che era un 
        # vecchio dato in chiaro (o un nome). Lo restituiamo così com'è.
        if not testo_str.startswith("gAAAAAB"):
            return testo_str
            
        try:
            cifrato_bytes = testo_str.encode('utf-8')
            decifrato = self.fernet.decrypt(cifrato_bytes)
            return decifrato.decode('utf-8')
        except Exception:
            # Se per caso la chiave è stata distrutta, evita il crash e restituisce il cifrato
            print(f"⚠️ Errore Crittografia: Impossibile decifrare il dato {testo_str[:15]}...")
            return testo_str