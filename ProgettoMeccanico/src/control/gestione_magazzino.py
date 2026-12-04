from datetime import datetime
from typing import Dict, List, Tuple, Optional

# Importazioni coerenti con il tuo Class Diagram
from src.entity.magazzino.ricambio import Ricambio
from src.entity.magazzino.avviso_stock import AvvisoStock
from src.entity.magazzino.fornitore import Fornitore
from src.entity.magazzino.ordine_fornitura import OrdineFornitura
from src.entity.magazzino.riga_ordine import RigaOrdine

class GestioneMagazzino:
    def __init__(self):
        self._catalogo_ricambi: Dict[int, Ricambio] = {}
        self._anagrafica_fornitori: Dict[int, Fornitore] = {}
        self._avvisi_stock: List[AvvisoStock] = []
        self._ordini_emessi: Dict[int, OrdineFornitura] = {}
        
        # Mappa per il Confronto Prezzi: {id_fornitore: {codice_ricambio: prezzo_specifico}}
        self._listini_fornitori: Dict[int, Dict[str, float]] = {}
        self.costi_sostenuti = 0.0

    # ---------------------------------------------------------
    # CASO D'USO: Gestione Ricambi
    # ---------------------------------------------------------
    def registra_ricambio(self, id_ricambio: int, codice: str, nome: str, desc: str, prezzo: float, giacenza: int, soglia: int) -> tuple[bool, str]:
        """Adattato per la GUI: ritorna tuple(successo, messaggio)"""
        if id_ricambio in self._catalogo_ricambi:
            return False, "Errore: Ricambio già esistente con questo ID."
            
        nuovo_ricambio = Ricambio(id_ricambio, codice, nome, desc, prezzo, giacenza, soglia)
        self._catalogo_ricambi[id_ricambio] = nuovo_ricambio
        self._verifica_soglie_e_genera_avvisi()  # «include» Gestione Giacenze
        return True, "Nuovo ricambio registrato nel catalogo."

    def ottieni_catalogo(self) -> List[Ricambio]:
        return list(self._catalogo_ricambi.values())

    # ---------------------------------------------------------
    # CASO D'USO: Gestione Giacenze
    # ---------------------------------------------------------
    def aggiorna_giacenza(self, id_ricambio: int, qta_variazione: int) -> tuple[bool, str, Optional[str]]:
        import time 
        ricambio = self._catalogo_ricambi.get(id_ricambio)
        # 🚀 FIX 1: Restituire None di default per superare il test "assertIsNone"
        msg_riordino = None 
        
        if ricambio:
            try:
                giacenza_attuale = getattr(ricambio, 'giacenzaAttuale', getattr(ricambio, '_giacenza', 0))
                soglia = getattr(ricambio, 'SogliaAvviso', getattr(ricambio, '_soglia_minima', 0))
                codice = getattr(ricambio, 'codice', getattr(ricambio, '_codice', ''))

                # 🚀 FIX 2: Prevenzione Giacenza Negativa (Blocca i meccanici prima che sfalsino i conti)
                if qta_variazione < 0 and (giacenza_attuale + qta_variazione) < 0:
                    return False, f"Giacenza insufficiente! Disponibili: {giacenza_attuale}.", None

                # Se supera il blocco, esegue l'aggiornamento matematico
                ricambio.aggiorna_giacenze(qta_variazione)
                giacenza_post = getattr(ricambio, 'giacenzaAttuale', getattr(ricambio, '_giacenza', 0))
                
                # 🚀 FIX 3: Allarme Sotto Scorta (La parola "SOTTO SCORTA" richiesta dal test)
                if giacenza_post <= soglia:
                    msg_riordino = f"⚠️ SOTTO SCORTA: Il ricambio è sceso a {giacenza_post} pezzi!"
                
                # LOGICA DI AUTO-RIORDINO (Mantenuta inalterata dalla tua versione)
                if qta_variazione < 0 and giacenza_post <= soglia:
                    offerte = self.confronta_prezzi(codice)
                    if offerte:
                        miglior_fornitore, prezzo = offerte[0]
                        qta_ordine = max(10, soglia * 2)
                        
                        id_ordine = int(time.time())
                        id_forn = getattr(miglior_fornitore, 'id', getattr(miglior_fornitore, 'id_f', 0))
                        
                        self.inserisci_ordine(id_ordine, id_forn, [(ricambio.id, qta_ordine)])
                        msg_riordino += f"\nInviato ordine automatico di {qta_ordine}pz a '{miglior_fornitore.nome}'."
                
                self._verifica_soglie_e_genera_avvisi() 
                return True, f"Giacenza aggiornata. Attuale: {giacenza_post}", msg_riordino
                
            except Exception as e:
                return False, f"Errore durante l'aggiornamento: {e}", None
                
        return False, "Ricambio non trovato nel sistema.", None
    
    # ---------------------------------------------------------
    # CASO D'USO: Avvisi Stock Basso («extend»)
    # ---------------------------------------------------------
    def _verifica_soglie_e_genera_avvisi(self) -> None:
        """Controlla le giacenze e innesca la generazione di avvisi se sotto soglia."""
        # Filtra via gli avvisi già risolti
        self._avvisi_stock = [avv for avv in self._avvisi_stock if not avv._risolto]
        
        for ricambio in self._catalogo_ricambi.values():
            if ricambio.giacenza <= ricambio.soglia_minima:
                # Controlla se esiste già un avviso attivo per questo ricambio per evitare duplicati
                avviso_esistente = any(hasattr(a, '_id_ricambio_rif') and a._id_ricambio_rif == ricambio.id for a in self._avvisi_stock)
                
                if not avviso_esistente:
                    nuovo_avviso = AvvisoStock(
                        id_avviso=len(self._avvisi_stock) + 1,
                        data_creazione=datetime.now(),
                        messaggio=f"CRITICITÀ STOCK: {ricambio._nome} (Giacenza: {ricambio._giacenza}/{ricambio._soglia_minima})",
                        risolto=False
                    )
                    nuovo_avviso._id_ricambio_rif = ricambio.id  # Riferimento interno all'entità
                    self._avvisi_stock.append(nuovo_avviso)

    def ottieni_avvisi_attivi(self) -> List[AvvisoStock]:
        return self._avvisi_stock

    # ---------------------------------------------------------
    # CASO D'USO: Gestione Fornitori («include»)
    # ---------------------------------------------------------
    def aggiungi_fornitore(self, id_f: int, nome: str, ind: str, tel: str, email: str) -> tuple[bool, str]:
        if id_f in self._anagrafica_fornitori:
            return False, "Fornitore già registrato."
            
        nuovo_fornitore = Fornitore(id_f, nome, ind, tel, email)
        self._anagrafica_fornitori[id_f] = nuovo_fornitore
        if id_f not in self._listini_fornitori:
            self._listini_fornitori[id_f] = {}  # Inizializza un listino vuoto per il fornitore
        return True, "Fornitore integrato nel sistema."

    def aggiorna_listino_fornitore(self, id_fornitore: int, codice_ricambio: str, prezzo_offerta: float) -> tuple[bool, str]:
        if id_fornitore in self._listini_fornitori:
            self._listini_fornitori[id_fornitore][codice_ricambio] = prezzo_offerta
            return True, "Listino aggiornato."
        return False, "Fornitore non trovato."

    # ---------------------------------------------------------
    # CASO D'USO: Confronto Prezzi Fornitori («include»)
    # ---------------------------------------------------------
    def confronta_prezzi(self, codice_ricambio: str) -> List[Tuple[Fornitore, float]]:
        """
        Interroga i listini dei fornitori per un componente specifico.
        Ritorna una lista ordinata (dal più economico al più costoso).
        """
        risultati_confronto = []
        for id_f, listino in self._listini_fornitori.items():
            if codice_ricambio in listino:
                fornitore = self._anagrafica_fornitori[id_f]
                risultati_confronto.append((fornitore, listino[codice_ricambio]))
                
        # Ordina l'array in base al prezzo (crescente)
        return sorted(risultati_confronto, key=lambda x: x[1])

    # ---------------------------------------------------------
    # CASO D'USO: Inserimento Ordini Fornitori
    # ---------------------------------------------------------
    def inserisci_ordine(self, id_ordine: int, id_fornitore: int, carrello: List[Tuple[int, int]]) -> tuple[bool, str]:
        fornitore = self._anagrafica_fornitori.get(id_fornitore)
        if not fornitore:
            return False, "Operazione annullata: Fornitore non esistente."

        totale_ordine = 0.0
        nuovo_ordine = OrdineFornitura(id_ordine, datetime.now())
        nuovo_ordine._stato = "Confermato"
        nuovo_ordine._righe = []

        for id_ricambio, quantita in carrello:
            ricambio = self._catalogo_ricambi.get(id_ricambio)
            if ricambio:
                codice = getattr(ricambio, 'codice', getattr(ricambio, '_codice', ''))
                prezzo_unitario = getattr(ricambio, 'prezzoUnitario', getattr(ricambio, '_prezzo', 0.0))

                prezzo_applicato = self._listini_fornitori.get(id_fornitore, {}).get(codice, prezzo_unitario)
                totale_riga = prezzo_applicato * quantita
                totale_ordine += totale_riga

                riga = RigaOrdine(len(nuovo_ordine._righe) + 1, quantita, prezzo_applicato, totale_riga)
                nuovo_ordine._righe.append(riga)

                for avviso in self._avvisi_stock:
                    if getattr(avviso, '_id_ricambio_rif', None) == ricambio.id:
                        avviso.risolto = True

        nuovo_ordine._totale = totale_ordine

        self._ordini_emessi[id_ordine] = nuovo_ordine
        self._avvisi_stock = [avv for avv in self._avvisi_stock if not getattr(avv, '_risolto', False)]

        return True, f"Ordine generato con successo. Totale stimato: {totale_ordine:.2f}€"

    def esegui_riordino_automatico(self) -> tuple[bool, str, float]:
        """Controlla le scorte e riordina automaticamente i pezzi sotto la soglia dal fornitore più economico."""
        import time
        pezzi_ordinati = 0
        costo_totale_ordini = 0.0
        dettagli_ordine = []

        for id_ricambio, ricambio in self._catalogo_ricambi.items():
            giacenza = getattr(ricambio, 'giacenzaAttuale', getattr(ricambio, '_giacenza', 0))
            soglia = getattr(ricambio, 'SogliaAvviso', getattr(ricambio, '_soglia_minima', 0))

            if giacenza < soglia:
                qta_ordine = max(5, (soglia * 2) - giacenza)
                codice = getattr(ricambio, 'codice', getattr(ricambio, '_codice', ''))
                nome_pezzo = getattr(ricambio, 'nome', getattr(ricambio, '_nome', 'Pezzo Sconosciuto'))

                offerte = self.confronta_prezzi(codice)
                if offerte:
                    miglior_fornitore, prezzo = offerte[0]
                    id_forn = getattr(miglior_fornitore, 'id', getattr(miglior_fornitore, 'id_f', 0))
                    id_ordine = int(time.time()) + pezzi_ordinati

                    succ, _ = self.inserisci_ordine(id_ordine, id_forn, [(id_ricambio, qta_ordine)])
                    if succ:
                        ricambio.aggiorna_giacenze(qta_ordine)
                        costo_operazione = prezzo * qta_ordine
                        costo_totale_ordini += costo_operazione
                        pezzi_ordinati += 1

                        nome_forn = getattr(miglior_fornitore, 'nome', 'Fornitore')
                        dettagli_ordine.append(f"📦 {qta_ordine}x {nome_pezzo} da {nome_forn} (Tot: €{costo_operazione:.2f})")

        if pezzi_ordinati > 0:
            self.costi_sostenuti += costo_totale_ordini
            msg_finale = (
                f"RIORDINO AUTOMATICO COMPLETATO\nArticoli riassortiti: {pezzi_ordinati}\n"
                f"Spesa totale: €{costo_totale_ordini:.2f}\n\nDettagli:\n" + "\n".join(dettagli_ordine)
            )
            return True, msg_finale, costo_totale_ordini

        return False, "", 0.0