from datetime import datetime
import json
import os
from typing import Dict, List, Optional, Any
import pandas as pd

from src.entity.utenti.meccanico import Meccanico
from src.entity.utenti.titolare import Titolare
from src.entity.utenti.cliente import Cliente
from src.entity.officina.veicolo import Veicolo
from src.entity.officina.ordine_lavoro import OrdineLavoro
from src.entity.magazzino.ricambio import Ricambio
from src.entity.amministrazione.pagamento import Pagamento


class CaricatoreDatiPandas:
    def __init__(self, data_folder: str = "data"):
        self.data_path = data_folder
        self.file_utenti = os.path.join(self.data_path, "utenti.csv")
        self.file_clienti = os.path.join(self.data_path, "clienti.csv")
        self.file_veicoli = os.path.join(self.data_path, "veicoli.csv")
        self.file_ricambi = os.path.join(self.data_path, "ricambi.csv")
        self.file_ordini = os.path.join(self.data_path, "ordini_lavoro.csv")
        self.file_ricambi_ordini = os.path.join(self.data_path, "ricambi_utilizzati_ordini.csv")
        self.file_storico = os.path.join(self.data_path, "storico_interventi.csv")
        self.file_pagamenti = os.path.join(self.data_path, "pagamenti.csv")

        try:
            from utils.sicurezza import GestoreCrittografia
            self.cripto = GestoreCrittografia()
        except ImportError as e:
            print(f"Avviso: modulo crittografia non disponibile ({e}).")
            self.cripto = None

    def _decifra_se_necessario(self, valore: Any) -> str:
        testo = "" if pd.isna(valore) else str(valore).strip()
        if self.cripto and testo.startswith("gAAAAAB"):
            try:
                return self.cripto.decifra_testo(testo).strip()
            except Exception:
                return testo
        return testo

    def _cifra_se_disponibile(self, valore: Any) -> str:
        testo = "" if valore is None else str(valore)
        if self.cripto and testo and not testo.startswith("gAAAAAB"):
            try:
                return self.cripto.cifra_testo(testo)
            except Exception:
                return testo
        return testo

    @staticmethod
    def _leggi_id_riga(row: pd.Series, colonne_candidate: List[str], default: int = 0) -> int:
        for col in colonne_candidate:
            if col in row.index and pd.notna(row[col]):
                try:
                    return int(float(row[col]))
                except (TypeError, ValueError):
                    continue
        return default

    # =========================================================
    # UTENTI (Colonna uniforme: 'id')
    # =========================================================
    # =========================================================
    # UTENTI (Colonna uniforme 'id' e 'password_hash')
    # =========================================================
    def carica_utenti(self) -> dict:
        utenti_dict = {}
        if not os.path.exists(self.file_utenti) or os.path.getsize(self.file_utenti) == 0:
            return utenti_dict

        try:
            df = pd.read_csv(self.file_utenti, sep=None, engine="python")
            df.columns = df.columns.str.strip()

            for idx, row in df.iterrows():
                id_u = self._leggi_id_riga(row, ["id", "id_utente"], default=idx + 1)
                ruolo = str(row.get("ruolo", "Meccanico")).strip()

                nome = str(row.get("nome", "Sconosciuto")).strip()
                cognome = self._decifra_se_necessario(row.get("cognome", "Sconosciuto"))
                email = self._decifra_se_necessario(row.get("email", f"utente{id_u}@officina.it"))
                telefono = self._decifra_se_necessario(row.get("telefono", ""))

                val_pwd = ""
                if "password_hash" in df.columns and pd.notna(row.get("password_hash")):
                    val_pwd = str(row["password_hash"]).strip()
                elif "password" in df.columns and pd.notna(row.get("password")):
                    val_pwd = self._decifra_se_necessario(row["password"])

                try:
                    dn_str = str(row.get("data_nascita", "1980-01-01")).split(" ")[0]
                    data_nascita = datetime.strptime(dn_str, "%Y-%m-%d")
                except ValueError:
                    data_nascita = datetime(1980, 1, 1)

                if ruolo.lower() == "titolare":
                    livello = str(row.get("livello_accesso", row.get("livelloAccesso", "Admin"))).strip()
                    p_iva = str(row.get("partita_iva", row.get("partitaIva", "IT00000000000"))).strip()
                    nuovo_utente = Titolare(id_u, nome, cognome, email, telefono, data_nascita, livello, p_iva)
                else:
                    specializzazione = str(row.get("specializzazione", "Generico")).strip()
                    try:
                        prezzo_ora = float(row.get("prezzo_ora", 35.0)) if pd.notna(row.get("prezzo_ora")) else 35.0
                    except (TypeError, ValueError):
                        prezzo_ora = 35.0
                    nuovo_utente = Meccanico(
                        id_u, nome, cognome, email, telefono, data_nascita, specializzazione, prezzo_ora, True
                    )

                nuovo_utente.id = id_u
                nuovo_utente.id_utente = id_u
                nuovo_utente._id = id_u
                nuovo_utente.ruolo = ruolo
                nuovo_utente.disponibile = True
                nuovo_utente.password_hash = val_pwd

                utenti_dict[id_u] = nuovo_utente

        except Exception as e:
            print(f"Errore imprevisto in carica_utenti: {e}")

        return utenti_dict

    def salva_utenti(self, lista_utenti: List[Any]) -> None:
        os.makedirs(self.data_path, exist_ok=True)
        colonne = [
            "id", "nome", "cognome", "email", "telefono", "password_hash", "ruolo",
            "data_nascita", "specializzazione", "prezzo_ora", "livello_accesso", "partita_iva"
        ]
        dati = []
        for u in lista_utenti:
            id_u = int(getattr(u, "id", getattr(u, "id_utente", 0)))
            dn = getattr(u, "data_nascita", datetime(1980, 1, 1))
            dn_str = dn.strftime("%Y-%m-%d") if isinstance(dn, datetime) else str(dn)[:10]

            pwd_hash = getattr(u, "password_hash", getattr(u, "_password_hash", ""))
            if not pwd_hash:
                pwd_legacy = getattr(u, "_password", "")
                if pwd_legacy:
                    u.password_hash = pwd_legacy
                    pwd_hash = u.password_hash

            dati.append({
                "id": id_u,
                "nome": getattr(u, "nome", ""),
                "cognome": self._cifra_se_disponibile(getattr(u, "cognome", "")),
                "email": self._cifra_se_disponibile(getattr(u, "email", "")),
                "telefono": self._cifra_se_disponibile(getattr(u, "telefono", "")),
                "password_hash": pwd_hash,
                "ruolo": getattr(u, "ruolo", "Meccanico"),
                "data_nascita": dn_str,
                "specializzazione": getattr(u, "specializzazione", getattr(u, "_specializzazione", "")),
                "prezzo_ora": getattr(u, "prezzo_ora", getattr(u, "_prezzo_ora", "")),
                "livello_accesso": getattr(u, "livello_accesso", getattr(u, "_livello_accesso", "")),
                "partita_iva": getattr(u, "partita_iva", getattr(u, "_partita_iva", "")),
            })

        pd.DataFrame(dati, columns=colonne).to_csv(self.file_utenti, index=False)

    # =========================================================
    # CLIENTI (Colonna uniforme: 'id')
    # =========================================================
    def carica_clienti(self) -> Dict[int, Cliente]:
        clienti_dict: Dict[int, Cliente] = {}
        if not os.path.exists(self.file_clienti) or os.path.getsize(self.file_clienti) == 0:
            return clienti_dict

        try:
            df = pd.read_csv(self.file_clienti)
            df.columns = df.columns.str.strip()

            for idx, r in df.iterrows():
                id_c = self._leggi_id_riga(r, ["id", "id_utente"], default=idx + 1)
                nome = str(r.get("nome", "")).strip()
                cognome = self._decifra_se_necessario(r.get("cognome", ""))
                cf = self._decifra_se_necessario(r.get("cf", ""))
                email = self._decifra_se_necessario(r.get("email", ""))
                telefono = self._decifra_se_necessario(r.get("telefono", ""))

                c = Cliente(id_c, nome, cognome, cf, email, telefono)
                c.id = id_c
                c.id_utente = id_c
                c._id = id_c

                if "saldo_debito" in df.columns and pd.notna(r.get("saldo_debito")):
                    debito = float(r["saldo_debito"])
                    if hasattr(c, "saldo_debito"):
                        c.saldo_debito = debito
                    else:
                        c._saldo_debito = debito

                clienti_dict[id_c] = c
        except Exception as e:
            print(f"Errore caricamento clienti: {e}")

        return clienti_dict

    def salva_clienti(self, dizionario_clienti: Dict[int, Cliente]) -> None:
        os.makedirs(self.data_path, exist_ok=True)
        colonne = ["id", "nome", "cognome", "cf", "email", "telefono", "saldo_debito"]
        dati = []
        for c in dizionario_clienti.values():
            id_c = int(getattr(c, "id", getattr(c, "id_utente", 0)))
            dati.append({
                "id": id_c,
                "nome": getattr(c, "nome", ""),
                "cognome": self._cifra_se_disponibile(getattr(c, "cognome", "")),
                "cf": self._cifra_se_disponibile(getattr(c, "codice_fiscale", getattr(c, "cf", ""))),
                "email": self._cifra_se_disponibile(getattr(c, "email", "")),
                "telefono": self._cifra_se_disponibile(getattr(c, "telefono", "")),
                "saldo_debito": round(float(getattr(c, "saldo_debito", getattr(c, "_saldo_debito", 0.0))), 2),
            })

        pd.DataFrame(dati, columns=colonne).to_csv(self.file_clienti, index=False)

    # =========================================================
    # VEICOLI
    # =========================================================
    def carica_veicoli(self) -> Dict[int, Veicolo]:
        veicoli_dict: Dict[int, Veicolo] = {}
        if not os.path.exists(self.file_veicoli) or os.path.getsize(self.file_veicoli) == 0:
            return veicoli_dict

        df = pd.read_csv(self.file_veicoli).fillna("")
        df.columns = df.columns.str.strip()

        for idx, row in df.iterrows():
            id_v = self._leggi_id_riga(row, ["id_veicolo", "id"], default=idx + 1)
            targa = str(row.get("targa", "")).strip().upper()
            marca = str(row.get("marca", "")).strip()
            modello = str(row.get("modello", "")).strip()
            anno = int(row["anno_immatricolazione"]) if str(row.get("anno_immatricolazione", "")).strip() else 2020
            km = int(row["chilometraggio"]) if str(row.get("chilometraggio", "")).strip() else 0
            note = str(row.get("note", ""))

            v = Veicolo(id_v, targa, marca, modello, anno, km, note)
            id_c = self._leggi_id_riga(row, ["id_cliente", "id_proprietario"], default=0)
            v.id_cliente = id_c
            v.id_proprietario = id_c
            v._id_cliente = id_c
            veicoli_dict[id_v] = v

        return veicoli_dict

    # =========================================================
    # RICAMBI
    # =========================================================
    def carica_ricambi(self) -> Dict[int, Ricambio]:
        ricambi_dict: Dict[int, Ricambio] = {}
        if not os.path.exists(self.file_ricambi) or os.path.getsize(self.file_ricambi) == 0:
            return ricambi_dict

        df = pd.read_csv(self.file_ricambi)
        df.columns = df.columns.str.strip()

        for idx, row in df.iterrows():
            id_r = self._leggi_id_riga(row, ["id_ricambio", "id"], default=idx + 1)
            soglia = int(row["soglia"]) if "soglia" in df.columns and pd.notna(row["soglia"]) else int(
                row.get("soglia_minima", 5) if pd.notna(row.get("soglia_minima", 5)) else 5
            )
            ricambi_dict[id_r] = Ricambio(
                id_r,
                str(row.get("codice", "ND")),
                str(row.get("nome", "Sconosciuto")),
                str(row.get("descrizione", "")) if pd.notna(row.get("descrizione", "")) else "",
                float(row.get("prezzo", 0.0)),
                int(row.get("giacenza", 0)),
                soglia,
            )
        return ricambi_dict

    def salva_ricambi(self, dizionario_ricambi: Dict[int, Ricambio]) -> None:
        os.makedirs(self.data_path, exist_ok=True)
        colonne = ["id_ricambio", "codice", "nome", "descrizione", "prezzo", "giacenza", "soglia"]
        dati_lista = []
        for r in dizionario_ricambi.values():
            dati_lista.append({
                "id_ricambio": r.id,
                "codice": getattr(r, "codice", getattr(r, "_codice", "")),
                "nome": getattr(r, "nome", getattr(r, "_nome", "")),
                "descrizione": getattr(r, "descrizione", getattr(r, "_desc", "")),
                "prezzo": getattr(r, "prezzo_unitario", getattr(r, "_prezzo", 0.0)),
                "giacenza": getattr(r, "giacenza_attuale", getattr(r, "_giacenza", 0)),
                "soglia": getattr(r, "soglia_minima", getattr(r, "_soglia_minima", 5)),
            })

        pd.DataFrame(dati_lista, columns=colonne).to_csv(self.file_ricambi, index=False)

    # =========================================================
    # ORDINI DI LAVORO E RICAMBI UTILIZZATI
    # =========================================================
    def salva_ordini_lavoro(self, dizionario_ordini: Dict[int, OrdineLavoro]) -> None:
        os.makedirs(self.data_path, exist_ok=True)
        colonne_ordini = [
            "id", "data_creazione", "descrizione", "stato", "tempo_impiegato",
            "note_lavoro", "id_cliente", "id_veicolo", "id_meccanico",
            "id_appuntamento", "id_fattura", "ricambi_utilizzati"
        ]
        colonne_dettagli = [
            "id_ordine", "id_ricambio", "codice", "nome", "quantita", "prezzo_unitario", "totale"
        ]

        dati_ordini = []
        dati_dettagli = []

        for ord_obj in dizionario_ordini.values():
            dt = getattr(ord_obj, "data_creazione", datetime.now())
            dt_str = dt.strftime("%Y-%m-%d %H:%M:%S") if isinstance(dt, datetime) else str(dt)

            mec = getattr(ord_obj, "meccanico", None)
            id_mec = getattr(mec, "id", getattr(mec, "id_utente", None)) if mec else getattr(
                ord_obj, "_id_meccanico_rif", getattr(ord_obj, "id_meccanico", None)
            )
            id_cli = getattr(ord_obj, "_id_cliente_rif", getattr(ord_obj, "id_cliente", 0))
            id_vei = getattr(ord_obj, "_id_veicolo_rif", getattr(ord_obj, "id_veicolo", "N/D"))
            id_app = getattr(ord_obj, "_id_appuntamento_rif", getattr(ord_obj, "id_appuntamento", None))
            id_fat = getattr(ord_obj, "_id_fattura_rif", getattr(ord_obj, "id_fattura", None))

            ricambi_usati = getattr(ord_obj, "ricambi_utilizzati", getattr(ord_obj, "_ricambi_utilizzati", [])) or []

            dati_ordini.append({
                "id": int(ord_obj.id),
                "data_creazione": dt_str,
                "descrizione": getattr(ord_obj, "descrizione", ""),
                "stato": getattr(ord_obj, "stato", "Creato"),
                "tempo_impiegato": float(getattr(ord_obj, "tempo_impiegato", 0.0)),
                "note_lavoro": getattr(ord_obj, "note_lavoro", ""),
                "id_cliente": int(id_cli) if id_cli is not None and str(id_cli) != "" else 0,
                "id_veicolo": str(id_vei) if id_vei is not None else "N/D",
                "id_meccanico": int(id_mec) if id_mec is not None and str(id_mec) != "" else "",
                "id_appuntamento": int(id_app) if id_app is not None and str(id_app) != "" else "",
                "id_fattura": int(id_fat) if id_fat is not None and str(id_fat) != "" else "",
                "ricambi_utilizzati": json.dumps(ricambi_usati, ensure_ascii=False),
            })

            for item in ricambi_usati:
                if isinstance(item, dict):
                    qta = int(item.get("quantita", 0))
                    prezzo = float(item.get("prezzo_unitario", 0.0))
                    dati_dettagli.append({
                        "id_ordine": int(ord_obj.id),
                        "id_ricambio": int(item.get("id_ricambio", 0)),
                        "codice": str(item.get("codice", "")),
                        "nome": str(item.get("nome", "")),
                        "quantita": qta,
                        "prezzo_unitario": prezzo,
                        "totale": round(float(item.get("totale", prezzo * qta)), 2),
                    })

        pd.DataFrame(dati_ordini, columns=colonne_ordini).to_csv(self.file_ordini, index=False)
        pd.DataFrame(dati_dettagli, columns=colonne_dettagli).to_csv(self.file_ricambi_ordini, index=False)

    def carica_ordini_lavoro(self, utenti_per_id: Optional[Dict[int, Any]] = None) -> Dict[int, OrdineLavoro]:
        ordini_dict: Dict[int, OrdineLavoro] = {}
        if not os.path.exists(self.file_ordini) or os.path.getsize(self.file_ordini) == 0:
            return ordini_dict

        dettagli_per_ordine: Dict[int, List[dict]] = {}
        if os.path.exists(self.file_ricambi_ordini) and os.path.getsize(self.file_ricambi_ordini) > 0:
            try:
                df_det = pd.read_csv(self.file_ricambi_ordini)
                for _, rd in df_det.iterrows():
                    id_o = int(rd["id_ordine"])
                    dettagli_per_ordine.setdefault(id_o, []).append({
                        "id_ricambio": int(rd.get("id_ricambio", 0)),
                        "codice": str(rd.get("codice", "")) if pd.notna(rd.get("codice")) else "",
                        "nome": str(rd.get("nome", "")) if pd.notna(rd.get("nome")) else "",
                        "quantita": int(rd.get("quantita", 0)),
                        "prezzo_unitario": float(rd.get("prezzo_unitario", 0.0)),
                        "totale": float(rd.get("totale", 0.0)),
                    })
            except Exception as e:
                print(f"Errore caricamento ricambi_utilizzati_ordini.csv: {e}")

        try:
            df = pd.read_csv(self.file_ordini)
            df.columns = df.columns.str.strip()

            for idx, r in df.iterrows():
                id_ord = self._leggi_id_riga(r, ["id", "id_ordine"], default=idx + 1)
                try:
                    dt_creaz = datetime.strptime(str(r["data_creazione"]).strip(), "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    dt_creaz = pd.to_datetime(r.get("data_creazione", datetime.now())).to_pydatetime()

                descrizione = str(r.get("descrizione", "")) if pd.notna(r.get("descrizione")) else ""
                stato = str(r.get("stato", "Creato")).strip() if pd.notna(r.get("stato")) else "Creato"
                tempo = float(r.get("tempo_impiegato", 0.0)) if pd.notna(r.get("tempo_impiegato")) else 0.0

                ordine = OrdineLavoro(id_ord, dt_creaz, descrizione, stato, tempo)
                ordine.note_lavoro = str(r.get("note_lavoro", "")) if pd.notna(r.get("note_lavoro")) else ""

                id_cli = self._leggi_id_riga(r, ["id_cliente"], default=0)
                ordine._id_cliente_rif = id_cli
                ordine.id_cliente = id_cli

                id_vei = str(r.get("id_veicolo", "N/D")).strip() if pd.notna(r.get("id_veicolo")) else "N/D"
                if id_vei.isdigit():
                    id_vei = int(id_vei)
                ordine._id_veicolo_rif = id_vei
                ordine.id_veicolo = id_vei

                id_app = self._leggi_id_riga(r, ["id_appuntamento"], default=0)
                if id_app > 0:
                    ordine._id_appuntamento_rif = id_app
                    ordine.id_appuntamento = id_app

                id_fat = self._leggi_id_riga(r, ["id_fattura"], default=0)
                if id_fat > 0:
                    ordine._id_fattura_rif = id_fat
                    ordine.id_fattura = id_fat

                id_mec = self._leggi_id_riga(r, ["id_meccanico"], default=0)
                if id_mec > 0:
                    ordine._id_meccanico_rif = id_mec
                    ordine.id_meccanico = id_mec
                    if utenti_per_id and id_mec in utenti_per_id:
                        mec_obj = utenti_per_id[id_mec]
                        ordine.meccanico = mec_obj
                        if stato in ("Assegnato", "In lavorazione", "In pausa"):
                            mec_obj.disponibile = False

                ricambi_caricati: List[dict] = []
                if "ricambi_utilizzati" in df.columns and pd.notna(r.get("ricambi_utilizzati")):
                    raw_json = str(r["ricambi_utilizzati"]).strip()
                    if raw_json:
                        try:
                            parsed = json.loads(raw_json)
                            if isinstance(parsed, list):
                                ricambi_caricati = parsed
                        except json.JSONDecodeError:
                            pass
                if not ricambi_caricati and id_ord in dettagli_per_ordine:
                    ricambi_caricati = dettagli_per_ordine[id_ord]

                ordine.ricambi_utilizzati = ricambi_caricati
                ordine._ricambi_utilizzati = ricambi_caricati
                ordini_dict[id_ord] = ordine

        except Exception as e:
            print(f"Errore caricamento ordini_lavoro.csv: {e}")

        return ordini_dict

    # =========================================================
    # STORICO INTERVENTI
    # =========================================================
    @staticmethod
    def _primo_attributo(obj: Any, nomi: List[str], default: Any = "") -> Any:
        for nome in nomi:
            if hasattr(obj, nome):
                val = getattr(obj, nome)
                if val is not None and not callable(val):
                    return val
        return default

    def salva_storico_interventi(self, lista_storico: List[Any]) -> None:
        os.makedirs(self.data_path, exist_ok=True)
        colonne = ["id_ordine", "data", "tipo", "descrizione", "utente"]
        dati = []

        for item in lista_storico:
            if isinstance(item, dict):
                id_ord = item.get("id_ordine", item.get("ordine_id", 0))
                data_val = item.get("data", item.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                if isinstance(data_val, datetime):
                    data_val = data_val.strftime("%Y-%m-%d %H:%M:%S")
                tipo_val = item.get("tipo", item.get("azione", item.get("evento", "Aggiornamento")))
                desc_val = item.get("descrizione", item.get("dettagli", item.get("messaggio", "")))
                utente_val = item.get("utente", item.get("operatore", "Sistema"))
            else:
                id_ord = self._primo_attributo(
                    item, ["id_ordine", "_id_ordine", "id_ordine_rif", "_id_ordine_rif"], 0
                )
                data_val = self._primo_attributo(
                    item, ["data", "_data", "data_ora", "_data_ora", "timestamp", "_timestamp"], None
                )
                if data_val is None:
                    data_val = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                elif isinstance(data_val, datetime):
                    data_val = data_val.strftime("%Y-%m-%d %H:%M:%S")

                tipo_val = self._primo_attributo(
                    item, ["tipo", "_tipo", "tipo_azione", "_tipo_azione", "azione", "_azione"], "Aggiornamento"
                )
                desc_val = self._primo_attributo(
                    item, ["descrizione", "_descrizione", "dettaglio", "_dettaglio", "dettagli", "_dettagli"], ""
                )
                utente_val = self._primo_attributo(
                    item, ["utente", "_utente", "operatore", "_operatore", "autore", "_autore"], "Sistema"
                )

            dati.append({
                "id_ordine": int(id_ord) if str(id_ord).isdigit() else id_ord,
                "data": str(data_val),
                "tipo": str(tipo_val),
                "descrizione": str(desc_val),
                "utente": str(utente_val),
            })

        pd.DataFrame(dati, columns=colonne).to_csv(self.file_storico, index=False)

    def carica_storico_interventi(self) -> List[dict]:
        storico: List[dict] = []
        if not os.path.exists(self.file_storico) or os.path.getsize(self.file_storico) == 0:
            return storico

        try:
            df = pd.read_csv(self.file_storico)
            df.columns = df.columns.str.strip()
            for _, r in df.iterrows():
                id_ord = self._leggi_id_riga(r, ["id_ordine"], default=0)
                data_str = str(r.get("data", "")) if pd.notna(r.get("data")) else ""
                tipo_str = str(r.get("tipo", "Aggiornamento")) if pd.notna(r.get("tipo")) else "Aggiornamento"
                desc_str = str(r.get("descrizione", "")) if pd.notna(r.get("descrizione")) else ""
                utente_str = str(r.get("utente", "Sistema")) if pd.notna(r.get("utente")) else "Sistema"

                storico.append({
                    "id_ordine": id_ord,
                    "data": data_str,
                    "timestamp": data_str,
                    "tipo": tipo_str,
                    "descrizione": desc_str,
                    "utente": utente_str,
                })
        except Exception as e:
            print(f"Errore caricamento storico_interventi.csv: {e}")

        return storico

    # =========================================================
    # PAGAMENTI FATTURE
    # =========================================================
    def salva_pagamenti(self, dizionario_fatture: Dict[int, Any]) -> None:
        os.makedirs(self.data_path, exist_ok=True)
        colonne = ["id", "id_fattura", "id_cliente", "data", "importo", "metodo", "note"]
        dati = []

        for fat in dizionario_fatture.values():
            id_fat = int(getattr(fat, "id", getattr(fat, "_id", 0)))
            id_cli = getattr(fat, "_id_cliente", getattr(fat, "id_cliente", 0))
            lista_pag = getattr(fat, "pagamenti", getattr(fat, "_pagamenti", [])) or []

            for idx, pag in enumerate(lista_pag, start=1):
                id_pag = int(getattr(pag, "id", getattr(pag, "id_pagamento", getattr(pag, "_id", idx))))
                dt_pag = getattr(pag, "data", getattr(pag, "data_pagamento", getattr(pag, "_data", datetime.now())))
                dt_str = dt_pag.strftime("%Y-%m-%d %H:%M:%S") if isinstance(dt_pag, datetime) else str(dt_pag)
                importo = float(getattr(pag, "importo", getattr(pag, "_importo", 0.0)))
                metodo = str(getattr(pag, "metodo", getattr(pag, "metodo_pagamento", getattr(pag, "_metodo", "Contanti"))))
                note = str(getattr(pag, "note", getattr(pag, "descrizione", getattr(pag, "_note", f"Rif. Fat {id_fat}"))))

                dati.append({
                    "id": id_pag,
                    "id_fattura": id_fat,
                    "id_cliente": int(id_cli) if id_cli is not None else 0,
                    "data": dt_str,
                    "importo": round(importo, 2),
                    "metodo": metodo,
                    "note": note,
                })

        pd.DataFrame(dati, columns=colonne).to_csv(self.file_pagamenti, index=False)

    def carica_pagamenti_su_fatture(self, dizionario_fatture: Dict[int, Any]) -> None:
        for fat in dizionario_fatture.values():
            fat._pagamenti = []

        pagamenti_caricati_per_fat: Dict[int, List[Pagamento]] = {}

        if os.path.exists(self.file_pagamenti) and os.path.getsize(self.file_pagamenti) > 0:
            try:
                df = pd.read_csv(self.file_pagamenti)
                df.columns = df.columns.str.strip()

                for idx, r in df.iterrows():
                    id_pag = self._leggi_id_riga(r, ["id", "id_pagamento"], default=idx + 1)
                    id_fat = self._leggi_id_riga(r, ["id_fattura"], default=0)
                    id_cli = self._leggi_id_riga(r, ["id_cliente"], default=0)
                    try:
                        dt_pag = datetime.strptime(str(r["data"]).strip(), "%Y-%m-%d %H:%M:%S")
                    except ValueError:
                        dt_pag = pd.to_datetime(r.get("data", datetime.now())).to_pydatetime()

                    importo = float(r.get("importo", 0.0))
                    metodo = str(r.get("metodo", "Contanti")) if pd.notna(r.get("metodo")) else "Contanti"
                    note = str(r.get("note", f"Rif. Fat {id_fat}")) if pd.notna(r.get("note")) else f"Rif. Fat {id_fat}"

                    if importo > 0 and id_fat in dizionario_fatture:
                        pag_obj = Pagamento(id_pag, dt_pag, importo, metodo, note)
                        pag_obj.id_fattura = id_fat
                        pag_obj.id_cliente = id_cli
                        pagamenti_caricati_per_fat.setdefault(id_fat, []).append(pag_obj)
            except Exception as e:
                print(f"Errore caricamento pagamenti.csv: {e}")

        for id_fat, fat in dizionario_fatture.items():
            if id_fat in pagamenti_caricati_per_fat:
                fat._pagamenti = pagamenti_caricati_per_fat[id_fat]
                fat._importo_pagato = round(sum(float(p.importo) for p in fat._pagamenti), 2)
            else:
                pagato_legacy = float(getattr(fat, "_importo_pagato", 0.0))
                if pagato_legacy > 0:
                    dt_em = getattr(fat, "_data_emissione", datetime.now())
                    pag_legacy = Pagamento(1, dt_em, pagato_legacy, "Pregresso", f"Rif. Fat {id_fat}")
                    pag_legacy.id_fattura = id_fat
                    pag_legacy.id_cliente = getattr(fat, "_id_cliente", 0)
                    fat._pagamenti = [pag_legacy]