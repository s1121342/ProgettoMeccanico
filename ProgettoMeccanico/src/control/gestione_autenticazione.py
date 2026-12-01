from typing import Dict, Optional, Sequence
from src.entity.utenti.utente import Utente
from src.entity.utenti.sessione_utilizzatore import SessioneUtilizzatore


class GestioneAutenticazione:
    """
    Controller per la gestione degli accessi e delle sessioni.
    """

    def __init__(self, database_utenti: Dict[int, Utente] = None):
        self._db_utenti = database_utenti if database_utenti is not None else {}
        self._sessione_corrente: Optional[SessioneUtilizzatore] = None

    def _verifica_credenziali(self, username: str, password: str, db_esterno: dict = None) -> Optional[Utente]:
        """
        Verifica username/email e confronta la password tramite password_hash.
        """
        db_da_usare = db_esterno if db_esterno is not None else self._db_utenti
        identificativo = str(username or "").strip().lower()
        pwd_inserita = str(password or "")

        if not identificativo or not pwd_inserita:
            return None

        for utente in db_da_usare.values():
            email_u = str(getattr(utente, "email", "")).strip().lower()
            user_u = str(getattr(utente, "username", "")).strip().lower()

            if identificativo in (email_u, user_u) and utente.verifica_password(pwd_inserita):
                return utente

        return None

    def login(self, username: str, password: str, db_esterno: dict = None) -> tuple[bool, str]:
        return self.richiedi_login(username, password, db_esterno)

    def richiedi_login(self, username: str, password: str, db_esterno: dict = None) -> tuple[bool, str]:
        try:
            utente_trovato = self._verifica_credenziali(username, password, db_esterno)

            if utente_trovato:
                if self._sessione_corrente and self._sessione_corrente.attiva:
                    self._sessione_corrente.chiudi_sessione()

                self._sessione_corrente = SessioneUtilizzatore(utente_trovato)
                return True, f"Login effettuato con successo. Benvenuto {utente_trovato.nome}."

            return False, "Errore: credenziali non valide. Verifica email e password."

        except Exception as e:
            return False, f"Errore critico durante l'autenticazione: {e}"

    @property
    def sessione_corrente(self) -> Optional[SessioneUtilizzatore]:
        if self._sessione_corrente and self._sessione_corrente.attiva:
            return self._sessione_corrente
        return None

    @property
    def utente_loggato(self) -> Optional[Utente]:
        return self.ottieni_utente_loggato()

    def is_autenticato(self) -> bool:
        """Stabilisce lo stato di autenticazione esclusivamente dalla sessione attiva."""
        return self.sessione_corrente is not None and self.sessione_corrente.utente is not None

    def ottieni_utente_loggato(self) -> Optional[Utente]:
        """Restituisce l'utente associato alla sessione attiva, oppure None."""
        sessione = self.sessione_corrente
        return sessione.utente if sessione else None

    def verifica_permesso(self, ruoli_ammessi: Optional[Sequence[str]] = None) -> tuple[bool, str]:
        """Verifica che esista una sessione attiva e che il ruolo sia autorizzato."""
        utente = self.ottieni_utente_loggato()
        if not utente:
            return False, "Accesso negato: nessuna sessione utente attiva."

        if ruoli_ammessi:
            ruolo_corrente = str(getattr(utente, "ruolo", utente.__class__.__name__)).strip().lower()
            ruoli_validi = {str(r).strip().lower() for r in ruoli_ammessi}
            if ruolo_corrente not in ruoli_validi:
                return False, f"Permesso negato: azione consentita solo a {', '.join(ruoli_ammessi)}."

        return True, "Autorizzato."

    def logout(self) -> tuple[bool, str]:
        return self.esegui_logout()

    def esegui_logout(self) -> tuple[bool, str]:
        try:
            if self._sessione_corrente:
                self._sessione_corrente.chiudi_sessione()
                self._sessione_corrente = None
                return True, "Logout effettuato con successo."

            return False, "Nessun utente è attualmente loggato nel sistema."
        except Exception as e:
            return False, f"Errore imprevisto durante il logout: {e}"