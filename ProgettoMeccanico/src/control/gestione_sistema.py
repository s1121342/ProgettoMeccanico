from typing import Optional, Dict, List, Sequence
import csv
import os
import re
import time
from datetime import datetime, timedelta
import pandas as pd

from src.entity.appuntamenti.scadenza import Scadenza
from src.entity.officina.veicolo import Veicolo
from src.control.gestione_dati import CaricatoreDatiPandas
from src.control.gestione_autenticazione import GestioneAutenticazione
from src.control.gestione_magazzino import GestioneMagazzino
from src.control.gestione_operativa import GestioneOperativa
from src.control.gestione_appuntamenti import GestioneAppuntamenti
from src.control.gestione_amministrativa import GestioneAmministrativa

from src.entity.utenti.utente import Utente
from src.entity.utenti.cliente import Cliente
from src.entity.utenti.meccanico import Meccanico
from src.entity.utenti.titolare import Titolare
from src.entity.appuntamenti.appuntamento import Appuntamento
from src.entity.amministrazione.preventivo import Preventivo
from src.entity.amministrazione.fattura import Fattura
from src.entity.appuntamenti.notifica import Notifica


class GestoreSistema:
    def __init__(self, data_folder: str = "data"):
        self.data_folder = data_folder
        self.caricatore = CaricatoreDatiPandas(data_folder=data_folder)

        from utils.sicurezza import GestoreCrittografia
        self.cripto = GestoreCrittografia()

        self._utenti: Dict[str, Utente] = {}
        self._veicoli: Dict[str, Veicolo] = {}
        self._clienti: Dict[int, Cliente] = {}

        self.autenticazione = GestioneAutenticazione()
        self.magazzino = GestioneMagazzino()
        self.amministrazione = GestioneAmministrativa(self._clienti)
        self.appuntamenti = GestioneAppuntamenti()
        self._notifiche: List[Notifica] = []
        self.operativa = GestioneOperativa(self.magazzino, self._clienti, self._utenti)
        self.operativa._veicoli = self._veicoli

        self._carica_dati_salvati()
        self.carica_scadenze()
        self.magazzino._verifica_soglie_e_genera_avvisi()

        self.log_automazioni = []

        # 1. Controllo e invio SMS simulato per scadenze
        sms_inviati = self.invia_promemoria_scadenze()
        if sms_inviati:
            self.log_automazioni.extend(sms_inviati)

        # 2. Controllo scorte e riordino automatico all'avvio
        succ_mag, msg_mag, spesa = self.magazzino.esegui_riordino_automatico()
        if succ_mag:
            if spesa > 0:
                self._registra_spesa_interna(spesa, "Riordino automatico all'avvio")
            self.salva_magazzino_su_disco()
            self.log_automazioni.append(msg_mag)

        # 3. Controllo appuntamenti scaduti
        avvisi_app = self.controlla_appuntamenti_scaduti(giorni_tolleranza=7)
        if avvisi_app:
            self.log_automazioni.extend(avvisi_app)

    def _percorso(self, nome_file: str) -> str:
        return os.path.join(self.data_folder, nome_file)

    @staticmethod
    def _genera_id_univoco(ids_esistenti) -> int:
        candidato = int(time.time())
        esistenti = set()
        for x in ids_esistenti:
            try:
                esistenti.add(int(x))
            except (TypeError, ValueError):
                pass
        while candidato in esistenti:
            candidato += 1
        return candidato

    def _utenti_per_id(self) -> Dict[int, Utente]:
        mappa: Dict[int, Utente] = {}
        for u in self._utenti.values():
            id_u = getattr(u, "id", getattr(u, "id_utente", None))
            if id_u is not None:
                mappa[int(id_u)] = u
        return mappa

    def _carica_dati_salvati(self):
        # --- 1. BLOCCO UTENTI ---
        self._utenti.clear()
        utenti_per_id = self.caricatore.carica_utenti()
        for u in utenti_per_id.values():
            email_chiara = str(getattr(u, "email", "")).strip()
            if email_chiara:
                self._utenti[email_chiara] = u

        if not self._utenti:
            u = Titolare(1, "Titolare", "Emergenza", "admin@officina.it", "", datetime(1980, 1, 1), "Admin", "IT00000000000")
            u.id = 1
            u.id_utente = 1
            u._id = 1
            u.ruolo = "Titolare"
            u.disponibile = True
            u.imposta_password("admin123")
            self._utenti["admin@officina.it"] = u
            self.salva_utenti_su_disco()

        self.operativa._meccanici_ref = self._utenti

        # --- 2. BLOCCO CLIENTI ---
        self._clienti.clear()
        self._clienti.update(self.caricatore.carica_clienti())

        # --- 3. CARICAMENTO VEICOLI DA CSV ---
        self._veicoli.clear()
        path_veicoli = self._percorso("veicoli.csv")
        if os.path.exists(path_veicoli) and os.path.getsize(path_veicoli) > 0:
            try:
                df_v = pd.read_csv(path_veicoli)
                df_v.columns = df_v.columns.str.strip()
                for idx, r in df_v.iterrows():
                    id_veicolo = int(r["id_veicolo"]) if "id_veicolo" in df_v.columns and pd.notna(r["id_veicolo"]) else idx + 1
                    targa = str(r["targa"]).strip().upper().replace(" ", "")
                    marca = str(r["marca"]) if "marca" in df_v.columns and pd.notna(r["marca"]) else ""
                    modello = str(r["modello"]) if "modello" in df_v.columns and pd.notna(r["modello"]) else ""
                    anno = int(r["anno_immatricolazione"]) if "anno_immatricolazione" in df_v.columns and pd.notna(r["anno_immatricolazione"]) else 2020
                    km = int(r["chilometraggio"]) if "chilometraggio" in df_v.columns and pd.notna(r["chilometraggio"]) else 0
                    note = str(r["note"]) if "note" in df_v.columns and pd.notna(r["note"]) else ""

                    v = Veicolo(id_veicolo, targa, marca, modello, anno, km, note)
                    id_c = 0
                    if "id_cliente" in df_v.columns and pd.notna(r["id_cliente"]):
                        id_c = int(r["id_cliente"])
                    elif "id_proprietario" in df_v.columns and pd.notna(r["id_proprietario"]):
                        id_c = int(r["id_proprietario"])

                    v.id = id_veicolo
                    v.id_veicolo = id_veicolo
                    v.id_cliente = id_c
                    v.id_proprietario = id_c
                    v._id_cliente = id_c

                    self._veicoli[targa] = v
            except Exception as e:
                print(f"Errore veicoli: {e}")

        # --- 4. CARICAMENTO APPUNTAMENTI ---
        self.appuntamenti._appuntamenti_db.clear()
        path_app = self._percorso("appuntamenti.csv")
        if os.path.exists(path_app) and os.path.getsize(path_app) > 0:
            try:
                df_a = pd.read_csv(path_app)
                df_a.columns = df_a.columns.str.strip()
                for _, r in df_a.iterrows():
                    id_a = int(r["id_appuntamento"])
                    dt_a = datetime.strptime(str(r["data_ora"]).strip(), "%Y-%m-%d %H:%M:%S")
                    durata = int(r["durata"]) if "durata" in df_a.columns and pd.notna(r["durata"]) else 60
                    stato_a = str(r["stato"]).strip() if "stato" in df_a.columns and pd.notna(r["stato"]) else "Prenotato"
                    app = Appuntamento(id_a, dt_a, str(r["descrizione"]), durata, stato_a)
                    app.macro_area = (
                        str(r["macro_area"])
                        if "macro_area" in df_a.columns and pd.notna(r["macro_area"])
                        else "Riparazione/Manutenzione"
                    )
                    if "id_meccanico" in df_a.columns and pd.notna(r["id_meccanico"]) and str(r["id_meccanico"]).strip() != "":
                        app.id_meccanico = int(float(r["id_meccanico"]))
                    if "id_ordine_rif" in df_a.columns and pd.notna(r["id_ordine_rif"]) and str(r["id_ordine_rif"]).strip() != "":
                        app.id_ordine_rif = int(float(r["id_ordine_rif"]))
                    if "id_preventivo" in df_a.columns and pd.notna(r["id_preventivo"]):
                        app.id_preventivo = int(float(r["id_preventivo"]))
                    self.appuntamenti._appuntamenti_db.append(app)
            except Exception as e:
                print(f"Errore caricamento appuntamenti: {e}")

        # --- 5. CARICAMENTO MAGAZZINO ---
        self.magazzino._catalogo_ricambi.clear()
        self.magazzino._catalogo_ricambi.update(self.caricatore.carica_ricambi())

        path_forn = self._percorso("fornitori.csv")
        if os.path.exists(path_forn) and os.path.getsize(path_forn) > 0:
            try:
                df_f = pd.read_csv(path_forn)
                for _, f in df_f.iterrows():
                    self.magazzino.aggiungi_fornitore(
                        int(f["id_f"]),
                        str(f["nome"]),
                        self.cripto.decifra_testo(str(f.get("indirizzo", ""))),
                        self.cripto.decifra_testo(str(f.get("telefono", ""))),
                        self.cripto.decifra_testo(str(f["email"])),
                    )
            except Exception as e:
                print(f"Errore caricamento fornitori: {e}")

        path_listini = self._percorso("listini.csv")
        if os.path.exists(path_listini) and os.path.getsize(path_listini) > 0:
            try:
                df_l = pd.read_csv(path_listini)
                for _, l in df_l.iterrows():
                    self.magazzino.aggiorna_listino_fornitore(
                        int(l["id_fornitore"]), str(l["codice_ricambio"]), float(l["prezzo"])
                    )
            except Exception as e:
                print(f"Errore caricamento listini: {e}")

        # --- 6. CARICAMENTO ORDINI DI LAVORO E STORICO INTERVENTI ---
        self.operativa._ordini_lavoro.clear()
        self.operativa._ordini_lavoro.update(
            self.caricatore.carica_ordini_lavoro(utenti_per_id=self._utenti_per_id())
        )

        for ordine in self.operativa._ordini_lavoro.values():
            riferimento = getattr(ordine, '_id_veicolo_rif', None)
            veicolo = self._veicoli.get(str(riferimento).strip().upper())
            if veicolo is not None:
                ordine._id_veicolo_rif = int(veicolo.id)
                ordine.id_veicolo = int(veicolo.id)

        apps_by_id = {int(a.id): a for a in self.appuntamenti._appuntamenti_db}
        for ord_obj in self.operativa._ordini_lavoro.values():
            id_app_rif = getattr(ord_obj, "_id_appuntamento_rif", getattr(ord_obj, "id_appuntamento", None))
            if id_app_rif and int(id_app_rif) in apps_by_id:
                app_col = apps_by_id[int(id_app_rif)]
                app_col.id_ordine_rif = int(ord_obj.id)
                id_mec_ord = getattr(ord_obj, "_id_meccanico_rif", getattr(ord_obj, "id_meccanico", None))
                if id_mec_ord:
                    app_col.id_meccanico = int(id_mec_ord)

                stato_app = str(getattr(app_col, "stato", getattr(app_col, "_stato", ""))).strip()
                if stato_app in ("In lavorazione", "In pausa") and ord_obj.stato not in ("Completato", "Fatturato", "Annullato"):
                    if ord_obj.stato != stato_app:
                        ord_obj._stato = stato_app
                    if getattr(ord_obj, "meccanico", None) is not None:
                        ord_obj.meccanico.disponibile = (stato_app == "In pausa")
                elif stato_app == "Prenotato" and ord_obj.stato in ("In lavorazione", "In pausa"):
                    app_col.stato = ord_obj.stato
                    if hasattr(app_col, "_stato"):
                        app_col._stato = ord_obj.stato
                    if getattr(ord_obj, "meccanico", None) is not None:
                        ord_obj.meccanico.disponibile = (ord_obj.stato == "In pausa")

        self.operativa._storico_interventi.clear()
        self.operativa._storico_interventi.extend(self.caricatore.carica_storico_interventi())

        # --- 7. CARICAMENTO AMMINISTRAZIONE ---
        mappa_nomi_clienti = {
            " ".join(f"{getattr(c, 'nome', '')} {getattr(c, 'cognome', '')}".split()).lower(): int(cid)
            for cid, c in self._clienti.items()
        }

        self.amministrazione._preventivi.clear()
        path_prev = self._percorso("preventivi.csv")
        if os.path.exists(path_prev) and os.path.getsize(path_prev) > 0:
            try:
                df_p = pd.read_csv(path_prev)
                for _, r in df_p.iterrows():
                    p = Preventivo(
                        int(r["id"]),
                        str(r["numero"]),
                        pd.to_datetime(r["data"]).to_pydatetime(),
                        float(r["totale"]),
                        pd.to_datetime(r["scadenza"]).to_pydatetime(),
                    )
                    p._stato = str(r["stato"]).strip()
                    p._tipo_intervento = (
                        str(r["tipo_intervento"])
                        if "tipo_intervento" in df_p.columns and pd.notna(r["tipo_intervento"])
                        else "Non specificato"
                    )
                    nome_p = str(r["nome_cliente"]).strip() if "nome_cliente" in df_p.columns and pd.notna(r["nome_cliente"]) else ""
                    cognome_p = str(r["cognome_cliente"]).strip() if "cognome_cliente" in df_p.columns and pd.notna(r["cognome_cliente"]) else ""
                    id_cli_p = int(r["id_cliente"]) if "id_cliente" in df_p.columns and pd.notna(r["id_cliente"]) else 0
                    if id_cli_p <= 0 and (nome_p or cognome_p):
                        id_cli_p = mappa_nomi_clienti.get(" ".join(f"{nome_p} {cognome_p}".split()).lower(), 0)

                    p._id_cliente = id_cli_p
                    p._nome_cliente = nome_p
                    p._cognome_cliente = cognome_p
                    if p._stato == "Fissato Appuntamento":
                        p._stato = "Accettato"
                    for campo in ("id_appuntamento", "id_fattura"):
                        if campo in df_p.columns and pd.notna(r[campo]):
                            setattr(p, "_" + campo + "_rif", int(float(r[campo])))
                    self.amministrazione._preventivi[p.id] = p
            except Exception as e:
                print(f"Errore preventivi: {e}")

        self.amministrazione._fatture.clear()
        path_fat = self._percorso("fatture.csv")
        if os.path.exists(path_fat) and os.path.getsize(path_fat) > 0:
            try:
                df_f = pd.read_csv(path_fat)
                for _, r in df_f.iterrows():
                    nome_f = str(r["nome_cliente"]).strip() if "nome_cliente" in df_f.columns and pd.notna(r["nome_cliente"]) else ""
                    cognome_f = str(r["cognome_cliente"]).strip() if "cognome_cliente" in df_f.columns and pd.notna(r["cognome_cliente"]) else ""
                    id_cli_fat = int(r["id_cliente"]) if "id_cliente" in df_f.columns and pd.notna(r["id_cliente"]) else 0
                    if id_cli_fat <= 0 and (nome_f or cognome_f):
                        id_cli_fat = mappa_nomi_clienti.get(" ".join(f"{nome_f} {cognome_f}".split()).lower(), 0)

                    f = Fattura(
                        int(r["id"]),
                        str(r["numero"]),
                        pd.to_datetime(r["data"]).to_pydatetime(),
                        float(r["totale"]),
                        pd.to_datetime(r["scadenza"]).to_pydatetime(),
                        float(r["iva"]),
                        id_cliente=id_cli_fat,
                    )
                    f._stato = str(r["stato"]).strip()
                    f._importo_pagato = float(r["pagato"]) if pd.notna(r.get("pagato")) else 0.0
                    f._id_cliente = id_cli_fat
                    f._nome_cliente = nome_f
                    f._cognome_cliente = cognome_f
                    if "id_preventivo" in df_f.columns and pd.notna(r["id_preventivo"]):
                        f._id_preventivo_rif = int(float(r["id_preventivo"]))
                    self.amministrazione._fatture[f.id] = f
            except Exception as e:
                print(f"Errore fatture: {e}")

        self.caricatore.carica_pagamenti_su_fatture(self.amministrazione._fatture)

        for app in self.appuntamenti._appuntamenti_db:
            for prev in self.amministrazione._preventivi.values():
                numero = str(getattr(prev, '_numero', ''))
                collegato = getattr(app, 'id_preventivo', None) == prev.id
                legacy = numero and re.search(r"Rif\.\s*" + re.escape(numero) + r"(?=\s|$)", app.descrizione)
                if collegato or legacy:
                    app.id_preventivo = prev.id
                    prev._id_appuntamento_rif = app.id
                    ordine = self.operativa.trova_ordine_per_appuntamento(app.id)
                    id_fat = getattr(ordine, '_id_fattura_rif', None) if ordine else None
                    if id_fat in self.amministrazione._fatture:
                        prev._id_fattura_rif = id_fat
                        prev._stato = 'Convertito'
                        self.amministrazione._fatture[id_fat]._id_preventivo_rif = prev.id
                    break

        self.amministrazione._spese = []
        path_spese = self._percorso("spese.csv")
        if os.path.exists(path_spese) and os.path.getsize(path_spese) > 0:
            try:
                df_s = pd.read_csv(path_spese)
                for _, r in df_s.iterrows():
                    self.amministrazione._spese.append({
                        "data": pd.to_datetime(r["data"]).to_pydatetime(),
                        "importo": float(r["importo"]),
                        "descrizione": str(r["descrizione"]),
                    })
            except Exception as e:
                print(f"⚠️ Errore caricamento spese.csv: {e}")

    # =========================================================
    # SESSIONE, LOGIN / LOGOUT E CONTROLLO PERMESSI NEI SERVIZI
    # =========================================================
    def esegui_login(self, email: str, password: str) -> tuple[bool, str]:
        email_pulita = str(email or "").strip()
        pwd_pulita = str(password or "")
        succ, msg = self.autenticazione.login(email_pulita, pwd_pulita, self._utenti)
        if succ:
            # Aggiorna eventuali hash migrati durante il primo login
            self.salva_utenti_su_disco()
        return succ, msg

    def esegui_logout(self) -> tuple[bool, str]:
        return self.autenticazione.logout()

    def is_autenticato(self) -> bool:
        return self.autenticazione.is_autenticato()

    def get_sessione_corrente(self):
        return self.autenticazione.sessione_corrente

    def get_utente_corrente(self) -> Optional[Utente]:
        return self.autenticazione.ottieni_utente_loggato()

    def _richiedi_permesso(self, ruoli_ammessi: Optional[Sequence[str]] = None) -> tuple[bool, str]:
        return self.autenticazione.verifica_permesso(ruoli_ammessi)

    def ottieni_lista_dipendenti(self) -> list:
        return list(self._utenti.values())

    def aggiungi_dipendente(self, dati: dict) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare",))
        if not autorizzato:
            return False, msg_perm

        email = str(dati["email"]).strip()
        if email in self._utenti:
            return False, "Email già in uso."

        id_u = self._genera_id_univoco(self._utenti_per_id().keys())
        data_nascita = dati.get("data_nascita", datetime(1980, 1, 1))

        if dati["ruolo"] == "Titolare":
            u = Titolare(
                id_u, dati["nome"], dati["cognome"], email, dati.get("telefono", ""),
                data_nascita, dati.get("livello_accesso", "Admin"), dati.get("partita_iva", "IT00000000000")
            )
        else:
            u = Meccanico(
                id_u, dati["nome"], dati["cognome"], email, dati.get("telefono", ""),
                data_nascita, dati.get("specializzazione", "Generico"), dati.get("prezzo_ora", 35.0), True
            )

        u.id = id_u
        u.id_utente = id_u
        u._id = id_u
        u.ruolo = dati["ruolo"]
        u.imposta_password(dati["password"])

        self._utenti[email] = u
        self.salva_utenti_su_disco()
        return True, "Dipendente aggiunto."

    def elimina_dipendente(self, email: str) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare",))
        if not autorizzato:
            return False, msg_perm

        if email not in self._utenti:
            return False, "Utente non trovato."
        if getattr(self._utenti[email], "ruolo", "").lower() == "titolare":
            return False, "Impossibile eliminare il Titolare."
        del self._utenti[email]
        self.salva_utenti_su_disco()
        return True, "Dipendente rimosso."

    # =========================================================
    # GESTIONE COMBINATA CLIENTI / VEICOLI / APPUNTAMENTI
    # =========================================================
    def ottieni_lista_clienti(self) -> list:
        return list(self._clienti.values())

    def _gestisci_anagrafica_cliente(self, nome, cognome, telefono, codice_fiscale=""):
        nome_norm = str(nome).strip().title()
        cognome_norm = str(cognome).strip().title()
        telefono_norm = str(telefono).strip()
        cf_norm = str(codice_fiscale).strip().upper()

        for id_c, c in self._clienti.items():
            c_nome = str(getattr(c, "nome", "")).strip().title()
            c_cognome_grezzo = str(getattr(c, "cognome", "")).strip()
            c_cognome = c_cognome_grezzo.title()
            c_telefono = str(getattr(c, "telefono", "")).strip()
            c_cf = str(getattr(c, "codice_fiscale", getattr(c, "cf", ""))).strip().upper()

            if cf_norm and cf_norm != "CF_NON_INSERITO" and c_cf == cf_norm:
                c.nome = nome_norm
                c.cognome = cognome_norm
                c.telefono = telefono_norm
                return c, False

            if c_nome == nome_norm and c_cognome == cognome_norm and c_telefono == telefono_norm:
                if cf_norm and cf_norm != "CF_NON_INSERITO":
                    if hasattr(c, "codice_fiscale"):
                        c.codice_fiscale = cf_norm
                    else:
                        c.cf = cf_norm
                return c, False

            if c_nome == nome_norm and c_cognome_grezzo.startswith("gAAAAAB"):
                c.cognome = cognome_norm
                c.telefono = telefono_norm
                if cf_norm and cf_norm != "CF_NON_INSERITO":
                    if hasattr(c, "codice_fiscale"):
                        c.codice_fiscale = cf_norm
                    else:
                        c.cf = cf_norm
                return c, False

        nuovo_id = self._genera_id_univoco(self._clienti.keys())
        email_fake = f"{nome_norm.lower().replace(' ', '')}.{cognome_norm.lower().replace(' ', '')}{nuovo_id}@email.it"
        cf_da_inserire = cf_norm if cf_norm else "CF_NON_INSERITO"

        nuovo_cliente = Cliente(nuovo_id, nome_norm, cognome_norm, cf_da_inserire, email_fake, telefono_norm)
        nuovo_cliente.id = nuovo_id
        nuovo_cliente.id_utente = nuovo_id
        nuovo_cliente._id = nuovo_id
        self._clienti[nuovo_id] = nuovo_cliente
        return nuovo_cliente, True

    def _conta_meccanici_attivi(self) -> int:
        tot = 0
        for d in self.ottieni_lista_dipendenti():
            ruolo = str(getattr(d, "ruolo", d.__class__.__name__)).strip().lower()
            if isinstance(d, Meccanico) or ruolo == "meccanico":
                tot += 1
        return tot

    def _verifica_disponibilita_officina(self, data_inizio, durata_minuti, id_app_da_ignorare=None) -> tuple[bool, str]:
        """
        Verifica la capacità dell'officina nell'intervallo richiesto:
        - Se ci sono 0 meccanici in organico, non c'è mai disponibilità.
        - Calcola il picco reale di lavorazioni contemporanee nell'intervallo [data_inizio, data_fine].
        """
        numero_meccanici = self._conta_meccanici_attivi()
        if numero_meccanici <= 0:
            return False, "Nessun meccanico disponibile in organico: impossibile fissare lavorazioni."

        data_fine = data_inizio + timedelta(minutes=durata_minuti)
        eventi: list[tuple[datetime, int]] = []

        for app in self.appuntamenti.visualizza_calendario():
            stato_attuale = str(getattr(app, "stato", getattr(app, "_stato", ""))).strip()
            if stato_attuale in ("Completato", "Annullato", "Chiuso") or app.id == id_app_da_ignorare:
                continue

            inizio_esistente = app.data_ora
            durata_esistente = int(getattr(app, "durata", 60) or 60)
            fine_esistente = inizio_esistente + timedelta(minutes=durata_esistente)

            if (data_inizio < fine_esistente) and (data_fine > inizio_esistente):
                s = max(data_inizio, inizio_esistente)
                e = min(data_fine, fine_esistente)
                if s < e:
                    eventi.append((s, +1))
                    eventi.append((e, -1))

        # Ordina cronologicamente; a parità di istante chiude (-1) prima di aprire (+1)
        eventi.sort(key=lambda item: (item[0], item[1]))

        concomitanti_correnti = 0
        picco_concomitanza = 0
        for _, delta in eventi:
            concomitanti_correnti += delta
            if concomitanti_correnti > picco_concomitanza:
                picco_concomitanza = concomitanti_correnti

        if picco_concomitanza >= numero_meccanici:
            return False, (
                f"Capacità massima raggiunta!\n\n"
                f"L'officina dispone di {numero_meccanici} meccanico/i e risultano già "
                f"{picco_concomitanza} lavorazioni contemporanee tra le {data_inizio.strftime('%H:%M')} "
                f"e le {data_fine.strftime('%H:%M')}."
            )

        return True, "Slot disponibile."

    def aggiungi_veicolo(self, targa: str, marca: str, modello: str, id_cliente: int, anno: int = 2020, km: int = 0, note: str = "") -> bool:
        targa_pulita = str(targa).upper().replace(" ", "")
        if targa_pulita in self._veicoli:
            return False

        ids_veicoli = [getattr(v, "id", getattr(v, "id_veicolo", 0)) for v in self._veicoli.values()]
        nuovo_id_veicolo = self._genera_id_univoco(ids_veicoli)

        nuovo_veicolo = Veicolo(nuovo_id_veicolo, targa_pulita, marca, modello, anno, km, note)
        nuovo_veicolo.id = nuovo_id_veicolo
        nuovo_veicolo.id_veicolo = nuovo_id_veicolo
        nuovo_veicolo.id_cliente = id_cliente
        nuovo_veicolo.id_proprietario = id_cliente
        nuovo_veicolo._id_cliente = id_cliente

        self._veicoli[targa_pulita] = nuovo_veicolo
        return True

    def _pianifica_promemoria_appuntamento(self, id_app: int, data_ora: datetime, desc: str, targa_pulita: str) -> None:
        veicolo = self._veicoli.get(targa_pulita)
        id_veicolo = int(getattr(veicolo, "id", getattr(veicolo, "id_veicolo", 0))) if veicolo else None
        ids_scad = [getattr(s, "id", 0) for s in self.operativa._scadenze_veicoli]
        nuovo_id = self._genera_id_univoco(ids_scad)

        promemoria = Scadenza(
            id=nuovo_id,
            data_scadenza=data_ora,
            descrizione=f"Promemoria appuntamento #{id_app}: {desc}",
            tipo="Promemoria Appuntamento",
            avviso_inviato=False,
        )
        promemoria.id_veicolo_rif = id_veicolo
        promemoria.targa_rif = targa_pulita
        self.operativa._scadenze_veicoli.append(promemoria)
        self.salva_scadenze()

    def _registra_notifica_cliente(self, messaggio: str, tipo: str = "Appuntamento") -> Notifica:
        id_notifica = self._genera_id_univoco([n.id for n in self._notifiche])
        notifica_obj = Notifica(
            id_notifica=id_notifica,
            data_invio=datetime.now(),
            messaggio=messaggio,
            stato_invio="Inviata",
            tipo=tipo,
        )
        self._notifiche.append(notifica_obj)
        self.amministrazione._traccia_log(messaggio)
        return notifica_obj

    def registra_prenotazione_completa(
        self, id_app, data_ora, desc, durata, nome, cognome, tel, targa, marca, mod,
        macro_area="Riparazione/Manutenzione", anno=2020, km=0, note_v="", cf=""
    ) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare",))
        if not autorizzato:
            return False, msg_perm

        slot_libero, msg_errore = self._verifica_disponibilita_officina(data_ora, durata)
        if not slot_libero:
            return False, msg_errore

        try:
            targa_pulita = str(targa).strip().upper().replace(" ", "")
            cliente_trovato, _ = self._gestisci_anagrafica_cliente(nome, cognome, tel, cf)

            if targa_pulita not in self._veicoli:
                self.aggiungi_veicolo(targa_pulita, marca, mod, cliente_trovato.id, anno, km, note_v)
            else:
                v = self._veicoli[targa_pulita]
                v.id_cliente = cliente_trovato.id
                v.id_proprietario = cliente_trovato.id
                v._id_cliente = cliente_trovato.id
                if marca:
                    v.marca = marca
                if mod:
                    v.modello = mod

            ids_app = [a.id for a in self.appuntamenti._appuntamenti_db]
            if id_app in ids_app:
                id_app = self._genera_id_univoco(ids_app)

            desc_completa = f"[{nome} {cognome}] [{targa_pulita}] - {desc}"
            successo, msg = self.appuntamenti.inserisci_appuntamento(id_app, data_ora, desc_completa, durata)

            if successo:
                app_creato = next((a for a in self.appuntamenti._appuntamenti_db if a.id == id_app), None)
                if app_creato:
                    setattr(app_creato, "durata", durata)
                    setattr(app_creato, "macro_area", macro_area)

                self.salva_clienti_su_disco()
                self.salva_veicoli_su_disco()
                self.salva_appuntamenti_su_disco()
                self._pianifica_promemoria_appuntamento(id_app, data_ora, desc, targa_pulita)

                # --- INVIO NOTIFICA SIMULATA AL CLIENTE ---
                data_str = data_ora.strftime("%d/%m/%Y %H:%M") if isinstance(data_ora, datetime) else str(data_ora)
                notifica_inserimento = (
                    f"📱 [NOTIFICA CLIENTE]: Gentile {nome} {cognome} ({tel or 'recapito in anagrafica'}), "
                    f"confermiamo l'appuntamento del {data_str} per il veicolo {targa_pulita}."
                )

                if not hasattr(self, "_notifiche"):
                    self._notifiche = []
                id_notifica = self._genera_id_univoco([n.id for n in self._notifiche])
                self._notifiche.append(
                    Notifica(id_notifica, datetime.now(), notifica_inserimento, "Inviata", "Conferma Appuntamento")
                )
                self.log_automazioni.append(notifica_inserimento)
                self.amministrazione._traccia_log(notifica_inserimento)

                msg = f"{msg}\n\n{notifica_inserimento}"

            return successo, msg
        except Exception as e:
            return False, str(e)

    def modifica_prenotazione_completa(
        self, id_app, data_ora, desc, durata, nome, cognome, tel, targa, marca, mod,
        anno=2020, km=0, note_v="", cf=""
    ) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare", ))
        if not autorizzato:
            return False, msg_perm

        slot_libero, msg_errore = self._verifica_disponibilita_officina(data_ora, durata, id_app_da_ignorare=id_app)
        if not slot_libero:
            return False, msg_errore

        try:
            app_reale = next((a for a in self.appuntamenti._appuntamenti_db if a.id == id_app), None)
            if not app_reale:
                return False, "Appuntamento non trovato."

            targa_pulita = str(targa).strip().upper().replace(" ", "")
            cliente_trovato, _ = self._gestisci_anagrafica_cliente(nome, cognome, tel, cf)

            if targa_pulita not in self._veicoli:
                self.aggiungi_veicolo(targa_pulita, marca, mod, cliente_trovato.id, anno, km, note_v)
            else:
                v = self._veicoli[targa_pulita]
                v.marca = marca
                v.modello = mod
                v.id_proprietario = cliente_trovato.id
                v.id_cliente = cliente_trovato.id
                v._id_cliente = cliente_trovato.id
                v.anno_immatricolazione = anno
                v.chilometraggio = km
                v.note = note_v

            desc_completa = f"[{nome} {cognome}] [{targa_pulita}] - {desc}"
            app_reale.data_ora = data_ora
            app_reale.descrizione = desc_completa
            setattr(app_reale, "durata", durata)

            for scad in self.operativa._scadenze_veicoli:
                if (
                    getattr(scad, "tipo", "") == "Promemoria Appuntamento"
                    and f"#{id_app}:" in str(getattr(scad, "descrizione", ""))
                ):
                    scad.data_scadenza = data_ora
                    scad.descrizione = f"Promemoria appuntamento #{id_app}: {desc}"
                    scad.targa_rif = targa_pulita
                    scad.avviso_inviato = False
                    if hasattr(scad, "_avviso_inviato"):
                        scad._avviso_inviato = False
            self.salva_scadenze()

            notifica = (
                f"📱 [NOTIFICA CLIENTE]: Gentile {nome} {cognome} ({tel or 'recapito in anagrafica'}), "
                f"l'appuntamento per il veicolo {targa_pulita} è stato aggiornato al {data_ora.strftime('%d/%m/%Y %H:%M')}."
            )
            self._registra_notifica_cliente(notifica, tipo="Modifica Appuntamento")

            self.salva_appuntamenti_su_disco()
            self.salva_clienti_su_disco()
            self.salva_veicoli_su_disco()

            return True, f"Appuntamento e anagrafica modificati con successo.\n\n{notifica}"
        except Exception as e:
            return False, str(e)

    def annulla_prenotazione(self, id_app: int) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare",))
        if not autorizzato:
            return False, msg_perm

        app = next((a for a in self.appuntamenti._appuntamenti_db if int(a.id) == int(id_app)), None)
        if not app:
            return False, "Appuntamento non trovato."

        stato_app = str(getattr(app, "stato", getattr(app, "_stato", ""))).strip()
        if stato_app in ("Completato", "Annullato", "Chiuso"):
            return False, f"Impossibile annullare: l'appuntamento #{id_app} è già in stato '{stato_app}'."

        ordine_col = self.operativa.trova_ordine_per_appuntamento(id_app)
        if ordine_col and ordine_col.stato in ("Completato", "Fatturato"):
            return False, f"Impossibile annullare: l'ordine #{ordine_col.id} è già stato {ordine_col.stato.lower()}."

        succ, msg = self.appuntamenti.annulla_appuntamento(id_app)
        if not succ:
            return False, msg

        if ordine_col and ordine_col.stato != "Annullato":
            ordine_col._stato = "Annullato"
            if getattr(ordine_col, "meccanico", None) is not None:
                ordine_col.meccanico.disponibile = True
            utente_curr = self.get_utente_corrente()
            nome_op = f"{utente_curr.nome} {utente_curr.cognome}".strip() if utente_curr else "Titolare"
            self.operativa._registra_storico(
                ordine_col.id, "Stato", "Ordine annullato contestualmente all'appuntamento", nome_op
            )
            self.salva_ordini_lavoro_su_disco()
            self.salva_storico_su_disco()

        id_prev = getattr(app, "id_preventivo", None)
        prev = self.amministrazione._preventivi.get(id_prev) if id_prev else None
        if prev is None:
            prev = next(
                (p for p in self.amministrazione._preventivi.values()
                 if getattr(p, "_id_appuntamento_rif", None) == app.id),
                None
            )
        if prev is not None:
            prev._id_appuntamento_rif = None
            if getattr(prev, "_stato", "") == "Fissato Appuntamento":
                prev._stato = "Accettato"
            self.salva_amministrazione_su_disco()
        app.id_preventivo = None

        scad_mod = False
        for scad in self.operativa._scadenze_veicoli:
            if (
                getattr(scad, "tipo", "") == "Promemoria Appuntamento"
                and f"#{app.id}:" in str(getattr(scad, "descrizione", ""))
            ):
                scad.avviso_inviato = True
                if hasattr(scad, "_avviso_inviato"):
                    scad._avviso_inviato = True
                scad_mod = True
        if scad_mod:
            self.salva_scadenze()

        # --- INVIO NOTIFICA SIMULATA AL CLIENTE ---
        id_cliente, targa_reale = self._estrai_cliente_e_targa_da_appuntamento(app)
        cli = self._clienti.get(id_cliente)
        if cli:
            nominativo_cli = f"{getattr(cli, 'nome', '')} {getattr(cli, 'cognome', '')}".strip()
            tel_cli = str(getattr(cli, "telefono", "")).strip()
        else:
            match_desc = re.match(r"^\[(.*?)\] \[(.*?)\]", getattr(app, "descrizione", ""))
            nominativo_cli = match_desc.group(1).strip() if match_desc else "Cliente"
            tel_cli = ""

        data_str = app.data_ora.strftime("%d/%m/%Y %H:%M") if isinstance(getattr(app, "data_ora", None), datetime) else "N/D"
        notifica_annullamento = (
            f"📱 [NOTIFICA CLIENTE]: Gentile {nominativo_cli or 'Cliente'} ({tel_cli or 'recapito in anagrafica'}), "
            f"l'appuntamento del {data_str} per il veicolo {targa_reale} è stato annullato."
        )

        if not hasattr(self, "_notifiche"):
            self._notifiche = []
        id_notifica = self._genera_id_univoco([n.id for n in self._notifiche])
        self._notifiche.append(
            Notifica(id_notifica, datetime.now(), notifica_annullamento, "Inviata", "Annullamento Appuntamento")
        )
        self.log_automazioni.append(notifica_annullamento)
        self.amministrazione._traccia_log(notifica_annullamento)

        self.salva_appuntamenti_su_disco()
        return True, f"{msg}\n\n{notifica_annullamento}"

    def aggiorna_stato_lavorazione_appuntamento(
        self, id_app: int, nuovo_stato: str, ore_aggiuntive: float = 0.0, note: str = ""
    ) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare", "Meccanico"))
        if not autorizzato:
            return False, msg_perm

        app = next((a for a in self.appuntamenti._appuntamenti_db if int(a.id) == int(id_app)), None)
        if not app:
            return False, "Appuntamento non trovato."

        stato_app = str(getattr(app, "stato", getattr(app, "_stato", ""))).strip()
        if stato_app in ("Completato", "Annullato", "Chiuso"):
            return False, f"Operazione non consentita: l'appuntamento #{id_app} è in stato '{stato_app}'."

        ordine = self.operativa.trova_ordine_per_appuntamento(id_app)
        if not ordine:
            return False, "Avvia prima la lavorazione dell'appuntamento per poterne cambiare lo stato."

        if float(ore_aggiuntive) < 0:
            return False, "Le ore lavorate non possono essere negative."

        utente_curr = self.get_utente_corrente()
        nome_operatore = (
            f"{getattr(utente_curr, 'nome', '')} {getattr(utente_curr, 'cognome', '')}".strip()
            if utente_curr else "Meccanico"
        ) or "Meccanico"

        if ordine.stato == nuovo_stato and stato_app != nuovo_stato:
            ordine._stato = stato_app

        esito = self.operativa.aggiornamento_stato(
            id_ordine=ordine.id,
            nuovo_stato=nuovo_stato,
            note=str(note or "").strip(),
            tempo_impiegato=float(ore_aggiuntive),
            utente_meccanico=nome_operatore,
        )
        
        if not isinstance(esito, dict) or not esito.get("successo"):
            msg_err = (
                esito.get("messaggio", "Transizione di stato non valida.")
                if isinstance(esito, dict)
                else "Errore durante l'aggiornamento dello stato."
            )
            return False, msg_err

        app.stato = nuovo_stato
        if hasattr(app, "_stato"):
            app._stato = nuovo_stato

        if getattr(ordine, "meccanico", None) is not None:
            ordine.meccanico.disponibile = (nuovo_stato == "In pausa")

        self.salva_ordini_lavoro_su_disco()
        self.salva_storico_su_disco()
        self.salva_appuntamenti_su_disco()
        return True, f"Stato lavorazione aggiornato a '{nuovo_stato}' (Ordine #{ordine.id})."

    # =========================================================
    # APERTURA E CHIUSURA LAVORAZIONE
    # =========================================================
    def _estrai_cliente_e_targa_da_appuntamento(self, app) -> tuple[int, str]:
        targa_reale = "N/D"
        descrizione_app = getattr(app, "descrizione", "")
        match = re.match(r"^\[(.*?)\] \[(.*?)\]", descrizione_app)

        if match:
            nominativo_app, targa_grezza = match.groups()
            nominativo_norm = " ".join(nominativo_app.split()).lower()
            targa_reale = targa_grezza.strip().upper().replace(" ", "")

            # 1. Priorità al proprietario registrato sul veicolo
            veicolo_trovato = self._veicoli.get(targa_reale)
            if veicolo_trovato:
                id_cli_v = getattr(veicolo_trovato, "id_cliente", getattr(veicolo_trovato, "id_proprietario", 0))
                if id_cli_v and int(id_cli_v) in self._clienti:
                    return int(id_cli_v), targa_reale

            # 2. Ricerca sull'intero nominativo (gestisce anche nomi o cognomi composti)
            for c in self.ottieni_lista_clienti():
                nome_c = str(getattr(c, "nome", "")).strip()
                cognome_c = str(getattr(c, "cognome", "")).strip()
                completo_c = " ".join(f"{nome_c} {cognome_c}".split()).lower()
                if completo_c and completo_c == nominativo_norm:
                    return int(getattr(c, "id", getattr(c, "id_utente", 0))), targa_reale

        return 0, targa_reale

    def _risolvi_meccanico_per_lavorazione(self, app, id_meccanico=None):
        candidati = [
            id_meccanico,
            getattr(app, "id_meccanico", None),
        ]
        utente_corrente = self.get_utente_corrente()
        if utente_corrente and getattr(utente_corrente, "ruolo", "").lower() != "titolare":
            candidati.append(utente_corrente)

        for cand in candidati:
            mec = self.operativa._trova_meccanico(cand)
            if mec:
                return mec

        return self.operativa._cerca_meccanico_disponibile(getattr(app, "data_ora", None))

    def avvia_lavorazione_appuntamento(self, id_app: int, id_meccanico=None) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare", "Meccanico"))
        if not autorizzato:
            return False, msg_perm

        app = next((a for a in self.appuntamenti._appuntamenti_db if a.id == id_app), None)
        if not app:
            return False, "Appuntamento non trovato."

        stato_app = str(getattr(app, "stato", getattr(app, "_stato", ""))).strip()
        if stato_app in ("Completato", "Annullato", "Chiuso"):
            return False, f"Impossibile avviare: l'appuntamento #{id_app} è già in stato '{stato_app}'."

        ordine_esistente = self.operativa.trova_ordine_per_appuntamento(id_app)
        if ordine_esistente:
            if ordine_esistente.stato in ("Completato", "Fatturato", "Annullato"):
                return False, f"L'ordine #{ordine_esistente.id} è già chiuso ({ordine_esistente.stato})."
            if ordine_esistente.stato == "In lavorazione":
                return False, f"Lavorazione già avviata (Ordine #{ordine_esistente.id})."

        meccanico = self._risolvi_meccanico_per_lavorazione(app, id_meccanico)
        if not meccanico:
            return False, "Nessun meccanico disponibile per avviare la lavorazione."
        if not getattr(meccanico, "disponibile", True):
            return False, f"Il meccanico {meccanico.nome} {meccanico.cognome} risulta già impegnato."

        id_cliente, targa_reale = self._estrai_cliente_e_targa_da_appuntamento(app)
        if targa_reale not in self._veicoli or id_cliente not in self._clienti:
            return False, "Cliente o veicolo dell'appuntamento non trovato."
        id_ordine_reale = self._genera_id_univoco(self.operativa._ordini_lavoro.keys())
        descrizione_app = getattr(app, "descrizione", "")

        ordine_lavoro = self.operativa.crea_ordine_lavoro(
            id_ordine=id_ordine_reale,
            id_cliente=id_cliente,
            id_veicolo=int(self._veicoli[targa_reale].id),
            id_meccanico=meccanico.id,
            problema=descrizione_app,
            id_appuntamento=id_app,
        )
        if not ordine_lavoro:
            return False, "Impossibile creare e assegnare l'Ordine di Lavoro."

        ok_lav, msg_lav = ordine_lavoro.imposta_stato("In lavorazione")
        if not ok_lav:
            meccanico.disponibile = True
            self.operativa._ordini_lavoro.pop(ordine_lavoro.id, None)
            return False, msg_lav

        ordine_lavoro._id_cliente_rif = id_cliente
        ordine_lavoro.id_cliente = id_cliente
        ordine_lavoro._id_veicolo_rif = int(self._veicoli[targa_reale].id)
        ordine_lavoro.id_veicolo = int(self._veicoli[targa_reale].id)
        ordine_lavoro._id_appuntamento_rif = id_app
        ordine_lavoro.id_appuntamento = id_app
        ordine_lavoro._id_meccanico_rif = meccanico.id
        ordine_lavoro.id_meccanico = meccanico.id
        if not hasattr(ordine_lavoro, "ricambi_utilizzati"):
            ordine_lavoro.ricambi_utilizzati = []
            ordine_lavoro._ricambi_utilizzati = ordine_lavoro.ricambi_utilizzati

        app.stato = "In lavorazione"
        if hasattr(app, "_stato"):
            app._stato = "In lavorazione"
        app.id_meccanico = meccanico.id
        app.id_ordine_rif = ordine_lavoro.id

        self.operativa._registra_storico(
            ordine_lavoro.id,
            "Stato",
            "Stato aggiornato a: In lavorazione",
            f"{meccanico.nome} {meccanico.cognome}",
        )
        self.salva_appuntamenti_su_disco()
        self.salva_ordini_lavoro_su_disco()
        self.salva_storico_su_disco()
        return True, f"Lavorazione avviata (Ordine #{ordine_lavoro.id} - Meccanico: {meccanico.nome} {meccanico.cognome})."

    def completa_prenotazione(self, id_app: int) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare", "Meccanico"))
        if not autorizzato:
            return False, msg_perm

        app = next((a for a in self.appuntamenti._appuntamenti_db if a.id == id_app), None)
        if not app:
            return False, "Appuntamento non trovato."
        stato_app = str(getattr(app, "stato", getattr(app, "_stato", ""))).strip()
        if stato_app in ("Completato", "Annullato", "Chiuso"):
            return False, f"L'appuntamento #{id_app} è già in stato '{stato_app}'."
        return self.completa_prenotazione_con_dettagli(id_app, tempo_impiegato=0, ricambi_usati=[])

    def completa_prenotazione_con_dettagli(
        self, id_app: int, tempo_impiegato: int, ricambi_usati: list, id_meccanico=None
    ) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare", "Meccanico"))
        if not autorizzato:
            return False, msg_perm

        app = next((a for a in self.appuntamenti._appuntamenti_db if a.id == id_app), None)
        if not app:
            return False, "Appuntamento non trovato."

        stato_app_iniziale = str(getattr(app, "stato", getattr(app, "_stato", "Prenotato"))).strip()
        if stato_app_iniziale in ("Completato", "Annullato", "Chiuso"):
            return False, f"Operazione non consentita: l'appuntamento #{id_app} è già '{stato_app_iniziale}'."

        ordine_creato_ora = False
        ordine_lavoro = self.operativa.trova_ordine_per_appuntamento(id_app)
        if not ordine_lavoro:
            succ_avvio, msg_avvio = self.avvia_lavorazione_appuntamento(id_app, id_meccanico=id_meccanico)
            if not succ_avvio:
                return False, msg_avvio
            ordine_lavoro = self.operativa.trova_ordine_per_appuntamento(id_app)
            ordine_creato_ora = True

        if not ordine_lavoro:
            return False, "Impossibile recuperare l'Ordine di Lavoro associato."

        if ordine_lavoro.stato in ("Completato", "Fatturato", "Annullato"):
            return False, f"Operazione non consentita: l'ordine #{ordine_lavoro.id} è già in stato '{ordine_lavoro.stato}'."

        if ordine_lavoro.stato == "In pausa":
            ok_rip, msg_rip = ordine_lavoro.imposta_stato("In lavorazione")
            if not ok_rip:
                return False, msg_rip

        richieste_aggregate: Dict[int, int] = {}
        for id_r, qta in ricambi_usati:
            if qta <= 0:
                return False, f"Quantità non valida ({qta}) per il ricambio ID {id_r}."
            richieste_aggregate[id_r] = richieste_aggregate.get(id_r, 0) + qta

        for id_r, qta_tot in richieste_aggregate.items():
            ric_check = self.magazzino._catalogo_ricambi.get(id_r)
            if not ric_check:
                return False, f"Errore: Ricambio ID {id_r} non trovato."

            giac_check = getattr(ric_check, "giacenza_attuale", getattr(ric_check, "_giacenza", 0))
            if giac_check < qta_tot:
                nome_r = getattr(ric_check, "nome", getattr(ric_check, "_nome", "Sconosciuto"))
                return False, (
                    f"Impossibile chiudere! Giacenza insufficiente per '{nome_r}'.\n"
                    f"Richiesti: {qta_tot}, Disponibili: {giac_check}"
                )

        stato_ordine_prec = ordine_lavoro.stato
        tempo_ordine_prec = ordine_lavoro.tempo_impiegato
        note_ordine_prec = ordine_lavoro.note_lavoro
        ricambi_prec = list(getattr(ordine_lavoro, "ricambi_utilizzati", []))
        mec_assegnato = ordine_lavoro.meccanico
        mec_disp_prec = getattr(mec_assegnato, "disponibile", None) if mec_assegnato else None
        len_storico_prec = len(self.operativa._storico_interventi)
        ricambi_scaricati: list[tuple[int, int]] = []
        fattura_creata_id = None
        cliente_ordine = self._clienti.get(getattr(ordine_lavoro, '_id_cliente_rif', None))
        saldo_cliente_prec = cliente_ordine.saldo_debito if cliente_ordine else None
        preventivo_collegato = self.amministrazione._preventivi.get(getattr(app, 'id_preventivo', None))
        if preventivo_collegato is None:
            preventivo_collegato = next((p for p in self.amministrazione._preventivi.values()
                if getattr(p, '_id_appuntamento_rif', None) == app.id), None)
        stato_preventivo_prec = preventivo_collegato.stato if preventivo_collegato else None
        fattura_preventivo_prec = getattr(preventivo_collegato, '_id_fattura_rif', None) if preventivo_collegato else None

        def _rollback_totale():
            for id_r_scar, qta_scar in reversed(ricambi_scaricati):
                try:
                    self.magazzino.aggiorna_giacenza(id_r_scar, +qta_scar)
                except Exception as e_rb:
                    print(f"Avviso rollback magazzino (ricambio {id_r_scar}): {e_rb}")

            if fattura_creata_id is not None:
                self.amministrazione._fatture.pop(fattura_creata_id, None)

            if ordine_creato_ora:
                self.operativa._ordini_lavoro.pop(ordine_lavoro.id, None)
            else:
                ordine_lavoro._stato = stato_ordine_prec
                ordine_lavoro._tempo_impiegato = tempo_ordine_prec
                ordine_lavoro._note_lavoro = note_ordine_prec
                ordine_lavoro.ricambi_utilizzati = ricambi_prec
                ordine_lavoro._ricambi_utilizzati = ricambi_prec

            if mec_assegnato is not None and mec_disp_prec is not None:
                mec_assegnato.disponibile = mec_disp_prec

            app.stato = stato_app_iniziale
            if hasattr(app, "_stato"):
                app._stato = stato_app_iniziale

            if cliente_ordine is not None and saldo_cliente_prec is not None:
                cliente_ordine.saldo_debito = saldo_cliente_prec
            if preventivo_collegato is not None:
                preventivo_collegato._stato = stato_preventivo_prec
                preventivo_collegato._id_fattura_rif = fattura_preventivo_prec
            del self.operativa._storico_interventi[len_storico_prec:]

        try:
            ore_lavoro = tempo_impiegato / 60.0
            if ore_lavoro > 0:
                ok_t, msg_t = ordine_lavoro.registra_tempo(ore_lavoro)
                if not ok_t:
                    _rollback_totale()
                    return False, msg_t

            costo_ricambi = 0.0
            log_riordini = ""
            lista_ricambi_ordine = list(getattr(ordine_lavoro, "ricambi_utilizzati", []))

            for id_r, qta in ricambi_usati:
                ricambio = self.magazzino._catalogo_ricambi.get(id_r)
                prezzo_unitario = float(getattr(ricambio, "prezzo_unitario", getattr(ricambio, "_prezzo", 0.0)))
                codice_r = str(getattr(ricambio, "codice", getattr(ricambio, "_codice", "")))
                nome_r = str(getattr(ricambio, "nome", getattr(ricambio, "_nome", "")))
                tot_riga = round(prezzo_unitario * qta, 2)
                costo_ricambi += tot_riga

                succ_mag, msg_mag, msg_allarme = self.magazzino.aggiorna_giacenza(id_r, -qta)
                if not succ_mag:
                    _rollback_totale()
                    return False, f"Errore durante lo scarico magazzino: {msg_mag}"

                ricambi_scaricati.append((id_r, qta))
                lista_ricambi_ordine.append({
                    "id_ricambio": int(id_r),
                    "codice": codice_r,
                    "nome": nome_r,
                    "quantita": int(qta),
                    "prezzo_unitario": prezzo_unitario,
                    "totale": tot_riga,
                })
                ordine_lavoro.aggiungi_nota(f"Usato: {qta}x {nome_r} (Tot: €{tot_riga:.2f})")
                if msg_allarme:
                    log_riordini += f"\n{msg_allarme}"

            ordine_lavoro.ricambi_utilizzati = lista_ricambi_ordine
            ordine_lavoro._ricambi_utilizzati = lista_ricambi_ordine

            ok_comp, msg_comp = ordine_lavoro.imposta_stato("Completato")
            if not ok_comp:
                _rollback_totale()
                return False, msg_comp

            succ_app, msg_app = self.appuntamenti.completa_appuntamento(id_app)
            if not succ_app:
                _rollback_totale()
                return False, msg_app

            id_cliente = int(getattr(ordine_lavoro, "_id_cliente_rif", 0) or 0)
            costo_orario = float(getattr(mec_assegnato, "prezzo_ora", 45.0)) if mec_assegnato else 45.0
            costo_servizi = ordine_lavoro.tempo_impiegato * costo_orario

            ids_fatture_prima = set(self.amministrazione._fatture.keys())
            fattura_esistente = self.amministrazione._fatture.get(fattura_preventivo_prec)
            if preventivo_collegato and preventivo_collegato.stato == 'Convertito':
                if fattura_esistente is None or fattura_esistente.stato == 'Annullato':
                    _rollback_totale()
                    return False, "La fattura collegata al preventivo è assente o annullata."
                if fattura_esistente.id_cliente != id_cliente:
                    _rollback_totale()
                    return False, "Intestatario della fattura collegata non coerente con l'ordine."
                risultato_fat = {'successo': True, 'documento': fattura_esistente,
                                 'messaggio': 'Fattura del preventivo già presente, nessuna duplicazione'}
            else:
                if preventivo_collegato and preventivo_collegato.stato != 'Accettato':
                    _rollback_totale()
                    return False, "Il preventivo della lavorazione deve essere accettato."
                risultato_fat = self.amministrazione.emetti_documento_da_ordine(
                    ordine=ordine_lavoro,
                    id_cliente=id_cliente,
                    costo_servizi=costo_servizi,
                    costo_ricambi=costo_ricambi,
                    sconto=0.0,
                    importo_pagato_subito=0.0,
                )

            nuove_fatture = set(self.amministrazione._fatture.keys()) - ids_fatture_prima
            if nuove_fatture:
                fattura_creata_id = next(iter(nuove_fatture))
                ordine_lavoro.id_fattura = fattura_creata_id
                ordine_lavoro._id_fattura_rif = fattura_creata_id

            if not isinstance(risultato_fat, dict) or not risultato_fat.get("successo"):
                err_fat = (
                    risultato_fat.get("messaggio", "Errore sconosciuto")
                    if isinstance(risultato_fat, dict)
                    else "Errore fatturazione"
                )
                _rollback_totale()
                return False, f"Chiusura annullata: impossibile emettere la fattura ({err_fat}). Nessun dato è stato aggiornato."

            fattura_finale = risultato_fat['documento']
            ordine_lavoro.id_fattura = fattura_finale.id
            ordine_lavoro._id_fattura_rif = fattura_finale.id
            if preventivo_collegato is not None:
                preventivo_collegato._stato = 'Convertito'
                preventivo_collegato._id_fattura_rif = fattura_finale.id
                fattura_finale._id_preventivo_rif = preventivo_collegato.id

            ok_fat, msg_fat = ordine_lavoro.imposta_stato("Fatturato")
            if not ok_fat:
                _rollback_totale()
                return False, f"Chiusura annullata: {msg_fat}"

            if mec_assegnato is not None:
                mec_assegnato.disponibile = True

            utente_log = f"{mec_assegnato.nome} {mec_assegnato.cognome}" if mec_assegnato else "Sistema"
            self.operativa._registra_storico(ordine_lavoro.id, "Stato", "Ordine completato e fatturato", utente_log)

            # --- SIMULAZIONE INVIO MESSAGGIO (SMS/EMAIL) CON FATTURA AL CLIENTE ---
            cli_dest = cliente_ordine or self._clienti.get(id_cliente)
            nome_cli = str(getattr(cli_dest, "nome", getattr(fattura_finale, "_nome_cliente", ""))).strip()
            cognome_cli = str(getattr(cli_dest, "cognome", getattr(fattura_finale, "_cognome_cliente", ""))).strip()
            nominativo_cli = f"{nome_cli} {cognome_cli}".strip() or "Cliente"

            tel_cli = str(getattr(cli_dest, "telefono", "")).strip()
            email_cli = str(getattr(cli_dest, "email", "")).strip()
            recapiti = [r for r in (tel_cli, email_cli) if r]
            recapiti_str = " / ".join(recapiti) if recapiti else "recapito in anagrafica"

            num_fat = str(getattr(fattura_finale, "numero", getattr(fattura_finale, "_numero", f"FAT-{fattura_finale.id}"))).strip()
            tot_fat = float(getattr(fattura_finale, "totale", getattr(fattura_finale, "_totale", 0.0)) or 0.0)
            stato_fat = str(getattr(fattura_finale, "stato", getattr(fattura_finale, "_stato", "Emessa"))).strip()
            scad_raw = getattr(fattura_finale, "data_scadenza", getattr(fattura_finale, "_data_scadenza", None))
            scad_str = scad_raw.strftime("%d/%m/%Y") if isinstance(scad_raw, datetime) else str(scad_raw or "N/D").split(" ")[0]

            notifica_fattura = (
                f"📱📧 [INVIO SIMULATO SMS/EMAIL]: Destinatario {nominativo_cli} ({recapiti_str}) — "
                f"Veicolo pronto per il ritiro ({app.descrizione}). "
                f"Allegata Fattura n. {num_fat} di €{tot_fat:.2f} (Stato: {stato_fat}, Scadenza: {scad_str})."
            )
            self.amministrazione._traccia_log(notifica_fattura)

            succ_riordino, msg_riordino_auto, spesa = self.magazzino.esegui_riordino_automatico()
            if succ_riordino and msg_riordino_auto:
                log_riordini += f"\n🛒 ORDINE AUTOMATICO: {msg_riordino_auto}"
                if spesa > 0:
                    self._registra_spesa_interna(spesa, f"Riordino automatico (Rif. Ordine #{ordine_lavoro.id})")

            self.salva_appuntamenti_su_disco()
            self.salva_magazzino_su_disco()
            self.salva_clienti_su_disco()
            self.salva_amministrazione_su_disco()
            self.salva_ordini_lavoro_su_disco()
            self.salva_storico_su_disco()

            messaggio_finale = (
                f"Lavoro completato (Rif. Ordine #{ordine_lavoro.id}).\n"
                f"✅ {risultato_fat.get('messaggio', 'Fattura generata')}.\n\n"
                f"{notifica_fattura}"
            )
            if log_riordini:
                messaggio_finale += f"\n\n{log_riordini}"

            return True, messaggio_finale

        except Exception as e:
            _rollback_totale()
            return False, f"Errore critico durante la chiusura (dati ripristinati): {e}"

    def registra_pagamento_fattura(self, id_fattura: int, id_cliente: int, importo: float, metodo: str) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare",))
        if not autorizzato:
            return False, msg_perm

        succ, msg = self.amministrazione.registra_pagamento(id_fattura, id_cliente, importo, metodo)
        if succ:
            self.salva_amministrazione_su_disco()
            self.salva_clienti_su_disco()
        return succ, msg

    def aggiungi_scadenza_veicolo(self, targa: str, tipo: str, data, descrizione: str) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare", "Meccanico"))
        if not autorizzato:
            return False, msg_perm

        targa_pulita = str(targa).upper().strip()
        veicolo = self._veicoli.get(targa_pulita)

        if not veicolo:
            return False, "Veicolo non trovato nel sistema. Assicurati che la targa esista."

        id_veicolo = int(getattr(veicolo, "id", getattr(veicolo, "id_veicolo", 0)))
        dati_scadenza = [{"tipo": tipo, "data": data, "descrizione": descrizione}]

        self.operativa.gestione_scadenze_veicolo(id_veicolo, dati_scadenza)
        self.salva_scadenze()
        return True, "Scadenza salvata correttamente nel sistema."

    # =========================================================
    # SALVATAGGI CSV E SPESE
    # =========================================================
    def salva_utenti_su_disco(self):
        try:
            self.caricatore.salva_utenti(list(self._utenti.values()))
        except Exception as e:
            print(f"ERRORE Salvataggio Utenti: {e}")

    def salva_clienti_su_disco(self):
        try:
            self.caricatore.salva_clienti(self._clienti)
        except Exception as e:
            print(f"ERRORE Salvataggio Clienti: {e}")

    def salva_veicoli_su_disco(self):
        try:
            os.makedirs(self.data_folder, exist_ok=True)
            dati = []
            for v in self._veicoli.values():
                id_cliente_reale = getattr(v, "id_cliente", getattr(v, "id_proprietario", getattr(v, "_id_cliente", 0)))
                id_v = getattr(v, "id", getattr(v, "id_veicolo", 0))

                dati.append({
                    "id_veicolo": id_v,
                    "targa": getattr(v, "targa", getattr(v, "_targa", "")),
                    "marca": getattr(v, "marca", getattr(v, "_marca", "")),
                    "modello": getattr(v, "modello", getattr(v, "_modello", "")),
                    "anno_immatricolazione": getattr(v, "anno_immatricolazione", getattr(v, "_anno_immatricolazione", 2020)),
                    "chilometraggio": getattr(v, "chilometraggio", getattr(v, "_chilometraggio", 0)),
                    "note": getattr(v, "note", getattr(v, "_note", "")),
                    "id_cliente": id_cliente_reale,
                })

            colonne = ["id_veicolo", "targa", "marca", "modello", "anno_immatricolazione", "chilometraggio", "note", "id_cliente"]
            pd.DataFrame(dati, columns=colonne).to_csv(self._percorso("veicoli.csv"), index=False)
        except Exception as e:
            print(f"ERRORE Salvataggio veicoli: {e}")

    def salva_appuntamenti_su_disco(self):
        try:
            os.makedirs(self.data_folder, exist_ok=True)
            colonne = ["id_appuntamento", "data_ora", "descrizione", "durata", "macro_area", "stato", "id_meccanico", "id_ordine_rif", "id_preventivo"]
            dati = []
            for a in self.appuntamenti._appuntamenti_db:
                id_mec = getattr(a, "id_meccanico", "")
                id_ord = getattr(a, "id_ordine_rif", "")
                dati.append({
                    "id_appuntamento": a.id,
                    "data_ora": a.data_ora.strftime("%Y-%m-%d %H:%M:%S"),
                    "descrizione": a.descrizione,
                    "durata": getattr(a, "durata", 60),
                    "macro_area": getattr(a, "macro_area", "Riparazione/Manutenzione"),
                    "stato": getattr(a, "stato", getattr(a, "_stato", "")),
                    "id_meccanico": int(id_mec) if id_mec not in (None, "") else "",
                    "id_ordine_rif": int(id_ord) if id_ord not in (None, "") else "",
                    "id_preventivo": getattr(a, 'id_preventivo', ''),
                })
            pd.DataFrame(dati, columns=colonne).to_csv(self._percorso("appuntamenti.csv"), index=False)
        except Exception as e:
            print(f"ERRORE Salvataggio appuntamenti: {e}")

    def salva_ordini_lavoro_su_disco(self):
        try:
            self.caricatore.salva_ordini_lavoro(self.operativa._ordini_lavoro)
        except Exception as e:
            print(f"ERRORE Salvataggio ordini di lavoro: {e}")

    def salva_storico_su_disco(self):
        try:
            self.caricatore.salva_storico_interventi(self.operativa._storico_interventi)
        except Exception as e:
            print(f"ERRORE Salvataggio storico interventi: {e}")

    def salva_magazzino_su_disco(self):
        try:
            os.makedirs(self.data_folder, exist_ok=True)
            self.caricatore.salva_ricambi(self.magazzino._catalogo_ricambi)

            fornitori = list(self.magazzino._anagrafica_fornitori.values())
            colonne_f = ["id_f", "nome", "indirizzo", "telefono", "email"]
            dati_f = [
                {
                    "id_f": getattr(f, "id_f", getattr(f, "id", 0)),
                    "nome": getattr(f, "nome", ""),
                    "indirizzo": self.cripto.cifra_testo(getattr(f, "ind", getattr(f, "indirizzo", ""))),
                    "telefono": self.cripto.cifra_testo(getattr(f, "tel", getattr(f, "telefono", ""))),
                    "email": self.cripto.cifra_testo(getattr(f, "email", "")),
                }
                for f in fornitori
            ]
            pd.DataFrame(dati_f, columns=colonne_f).to_csv(self._percorso("fornitori.csv"), index=False)

            colonne_l = ["id_fornitore", "codice_ricambio", "prezzo"]
            dati_l = []
            for id_f, listino in self.magazzino._listini_fornitori.items():
                for cod_ricambio, prezzo in listino.items():
                    dati_l.append({"id_fornitore": id_f, "codice_ricambio": cod_ricambio, "prezzo": prezzo})
            pd.DataFrame(dati_l, columns=colonne_l).to_csv(self._percorso("listini.csv"), index=False)
        except Exception as e:
            print(f"ERRORE CRITICO: Impossibile salvare i file del magazzino. Dettagli: {e}")

    def salva_amministrazione_su_disco(self):
        try:
            os.makedirs(self.data_folder, exist_ok=True)

            dati_p = [
                {
                    "id": p._id,
                    "numero": getattr(p, "_numero", ""),
                    "data": p._data_emissione,
                    "totale": p._totale,
                    "scadenza": getattr(p, "_data_valida", ""),
                    "stato": str(getattr(p, "stato", getattr(p, "_stato", ""))).strip(),
                    "id_cliente": getattr(p, "_id_cliente", 0),
                    "nome_cliente": getattr(p, "_nome_cliente", ""),
                    "cognome_cliente": getattr(p, "_cognome_cliente", ""),
                    "tipo_intervento": getattr(p, "_tipo_intervento", ""),
                    "id_appuntamento": getattr(p, '_id_appuntamento_rif', ''),
                    "id_fattura": getattr(p, '_id_fattura_rif', ''),
                }
                for p in self.amministrazione._preventivi.values()
            ]
            colonne_p = [
                "id", "numero", "data", "totale", "scadenza", "stato",
                "id_cliente", "nome_cliente", "cognome_cliente", "tipo_intervento", "id_appuntamento", "id_fattura"
            ]
            pd.DataFrame(dati_p, columns=colonne_p).to_csv(self._percorso("preventivi.csv"), index=False)

            dati_f = [
                {
                    "id": f._id,
                    "numero": getattr(f, "_numero", ""),
                    "data": f._data_emissione,
                    "totale": f._totale,
                    "scadenza": getattr(f, "_data_scadenza", ""),
                    "iva": getattr(f, "_aliquota_iva", 0.22),
                    "stato": str(getattr(f, "stato", getattr(f, "_stato", ""))).strip(),
                    "pagato": getattr(f, "_importo_pagato", 0.0),
                    "id_cliente": getattr(f, "_id_cliente", 0),
                    "nome_cliente": getattr(f, "_nome_cliente", ""),
                    "cognome_cliente": getattr(f, "_cognome_cliente", ""),
                    "id_preventivo": getattr(f, '_id_preventivo_rif', ''),
                }
                for f in self.amministrazione._fatture.values()
            ]
            colonne_f = [
                "id", "numero", "data", "totale", "scadenza", "iva",
                "stato", "pagato", "id_cliente", "nome_cliente", "cognome_cliente", "id_preventivo"
            ]
            pd.DataFrame(dati_f, columns=colonne_f).to_csv(self._percorso("fatture.csv"), index=False)

            self.caricatore.salva_pagamenti(self.amministrazione._fatture)
            self.caricatore.salva_clienti(self._clienti)

            spese = getattr(self.amministrazione, "_spese", [])
            dati_s = [
                {
                    "data": s["data"].strftime("%Y-%m-%d %H:%M:%S") if isinstance(s["data"], datetime) else str(s["data"]),
                    "importo": s["importo"],
                    "descrizione": s["descrizione"],
                }
                for s in spese
            ]
            pd.DataFrame(dati_s, columns=["data", "importo", "descrizione"]).to_csv(self._percorso("spese.csv"), index=False)
        except Exception as e:
            print(f"ERRORE Salvataggio amministrazione: {e}")

    def salva_scadenze(self):
        percorso = self._percorso("scadenze.csv")
        os.makedirs(os.path.dirname(percorso), exist_ok=True)

        with open(percorso, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "data_scadenza", "descrizione", "tipo", "avviso_inviato", "id_veicolo_rif", "targa_rif"])

            for scad in self.operativa._scadenze_veicoli:
                if isinstance(getattr(scad, "data_scadenza", None), datetime):
                    data_str = scad.data_scadenza.strftime("%Y-%m-%d %H:%M:%S")
                else:
                    data_str = str(getattr(scad, "data_scadenza", ""))

                inviato = getattr(scad, "avviso_inviato", getattr(scad, "_avviso_inviato", False))
                writer.writerow([
                    getattr(scad, "id", getattr(scad, "_id", 0)),
                    data_str,
                    getattr(scad, "descrizione", getattr(scad, "_descrizione", "")),
                    getattr(scad, "tipo", getattr(scad, "_tipo", "")),
                    inviato,
                    getattr(scad, "id_veicolo_rif", getattr(scad, "_id_veicolo_rif", "")),
                    getattr(scad, "targa_rif", getattr(scad, "_targa_rif", "N/D")),
                ])

    def carica_scadenze(self):
        percorso = self._percorso("scadenze.csv")
        self.operativa._scadenze_veicoli = []

        if not os.path.exists(percorso):
            return

        try:
            with open(percorso, "r", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        data_obj = datetime.strptime(row["data_scadenza"], "%Y-%m-%d %H:%M:%S")
                    except ValueError:
                        data_obj = datetime.now()

                    scad = Scadenza(
                        id=int(row.get("id", 0)),
                        data_scadenza=data_obj,
                        descrizione=row.get("descrizione", ""),
                        tipo=row.get("tipo", ""),
                        avviso_inviato=(row.get("avviso_inviato") == "True"),
                    )

                    id_veicolo_str = row.get("id_veicolo_rif", "")
                    scad.id_veicolo_rif = int(id_veicolo_str) if id_veicolo_str.isdigit() else None
                    scad.targa_rif = row.get("targa_rif", "N/D")
                    self.operativa._scadenze_veicoli.append(scad)
        except Exception as e:
            print(f"Errore nel caricamento delle scadenze CSV: {e}")

    def invia_promemoria_scadenze(self) -> list[str]:
        oggi = datetime.now()
        soglia_preavviso = timedelta(days=30)
        messaggi_spediti = []
        modifiche_flag = False
        apps_by_id = {int(a.id): a for a in self.appuntamenti._appuntamenti_db}

        for scadenza in self.operativa._scadenze_veicoli:
            val_grezzo = getattr(scadenza, "avviso_inviato", getattr(scadenza, "_avviso_inviato", False))
            gia_inviato = str(val_grezzo).strip().lower() == "true"

            if gia_inviato:
                continue

            data_scad = getattr(scadenza, "data_scadenza", oggi)
            targa = getattr(scadenza, "targa_rif", "Sconosciuta")
            tipo = getattr(scadenza, "tipo", "Scadenza")
            descrizione = str(getattr(scadenza, "descrizione", "")).strip()

            if tipo == "Promemoria Appuntamento":
                m_app = re.search(r"#(\d+):", descrizione)
                if m_app:
                    app_rif = apps_by_id.get(int(m_app.group(1)))
                    stato_app_rif = str(getattr(app_rif, "stato", getattr(app_rif, "_stato", ""))).strip() if app_rif else "Annullato"
                    if stato_app_rif in ("Completato", "Annullato", "Chiuso"):
                        scadenza.avviso_inviato = True
                        if hasattr(scadenza, "_avviso_inviato"):
                            scadenza._avviso_inviato = True
                        modifiche_flag = True
                        continue

            if isinstance(data_scad, str):
                try:
                    data_pulita = str(data_scad).strip()
                    if " " in data_pulita and "-" in data_pulita:
                        data_scad = datetime.strptime(data_pulita, "%Y-%m-%d %H:%M:%S")
                    elif "-" in data_pulita:
                        data_scad = datetime.strptime(data_pulita, "%Y-%m-%d")
                    elif "/" in data_pulita:
                        data_scad = datetime.strptime(data_pulita.split(" ")[0], "%d/%m/%Y")
                except Exception:
                    data_scad = oggi + timedelta(days=100)

            if isinstance(data_scad, datetime) and data_scad <= (oggi + soglia_preavviso):
                formato_data = "%d/%m/%Y %H:%M" if tipo == "Promemoria Appuntamento" else "%d/%m/%Y"
                testo_sms = (
                    f"📱 [SMS SIMULATO]: Gentile cliente, promemoria per {tipo} "
                    f"del veicolo {targa} (Data: {data_scad.strftime(formato_data)})."
                )
                messaggi_spediti.append(testo_sms)
                scadenza.avviso_inviato = True
                if hasattr(scadenza, "_avviso_inviato"):
                    scadenza._avviso_inviato = True
                modifiche_flag = True

        if modifiche_flag:
            self.salva_scadenze()

        return messaggi_spediti

    def _registra_spesa_interna(self, importo: float, descrizione: str):
        if not hasattr(self.amministrazione, "_spese"):
            self.amministrazione._spese = []

        self.amministrazione._spese.append({
            "data": datetime.now(),
            "importo": float(importo),
            "descrizione": str(descrizione),
        })
        self.salva_amministrazione_su_disco()

    def registra_spesa_aziendale(self, importo: float, descrizione: str) -> tuple[bool, str]:
        autorizzato, msg_perm = self._richiedi_permesso(("Titolare",))
        if not autorizzato:
            return False, msg_perm

        self._registra_spesa_interna(importo, descrizione)
        return True, "Spesa aziendale registrata."

    def esegui_manutenzione_automatica(self) -> list[str]:
        """Esegue i controlli automatici di sistema (scadenze, riordino sottoscorta e appuntamenti scaduti)."""
        messaggi = []
        sms_inviati = self.invia_promemoria_scadenze()
        if sms_inviati:
            messaggi.extend(sms_inviati)

        succ_mag, msg_mag, spesa = self.magazzino.esegui_riordino_automatico()
        if succ_mag:
            if spesa > 0:
                self._registra_spesa_interna(spesa, "Riordino di sicurezza in background")
            self.salva_magazzino_su_disco()
            messaggi.append(msg_mag)

        avvisi_app = self.controlla_appuntamenti_scaduti(giorni_tolleranza=7)
        if avvisi_app:
            messaggi.extend(avvisi_app)

        return messaggi

    def esegui_backup_automatico_se_necessario(self) -> str | None:
        """Esegue un backup automatico giornaliero se non è già stato fatto oggi."""
        cartella_backup = "backup"
        os.makedirs(cartella_backup, exist_ok=True)

        prefisso_oggi = f"backup_officina_{datetime.now().strftime('%Y%m%d')}_"
        if any(nome.startswith(prefisso_oggi) and nome.endswith(".zip") for nome in os.listdir(cartella_backup)):
            return None

        succ, _ = self.amministrazione.esegui_backup()
        if succ:
            return "Backup automatico giornaliero eseguito con successo."

        return None
    
    def controlla_appuntamenti_scaduti(self, giorni_tolleranza: int = 7) -> list[str]:
        soglia = datetime.now() - timedelta(days=giorni_tolleranza)
        messaggi: list[str] = []
        modifiche_effettuate = False
        scadenze_modificate = False

        for app in self.appuntamenti._appuntamenti_db:
            stato = str(getattr(app, "stato", getattr(app, "_stato", ""))).strip()
            if stato in ("Completato", "Annullato", "Chiuso"):
                continue

            data_app = getattr(app, "data_ora", None)
            if not isinstance(data_app, datetime) or data_app > soglia:
                continue

            ordine_col = self.operativa.trova_ordine_per_appuntamento(app.id)
            ha_ordine = bool(getattr(app, "id_ordine_rif", None)) or (ordine_col is not None)

            if stato == "Prenotato" and not ha_ordine:
                app.stato = "Annullato"
                if hasattr(app, "_stato"):
                    app._stato = "Annullato"

                id_prev = getattr(app, "id_preventivo", None)
                prev = self.amministrazione._preventivi.get(id_prev) if id_prev else None
                if prev is None:
                    prev = next(
                        (p for p in self.amministrazione._preventivi.values()
                         if getattr(p, "_id_appuntamento_rif", None) == app.id),
                        None
                    )
                if prev is not None:
                    prev._id_appuntamento_rif = None
                    if getattr(prev, "_stato", "") == "Fissato Appuntamento":
                        prev._stato = "Accettato"
                app.id_preventivo = None

                for scad in self.operativa._scadenze_veicoli:
                    if (
                        getattr(scad, "tipo", "") == "Promemoria Appuntamento"
                        and f"#{app.id}:" in str(getattr(scad, "descrizione", ""))
                    ):
                        scad.avviso_inviato = True
                        if hasattr(scad, "_avviso_inviato"):
                            scad._avviso_inviato = True
                        scadenze_modificate = True

                msg_log = (
                    f"Annullamento automatico appuntamento #{app.id} ({app.descrizione}) "
                    f"del {data_app.strftime('%d/%m/%Y %H:%M')}: non avviato entro {giorni_tolleranza} giorni."
                )
                self.amministrazione._traccia_log(msg_log)
                messaggi.append(f"🗑️ [AUTO-ANNULLATO]: {msg_log}")
                modifiche_effettuate = True

            elif stato == "In lavorazione" or ha_ordine:
                messaggi.append(
                    f"⚠️ [LAVORAZIONE APERTA]: L'appuntamento #{app.id} ({app.descrizione}) "
                    f"del {data_app.strftime('%d/%m/%Y')} risulta ancora '{stato}' da oltre {giorni_tolleranza} giorni."
                )

        if modifiche_effettuate:
            self.salva_appuntamenti_su_disco()
            self.salva_amministrazione_su_disco()
        if scadenze_modificate:
            self.salva_scadenze()

        return messaggi