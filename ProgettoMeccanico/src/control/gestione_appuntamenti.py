from datetime import datetime
from typing import List

# Importazioni coerenti con la struttura dei package definita dal Class Diagram
from src.entity.appuntamenti.calendario import Calendario
from src.entity.appuntamenti.appuntamento import Appuntamento
from src.entity.appuntamenti.notifica import Notifica

class GestioneAppuntamenti:
    """
    Controller per il package Gestione Appuntamenti.
    Gestisce la logica di business per la prenotazione, modifica e disdetta
    degli appuntamenti, interfacciandosi con il Calendario e le Notifiche.
    Adattato per l'integrazione nativa con interfacce grafiche (PyQt) tramite pattern MVC.
    """
    def __init__(self):
        # Inizializzazione basata sugli attributi esatti del Class Diagram
        self._calendario = Calendario(id_cal=1, vista_corrente="Settimanale")
        
        # Strutture dati per mantenere lo stato in memoria (Simulazione DB)
        self._appuntamenti_db: List[Appuntamento] = [] 
        self._notifiche: List[Notifica] = []

    # =========================================================
    # FLUSSO: INSERIMENTO APPUNTAMENTO
    # =========================================================
    def inserisci_appuntamento(self, id_app: int, data_ora: datetime, descrizione: str, durata: int, stato: str = "Prenotato") -> tuple[bool, str]:
        """
        Implementa il flusso per l'inserimento di un nuovo appuntamento.
        Il controllo delle sovrapposizioni avanzato (per numero meccanici) è delegato al GestoreSistema.
        """
        try:
            if data_ora < datetime.now():
                return False, "Impossibile registrare appuntamenti in una data o ora passata."

            nuovo_app = Appuntamento(
                id_app=id_app,
                data_ora=data_ora,
                descrizione=descrizione,
                durata=durata,
                stato=stato
            )
            self._appuntamenti_db.append(nuovo_app)
            self._invia_notifica(nuovo_app, "Promemoria: Appuntamento confermato")

            return True, "Appuntamento confermato nel calendario."
        except Exception as e:
            return False, f"Errore critico del sistema durante l'inserimento: {e}"

    # =========================================================
    # SUPPORTO LOGICO E MACCHINA A STATI (CRUD E COMPLETAMENTO)
    # =========================================================
    def _invia_notifica(self, appuntamento: Appuntamento, testo_base: str = "Promemoria: Appuntamento confermato") -> None:
        """
        Genera una Notifica collegata all'appuntamento.
        Messa in sicurezza per evitare crash dell'interfaccia principale.
        """
        try:
            messaggio = f"{testo_base} il {appuntamento.data_ora.strftime('%d/%m/%Y %H:%M')}"
            
            nuova_notifica = Notifica(
                id_notifica=len(self._notifiche) + 1,
                data_invio=datetime.now(),
                messaggio=messaggio,
                stato_invio="Inviata",
                tipo="Promemoria"
            )
            self._notifiche.append(nuova_notifica)
        except Exception as e:
            print(f"Errore silenzioso nella generazione della notifica: {e}")

    def modifica_appuntamento(self, id_app: int, nuova_data: datetime, nuova_desc: str, nuova_durata: int) -> tuple[bool, str]:
        """
        Modifica i dati di un appuntamento verificando le sovrapposizioni e le date passate.
        """
        try:
            app = next((a for a in self._appuntamenti_db if a.id == id_app), None)
            if not app:
                return False, "Impossibile trovare l'appuntamento richiesto."

            if nuova_data != app.data_ora and nuova_data < datetime.now():
                return False, "Impossibile spostare l'appuntamento in una data o ora passata."

            sovrapposto = any(
                a.data_ora == nuova_data and a.id != id_app and a.stato != "Annullato"
                for a in self._appuntamenti_db
            )

            if not sovrapposto:
                app.data_ora = nuova_data
                app.descrizione = nuova_desc
                app.durata = nuova_durata
                return True, "Dati dell'appuntamento aggiornati con successo."

            return False, "Attenzione: la nuova data scelta è già occupata da un altro lavoro."
        except Exception as e:
            return False, f"Errore imprevisto durante la modifica: {e}"

    def completa_appuntamento(self, id_app: int) -> tuple[bool, str]:
        for app in self._appuntamenti_db:
            if app.id == id_app:
                stato_attuale = str(getattr(app, "stato", getattr(app, "_stato", ""))).strip()
                if stato_attuale not in ("Prenotato", "In lavorazione"):
                    return False, (
                        f"Impossibile completare l'appuntamento #{id_app}: "
                        f"stato attuale '{stato_attuale}'."
                    )

                app.stato = "Completato"
                if hasattr(app, "_stato"):
                    app._stato = "Completato"
                return True, f"Appuntamento #{id_app} completato con successo."

        return False, f"Appuntamento #{id_app} non trovato."

    def annulla_appuntamento(self, id_app: int) -> tuple[bool, str]:
        """
        Cambia lo stato in Annullato tramite la macchina a stati dell'entità Appuntamento.
        """
        try:
            app = next((a for a in self._appuntamenti_db if a.id == id_app), None)
            if not app:
                return False, "Operazione non valida: appuntamento inesistente."

            return app.annulla_appuntamento()
        except Exception as e:
            return False, f"Errore imprevisto durante l'annullamento: {e}"
            
    def visualizza_calendario(self) -> List[Appuntamento]:
        """
        Ritorna la lista degli appuntamenti attivi nel calendario.
        """
        return [app for app in self._appuntamenti_db if app._stato != "Annullato"]