from datetime import datetime
import os
import re
import shutil
import time
import traceback
from typing import Dict, List, Optional

from src.entity.amministrazione.preventivo import Preventivo
from src.entity.amministrazione.fattura import Fattura
from src.entity.amministrazione.pagamento import Pagamento
from src.entity.amministrazione.report import Report
from src.entity.utenti.cliente import Cliente


class GestioneAmministrativa:
    """
    Controller per il package Gestione Amministrativa e Sistema.
    Mantiene il rispetto rigoroso dei diagrammi UML (Casi d'uso e Macchina a stati).
    """
    def __init__(self, dizionario_clienti: Dict[int, Cliente]):
        self._preventivi: Dict[int, Preventivo] = {}
        self._fatture: Dict[int, Fattura] = {}
        self._clienti_ref = dizionario_clienti
        self._log_operazioni: List[str] = []

    # =========================================================
    # CASO D'USO: Tracciamento Operazioni (Log)
    # =========================================================
    def _traccia_log(self, azione: str) -> None:
        """Registra un evento amministrativo in memoria e su file fisico."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        riga_log = f"[{timestamp}] {azione}"
        self._log_operazioni.append(riga_log)

        os.makedirs("data", exist_ok=True)
        try:
            with open("data/operazioni.log", "a", encoding="utf-8") as file_log:
                file_log.write(riga_log + "\n")
        except OSError as e:
            print(f"Avviso: impossibile scrivere su data/operazioni.log: {e}")

    def visualizza_log(self) -> List[str]:
        return self._log_operazioni

    # =========================================================
    # CASI D'USO: Preventivi (Bozza -> Emesso -> Accettato/Rifiutato -> Convertito)
    # =========================================================
    def crea_preventivo(
        self,
        id_doc: int,
        numero: str,
        totale: float,
        data_valida: datetime,
        id_cliente: int
    ) -> tuple[bool, str, Optional[Preventivo]]:
        if id_doc in self._preventivi:
            return False, "Errore: ID già esistente.", None

        cliente = self._clienti_ref.get(id_cliente)
        if not cliente:
            return False, "Cliente non valido o non trovato in anagrafica.", None

        nuovo_preventivo = Preventivo(id_doc, numero, datetime.now(), totale, data_valida)
        nuovo_preventivo._id_cliente = id_cliente

        # Transizione UML: Bozza -> Emesso
        nuovo_preventivo.emetti()

        nuovo_preventivo._nome_cliente = getattr(cliente, 'nome', '')
        nuovo_preventivo._cognome_cliente = getattr(cliente, 'cognome', '')

        self._preventivi[id_doc] = nuovo_preventivo
        self._traccia_log(
            f"Creato preventivo {numero} per {nuovo_preventivo._nome_cliente} {nuovo_preventivo._cognome_cliente}"
        )
        return True, "Preventivo creato con successo.", nuovo_preventivo
    
    def accetta_preventivo(self, id_preventivo: int) -> tuple[bool, str]:
        """Transizione UML: Emesso -> Accettato."""
        prev = self._preventivi.get(id_preventivo)
        if not prev:
            return False, "Preventivo non trovato."

        succ, msg = prev.accetta()
        if succ:
            self._traccia_log(f"Preventivo {prev._numero} accettato.")
        return succ, msg

    def rifiuta_preventivo(self, id_preventivo: int) -> tuple[bool, str]:
        """Transizione UML: Emesso -> Rifiutato."""
        prev = self._preventivi.get(id_preventivo)
        if not prev:
            return False, "Preventivo non trovato."

        succ, msg = prev.rifiuta()
        if succ:
            self._traccia_log(f"Preventivo {prev._numero} rifiutato.")
        return succ, msg

    def converti_in_fattura(self, id_preventivo: int, id_cliente: int) -> tuple[bool, str]:
        """Transizione UML: Accettato -> Convertito (impedisce conversioni ripetute)."""
        prev = self._preventivi.get(id_preventivo)
        if not prev:
            return False, "Preventivo non trovato."

        cliente = self._clienti_ref.get(id_cliente)
        if not cliente:
            return False, "Cliente non trovato."

        id_cliente_prev = getattr(prev, '_id_cliente', None)
        if id_cliente_prev is not None and int(id_cliente_prev) != int(id_cliente):
            return False, "Il cliente indicato non corrisponde all'intestatario del preventivo."

        if prev.stato == "Convertito":
            return False, "Errore: il preventivo è già stato convertito in fattura."
        if prev.stato != "Accettato":
            return False, f"Impossibile convertire il preventivo: stato attuale '{prev.stato}' (deve essere 'Accettato')."

        if getattr(prev, '_id_appuntamento_rif', None):
            return False, "Il preventivo è collegato a una lavorazione: la fattura viene emessa alla sua chiusura."

        stato_precedente = prev.stato
        id_fat = int(prev.id)
        while id_fat in self._fatture:
            id_fat += 1

        try:
            numero_prev = str(getattr(prev, '_numero', getattr(prev, 'numero', '')))
            numero_fattura = numero_prev.replace("PREV", "FAT") if "PREV" in numero_prev else f"FAT-{id_fat}"

            nuova_fattura = Fattura(
                id_doc=id_fat,
                numero=numero_fattura,
                data_emissione=datetime.now(),
                totale=float(prev.totale),
                data_scadenza=prev.data_valida,
                aliquota_iva=0.22,
                id_cliente=id_cliente
            )
            nuova_fattura._id_cliente = id_cliente
            nuova_fattura._nome_cliente = getattr(prev, '_nome_cliente', getattr(cliente, 'nome', ''))
            nuova_fattura._cognome_cliente = getattr(prev, '_cognome_cliente', getattr(cliente, 'cognome', ''))
            nuova_fattura._id_preventivo_rif = prev.id

            # Transizione UML Fattura: Bozza -> Emesso
            nuova_fattura.emetti()

            # Transizione UML Preventivo: Accettato -> Convertito
            prev.stato = "Convertito"
            prev._id_fattura_rif = id_fat
            self._fatture[id_fat] = nuova_fattura

            totale_prev = float(prev.totale)
            if hasattr(cliente, 'saldo_debito'):
                cliente.saldo_debito = round(float(cliente.saldo_debito) + totale_prev, 2)
            else:
                cliente._saldo_debito = round(float(cliente._saldo_debito) + totale_prev, 2)

            self._traccia_log(f"Preventivo {numero_prev} convertito in Fattura {nuova_fattura._numero}.")
            return True, "Documento convertito in Fattura fiscale."
        except Exception as e:
            prev._stato = stato_precedente
            prev._id_fattura_rif = None
            self._fatture.pop(id_fat, None)
            return False, f"Errore durante la conversione: {e}"

    # =========================================================
    # CASO D'USO: Registrazione Pagamenti e Pagamenti Parziali («extend»)
    # =========================================================
    def registra_pagamento(self, id_fattura: int, id_cliente: int, importo: float, metodo: str) -> tuple[bool, str]:
        fattura = self._fatture.get(id_fattura)
        if not fattura:
            return False, "Fattura inesistente."

        cliente = self._clienti_ref.get(id_cliente)
        if not cliente:
            return False, "Cliente inesistente."

        # Verifica corrispondenza cliente <-> fattura
        id_cliente_fattura = getattr(fattura, '_id_cliente', getattr(fattura, 'id_cliente', None))
        if id_cliente_fattura is not None and int(id_cliente_fattura) != int(id_cliente):
            return False, f"Il cliente (ID {id_cliente}) non corrisponde all'intestatario della fattura (ID {id_cliente_fattura})."

        stato_fattura = str(getattr(fattura, 'stato', getattr(fattura, '_stato', ''))).strip()
        if stato_fattura == "Annullato":
            return False, "Impossibile registrare un pagamento su una fattura annullata."
        if stato_fattura == "Bozza":
            return False, "Impossibile registrare un pagamento su una fattura non ancora emessa."
        if stato_fattura == "Pagato":
            return False, "La fattura risulta già completamente saldata."

        try:
            importo_val = float(importo)
        except (TypeError, ValueError):
            return False, "Importo del pagamento non valido."

        if importo_val <= 0:
            return False, "L'importo del pagamento deve essere maggiore di zero."

        totale_fattura = float(getattr(fattura, '_totale', getattr(fattura, 'totale', 0.0)))
        importo_pagato_attuale = float(getattr(fattura, '_importo_pagato', getattr(fattura, 'importo_pagato', 0.0)))
        residuo = max(0.0, round(totale_fattura - importo_pagato_attuale, 2))

        if importo_val > residuo + 1e-6:
            return False, f"L'importo ({importo_val:.2f}€) supera il residuo da pagare ({residuo:.2f}€)."

        # Crea l'oggetto Pagamento e delega a fattura.aggiungi_pagamento()
        # (aggiorna _pagamenti, _importo_pagato e _stato una sola volta)
        id_pag = len(fattura.pagamenti) + 1
        pagamento = Pagamento(id_pag, datetime.now(), importo_val, metodo, f"Rif. Fat {id_fattura}")
        try:
            fattura.aggiungi_pagamento(pagamento)
        except ValueError as e:
            return False, str(e)

        # Abbattimento del debito sul cliente
        saldo_attuale = float(getattr(cliente, 'saldo_debito', getattr(cliente, '_saldo_debito', 0.0)))
        nuovo_saldo = max(0.0, round(saldo_attuale - importo_val, 2))
        if hasattr(cliente, 'saldo_debito'):
            cliente.saldo_debito = nuovo_saldo
        else:
            cliente._saldo_debito = nuovo_saldo

        self._traccia_log(f"Incassati EUR {importo_val:.2f} dal cliente {id_cliente}. Metodo: {metodo}")
        return True, f"Pagamento di {importo_val:.2f}€ registrato con successo."

    # =========================================================
    # FLUSSO: EMISSIONE DOCUMENTO FISCALE DA ORDINE (Activity Diagram)
    # =========================================================
    def emetti_documento_da_ordine(
        self,
        ordine,
        id_cliente: int,
        costo_servizi: float,
        costo_ricambi: float,
        sconto: float,
        importo_pagato_subito: float = 0.0
    ) -> dict:
        """Genera la fattura a fine lavoro; l'assenza di pagamento immediato (0€) non crea alcun Pagamento."""
        risultato = {"successo": False, "messaggio": "", "documento": None}

        try:
            pagato_subito = float(importo_pagato_subito) if importo_pagato_subito is not None else 0.0
            if pagato_subito < 0:
                risultato["messaggio"] = "L'importo pagato subito non può essere negativo."
                return risultato

            # L'identità proviene dall'ordine, mai dal testo libero o dagli omonimi.
            vero_id_cliente = getattr(ordine, '_id_cliente_rif', id_cliente)
            cliente_reale = self._clienti_ref.get(vero_id_cliente)
            if cliente_reale is None:
                risultato["messaggio"] = "Cliente dell'ordine non trovato: emissione annullata."
                return risultato
            nome_c = str(getattr(cliente_reale, 'nome', ''))
            cognome_c = str(getattr(cliente_reale, 'cognome', ''))

            # 2. Calcoli importi
            aliquota_iva = 0.22
            imponibile = round((float(costo_servizi) + float(costo_ricambi)) - float(sconto), 2)
            if imponibile < 0:
                risultato["messaggio"] = "L'imponibile della fattura non può essere negativo."
                return risultato

            totale_ivato = round(imponibile + (imponibile * aliquota_iva), 2)
            if pagato_subito > totale_ivato + 1e-6:
                risultato["messaggio"] = (
                    f"L'importo pagato subito ({pagato_subito:.2f}€) supera il totale della fattura ({totale_ivato:.2f}€)."
                )
                return risultato

            id_doc = int(time.time())
            while id_doc in self._fatture:
                id_doc += 1
            numero_doc = f"FAT-{datetime.now().strftime('%Y%m')}-{len(self._fatture) + 1}"

            # 3. Creazione ed emissione Fattura
            nuova_fattura = Fattura(
                id_doc=id_doc,
                numero=numero_doc,
                data_emissione=datetime.now(),
                totale=totale_ivato,
                data_scadenza=datetime.now(),
                aliquota_iva=aliquota_iva,
                id_cliente=vero_id_cliente
            )
            nuova_fattura.emetti()

            # 4. Assegnazione cliente alla fattura
            nuova_fattura._id_cliente = vero_id_cliente
            nuova_fattura._nome_cliente = nome_c
            nuova_fattura._cognome_cliente = cognome_c

            # 5. Pagamento immediato solo se > 0 (nessun pagamento da 0€ se assente)
            if pagato_subito > 0:
                id_pag = len(nuova_fattura.pagamenti) + 1
                nuovo_pag = Pagamento(id_pag, datetime.now(), pagato_subito, "Immediato", f"Rif. Fat {id_doc}")
                try:
                    nuova_fattura.aggiungi_pagamento(nuovo_pag)
                except ValueError as e_pag:
                    risultato["messaggio"] = str(e_pag)
                    return risultato

            # 6. Aggiornamento debito residuo sul conto del cliente
            cliente_reale = self._clienti_ref.get(vero_id_cliente)
            debito_generato = max(0.0, round(totale_ivato - pagato_subito, 2))
            if cliente_reale and debito_generato > 0:
                saldo_attuale = float(getattr(cliente_reale, 'saldo_debito', getattr(cliente_reale, '_saldo_debito', 0.0)))
                nuovo_saldo = round(saldo_attuale + debito_generato, 2)
                if hasattr(cliente_reale, 'saldo_debito'):
                    cliente_reale.saldo_debito = nuovo_saldo
                elif hasattr(cliente_reale, '_saldo_debito'):
                    cliente_reale._saldo_debito = nuovo_saldo

            self._fatture[id_doc] = nuova_fattura
            self._traccia_log(f"Emessa in automatico {numero_doc} intestata a {nome_c} {cognome_c}")

            risultato["successo"] = True
            risultato["messaggio"] = f"Fattura {numero_doc} autogenerata. Totale: {totale_ivato:.2f}€"
            risultato["documento"] = nuova_fattura

        except Exception as e:
            traceback.print_exc()
            risultato["messaggio"] = f"Errore critico durante l'emissione: {e}"

        return risultato

    # =========================================================
    # CASI D'USO: Reportistica e Backup
    # =========================================================
    def genera_report_crediti(self) -> Report:
        """Generazione Report («include» da Gestione Crediti)"""
        crediti_totali = 0.0
        for c in self._clienti_ref.values():
            crediti_totali += getattr(c, 'saldo_debito', getattr(c, '_saldo_debito', 0.0))

        descrizione = f"Report Finanziario. Totale crediti da riscuotere: EUR {crediti_totali:.2f}"

        nuovo_report = Report(
            id_report=len(self._log_operazioni) + 1,
            descrizione=descrizione,
            tipo="Amministrativo",
            data_generazione=datetime.now()
        )
        self._traccia_log("Generato report di controllo crediti e debiti.")
        return nuovo_report

    def esegui_backup(self) -> tuple[bool, str]:
        """Crea un archivio compresso (.zip) della cartella 'data' dentro 'backup'."""
        try:
            os.makedirs("backup", exist_ok=True)
            if not os.path.exists("data"):
                return False, "Nessun dato trovato da salvare (cartella 'data' mancante)."

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            nome_file = f"backup_officina_{timestamp}"
            percorso_destinazione = os.path.join("backup", nome_file)

            shutil.make_archive(percorso_destinazione, 'zip', "data")

            messaggio = f"Backup eseguito con successo!\nFile creato: {nome_file}.zip"
            self._traccia_log("Eseguito backup completo del sistema.")
            return True, messaggio
        except Exception as e:
            return False, f"Errore critico durante il salvataggio dei dati: {e}"

    # =========================================================
    # CASI D'USO: Modifica e Annullamento Documenti
    # =========================================================
    def annulla_documento(self, id_doc: int, tipo_doc: str) -> tuple[bool, str]:
        """Annulla un documento specificando se è un preventivo o una fattura."""
        if tipo_doc == "preventivo":
            if id_doc in self._preventivi:
                return self._preventivi[id_doc].annulla()
            return False, "Preventivo non trovato."

        elif tipo_doc == "fattura":
            if id_doc in self._fatture:
                fat = self._fatture[id_doc]
                stato = str(getattr(fat, '_stato', '')).strip()
                pagato = float(getattr(fat, '_importo_pagato', 0.0))
                if stato in ["Pagato", "Parziale pagato"] or pagato > 0 or len(fat.pagamenti) > 0:
                    return False, "Impossibile stornare: risultano già dei pagamenti incassati."
                if stato == "Annullato":
                    return False, "La fattura risulta già annullata."

                succ, msg = fat.annulla()
                if succ:
                    id_cli = getattr(fat, '_id_cliente', None)
                    cli = self._clienti_ref.get(id_cli) if id_cli is not None else None
                    if cli is not None:
                        tot_f = float(getattr(fat, '_totale', getattr(fat, 'totale', 0.0)))
                        saldo_att = float(getattr(cli, 'saldo_debito', getattr(cli, '_saldo_debito', 0.0)))
                        nuovo_saldo = max(0.0, round(saldo_att - tot_f, 2))
                        if hasattr(cli, 'saldo_debito'):
                            cli.saldo_debito = nuovo_saldo
                        elif hasattr(cli, '_saldo_debito'):
                            cli._saldo_debito = nuovo_saldo
                return succ, msg
            return False, "Fattura non trovata."

        return False, "Tipo di documento non valido."

    def trasforma_preventivo_in_appuntamento(self, id_doc: int, id_appuntamento=None) -> tuple[bool, str]:
        """Collega la prenotazione senza introdurre nuovi stati del preventivo."""
        prev = self._preventivi.get(id_doc)
        if not prev:
            return False, "Preventivo non trovato."
        if prev.stato == "Emesso":
            ok, msg = prev.accetta()
            if not ok:
                return False, msg
        elif prev.stato == "Fissato Appuntamento":
            # Compatibilità con dati prodotti dalla versione precedente.
            prev._stato = "Accettato"
        if prev.stato != "Accettato":
            return False, f"Impossibile fissare appuntamento: preventivo in stato '{prev.stato}'."
        if id_appuntamento is not None:
            esistente = getattr(prev, '_id_appuntamento_rif', None)
            if esistente is not None and int(esistente) != int(id_appuntamento):
                return False, "Il preventivo è già collegato a un altro appuntamento."
            prev._id_appuntamento_rif = int(id_appuntamento)
        self._traccia_log(f"Appuntamento collegato al preventivo {prev._numero}, stato Accettato.")
        return True, "Appuntamento collegato al preventivo accettato."

    def modifica_preventivo(self, id_doc: int, nuovo_totale: float, nuova_scadenza: datetime) -> tuple[bool, str]:
        """Modifica gli attributi di un preventivo esistente."""
        prev = self._preventivi.get(id_doc)
        if not prev:
            return False, "Preventivo non trovato."

        if prev.stato in ("Annullato", "Rifiutato", "Convertito"):
            return False, f"Impossibile modificare un preventivo in stato '{prev.stato}'."

        prev._totale = nuovo_totale
        prev._data_valida = nuova_scadenza
        self._traccia_log(f"Modificato preventivo {prev._numero}. Nuovo totale: EUR {nuovo_totale}")
        return True, "Preventivo aggiornato con successo."
