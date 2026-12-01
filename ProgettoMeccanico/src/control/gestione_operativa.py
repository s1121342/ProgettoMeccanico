from datetime import datetime
from typing import Dict, List, Optional

from src.entity.officina.ordine_lavoro import OrdineLavoro
from src.entity.officina.veicolo import Veicolo
from src.entity.officina.storico_intervento import StoricoIntervento
from src.entity.utenti.meccanico import Meccanico
from src.entity.utenti.cliente import Cliente
from src.entity.appuntamenti.scadenza import Scadenza
from src.control.gestione_magazzino import GestioneMagazzino


class GestioneOperativa:
    def __init__(self, magazzino: GestioneMagazzino, dizionario_clienti: Dict[int, Cliente], dizionario_meccanici: Dict[int, Meccanico]):
        self._magazzino = magazzino
        self._clienti_ref = dizionario_clienti
        self._meccanici_ref = dizionario_meccanici
        
        self._ordini_lavoro: Dict[int, OrdineLavoro] = {}
        self._veicoli: Dict[int, Veicolo] = {}
        self._veicoli_clienti: Dict[int, List[int]] = {} # Struttura per associazione {id_cliente: [id_veicolo1, ...]}
        self._scadenze_veicoli: List[Scadenza] = []
        
        # Inizializzazione dell'oggetto Storico Interventi richiesto dal Sequence Diagram
        self._storico_interventi: List[StoricoIntervento] = []

    # =========================================================
    # SEZIONE 1: AGGIORNAMENTO STATI E STORICO (Activity/Sequence)
    # =========================================================

    def _registra_storico(self, id_ordine: int, tipo: str, dettaglio: str, utente: str) -> None:
        """Metodo helper per l'invio dati allo storico interventi in background."""
        record = StoricoIntervento(len(self._storico_interventi) + 1, id_ordine, utente, tipo, dettaglio)
        self._storico_interventi.append(record)

    def _trova_meccanico(self, identificativo) -> Optional[Meccanico]:
        """Recupera un meccanico coerente con qualsiasi identificativo (ID int/str, email o oggetto)."""
        if identificativo is None:
            return None

        if hasattr(identificativo, "ruolo"):
            return identificativo if getattr(identificativo, "ruolo", "") != "Titolare" else None

        if identificativo in self._meccanici_ref:
            cand = self._meccanici_ref[identificativo]
            if getattr(cand, "ruolo", "Meccanico") != "Titolare":
                return cand

        id_str = str(identificativo).strip()
        for m in self._meccanici_ref.values():
            if getattr(m, "ruolo", "Meccanico") == "Titolare":
                continue
            m_id = str(getattr(m, "id", getattr(m, "id_utente", ""))).strip()
            m_email = str(getattr(m, "email", "")).strip()
            if id_str == m_id or (m_email and id_str == m_email):
                return m

        return None

    def trova_ordine_per_appuntamento(self, id_appuntamento: int) -> Optional[OrdineLavoro]:
        """Recupera l'OrdineLavoro collegato all'appuntamento indicato."""
        for ordine in self._ordini_lavoro.values():
            if getattr(ordine, "_id_appuntamento_rif", None) == id_appuntamento:
                return ordine
        return None

    def aggiornamento_stato(
        self,
        id_ordine: int,
        nuovo_stato: str,
        note: str,
        tempo_impiegato: float,
        utente_meccanico: str
    ) -> dict:
        ordine = self._ordini_lavoro.get(id_ordine)
        risposta = {"successo": False, "messaggio": ""}

        if not ordine:
            risposta["messaggio"] = "Ordine di Lavoro non trovato."
            return risposta

        if ordine.stato in ("Completato", "Fatturato", "Annullato"):
            risposta["messaggio"] = f"Operazione non consentita: l'ordine #{id_ordine} è già chiuso ({ordine.stato})."
            return risposta

        try:
            ore = float(tempo_impiegato)
        except (TypeError, ValueError):
            risposta["messaggio"] = "Il tempo impiegato non è un numero valido."
            return risposta

        if ore < 0:
            risposta["messaggio"] = "Il tempo impiegato non può essere negativo."
            return risposta

        note_pulite = str(note or "").strip()

        # Valida e applica la transizione solo se lo stato effettivamente cambia
        if nuovo_stato != ordine.stato:
            ok, msg = ordine.imposta_stato(nuovo_stato)
            if not ok:
                risposta["messaggio"] = msg
                return risposta
            self._registra_storico(id_ordine, "Stato", f"Stato aggiornato a: {nuovo_stato}", utente_meccanico)
        elif ore <= 0 and not note_pulite:
            risposta["messaggio"] = (
                f"L'ordine è già in stato '{nuovo_stato}'. Inserisci ore o note per registrare un avanzamento."
            )
            return risposta

        if ore > 0:
            ok_tempo, msg_tempo = ordine.registra_tempo(ore)
            if not ok_tempo:
                risposta["messaggio"] = msg_tempo
                return risposta
            self._registra_storico(id_ordine, "Tempo", f"Aggiunte {ore} ore di lavoro", utente_meccanico)

        if note_pulite:
            ordine.aggiungi_nota(note_pulite)
            self._registra_storico(id_ordine, "Nota", note_pulite, utente_meccanico)

        if nuovo_stato == "Completato" and getattr(ordine, "_meccanico", None):
            ordine._meccanico.disponibile = True

        risposta["successo"] = True
        risposta["messaggio"] = "Aggiornamento completato con successo."
        return risposta
    
    # =========================================================
    # SEZIONE 2: ASSOCIAZIONI E REGISTRAZIONI (Use Case Diagram)
    # =========================================================

    def _gestisci_anagrafica_cliente(self, nome, cognome, telefono):
        import time
        print("\n🔍 --- INIZIO RICERCA ANAGRAFICA ---")
        
        nome_norm = str(nome).strip().title()
        cognome_norm = str(cognome).strip().title()
        telefono_norm = str(telefono).strip()
        
        print(f"🎯 Sto cercando questo Input Normalizzato: Nome:'{nome_norm}' | Cognome:'{cognome_norm}' | Tel:'{telefono_norm}'")
        
        for id_c, c in self._clienti_ref.items():
            c_nome = str(getattr(c, 'nome', '')).strip().title()
            c_cognome_grezzo = str(getattr(c, 'cognome', '')).strip()
            c_cognome_norm = c_cognome_grezzo.title()
            
            # Estraiamo anche il telefono per il confronto
            c_telefono = str(getattr(c, 'telefono', '')).strip()
            
            print(f"   🔄 Confronto con ID {id_c} -> Nome RAM:'{c_nome}' | Cognome RAM:'{c_cognome_grezzo}' | Tel RAM:'{c_telefono}'")
            
            # Controllo combinato Nome + Cognome + Telefono
            if c_nome == nome_norm and c_cognome_norm == cognome_norm:
                if c_telefono == telefono_norm:
                    print("   ✅ MATCH TOTALE TROVATO! È sicuramente la stessa persona.")
                    return c, False
                else:
                    print(f"   ⚠️ OMONIMIA RILEVATA! Stesso nome ma telefono diverso ({c_telefono} vs {telefono_norm}). Salto...")
                
            # Logica di auto-riparazione invariata
            if c_nome == nome_norm and c_cognome_grezzo.startswith("gAAAAAB"):
                print("   🔧 MATCH PARZIALE! Trovato cognome corrotto, applico auto-riparazione.")
                c.cognome = cognome_norm 
                c.telefono = telefono_norm 
                return c, False 
                
        print("❌ NESSUN MATCH TROVATO (o rilevato omonimo)! Procedo a creare un nuovo cliente.")
        
        nuovo_id = int(time.time())
        email_fake = f"{nome_norm.lower().replace(' ', '')}.{cognome_norm.lower().replace(' ', '')}{nuovo_id}@email.it"
        c = Cliente(nuovo_id, nome_norm, cognome_norm, "CF_NON_INSERITO", email_fake, telefono_norm)
        self._clienti_ref[nuovo_id] = c
        print(f"🆕 CREATO NUOVO CLIENTE -> ID Temporale:{nuovo_id}")
        
        return c, True

    def registra_dati_veicolo(self, id_veicolo: int, targa: str, marca: str, modello: str, anno: int, km: int):
        if id_veicolo not in self._veicoli:
            self._veicoli[id_veicolo] = Veicolo(id_veicolo, targa, marca, modello, anno, km)
        return self._veicoli[id_veicolo]

    def gestione_scadenze_veicolo(self, id_veicolo: int, lista_scadenze: list) -> None:
        """Aggiunge scadenze (es. revisione, bollo) al veicolo appena registrato."""
        veicolo = next(
            (v for v in self._veicoli.values() if getattr(v, 'id', getattr(v, 'id_veicolo', 0)) == id_veicolo),
            None
        )

        if veicolo:
            for scadenza_dati in lista_scadenze:
                nuova_scadenza = Scadenza(
                    id=len(self._scadenze_veicoli) + 1,
                    data_scadenza=scadenza_dati.get('data'),
                    descrizione=scadenza_dati.get('descrizione'),
                    tipo=scadenza_dati.get('tipo'),
                    avviso_inviato=False
                )
                nuova_scadenza.id_veicolo_rif = id_veicolo
                nuova_scadenza.targa_rif = getattr(veicolo, 'targa', getattr(veicolo, '_targa', 'N/D'))
                self._scadenze_veicoli.append(nuova_scadenza)

    def visualizza_storico_interventi(self, id_veicolo: int) -> List[OrdineLavoro]:
        """Consulta per ID; accetta anche targhe e riferimenti CSV legacy."""
        chiavi = {str(id_veicolo).strip().upper()}
        for veicolo in self._veicoli.values():
            ident = str(getattr(veicolo, 'id', getattr(veicolo, 'id_veicolo', '')))
            targa = str(getattr(veicolo, 'targa', '')).strip().upper()
            if str(id_veicolo).strip().upper() in (ident, targa):
                chiavi.update((ident, targa))
        return [ordine for ordine in self._ordini_lavoro.values()
                if str(getattr(ordine, '_id_veicolo_rif', '')).strip().upper() in chiavi
                and ordine.stato in ('Completato', 'Fatturato')]

    def associa_veicoli_clienti(self, id_cliente: int, id_veicolo: int, dati_veicolo: dict = None) -> None:
        """«include» Registrazione Dati Veicolo"""
        if id_veicolo not in self._veicoli and dati_veicolo:
            self.registra_dati_veicolo(id_veicolo, **dati_veicolo)
            
        if id_cliente not in self._veicoli_clienti:
            self._veicoli_clienti[id_cliente] = []
            
        if id_veicolo not in self._veicoli_clienti[id_cliente]:
            self._veicoli_clienti[id_cliente].append(id_veicolo)

    def assegna_lavoro_meccanico(self, id_ordine: int, id_meccanico) -> bool:
        ordine = self._ordini_lavoro.get(id_ordine)
        meccanico = self._trova_meccanico(id_meccanico)

        if ordine and meccanico and getattr(meccanico, "disponibile", True):
            ok, _ = ordine.assegna_meccanico(meccanico)
            if ok:
                meccanico.disponibile = False
                return True
        return False

    def associa_ordine_cliente_veicolo(self, id_ordine: int, id_cliente: int, id_veicolo: int, id_meccanico, dati_veicolo: dict = None) -> None:
        """
        «include» Associazione Veicoli Clienti
        «include» Assegnazione Lavoro Meccanico
        """
        self.associa_veicoli_clienti(id_cliente, id_veicolo, dati_veicolo)
        
        ordine = self._ordini_lavoro.get(id_ordine)
        if ordine:
            ordine._id_cliente_rif = id_cliente
            ordine._id_veicolo_rif = id_veicolo
            self.assegna_lavoro_meccanico(id_ordine, id_meccanico)

    def crea_ordine_lavoro(self, id_ordine: int, id_cliente: int, id_veicolo, id_meccanico, problema: str, id_appuntamento: Optional[int] = None) -> Optional[OrdineLavoro]:
        """Crea un nuovo OrdineLavoro e gli assegna il meccanico reale."""
        if id_appuntamento is not None:
            esistente = self.trova_ordine_per_appuntamento(id_appuntamento)
            if esistente:
                return esistente

        meccanico = self._trova_meccanico(id_meccanico)
        if not meccanico or not getattr(meccanico, "disponibile", True):
            return None

        nuovo_ordine = OrdineLavoro(id_ordine, datetime.now(), problema, "Creato", 0)
        nuovo_ordine._id_cliente_rif = id_cliente
        nuovo_ordine._id_veicolo_rif = id_veicolo
        nuovo_ordine._id_appuntamento_rif = id_appuntamento

        ok, _ = nuovo_ordine.assegna_meccanico(meccanico)
        if not ok:
            return None

        meccanico.disponibile = False
        self._ordini_lavoro[id_ordine] = nuovo_ordine
        self._registra_storico(
            id_ordine,
            "Creazione",
            f"Ordine creato e assegnato a {meccanico.nome} {meccanico.cognome}",
            f"{meccanico.nome} {meccanico.cognome}"
        )
        return nuovo_ordine

    def _cerca_meccanico_disponibile(self, data_prevista: datetime = None) -> Optional[Meccanico]:
        """Sequence Diagram: cercaMeccanicoDisponibile(dataPrevista)"""
        for m in self._meccanici_ref.values():
            if getattr(m, "ruolo", "Meccanico") != "Titolare" and getattr(m, "disponibile", True):
                return m
        return None

    def tracciamento_tempo_lavorazione(self, id_ordine: int, ore_impiegate: int) -> None:
        """Metodo isolato per il tracciamento del tempo esterno all'aggiornamento di stato («extend»)"""
        ordine = self._ordini_lavoro.get(id_ordine)
        if ordine:
            ordine.registra_tempo(ore_impiegate)
