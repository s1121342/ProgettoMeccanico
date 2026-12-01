from datetime import datetime
import os
import re
import time
from PyQt6.QtWidgets import (
    QDialog, QTableWidgetItem, QVBoxLayout, QHBoxLayout,
    QMenuBar, QTabWidget, QMessageBox, QWidget, QLineEdit,
    QTableWidget, QHeaderView, QAbstractItemView, QPushButton,
    QLabel, QFormLayout, QGroupBox, QMenu, QTextEdit,
    QInputDialog, QFileDialog, QFrame
)
from PyQt6.QtGui import QColor
from PyQt6.QtCore import Qt

from src.boundary.dialog_form_preventivo import DialogFormPreventivo
from src.boundary.dialog_gestione_appuntamento import DialogGestioneAppuntamento


class DialogGestioneAmministrativa(QDialog):
    def __init__(self, sistema, parent=None):
        super().__init__(parent)
        self.sistema = sistema
        self.setWindowTitle("💼 Gestione Amministrativa")
        self.resize(950, 600)

        self.layout_principale = QVBoxLayout(self)

        self.menu_bar = QMenuBar(self)

        menu_sistema = self.menu_bar.addMenu("⚙️ Sistema")
        azione_backup = menu_sistema.addAction("💾 Esegui Backup di Sicurezza")
        azione_backup.triggered.connect(self.azione_backup)

        menu_aiuto = self.menu_bar.addMenu("ℹ️ Aiuto")
        azione_info = menu_aiuto.addAction("Informazioni Software")
        azione_info.triggered.connect(self.mostra_info_software)

        self.layout_principale.addWidget(self.menu_bar)

        self.tabs = QTabWidget()

        self.crea_tab_fatture()
        self.crea_tab_preventivi()
        self.crea_tab_sistema()
        self.crea_tab_bilancio()
        self.crea_tab_crediti()

        self.layout_principale.addWidget(self.tabs)
        self.aggiorna_tabelle()

    def mostra_info_software(self):
        """Mostra la finestra di About/Info del gestionale."""
        testo_info = (
            "<h3>Autofficina Manager Pro</h3>"
            "<p>Versione 1.0.0</p>"
            "<p>Gestionale avanzato per autofficine, sviluppato per semplificare "
            "l'amministrazione, la fatturazione e la gestione degli appuntamenti.</p>"
            "<p><b>Moduli attivi:</b><br>"
            "- CRM Clienti e Veicoli<br>"
            "- Calendario Interventi<br>"
            "- Amministrazione (Preventivi e Fatture)</p>"
            "<hr>"
            "<p><i>Sviluppato con Python e PyQt</i></p>"
        )

        msg = QMessageBox(self)
        msg.setWindowTitle("Informazioni Software")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setText(testo_info)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.exec()

    # =========================================================
    # COSTRUZIONE DELLE INTERFACCE
    # =========================================================
    def crea_tab_preventivi(self):
        tab = QWidget()
        layout_principale = QVBoxLayout(tab)

        layout_centrale = QHBoxLayout()

        self.filtro_preventivi = QLineEdit()
        self.filtro_preventivi.setPlaceholderText("🔍 Cerca preventivo per Numero, Importo, Stato...")
        self.filtro_preventivi.setStyleSheet(
            "padding: 5px; font-size: 14px; border: 1px solid #ccc; border-radius: 4px; margin-bottom: 5px;"
        )
        self.filtro_preventivi.textChanged.connect(lambda text: self.applica_filtro_tabella(text, self.tabella_prev))
        layout_principale.addWidget(self.filtro_preventivi)

        self.tabella_prev = QTableWidget(0, 4)
        self.tabella_prev.setHorizontalHeaderLabels(["ID", "Numero Preventivo", "Totale Stimato (€)", "Stato"])
        self.tabella_prev.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_prev.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabella_prev.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        self.tabella_prev.cellClicked.connect(self.mostra_dettagli_preventivo)
        self.tabella_prev.currentCellChanged.connect(
            lambda row, col, p_row, p_col: self.mostra_dettagli_preventivo(row, col) if row >= 0 else None
        )
        self.tabella_prev.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabella_prev.customContextMenuRequested.connect(self.apri_menu_preventivi)

        layout_centrale.addWidget(self.tabella_prev, stretch=7)

        self.pannello_det_prev = QGroupBox("📝 Dettagli Preventivo")
        self.pannello_det_prev.setVisible(False)
        self.pannello_det_prev.setStyleSheet("QGroupBox { font-weight: bold; border: 1px solid #bdc3c7; margin-top: 10px; }")

        layout_destro = QFormLayout(self.pannello_det_prev)

        self.lbl_prev_nome = QLabel("-")
        self.lbl_prev_nome.setWordWrap(True)
        self.lbl_prev_intervento = QLabel("-")
        self.lbl_prev_intervento.setWordWrap(True)
        self.lbl_prev_scadenza = QLabel("-")
        self.lbl_prev_stato = QLabel("-")

        layout_destro.addRow("<b>Intestatario:</b>", self.lbl_prev_nome)
        layout_destro.addRow("<b>Intervento:</b>", self.lbl_prev_intervento)
        layout_destro.addRow("<b>Scadenza:</b>", self.lbl_prev_scadenza)
        layout_destro.addRow("<b>Stato:</b>", self.lbl_prev_stato)

        btn_chiudi_prev = QPushButton("❌ Chiudi")
        btn_chiudi_prev.clicked.connect(lambda: self.pannello_det_prev.setVisible(False))
        layout_destro.addWidget(btn_chiudi_prev)

        layout_centrale.addWidget(self.pannello_det_prev, stretch=3)
        layout_principale.addLayout(layout_centrale)

        # --- BOTTONI ---
        layout_btn = QHBoxLayout()
        btn_nuovo = QPushButton("📝 Nuovo Preventivo")
        btn_nuovo.clicked.connect(self.azione_nuovo_preventivo)

        btn_accetta = QPushButton("✅ Accetta Preventivo")
        btn_accetta.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        btn_accetta.clicked.connect(self.azione_accetta_preventivo)

        btn_prenota = QPushButton("📅 Trasforma in Appuntamento")
        btn_prenota.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold;")
        btn_prenota.clicked.connect(self.azione_prenota_da_preventivo)

        btn_converti = QPushButton("🔄 Converti in Fattura")
        btn_converti.clicked.connect(self.azione_converti_fattura)

        btn_annulla = QPushButton("❌ Annulla Preventivo")
        btn_annulla.setStyleSheet("background-color: #c0392b; color: white; font-weight: bold;")
        btn_annulla.clicked.connect(self.azione_annulla_preventivo)

        layout_btn.addWidget(btn_nuovo)
        layout_btn.addWidget(btn_accetta)
        layout_btn.addWidget(btn_prenota)
        layout_btn.addWidget(btn_converti)
        layout_btn.addWidget(btn_annulla)

        layout_principale.addLayout(layout_btn)
        self.tabs.addTab(tab, "📝 Preventivi")

    def crea_tab_fatture(self):
        tab = QWidget()
        layout_principale = QVBoxLayout(tab)

        layout_centrale = QHBoxLayout()

        self.filtro_fatture = QLineEdit()
        self.filtro_fatture.setPlaceholderText("🔍 Cerca fattura per Numero, Importo, Stato...")
        self.filtro_fatture.setStyleSheet(
            "padding: 5px; font-size: 14px; border: 1px solid #ccc; border-radius: 4px; margin-bottom: 5px;"
        )
        self.filtro_fatture.textChanged.connect(lambda text: self.applica_filtro_tabella(text, self.tabella_fat))
        layout_principale.addWidget(self.filtro_fatture)

        self.tabella_fat = QTableWidget(0, 5)
        self.tabella_fat.setHorizontalHeaderLabels(["ID", "Numero Fattura", "Totale (€)", "Pagato (€)", "Stato"])
        self.tabella_fat.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_fat.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabella_fat.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        self.tabella_fat.cellClicked.connect(self.mostra_dettagli_cliente)
        self.tabella_fat.currentCellChanged.connect(
            lambda row, col, p_row, p_col: self.mostra_dettagli_cliente(row, col) if row >= 0 else None
        )
        self.tabella_fat.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabella_fat.customContextMenuRequested.connect(self.apri_menu_fatture)

        layout_centrale.addWidget(self.tabella_fat, stretch=7)

        self.pannello_dettagli = QGroupBox("👤 Dettagli Intestatario")
        self.pannello_dettagli.setVisible(False)
        self.pannello_dettagli.setStyleSheet("QGroupBox { font-weight: bold; border: 1px solid #bdc3c7; margin-top: 10px; }")

        layout_destro = QFormLayout(self.pannello_dettagli)

        self.lbl_det_nome = QLabel("-")
        self.lbl_det_nome.setWordWrap(True)
        self.lbl_det_telefono = QLabel("-")
        self.lbl_det_veicoli = QLabel("-")
        self.lbl_det_veicoli.setWordWrap(True)
        self.lbl_det_debito = QLabel("-")

        layout_destro.addRow("<b>Nome:</b>", self.lbl_det_nome)
        layout_destro.addRow("<b>Telefono:</b>", self.lbl_det_telefono)
        layout_destro.addRow("<b>Veicoli:</b>", self.lbl_det_veicoli)
        layout_destro.addRow("<b>Stato Debito:</b>", self.lbl_det_debito)

        btn_chiudi_pannello = QPushButton("❌ Chiudi Dettagli")
        btn_chiudi_pannello.clicked.connect(lambda: self.pannello_dettagli.setVisible(False))
        layout_destro.addWidget(btn_chiudi_pannello)

        layout_centrale.addWidget(self.pannello_dettagli, stretch=3)
        layout_principale.addLayout(layout_centrale)

        layout_btn = QHBoxLayout()
        btn_paga = QPushButton("💰 Registra Incasso")
        btn_paga.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        btn_paga.clicked.connect(self.azione_registra_pagamento)

        btn_scarica = QPushButton("⬇️ Scarica/Stampa Fattura")
        btn_scarica.clicked.connect(self.azione_scarica_fattura)

        btn_annulla = QPushButton("❌ Storna Fattura")
        btn_annulla.setStyleSheet("background-color: #c0392b; color: white; font-weight: bold;")
        btn_annulla.clicked.connect(self.azione_annulla_fattura)

        layout_btn.addWidget(btn_paga)
        layout_btn.addWidget(btn_scarica)
        layout_btn.addWidget(btn_annulla)

        layout_principale.addLayout(layout_btn)
        self.tabs.addTab(tab, "🧾 Fatture")

    # =========================================================
    # MENU TENDINA TASTO DESTRO
    # =========================================================
    def apri_menu_preventivi(self, pos):
        """Mostra solo le azioni coerenti con lo stato del preventivo selezionato."""
        riga = self.tabella_prev.rowAt(pos.y())
        if riga < 0:
            return

        self.tabella_prev.selectRow(riga)
        stato = self.tabella_prev.item(riga, 3).text().strip()
        menu = QMenu(self)

        azione_dettagli = menu.addAction("👁️ Mostra Dettagli")
        azione_accetta = azione_rifiuta = azione_prenota = azione_converti = azione_annulla = None

        if stato in ("In attesa", "Bozza", "Emesso"):
            menu.addSeparator()
            azione_accetta = menu.addAction("✅ Accetta Preventivo")
            azione_rifiuta = menu.addAction("🚫 Rifiuta Preventivo")

        if stato in ("In attesa", "Bozza", "Emesso", "Accettato"):
            menu.addSeparator()
            azione_prenota = menu.addAction("📅 Trasforma in Appuntamento")
            azione_converti = menu.addAction("🔄 Converti in Fattura")

        if stato != "Convertito":
            menu.addSeparator()
            azione_annulla = menu.addAction("🗑️ Storna / Elimina Preventivo")

        azione_scelta = menu.exec(self.tabella_prev.viewport().mapToGlobal(pos))

        if azione_scelta == azione_dettagli:
            self.mostra_dettagli_preventivo(riga, 0)
        elif azione_accetta and azione_scelta == azione_accetta:
            self.azione_accetta_preventivo()
        elif azione_rifiuta and azione_scelta == azione_rifiuta:
            self.azione_rifiuta_preventivo()
        elif azione_prenota and azione_scelta == azione_prenota:
            self.azione_prenota_da_preventivo()
        elif azione_converti and azione_scelta == azione_converti:
            self.azione_converti_fattura()
        elif azione_annulla and azione_scelta == azione_annulla:
            self.azione_annulla_preventivo()

    def apri_menu_fatture(self, pos):
        """Mostra il menu a tendina cliccando col tasto destro sulle Fatture."""
        riga = self.tabella_fat.rowAt(pos.y())

        if riga >= 0:
            self.tabella_fat.selectRow(riga)
            menu = QMenu(self)

            azione_dettagli = menu.addAction("👁️ Mostra Dettagli Intestatario")
            menu.addSeparator()
            azione_paga = menu.addAction("💰 Registra Incasso")
            azione_scarica = menu.addAction("⬇️ Scarica / Esporta Fattura")
            menu.addSeparator()
            azione_annulla = menu.addAction("❌ Storna Fattura")

            azione_scelta = menu.exec(self.tabella_fat.viewport().mapToGlobal(pos))

            if azione_scelta == azione_dettagli:
                self.mostra_dettagli_cliente(riga, 0)
            elif azione_scelta == azione_paga:
                self.azione_registra_pagamento()
            elif azione_scelta == azione_scarica:
                self.azione_scarica_fattura()
            elif azione_scelta == azione_annulla:
                self.azione_annulla_fattura()

    # =========================================================
    # DETTAGLI DOCUMENTI
    # =========================================================
    def mostra_dettagli_preventivo(self, row, col):
        """Svela il pannello laterale e popola i dati in diretta del Preventivo."""
        try:
            if row < 0:
                self.pannello_det_prev.setVisible(False)
                return

            item_id = self.tabella_prev.item(row, 0)
            if not item_id or not item_id.text().strip():
                self.pannello_det_prev.setVisible(False)
                return

            id_doc = int(item_id.text().strip())
            preventivo = self.sistema.amministrazione._preventivi.get(id_doc)
            if not preventivo:
                self.pannello_det_prev.setVisible(False)
                return

            raw_id_cliente = getattr(preventivo, '_id_cliente', getattr(preventivo, 'id_cliente', 0))
            try:
                id_cliente = int(raw_id_cliente) if raw_id_cliente is not None else 0
            except (ValueError, TypeError):
                id_cliente = 0

            cliente_trovato = None
            for c in self.sistema.ottieni_lista_clienti():
                try:
                    raw_c_id = getattr(c, 'id', getattr(c, 'id_utente', getattr(c, '_id', -1)))
                    c_id = int(raw_c_id) if raw_c_id is not None else -1
                    if c_id == id_cliente:
                        cliente_trovato = c
                        break
                except (ValueError, TypeError):
                    continue

            if cliente_trovato:
                nome_completo = f"{getattr(cliente_trovato, 'nome', '')} {getattr(cliente_trovato, 'cognome', '')}".strip()
            else:
                nome_c = str(getattr(preventivo, '_nome_cliente', '') or '').strip()
                cognome_c = str(getattr(preventivo, '_cognome_cliente', '') or '').strip()
                nome_completo = f"{nome_c} {cognome_c}".strip() if (nome_c or cognome_c) else "Cliente Sconosciuto"

            scadenza = getattr(preventivo, '_data_valida', getattr(preventivo, 'data_valida', None))
            if scadenza:
                if isinstance(scadenza, str):
                    testo_scadenza = scadenza[:10]
                else:
                    try:
                        testo_scadenza = scadenza.strftime('%d/%m/%Y')
                    except Exception:
                        testo_scadenza = str(scadenza)
            else:
                testo_scadenza = "Nessuna scadenza"

            stato = str(getattr(preventivo, 'stato', getattr(preventivo, '_stato', 'Sconosciuto')) or 'Sconosciuto').strip()
            colore = "black"
            if stato in ("Accettato", "Fissato Appuntamento"):
                colore = "#27ae60"
            elif stato in ("Annullato", "Rifiutato"):
                colore = "#c0392b"
            elif stato in ("Convertito", "Convertito in Fattura"):
                colore = "#2980b9"

            intervento = str(getattr(preventivo, '_tipo_intervento', getattr(preventivo, 'tipo_intervento', '')) or '').strip()
            if not intervento or intervento.lower() == 'nan':
                intervento = "Non specificato"

            self.lbl_prev_nome.setText(nome_completo)
            self.lbl_prev_intervento.setText(intervento)
            self.lbl_prev_scadenza.setText(testo_scadenza)
            self.lbl_prev_stato.setText(stato)
            self.lbl_prev_stato.setStyleSheet(f"font-weight: bold; color: {colore};")

            self.pannello_det_prev.setVisible(True)

        except Exception as e:
            print(f"Errore durante l'apertura dettagli preventivo: {e}")
            self.pannello_det_prev.setVisible(False)

    def mostra_dettagli_cliente(self, row, col):
        """Svela il pannello laterale e popola i dati usando il report della classe Cliente."""
        try:
            if row < 0:
                self.pannello_dettagli.setVisible(False)
                return

            item_id = self.tabella_fat.item(row, 0)
            if not item_id or not item_id.text().strip():
                self.pannello_dettagli.setVisible(False)
                return

            id_doc = int(item_id.text().strip())
            fattura = self.sistema.amministrazione._fatture.get(id_doc)
            if not fattura:
                self.pannello_dettagli.setVisible(False)
                return

            raw_id_cliente = getattr(fattura, '_id_cliente', getattr(fattura, 'id_cliente', 0))
            try:
                id_cliente = int(raw_id_cliente) if raw_id_cliente is not None else 0
            except (ValueError, TypeError):
                id_cliente = 0

            cliente_trovato = None
            for c in self.sistema.ottieni_lista_clienti():
                try:
                    raw_c_id = getattr(c, 'id', getattr(c, 'id_utente', getattr(c, '_id', -1)))
                    c_id = int(raw_c_id) if raw_c_id is not None else -1
                    if c_id == id_cliente:
                        cliente_trovato = c
                        break
                except (ValueError, TypeError):
                    continue

            tutte_le_fatture = list(self.sistema.amministrazione._fatture.values())

            if cliente_trovato:
                nome_completo = f"{getattr(cliente_trovato, 'nome', '')} {getattr(cliente_trovato, 'cognome', '')}".strip()
                telefono = str(getattr(cliente_trovato, 'telefono', 'N/D') or 'N/D')

                try:
                    testo_report, debito_totale, num_fatture = cliente_trovato.genera_report_amministrativo(tutte_le_fatture)
                    print(f"\n{testo_report}")
                except Exception:
                    debito_totale = 0.0
                    num_fatture = 0
                    for f in tutte_le_fatture:
                        if str(getattr(f, 'stato', getattr(f, '_stato', ''))).strip() == "Annullato":
                            continue
                        f_cid = int(getattr(f, '_id_cliente', getattr(f, 'id_cliente', -1)) or -1)
                        if f_cid == id_cliente:
                            res = round(
                                float(getattr(f, 'totale', getattr(f, '_totale', 0.0))) -
                                float(getattr(f, '_importo_pagato', 0.0)),
                                2
                            )
                            if res > 0.01:
                                debito_totale += res
                                num_fatture += 1
            else:
                nome_c = str(getattr(fattura, '_nome_cliente', '') or '').strip()
                cognome_c = str(getattr(fattura, '_cognome_cliente', '') or '').strip()
                nome_completo = f"{nome_c} {cognome_c}".strip() if (nome_c or cognome_c) else "Sconosciuto"
                telefono = "Non in archivio"

                tot_f = float(getattr(fattura, 'totale', getattr(fattura, '_totale', 0.0)))
                pag_f = float(getattr(fattura, '_importo_pagato', 0.0))
                debito_totale = round(tot_f - pag_f, 2)
                num_fatture = 1 if debito_totale > 0.01 else 0

            targa_veicolo = "Veicolo non specificato"

            if hasattr(self.sistema, 'appuntamenti'):
                numero_rif_fattura = str(getattr(fattura, '_numero', '') or '')

                for app in self.sistema.appuntamenti.visualizza_calendario():
                    desc = str(getattr(app, 'descrizione', '') or '')

                    if numero_rif_fattura and numero_rif_fattura in desc:
                        match = re.match(r"^\[(.*?)\] \[(.*?)\]", desc)
                        if match:
                            targa_veicolo = match.group(2).strip().upper()
                            break

                    if targa_veicolo == "Veicolo non specificato" and cliente_trovato:
                        nome_cliente_app = str(getattr(cliente_trovato, 'nome', '') or '').lower()
                        cognome_cliente_app = str(getattr(cliente_trovato, 'cognome', '') or '').lower()

                        match = re.match(r"^\[(.*?) (.*?)\] \[(.*?)\]", desc)
                        if match:
                            n, c, t = match.groups()
                            if n.lower() == nome_cliente_app and c.lower() == cognome_cliente_app:
                                targa_veicolo = t.strip().upper()

            targhe_str = targa_veicolo
            if targa_veicolo != "Veicolo non specificato" and hasattr(self.sistema, '_veicoli'):
                veicolo_db = self.sistema._veicoli.get(targa_veicolo)
                if veicolo_db:
                    marca_v = str(getattr(veicolo_db, 'marca', getattr(veicolo_db, '_marca', '')) or '')
                    modello_v = str(getattr(veicolo_db, 'modello', getattr(veicolo_db, '_modello', '')) or '')
                    if marca_v or modello_v:
                        targhe_str = f"{targa_veicolo} ({marca_v} {modello_v})".strip()

            if debito_totale <= 0.01:
                testo_debito = "Saldato (0.00 €)"
                colore = "#27ae60"
            else:
                if num_fatture == 1:
                    testo_debito = f"Da pagare: € {debito_totale:.2f}\n(su 1 fattura)"
                else:
                    testo_debito = f"Da pagare: € {debito_totale:.2f}\n(su {num_fatture} fatture separate)"
                colore = "#c0392b"

            self.lbl_det_nome.setText(nome_completo)
            self.lbl_det_telefono.setText(telefono)
            self.lbl_det_veicoli.setText(targhe_str)
            self.lbl_det_debito.setText(testo_debito)
            self.lbl_det_debito.setStyleSheet(f"font-weight: bold; font-size: 14px; color: {colore};")

            self.pannello_dettagli.setVisible(True)

        except Exception as e:
            print(f"Errore durante l'apertura dettagli: {e}")
            self.pannello_dettagli.setVisible(False)

    # =========================================================
    # TAB SISTEMA & REPORT
    # =========================================================
    def crea_tab_sistema(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.testo_report = QTextEdit()
        self.testo_report.setReadOnly(True)
        layout.addWidget(QLabel("<b>Log Operazioni di Sistema:</b>"))
        layout.addWidget(self.testo_report)

        layout_btn = QHBoxLayout()
        btn_report = QPushButton("📜 Aggiorna Report")
        btn_report.clicked.connect(self.azione_aggiorna_report)

        btn_backup = QPushButton("💾 Esegui Backup Dati")
        btn_backup.setStyleSheet("background-color: #8e44ad; color: white; font-weight: bold;")
        btn_backup.clicked.connect(self.azione_backup)

        layout_btn.addWidget(btn_report)
        layout_btn.addWidget(btn_backup)
        layout.addLayout(layout_btn)

        self.tabs.addTab(tab, "⚙️ Sistema & Backup")
        self.azione_aggiorna_report()

    def azione_aggiorna_report(self):
        percorsi_possibili = ["data/operazioni.log", "operazioni.log", "data/system_log.txt"]
        testo_log = "Nessun file di log trovato nel sistema."

        for percorso in percorsi_possibili:
            if os.path.exists(percorso):
                try:
                    with open(percorso, "r", encoding="utf-8") as f:
                        testo_log = f.read()
                    break
                except Exception as e:
                    testo_log = f"Errore durante la lettura di {percorso}: {e}"

        self.testo_report.setPlainText(testo_log)

        try:
            scrollbar = self.testo_report.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
        except Exception:
            pass

    def azione_backup(self):
        if hasattr(self.sistema.amministrazione, 'esegui_backup'):
            succ, msg = self.sistema.amministrazione.esegui_backup()
            QMessageBox.information(self, "Backup", msg)
        else:
            QMessageBox.information(self, "Backup", "Simulazione: Backup eseguito con successo.")

    # =========================================================
    # LOGICA DI AGGIORNAMENTO DATI
    # =========================================================
    def aggiorna_tabelle(self):
        self.tabella_prev.setRowCount(0)
        self.tabella_fat.setRowCount(0)

        def get_id_sicuro(obj):
            try:
                return int(getattr(obj, 'id', getattr(obj, '_id', 0)))
            except Exception:
                return 0

        # 1. POPOLA PREVENTIVI
        preventivi = [
            p for p in self.sistema.amministrazione._preventivi.values()
            if str(getattr(p, 'stato', getattr(p, '_stato', ''))).strip() != "Annullato"
        ]
        preventivi_ordinate = sorted(preventivi, key=get_id_sicuro, reverse=True)

        for riga, doc in enumerate(preventivi_ordinate):
            try:
                self.tabella_prev.insertRow(riga)

                id_doc = str(getattr(doc, 'id', getattr(doc, '_id', '')))
                numero = str(getattr(doc, '_numero', '') or "N/D")

                try:
                    totale = float(getattr(doc, 'totale', getattr(doc, '_totale', 0.0)))
                except Exception:
                    totale = 0.0

                stato_doc = str(getattr(doc, 'stato', getattr(doc, '_stato', ''))).strip()

                self.tabella_prev.setItem(riga, 0, QTableWidgetItem(id_doc))
                self.tabella_prev.setItem(riga, 1, QTableWidgetItem(numero))
                self.tabella_prev.setItem(riga, 2, QTableWidgetItem(f"{totale:.2f}"))

                item_stato = QTableWidgetItem(stato_doc)
                if stato_doc in ("Accettato", "Fissato Appuntamento"):
                    item_stato.setForeground(QColor(0, 150, 0))
                elif stato_doc == "Convertito":
                    item_stato.setForeground(QColor("#2980b9"))
                elif stato_doc == "Rifiutato":
                    item_stato.setForeground(QColor("#c0392b"))
                self.tabella_prev.setItem(riga, 3, item_stato)
            except Exception as e:
                print(f"⚠️ Errore GUI disegno Preventivo ID {getattr(doc, 'id', '?')}: {e}")

        # 2. POPOLA FATTURE
        fatture = [
            f for f in self.sistema.amministrazione._fatture.values()
            if str(getattr(f, 'stato', getattr(f, '_stato', ''))).strip() != "Annullato"
        ]
        fatture_ordinate = sorted(fatture, key=get_id_sicuro, reverse=True)

        for riga, doc in enumerate(fatture_ordinate):
            try:
                self.tabella_fat.insertRow(riga)

                id_doc = str(getattr(doc, 'id', getattr(doc, '_id', '')))
                numero = str(getattr(doc, '_numero', '') or "N/D")

                try:
                    totale = float(getattr(doc, 'totale', getattr(doc, '_totale', 0.0)))
                except Exception:
                    totale = 0.0

                try:
                    pagato = float(getattr(doc, '_importo_pagato', 0.0))
                except Exception:
                    pagato = 0.0

                stato_doc = str(getattr(doc, 'stato', getattr(doc, '_stato', ''))).strip()

                self.tabella_fat.setItem(riga, 0, QTableWidgetItem(id_doc))
                self.tabella_fat.setItem(riga, 1, QTableWidgetItem(numero))
                self.tabella_fat.setItem(riga, 2, QTableWidgetItem(f"{totale:.2f}"))
                self.tabella_fat.setItem(riga, 3, QTableWidgetItem(f"{pagato:.2f}"))

                item_stato = QTableWidgetItem(stato_doc)
                if stato_doc == "Pagato":
                    item_stato.setForeground(QColor(0, 150, 0))
                elif stato_doc in ["Bozza", "Parziale pagato"]:
                    item_stato.setForeground(QColor(200, 100, 0))
                self.tabella_fat.setItem(riga, 4, item_stato)
            except Exception as e:
                print(f"⚠️ Errore GUI disegno Fattura ID {getattr(doc, 'id', '?')}: {e}")

        self.calcola_bilancio()
        if hasattr(self, 'tabella_crediti'):
            self.aggiorna_tabella_crediti()

    def get_prev_selezionato(self):
        riga = self.tabella_prev.currentRow()
        if riga < 0:
            QMessageBox.warning(self, "Attenzione", "Seleziona un preventivo dalla tabella.")
            return None
        return int(self.tabella_prev.item(riga, 0).text())

    def get_fat_selezionato(self):
        riga = self.tabella_fat.currentRow()
        if riga < 0:
            QMessageBox.warning(self, "Attenzione", "Seleziona una fattura dalla tabella.")
            return None
        return int(self.tabella_fat.item(riga, 0).text())

    # =========================================================
    # AZIONI SUI DOCUMENTI
    # =========================================================
    def azione_nuovo_preventivo(self):
        clienti = self.sistema.ottieni_lista_clienti()
        dialog = DialogFormPreventivo(clienti, self.sistema, self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            dati = dialog.get_dati()
            id_doc = int(time.time())
            numero_prev = f"PREV-{datetime.now().strftime('%Y%m')}-{len(self.sistema.amministrazione._preventivi) + 1}"

            succ, msg, doc = self.sistema.amministrazione.crea_preventivo(
                id_doc, numero_prev, dati["totale"], dati["data_valida"], dati["id_cliente"]
            )

            if succ:
                doc._nome_cliente = dati["nome_cliente"]
                doc._cognome_cliente = dati["cognome_cliente"]
                doc._tipo_intervento = dati.get("tipo_intervento", "Non specificato")

                self.sistema.salva_amministrazione_su_disco()
                self.aggiorna_tabelle()
                QMessageBox.information(self, "Successo", msg)
            else:
                QMessageBox.warning(self, "Errore", msg)

    def azione_accetta_preventivo(self):
        id_doc = self.get_prev_selezionato()
        if not id_doc:
            return

        succ, msg = self.sistema.amministrazione.accetta_preventivo(id_doc)
        if succ:
            self.sistema.salva_amministrazione_su_disco()
            self.aggiorna_tabelle()
            QMessageBox.information(self, "Preventivo Accettato", msg)
        else:
            QMessageBox.warning(self, "Errore", msg)

    def azione_rifiuta_preventivo(self):
        id_doc = self.get_prev_selezionato()
        if not id_doc:
            return

        succ, msg = self.sistema.amministrazione.rifiuta_preventivo(id_doc)
        if succ:
            self.sistema.salva_amministrazione_su_disco()
            self.aggiorna_tabelle()
            QMessageBox.information(self, "Preventivo Rifiutato", msg)
        else:
            QMessageBox.warning(self, "Errore", msg)

    def azione_converti_fattura(self):
        id_doc = self.get_prev_selezionato()
        if not id_doc:
            return

        preventivo = self.sistema.amministrazione._preventivi.get(id_doc)
        if not preventivo:
            return

        id_cliente = getattr(preventivo, '_id_cliente', 1)

        succ, msg = self.sistema.amministrazione.converti_in_fattura(id_doc, id_cliente)
        if succ:
            self.sistema.salva_amministrazione_su_disco()
            self.aggiorna_tabelle()
            self.tabs.setCurrentIndex(1)
            QMessageBox.information(self, "Successo", msg)
        else:
            QMessageBox.warning(self, "Conversione non consentita", msg)

    def azione_prenota_da_preventivo(self):
        id_doc = self.get_prev_selezionato()
        if not id_doc:
            return

        preventivo = self.sistema.amministrazione._preventivi.get(id_doc)
        if not preventivo:
            return

        stato_prev = str(getattr(preventivo, 'stato', getattr(preventivo, '_stato', ''))).strip()
        if stato_prev == "Fissato Appuntamento" or getattr(preventivo, "_id_appuntamento_rif", None):
            return QMessageBox.warning(self, "Info", "Già trasformato in appuntamento.")
        if stato_prev in ("Annullato", "Rifiutato", "Convertito"):
            return QMessageBox.warning(
                self, "Azione non consentita", f"Impossibile fissare appuntamento: preventivo in stato '{stato_prev}'."
            )

        id_cliente = getattr(preventivo, '_id_cliente', 0)
        cliente_trovato = next(
            (c for c in self.sistema.ottieni_lista_clienti() if getattr(c, 'id', getattr(c, 'id_utente', 0)) == id_cliente),
            None
        )

        nome_sicuro = getattr(preventivo, '_nome_cliente', '')
        cognome_sicuro = getattr(preventivo, '_cognome_cliente', '')

        dati_precompilati = {
            "is_template": True,
            "descrizione": f"Rif. {getattr(preventivo, '_numero', '')} - Lavoro Preventivato",
            "data_ora": datetime.now(),
            "durata": 120,
            "nome": getattr(cliente_trovato, 'nome', nome_sicuro),
            "cognome": getattr(cliente_trovato, 'cognome', cognome_sicuro),
            "telefono": getattr(cliente_trovato, 'telefono', '') if cliente_trovato else ""
        }

        dialog = DialogGestioneAppuntamento(
            lista_clienti=self.sistema.ottieni_lista_clienti(),
            dati_esistenti=dati_precompilati,
            titolo_custom=f"📅 Nuovo Appuntamento da {getattr(preventivo, '_numero', 'Preventivo')}",
            parent=self.parent()
        )

        dialog.bottoni.accepted.disconnect()

        def tenta_salvataggio():
            dati = dialog.get_dati()
            ids_precedenti = {a.id for a in self.sistema.appuntamenti._appuntamenti_db}
            succ, msg = self.sistema.registra_prenotazione_completa(
                int(time.time()), dati["data_ora"], dati["descrizione"], dati["durata"],
                dati["nome_cliente"], dati["cognome_cliente"], dati["telefono"],
                dati["targa"], dati["marca"], dati["modello"]
            )
            if succ:
                app_creato = next(a for a in self.sistema.appuntamenti._appuntamenti_db if a.id not in ids_precedenti)
                ok_link, msg_link = self.sistema.amministrazione.trasforma_preventivo_in_appuntamento(id_doc, app_creato.id)
                if not ok_link:
                    self.sistema.appuntamenti._appuntamenti_db.remove(app_creato)
                    self.sistema.salva_appuntamenti_su_disco()
                    QMessageBox.warning(dialog, "Collegamento non riuscito", msg_link)
                    return
                app_creato.id_preventivo = id_doc
                self.sistema.salva_appuntamenti_su_disco()
                self.sistema.salva_amministrazione_su_disco()
                self.aggiorna_tabelle()
                if hasattr(self.parent(), 'popola_tabella_appuntamenti'):
                    self.parent().popola_tabella_appuntamenti()
                dialog.accept()
            else:
                QMessageBox.warning(dialog, "Impossibile Fissare Appuntamento", msg)

        dialog.bottoni.accepted.connect(tenta_salvataggio)
        dialog.exec()

    def azione_registra_pagamento(self):
        id_doc = self.get_fat_selezionato()
        if not id_doc:
            return

        fattura = self.sistema.amministrazione._fatture.get(id_doc)
        if not fattura:
            return

        debito_residuo = round(float(fattura._totale) - float(getattr(fattura, '_importo_pagato', 0.0)), 2)
        id_cliente_reale = getattr(fattura, '_id_cliente', 1)

        if debito_residuo <= 0:
            return QMessageBox.information(self, "Info", "Questa fattura è già stata saldata completamente.")

        importo, ok = QInputDialog.getDouble(
            self, "Incasso", "Importo pagato (€):",
            debito_residuo, 0.01, debito_residuo, 2
        )

        if ok and importo > 0:
            metodo, ok_m = QInputDialog.getItem(self, "Metodo", "Metodo:", ["Contanti", "Carta", "Bonifico"], 0, False)
            if ok_m:
                succ, msg = self.sistema.registra_pagamento_fattura(id_doc, id_cliente_reale, importo, metodo)
                if succ:
                    self.aggiorna_tabelle()
                    QMessageBox.information(self, "Pagamento Registrato", msg)
                else:
                    QMessageBox.warning(self, "Errore Pagamento", msg)

    def azione_annulla_preventivo(self):
        id_doc = self.get_prev_selezionato()
        if not id_doc:
            return

        preventivo = self.sistema.amministrazione._preventivi.get(id_doc)
        stato_corrente = str(getattr(preventivo, 'stato', getattr(preventivo, '_stato', ''))).strip() if preventivo else ""

        if preventivo and (stato_corrente == "Fissato Appuntamento" or getattr(preventivo, "_id_appuntamento_rif", None)):
            app_collegato = next(
                (a for a in self.sistema.appuntamenti.visualizza_calendario()
                 if getattr(preventivo, '_numero', '') in a.descrizione),
                None
            )

            if app_collegato:
                risp = QMessageBox.question(
                    self, "Attenzione",
                    "Questo preventivo è legato a un appuntamento.\nVuoi annullare anche l'appuntamento?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )

                if risp == QMessageBox.StandardButton.Yes:
                    self.sistema.appuntamenti.annulla_appuntamento(app_collegato.id)
                    self.sistema.salva_appuntamenti_su_disco()
                else:
                    return

        succ, msg = self.sistema.amministrazione.annulla_documento(id_doc, "preventivo")

        if succ:
            self.sistema.salva_amministrazione_su_disco()
            self.aggiorna_tabelle()
            QMessageBox.information(self, "Documento Stornato", msg)
        else:
            QMessageBox.warning(self, "Errore", msg)

    def azione_annulla_fattura(self):
        id_doc = self.get_fat_selezionato()
        if not id_doc:
            return

        succ, msg = self.sistema.amministrazione.annulla_documento(id_doc, "fattura")
        if succ:
            self.sistema.salva_amministrazione_su_disco()
            self.aggiorna_tabelle()
            QMessageBox.information(self, "Documento Stornato", msg)
        else:
            QMessageBox.warning(self, "Errore", msg)

    # =========================================================
    # ESPORTAZIONE FATTURA
    # =========================================================

    def azione_scarica_fattura(self):
        from PyQt6.QtWidgets import QMessageBox, QFileDialog
        from PyQt6.QtGui import QTextDocument, QPageSize
        from PyQt6.QtPrintSupport import QPrinter
        from PyQt6.QtCore import QSizeF
        
        id_doc = self.get_fat_selezionato()
        if not id_doc: return
        
        fattura = self.sistema.amministrazione._fatture.get(id_doc)
        if not fattura: return
            
        nome_file_suggerito = f"{getattr(fattura, '_numero', 'Fattura')}.pdf"
        percorso, _ = QFileDialog.getSaveFileName(self, "Esporta Fattura PDF", nome_file_suggerito, "File PDF (*.pdf)")
        
        if percorso:
            try:
                # 1. Recupero dati anagrafici cliente
                nome_c = getattr(fattura, '_nome_cliente', '')                
                cognome_c = getattr(fattura, '_cognome_cliente', '')
                id_cliente = int(getattr(fattura, '_id_cliente', 0))
                
                cliente_trovato = None
                for c in self.sistema.ottieni_lista_clienti():
                    c_id = int(getattr(c, 'id', getattr(c, 'id_utente', -1)))
                    if c_id == id_cliente:
                        cliente_trovato = c
                        break
                
                if cliente_trovato:
                    nome_c = getattr(cliente_trovato, 'nome', nome_c)
                    cognome_c = getattr(cliente_trovato, 'cognome', cognome_c)
                    telefono = getattr(cliente_trovato, 'telefono', 'N/D')
                else:
                    telefono = 'N/D'
                    
                nome_c = nome_c.strip() if nome_c.strip() else "Cliente"
                cognome_c = cognome_c.strip() if cognome_c.strip() else "Sconosciuto"
                
                # 2. Calcoli economici e importi
                totale = float(getattr(fattura, '_totale', 0.0))
                imponibile = totale / 1.22  # Scorporo IVA 22%
                iva = totale - imponibile
                pagato = float(getattr(fattura, '_importo_pagato', 0.0))
                debito = totale - pagato
                
                data_em = fattura._data_emissione.strftime('%d/%m/%Y %H:%M') if hasattr(fattura, '_data_emissione') else "N/D"
                numero_doc = getattr(fattura, '_numero', 'N/D')
                stato_doc = str(getattr(fattura, '_stato', 'Emesso')).upper()

                # 3. Generazione dinamica delle righe (disaccorpamento voci)
                righe_fattura = getattr(fattura, '_righe', getattr(fattura, 'righe', []))
                righe_html = ""
                
                if righe_fattura:
                    for riga_item in righe_fattura:
                        desc = riga_item.get('descrizione', 'Intervento officina')
                        qta = riga_item.get('qta', 1)
                        prezzo = riga_item.get('prezzo', totale)
                        subtot = qta * prezzo
                        righe_html += f"""
                        <tr>
                            <td>{desc}</td>
                            <td class="text-center">{qta}</td>
                            <td class="text-right">{prezzo:.2f}</td>
                            <td class="text-right">{subtot:.2f}</td>
                            <td class="text-center">22%</td>
                        </tr>
                        """
                else:
                    # Suddivisione professionale standard se non ci sono righe specifiche registrate
                    imponibile_base = totale / 1.22
                    quota_manodopera = round(imponibile_base * 0.6, 2)
                    quota_ricambi = round(imponibile_base - quota_manodopera, 2)
                    
                    righe_html += f"""
                    <tr>
                        <td>Manodopera officina e test diagnostici computerizzati</td>
                        <td class="text-center">2h</td>
                        <td class="text-right">{(quota_manodopera/2):.2f}</td>
                        <td class="text-right">{quota_manodopera:.2f}</td>
                        <td class="text-center">22%</td>
                    </tr>
                    <tr>
                        <td>Fornitura ricambi originali e materiali di consumo</td>
                        <td class="text-center">1</td>
                        <td class="text-right">{quota_ricambi:.2f}</td>
                        <td class="text-right">{quota_ricambi:.2f}</td>
                        <td class="text-center">22%</td>
                    </tr>
                    """

                # 4. HTML strutturato a larghezza fissa (700px) per una perfetta resa su A4
                html_content = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="UTF-8">
                    <style>
                        body {{
                            font-family: Arial, sans-serif;
                            font-size: 13px;
                            color: #2c3e50;
                            margin: 0;
                            padding: 20px;
                            background-color: #ffffff;
                        }}
                        .invoice-box {{
                            width: 700px;
                            margin: auto;
                            background: #ffffff;
                        }}
                        .header-table {{
                            width: 100%;
                            border-collapse: collapse;
                            margin-bottom: 25px;
                        }}
                        .header-table td {{
                            vertical-align: top;
                            border: none;
                            padding: 0;
                        }}
                        .company-title {{
                            font-size: 20px;
                            font-weight: bold;
                            color: #1d4ed8;
                            margin-bottom: 5px;
                        }}
                        .company-details {{
                            font-size: 12px;
                            color: #555555;
                            line-height: 1.4;
                        }}
                        .invoice-title {{
                            font-size: 22px;
                            font-weight: bold;
                            text-align: right;
                            color: #2c3e50;
                        }}
                        .client-box {{
                            border: 1px solid #bdc3c7;
                            border-radius: 6px;
                            padding: 12px;
                            margin-bottom: 20px;
                            background-color: #f8fafc;
                        }}
                        .client-title {{
                            font-size: 11px;
                            font-weight: bold;
                            color: #7f8c8d;
                            text-transform: uppercase;
                            margin-bottom: 5px;
                        }}
                        .info-table, .items-table {{
                            width: 100%;
                            border-collapse: collapse;
                            margin-bottom: 20px;
                        }}
                        .info-table th, .info-table td, .items-table th, .items-table td {{
                            border: 1px solid #bdc3c7;
                            padding: 10px;
                            font-size: 12px;
                            text-align: left;
                        }}
                        .info-table th, .items-table th {{
                            background-color: #1d4ed8;
                            color: #ffffff;
                            font-weight: bold;
                        }}
                        .text-right {{
                            text-align: right;
                        }}
                        .text-center {{
                            text-align: center;
                        }}
                        .totals-table {{
                            width: 320px;
                            border-collapse: collapse;
                            float: right;
                            margin-top: 10px;
                        }}
                        .totals-table td {{
                            border: 1px solid #bdc3c7;
                            padding: 8px 12px;
                            font-size: 12px;
                        }}
                        .totals-table .label {{
                            background-color: #f8fafc;
                            font-weight: bold;
                        }}
                        .totals-table .value {{
                            text-align: right;
                        }}
                        .grand-total {{
                            font-size: 14px;
                            font-weight: bold;
                            color: #1d4ed8;
                            background-color: #eff6ff;
                        }}
                    </style>
                </head>
                <body>
                    <div class="invoice-box">
                        <table class="header-table">
                            <tr>
                                <td style="width: 55%;">
                                    <div class="company-title">Autofficina Manager Pro S.r.l.</div>
                                    <div class="company-details">
                                        Via delle Industrie 10, 60131 Ancona (AN)<br>
                                        Tel. 071 88879355 - Cell. 333 66497350<br>
                                        E-mail: amministrazione@officinamanager.it<br>
                                        P.IVA: 0213654987
                                    </div>
                                </td>
                                <td style="width: 45%; text-align: right;">
                                    <div class="invoice-title">FATTURA</div>
                                    <div style="font-size: 12px; color: #555555; margin-top: 5px;">
                                        N°: <b>{numero_doc}</b><br>
                                        Data: {data_em}<br>
                                        Stato: <b>{stato_doc}</b>
                                    </div>
                                </td>
                            </tr>
                        </table>

                        <div class="client-box">
                            <div class="client-title">Spettabile Cliente</div>
                            <div style="font-size: 14px; font-weight: bold;">{nome_c} {cognome_c}</div>
                            <div style="font-size: 12px; color: #555555; margin-top: 3px;">Telefono: {telefono}</div>
                        </div>

                        <table class="info-table">
                            <tr>
                                <th>Tipo Documento</th>
                                <th>Causale</th>
                                <th>Condizioni di Pagamento</th>
                            </tr>
                            <tr>
                                <td>Fattura Immediata</td>
                                <td>Riparazione / Manutenzione officina</td>
                                <td>Rimessa Diretta / Contanti</td>
                            </tr>
                        </table>

                        <table class="items-table">
                            <tr>
                                <th>Descrizione Intervento / Fornitura</th>
                                <th class="text-center" style="width: 60px;">Q.tà</th>
                                <th class="text-right" style="width: 110px;">Prezzo (€)</th>
                                <th class="text-right" style="width: 110px;">Importo (€)</th>
                                <th class="text-center" style="width: 60px;">IVA</th>
                            </tr>
                            {righe_html}
                        </table>

                        <div style="width: 100%; overflow: hidden;">
                            <table class="totals-table">
                                <tr>
                                    <td class="label">Imponibile:</td>
                                    <td class="value">€ {imponibile:.2f}</td>
                                </tr>
                                <tr>
                                    <td class="label">Imposta IVA (22%):</td>
                                    <td class="value">€ {iva:.2f}</td>
                                </tr>
                                <tr>
                                    <td class="label">Importo Pagato:</td>
                                    <td class="value" style="color: #16a34a;">€ {pagato:.2f}</td>
                                </tr>
                                <tr class="grand-total">
                                    <td class="label" style="color: #1d4ed8;">Totale a Pagare:</td>
                                    <td class="value">€ {debito:.2f}</td>
                                </tr>
                            </table>
                        </div>
                    </div>
                </body>
                </html>
                """
                
                # 5. Configurazione del documento e stampa pulita a pieno formato A4
                document = QTextDocument()
                document.setHtml(html_content)
                
                printer = QPrinter(QPrinter.PrinterMode.HighResolution)
                printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                printer.setOutputFileName(percorso)
                printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
                document.setPageSize(QSizeF(700, 1000))
                
                document.print(printer)
                
                QMessageBox.information(self, "PDF Esportato", f"La fattura con voci disaccorpate è stata generata correttamente in:\n{percorso}")
            except Exception as e:
                QMessageBox.critical(self, "Errore Esportazione", f"Impossibile generare il file PDF: {e}")
                                
    def applica_filtro_tabella(self, testo_ricerca, tabella):
        testo = testo_ricerca.lower().strip()

        for riga in range(tabella.rowCount()):
            riga_visibile = False
            for col in range(tabella.columnCount()):
                item = tabella.item(riga, col)
                if item and testo in item.text().lower():
                    riga_visibile = True
                    break

            tabella.setRowHidden(riga, not riga_visibile)

    def crea_tab_bilancio(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        titolo = QLabel("📊 Bilancio e Flussi di Cassa dell'Officina")
        titolo.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(titolo)

        form_layout = QFormLayout()

        self.lbl_entrate = QLabel("0.00 €")
        self.lbl_entrate.setStyleSheet("color: #27ae60; font-size: 18px; font-weight: bold;")

        self.lbl_uscite = QLabel("0.00 €")
        self.lbl_uscite.setStyleSheet("color: #c0392b; font-size: 18px; font-weight: bold;")

        self.lbl_utile = QLabel("0.00 €")

        form_layout.addRow("<b>Entrate Totali (Da Fatture Pagate):</b>", self.lbl_entrate)
        form_layout.addRow("<b>Uscite Totali (Acquisti Magazzino):</b>", self.lbl_uscite)

        linea = QFrame()
        linea.setFrameShape(QFrame.Shape.HLine)
        linea.setFrameShadow(QFrame.Shadow.Sunken)
        form_layout.addRow(linea)

        form_layout.addRow("<b>UTILE NETTO (Entrate - Uscite):</b>", self.lbl_utile)

        layout.addLayout(form_layout)
        layout.addStretch()

        self.tabs.addTab(tab, "📊 Bilancio")

    def calcola_bilancio(self):
        """Calcola l'utile netto incrociando incassi e spese di magazzino."""
        totale_entrate = 0.0
        for f in self.sistema.amministrazione._fatture.values():
            if str(getattr(f, 'stato', getattr(f, '_stato', ''))).strip() != "Annullato":
                totale_entrate += float(getattr(f, '_importo_pagato', 0.0))

        totale_uscite = 0.0
        spese = getattr(self.sistema.amministrazione, '_spese', [])
        for spesa in spese:
            totale_uscite += float(spesa.get('importo', 0.0))

        utile = totale_entrate - totale_uscite

        self.lbl_entrate.setText(f"+ {totale_entrate:.2f} €")
        self.lbl_uscite.setText(f"- {totale_uscite:.2f} €")

        colore_utile = "#27ae60" if utile >= 0 else "#c0392b"
        segno = "+" if utile >= 0 else ""
        self.lbl_utile.setText(f"{segno}{utile:.2f} €")
        self.lbl_utile.setStyleSheet(f"color: {colore_utile}; font-size: 24px; font-weight: bold;")

    def crea_tab_crediti(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        titolo = QLabel("👥 Crediti Pendenti Verso Clienti (Fatture da Incassare)")
        titolo.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(titolo)

        self.lbl_totale_crediti = QLabel("Totale da incassare: 0.00 €")
        self.lbl_totale_crediti.setStyleSheet("font-size: 16px; font-weight: bold; color: #c0392b; margin-bottom: 10px;")
        layout.addWidget(self.lbl_totale_crediti)

        self.tabella_crediti = QTableWidget(0, 4)
        self.tabella_crediti.setHorizontalHeaderLabels(["Cliente", "Telefono", "N. Fattura", "Importo Residuo (€)"])
        self.tabella_crediti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_crediti.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabella_crediti.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        # clic tasto destro per passare alla fattura e aprire l'incasso
        self.tabella_crediti.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabella_crediti.customContextMenuRequested.connect(self.apri_menu_crediti)

        layout.addWidget(self.tabella_crediti)

        layout_btn = QHBoxLayout()

        btn_incassa = QPushButton("💰 Registra Incasso")
        btn_incassa.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        btn_incassa.clicked.connect(self.azione_registra_pagamento_crediti)

        btn_aggiorna = QPushButton("🔄 Aggiorna Elenco Crediti")
        btn_aggiorna.clicked.connect(self.aggiorna_tabella_crediti)

        layout_btn.addWidget(btn_incassa)
        layout_btn.addWidget(btn_aggiorna)
        layout.addLayout(layout_btn)

        self.tabs.addTab(tab, "👥 Crediti Clienti")
        self.aggiorna_tabella_crediti()

    def apri_menu_crediti(self, pos):
        """Menu contestuale tasto destro nella tab Crediti Clienti."""
        riga = self.tabella_crediti.rowAt(pos.y())
        if riga < 0:
            return

        self.tabella_crediti.selectRow(riga)
        menu = QMenu(self)
        azione_incassa = menu.addAction("💰 Vai alla Fattura e Registra Incasso")

        if menu.exec(self.tabella_crediti.viewport().mapToGlobal(pos)) == azione_incassa:
            self.azione_registra_pagamento_crediti()

    def azione_registra_pagamento_crediti(self):
        """Passa alla tab Fatture, seleziona la fattura del credito scelto e apre il dialogo di incasso."""
        riga_cred = self.tabella_crediti.currentRow()
        if riga_cred < 0:
            QMessageBox.warning(self, "Attenzione", "Seleziona una posizione dalla tabella dei crediti.")
            return

        item_cliente = self.tabella_crediti.item(riga_cred, 0)
        id_doc = item_cliente.data(Qt.ItemDataRole.UserRole) if item_cliente else None
        if id_doc is None:
            QMessageBox.warning(self, "Errore", "Impossibile risalire all'ID della fattura selezionata.")
            return

        # 1. Sposta il focus sulla tab "Fatture" (indice 0)
        self.tabs.setCurrentIndex(0)

        # 2. Rimuove eventuali filtri di ricerca attivi per rendere visibile la riga
        if hasattr(self, "filtro_fatture") and self.filtro_fatture.text().strip():
            self.filtro_fatture.clear()

        # 3. Individua e seleziona la fattura nella tabella principale
        riga_trovata = -1
        for r in range(self.tabella_fat.rowCount()):
            item_id = self.tabella_fat.item(r, 0)
            if item_id and item_id.text().strip() == str(id_doc):
                riga_trovata = r
                break

        if riga_trovata < 0:
            QMessageBox.warning(self, "Attenzione", f"Fattura ID {id_doc} non trovata nell'elenco fatture.")
            return

        self.tabella_fat.selectRow(riga_trovata)
        self.tabella_fat.setCurrentCell(riga_trovata, 0)
        self.tabella_fat.scrollToItem(self.tabella_fat.item(riga_trovata, 0))

        # 4. Aggiorna il pannello laterale dei dettagli e apre subito Registra Incasso
        if hasattr(self, "mostra_dettagli_cliente"):
            self.mostra_dettagli_cliente(riga_trovata, 0)
        self.azione_registra_pagamento()

    def aggiorna_tabella_crediti(self):
        self.tabella_crediti.setRowCount(0)
        totale_crediti = 0.0

        clienti_map = {}
        for c in self.sistema.ottieni_lista_clienti():
            c_id = int(getattr(c, 'id', getattr(c, 'id_utente', -1)))
            clienti_map[c_id] = c

        for fattura in self.sistema.amministrazione._fatture.values():
            if str(getattr(fattura, 'stato', getattr(fattura, '_stato', ''))).strip() == "Annullato":
                continue

            tot_f = float(getattr(fattura, 'totale', getattr(fattura, '_totale', 0.0)))
            pag_f = float(getattr(fattura, '_importo_pagato', 0.0))
            residuo = round(tot_f - pag_f, 2)

            if residuo > 0.01:
                totale_crediti += residuo
                id_fat = int(getattr(fattura, 'id', getattr(fattura, '_id', 0)))
                id_cliente = int(getattr(fattura, '_id_cliente', 0))
                cliente = clienti_map.get(id_cliente)

                if cliente:
                    nome_completo = f"{getattr(cliente, 'nome', '')} {getattr(cliente, 'cognome', '')}".strip()
                    telefono = getattr(cliente, 'telefono', 'N/D')
                else:
                    nome_c = getattr(fattura, '_nome_cliente', '').strip()
                    cognome_c = getattr(fattura, '_cognome_cliente', '').strip()
                    nome_completo = f"{nome_c} {cognome_c}".strip() if (nome_c or cognome_c) else "Cliente Sconosciuto"
                    telefono = "Non in archivio"

                numero_fattura = str(getattr(fattura, '_numero', 'N/D'))

                riga = self.tabella_crediti.rowCount()
                self.tabella_crediti.insertRow(riga)

                item_cliente = QTableWidgetItem(nome_completo)
                item_cliente.setData(Qt.ItemDataRole.UserRole, id_fat)
                self.tabella_crediti.setItem(riga, 0, item_cliente)

                self.tabella_crediti.setItem(riga, 1, QTableWidgetItem(telefono))
                self.tabella_crediti.setItem(riga, 2, QTableWidgetItem(numero_fattura))

                item_residuo = QTableWidgetItem(f"{residuo:.2f} €")
                item_residuo.setForeground(QColor("#c0392b"))
                self.tabella_crediti.setItem(riga, 3, item_residuo)

        self.lbl_totale_crediti.setText(f"Totale da incassare: {totale_crediti:.2f} €")