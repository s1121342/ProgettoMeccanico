# src/boundary/finestra_principale.py
import os
import sys
import time
import re
from PyQt6.QtGui import QIcon, QColor, QPixmap
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QStackedWidget, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog,
    QGroupBox, QFormLayout, QMenu, QAbstractItemView
)
from PyQt6.QtCore import Qt, QTimer

from src.control.gestione_sistema import GestoreSistema
from src.boundary.dialog_completa_lavoro import DialogCompletaLavoro
from src.boundary.dialog_gestione_amministrativa import DialogGestioneAmministrativa
from src.boundary.dialog_gestione_appuntamento import DialogGestioneAppuntamento
from src.boundary.dialog_gestione_dipendenti import DialogGestioneDipendenti
from src.boundary.dialog_gestione_magazzino import DialogGestioneMagazzino
from src.boundary.dialog_gestione_scadenze import DialogGestioneScadenze
from src.boundary.dialog_aggiorna_stato_lavoro import DialogAggiornaStatoLavoro


def resource_path(relative_path):
    """Ottiene il percorso assoluto, compatibile con l'eseguibile di PyInstaller."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


class OfficinaApp(QMainWindow):
    def __init__(self):
        super().__init__()
        percorso_icona = resource_path("img/logo.ico")
        self.setWindowIcon(QIcon(percorso_icona))

        self.setWindowTitle("Sistema Gestionale Officina")
        self.resize(950, 600)
        self.setWindowState(Qt.WindowState.WindowMaximized)

        self.sistema = GestoreSistema()
        self._id_app_dettagli_aperto = None

        # 1. Impostazione della visualizzazione a "Pagine"
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # 2. Creazione delle schermate
        self.schermata_login = self.crea_schermata_login()
        self.schermata_dashboard = self.crea_schermata_dashboard()

        self.stack.addWidget(self.schermata_login)
        self.stack.addWidget(self.schermata_dashboard)
        self.stack.setCurrentIndex(0)

        self.timer_automazioni = QTimer(self)
        self.timer_automazioni.timeout.connect(self.esegui_controlli_periodici)
        self.timer_automazioni.start(3600000)

        # 🎨 APPLICAZIONE STILE GLOBALE (Palette dai Mockup)
        self.setStyleSheet("""
            QMainWindow, QDialog {
                background-color: #F4F6F9;
            }
            QWidget {
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 13px;
                color: #2C3E50;
                background-color: #F4F6F9;
            }
            /* Ripristina lo sfondo bianco specifico per i widget interattivi */
            QPushButton, QLineEdit, QComboBox, QDateTimeEdit, QSpinBox, QTextEdit, QTableWidget {
                background-color: #FFFFFF;
            }
            /* Group Boxes */
            QGroupBox {
                font-weight: bold;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                margin-top: 12px;
                background-color: #FFFFFF;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 6px;
                color: #1D4ED8;
                font-size: 13px;
            }
            /* Input, Tendine e Spinner */
            QLineEdit, QComboBox, QDateTimeEdit, QSpinBox, QTextEdit {
                border: 1px solid #CBD5E1;
                border-radius: 4px;
                padding: 6px;
                selection-background-color: #1D4ED8;
                color: #2C3E50;
            }
            QLineEdit:focus, QComboBox:focus, QDateTimeEdit:focus, QSpinBox:focus {
                border: 1px solid #1D4ED8;
            }
            /* Pulsanti Standard */
            QPushButton {
                background-color: #E2E8F0;
                border: 1px solid #CBD5E1;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: 600;
                color: #1E293B;
            }
            QPushButton:hover {
                background-color: #CBD5E1;
            }
            QPushButton:pressed {
                background-color: #94A3B8;
            }
            
            /* --- TABELLE E VIEWPORT --- */
            QTableWidget {
                background-color: #FFFFFF;
                alternate-background-color: #F8FAFC;
                gridline-color: #E2E8F0;
                border: 1px solid #CBD5E1;
                border-radius: 4px;
                selection-background-color: #DBEAFE;
                selection-color: #1E293B;
            }
            QTableWidget::viewport {
                background-color: #FFFFFF;
            }
            /* Intestazione Orizzontale */
            QHeaderView::section {
                background-color: #E2E8F0;
                color: #1E293B;
                padding: 7px;
                border: none;
                border-bottom: 2px solid #CBD5E1;
                border-right: 1px solid #CBD5E1;
                font-weight: bold;
            }
            /* Intestazione Verticale */
            QHeaderView[orientation="vertical"] {
                background-color: #F8FAFC;
                border: none;
                border-right: 1px solid #CBD5E1;
            }
            QTableWidget QTableCornerButton::section {
                background-color: #E2E8F0;
                border: none;
                border-bottom: 2px solid #CBD5E1;
                border-right: 1px solid #CBD5E1;
            }

            /* --- TAB WIDGET E SCHEDE (Elimina il fondo nero attorno alle tab) --- */
            QTabWidget {
                background-color: #F4F6F9;
            }
            QTabWidget::pane {
                border: 1px solid #CBD5E1;
                background: #FFFFFF;
                border-radius: 4px;
            }
            QTabBar {
                background-color: #F4F6F9;
            }
            QTabBar::tab {
                background: #E2E8F0;
                color: #475569;
                padding: 8px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
                font-weight: 500;
            }
            QTabBar::tab:selected {
                background: #1D4ED8;
                color: #FFFFFF;
                font-weight: bold;
            }
        """)

    def crea_schermata_login(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # --- LOGO OFFICINA ---
        lbl_logo = QLabel()
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_logo.setStyleSheet("margin-bottom: 10px;")

        percorso_logo = resource_path("img/logo.ico")
        pixmap = QIcon(percorso_logo).pixmap(120, 120)
        if not pixmap.isNull():
            lbl_logo.setPixmap(pixmap)
            layout.addWidget(lbl_logo)

        titolo = QLabel("Accesso Gestionale")
        titolo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titolo.setStyleSheet("font-size: 26px; font-weight: bold; margin-bottom: 20px;")

        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText("Email (es. enrico@officina.it)")
        self.input_email.setText("admin@officina.it")
        self.input_email.setFixedWidth(300)

        self.input_password = QLineEdit()
        self.input_password.setPlaceholderText("Password")
        self.input_password.setText("admin123")
        self.input_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_password.setFixedWidth(300)
        self.input_password.returnPressed.connect(self.azione_login)

        btn_login = QPushButton("Accedi al Sistema")
        btn_login.setFixedWidth(300)
        btn_login.setStyleSheet("padding: 8px; font-weight: bold;")
        btn_login.clicked.connect(self.azione_login)

        layout.addWidget(titolo)
        layout.addWidget(self.input_email)
        layout.addWidget(self.input_password)
        layout.addWidget(btn_login)

        widget.setLayout(layout)
        return widget

    def crea_schermata_dashboard(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout()

        header_layout = QHBoxLayout()
        self.label_benvenuto = QLabel("Dashboard Appuntamenti")
        self.label_benvenuto.setStyleSheet("font-size: 20px; font-weight: bold;")

        self.btn_logout = QPushButton("🚪 Logout")
        self.btn_logout.setStyleSheet("background-color: #c0392b; color: white; font-weight: bold; padding: 5px;")
        self.btn_logout.setFixedWidth(100)
        self.btn_logout.clicked.connect(self.azione_logout)

        header_layout.addWidget(self.label_benvenuto)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_logout)

        # --- LAYOUT CENTRALE ORIZZONTALE (Tabella a SX, Dettagli a DX) ---
        layout_centrale = QHBoxLayout()

        self.tabella_appuntamenti = QTableWidget(0, 4)
        self.tabella_appuntamenti.setHorizontalHeaderLabels(["ID", "Data/Ora", "Cliente/Veicolo - Intervento", "Stato"])
        self.tabella_appuntamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_appuntamenti.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabella_appuntamenti.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        # Doppio clic per dettagli
        self.tabella_appuntamenti.cellDoubleClicked.connect(self.mostra_dettagli_appuntamento)

        # Menu contestuale della tabella
        self.tabella_appuntamenti.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabella_appuntamenti.customContextMenuRequested.connect(self.apri_menu_tasto_destro_app)

        layout_centrale.addWidget(self.tabella_appuntamenti, stretch=7)

        # ---------------------------------------------------------
        # PANNELLO LATERALE A SCOMPARSA
        # ---------------------------------------------------------
        self.pannello_dettagli_app = QGroupBox("🔍 Dettagli Intervento")
        self.pannello_dettagli_app.setVisible(False)
        self.pannello_dettagli_app.setStyleSheet("QGroupBox { font-weight: bold; border: 1px solid #bdc3c7; margin-top: 10px; }")

        self.layout_destro_app = QFormLayout(self.pannello_dettagli_app)

        self.lbl_app_cliente = QLabel("-")
        self.lbl_app_targa = QLabel("-")
        self.lbl_app_data = QLabel("-")
        self.lbl_app_durata = QLabel("-")
        self.lbl_app_macro = QLabel("-")
        self.lbl_app_note = QLabel("-")
        self.lbl_app_note.setWordWrap(True)
        self.lbl_app_stato = QLabel("-")

        self.lbl_app_meccanico_titolo = QLabel("<b>👷 Meccanico:</b>")
        self.lbl_app_meccanico = QLabel("-")
        self.lbl_app_meccanico.setWordWrap(True)
        self.lbl_app_meccanico_titolo.setVisible(False)
        self.lbl_app_meccanico.setVisible(False)

        self.lbl_app_ore_titolo = QLabel("<b>⏱️ Ore Lavorate:</b>")
        self.lbl_app_ore = QLabel("0.00 ore")
        self.lbl_app_ore_titolo.setVisible(False)
        self.lbl_app_ore.setVisible(False)

        self.lbl_app_note_tecniche_titolo = QLabel("<b>🛠️ Note Tecniche:</b>")
        self.lbl_app_note_tecniche = QLabel("-")
        self.lbl_app_note_tecniche.setWordWrap(True)
        self.lbl_app_note_tecniche_titolo.setVisible(False)
        self.lbl_app_note_tecniche.setVisible(False)

        self.layout_destro_app.addRow("<b>👤 Cliente:</b>", self.lbl_app_cliente)
        self.layout_destro_app.addRow("<b>🚗 Targa:</b>", self.lbl_app_targa)
        self.layout_destro_app.addRow("<b>📅 Fissato il:</b>", self.lbl_app_data)
        self.layout_destro_app.addRow("<b>⏱️ Durata:</b>", self.lbl_app_durata)
        self.layout_destro_app.addRow("<b>🔧 Macro Area:</b>", self.lbl_app_macro)
        self.layout_destro_app.addRow("<b>📝 Note:</b>", self.lbl_app_note)
        self.layout_destro_app.addRow("<b>📌 Stato:</b>", self.lbl_app_stato)
        self.layout_destro_app.addRow(self.lbl_app_meccanico_titolo, self.lbl_app_meccanico)
        self.layout_destro_app.addRow(self.lbl_app_ore_titolo, self.lbl_app_ore)
        self.layout_destro_app.addRow(self.lbl_app_note_tecniche_titolo, self.lbl_app_note_tecniche)

        btn_chiudi_app = QPushButton("❌ Chiudi Dettagli")
        btn_chiudi_app.clicked.connect(self.chiudi_pannello_dettagli)
        self.layout_destro_app.addWidget(btn_chiudi_app)

        layout_centrale.addWidget(self.pannello_dettagli_app, stretch=3)

        # --- BOTTONI INFERIORI ---
        layout_bottoni = QHBoxLayout()

        self.btn_nuovo = QPushButton("Nuovo Appuntamento")
        self.btn_nuovo.clicked.connect(self.azione_nuovo_appuntamento)

        self.btn_modifica = QPushButton("Modifica Selezionato")
        self.btn_modifica.clicked.connect(self.azione_modifica_appuntamento)

        self.btn_avvia = QPushButton("🔧 Avvia Lavorazione")
        self.btn_avvia.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold;")
        self.btn_avvia.clicked.connect(self.azione_avvia_lavorazione)

        self.btn_cambia_stato = QPushButton("🔄 Cambia Stato / Pausa")
        self.btn_cambia_stato.setStyleSheet("background-color: #e67e22; color: white; font-weight: bold;")
        self.btn_cambia_stato.clicked.connect(self.azione_cambia_stato_lavorazione)

        self.btn_completa = QPushButton("✅ Completa Lavoro")
        self.btn_completa.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        self.btn_completa.clicked.connect(self.azione_completa_lavoro)

        self.btn_annulla = QPushButton("Annulla Selezionato")
        self.btn_annulla.clicked.connect(self.azione_annulla_appuntamento)

        # --- BOTTONE DIPENDENTI ---
        self.btn_dipendenti = QPushButton("👥 Gestione Dipendenti")
        self.btn_dipendenti.setStyleSheet("background-color: #2c3e50; color: white; font-weight: bold;")
        self.btn_dipendenti.clicked.connect(self.apri_gestione_dipendenti)
        self.btn_dipendenti.setVisible(False)
        self.btn_dipendenti.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.btn_dipendenti.customContextMenuRequested.connect(
            lambda pos: self.apri_menu_tasto_destro_bottone(pos, self.btn_dipendenti, "dipendenti")
        )

        # --- BOTTONE MAGAZZINO ---
        self.btn_magazzino = QPushButton("📦 Magazzino e Fornitori")
        self.btn_magazzino.setStyleSheet("background-color: #f39c12; color: white; font-weight: bold;")
        self.btn_magazzino.clicked.connect(self.apri_gestione_magazzino)
        self.btn_magazzino.setVisible(False)
        self.btn_magazzino.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.btn_magazzino.customContextMenuRequested.connect(
            lambda pos: self.apri_menu_tasto_destro_bottone(pos, self.btn_magazzino, "magazzino")
        )

        # --- BOTTONE AMMINISTRAZIONE ---
        self.btn_amministrazione = QPushButton("💼 Amministrazione")
        self.btn_amministrazione.setStyleSheet("background-color: #8e44ad; color: white; font-weight: bold;")
        self.btn_amministrazione.clicked.connect(self.apri_gestione_amministrativa)
        self.btn_amministrazione.setVisible(False)
        self.btn_amministrazione.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.btn_amministrazione.customContextMenuRequested.connect(
            lambda pos: self.apri_menu_tasto_destro_bottone(pos, self.btn_amministrazione, "amministrazione")
        )

        # --- BOTTONE SCADENZE ---
        self.btn_scadenze = QPushButton("⏳ Scadenze Auto")
        self.btn_scadenze.setStyleSheet("background-color: #d35400; color: white; font-weight: bold;")
        self.btn_scadenze.clicked.connect(self.apri_gestione_scadenze)
        self.btn_scadenze.setVisible(False)

        # --- RIGA 1: OPERATIVITÀ APPUNTAMENTI ---
        layout_bottoni_app = QHBoxLayout()
        layout_bottoni_app.addWidget(self.btn_nuovo)
        layout_bottoni_app.addWidget(self.btn_modifica)
        layout_bottoni_app.addWidget(self.btn_annulla)
        layout_bottoni_app.addWidget(self.btn_avvia)
        layout_bottoni_app.addWidget(self.btn_cambia_stato)
        layout_bottoni_app.addWidget(self.btn_completa)

        # --- RIGA 2: MODULI GESTIONALI (SOLO TITOLARE) ---
        layout_bottoni_moduli = QHBoxLayout()
        layout_bottoni_moduli.addWidget(self.btn_scadenze)
        layout_bottoni_moduli.addWidget(self.btn_dipendenti)
        layout_bottoni_moduli.addWidget(self.btn_magazzino)
        layout_bottoni_moduli.addWidget(self.btn_amministrazione)

        layout.addLayout(header_layout)
        layout.addLayout(layout_centrale)
        layout.addLayout(layout_bottoni_app)
        layout.addLayout(layout_bottoni_moduli)

        widget.setLayout(layout)
        return widget

    def _is_titolare_loggato(self) -> bool:
        utente = self.sistema.get_utente_corrente()
        if not utente:
            return False
        ruolo = str(getattr(utente, 'ruolo', getattr(utente, '_ruolo', utente.__class__.__name__))).lower()
        return 'titolare' in ruolo or 'admin' in ruolo

    def _get_id_meccanico_corrente(self):
        utente = self.sistema.get_utente_corrente()
        if utente and not self._is_titolare_loggato():
            return getattr(utente, 'id', getattr(utente, 'id_utente', None))
        return None

    def azione_login(self):
        email, password = self.input_email.text(), self.input_password.text()
        successo, messaggio = self.sistema.esegui_login(email, password)

        if successo:
            self.stack.setCurrentIndex(1)

            ruolo = getattr(self.sistema.get_utente_corrente(), 'ruolo', 'Meccanico')
            self.label_benvenuto.setText(f"Dashboard Appuntamenti - Connesso come: {ruolo}")

            is_titolare = self._is_titolare_loggato()
            self.btn_nuovo.setEnabled(is_titolare)
            self.btn_nuovo.setVisible(is_titolare)
            self.btn_modifica.setEnabled(is_titolare)
            self.btn_modifica.setVisible(is_titolare)
            self.btn_annulla.setEnabled(is_titolare)
            self.btn_annulla.setVisible(is_titolare)

            self.btn_dipendenti.setVisible(is_titolare)
            self.btn_magazzino.setVisible(is_titolare)
            self.btn_amministrazione.setVisible(is_titolare)
            self.btn_scadenze.setVisible(is_titolare)

            self.popola_tabella_appuntamenti()
            QTimer.singleShot(300, self.mostra_notifiche_automazioni)
        else:
            QMessageBox.critical(self, "Accesso Negato", messaggio)

    def azione_logout(self):
        for attr in ("finestra_admin", "finestra_magazzino", "finestra_dipendenti"):
            finestra = getattr(self, attr, None)
            if finestra is not None:
                finestra.close()

        self.chiudi_pannello_dettagli()
        self.tabella_appuntamenti.setRowCount(0)
        self.sistema.esegui_logout()
        self.input_password.clear()
        self.stack.setCurrentIndex(0)

    def apri_gestione_dipendenti(self):
        DialogGestioneDipendenti(sistema=self.sistema, parent=self).exec()

    def apri_gestione_magazzino(self):
        DialogGestioneMagazzino(sistema=self.sistema, parent=self).exec()

    def apri_gestione_scadenze(self):
        DialogGestioneScadenze(sistema=self.sistema, parent=self).exec()

    def popola_tabella_appuntamenti(self):
        id_selezionato_prima = None
        riga_corrente = self.tabella_appuntamenti.currentRow()
        if riga_corrente >= 0 and self.tabella_appuntamenti.item(riga_corrente, 0):
            try:
                id_selezionato_prima = int(self.tabella_appuntamenti.item(riga_corrente, 0).text())
            except ValueError:
                id_selezionato_prima = None

        lista_oggetti = sorted(self.sistema.appuntamenti.visualizza_calendario(), key=lambda x: x.data_ora)
        self.tabella_appuntamenti.setRowCount(0)

        for riga, app in enumerate(lista_oggetti):
            self.tabella_appuntamenti.insertRow(riga)
            self.tabella_appuntamenti.setItem(riga, 0, QTableWidgetItem(str(app.id)))
            self.tabella_appuntamenti.setItem(riga, 1, QTableWidgetItem(app.data_ora.strftime("%d/%m/%Y %H:%M")))
            self.tabella_appuntamenti.setItem(riga, 2, QTableWidgetItem(app.descrizione))

            stato_app = str(getattr(app, 'stato', getattr(app, '_stato', '')))
            item_stato = QTableWidgetItem(stato_app)
            if stato_app == "Completato":
                item_stato.setForeground(Qt.GlobalColor.darkGreen)
            elif stato_app == "In lavorazione":
                item_stato.setForeground(QColor("#2980b9"))
            elif stato_app == "In pausa":
                item_stato.setForeground(QColor("#e67e22"))
            elif stato_app == "Annullato":
                item_stato.setForeground(Qt.GlobalColor.red)
            self.tabella_appuntamenti.setItem(riga, 3, item_stato)

            if id_selezionato_prima is not None and int(app.id) == id_selezionato_prima:
                self.tabella_appuntamenti.selectRow(riga)

        if self.pannello_dettagli_app.isVisible() and self._id_app_dettagli_aperto is not None:
            self.aggiorna_pannello_dettagli(self._id_app_dettagli_aperto)

    def chiudi_pannello_dettagli(self):
        self._id_app_dettagli_aperto = None
        self.pannello_dettagli_app.setVisible(False)

    def _ottieni_nome_meccanico_appuntamento(self, app) -> str:
        """Recupera nome e cognome del meccanico assegnato all'appuntamento o all'ordine collegato."""
        id_mec = getattr(app, 'id_meccanico', None)
        ordine = None

        if hasattr(self.sistema, 'operativa') and hasattr(self.sistema.operativa, 'trova_ordine_per_appuntamento'):
            ordine = self.sistema.operativa.trova_ordine_per_appuntamento(app.id)
            if not id_mec and ordine:
                id_mec = getattr(ordine, '_id_meccanico_rif', getattr(ordine, 'id_meccanico', None))

        if ordine and getattr(ordine, 'meccanico', None):
            mec_obj = ordine.meccanico
            nome = getattr(mec_obj, 'nome', '').strip()
            cognome = getattr(mec_obj, 'cognome', '').strip()
            if nome or cognome:
                return f"{nome} {cognome}".strip()

        if id_mec is not None and str(id_mec).strip() != "":
            try:
                id_mec_int = int(id_mec)
                for u in self.sistema.ottieni_lista_dipendenti():
                    id_u = int(getattr(u, 'id', getattr(u, 'id_utente', -1)))
                    if id_u == id_mec_int:
                        nome = getattr(u, 'nome', '').strip()
                        cognome = getattr(u, 'cognome', '').strip()
                        spec = getattr(u, 'specializzazione', getattr(u, '_specializzazione', '')).strip()
                        nominativo = f"{nome} {cognome}".strip()
                        return f"{nominativo} ({spec})" if spec else nominativo
            except (TypeError, ValueError):
                pass

        return ""

    def mostra_dettagli_appuntamento(self, row, col):
        """Apre il pannello laterale per l'appuntamento selezionato."""
        try:
            id_app = int(self.tabella_appuntamenti.item(row, 0).text())
        except (ValueError, AttributeError):
            return

        self._id_app_dettagli_aperto = id_app
        self.aggiorna_pannello_dettagli(id_app)

    def aggiorna_pannello_dettagli(self, id_app: int):
        """Popola o aggiorna in tempo reale i campi del pannello laterale."""
        app = next((a for a in self.sistema.appuntamenti._appuntamenti_db if int(a.id) == int(id_app)), None)
        if not app:
            self.chiudi_pannello_dettagli()
            return

        data_formattata = app.data_ora.strftime('%d/%m/%Y alle %H:%M') if hasattr(app, 'data_ora') else "N/D"
        durata = getattr(app, 'durata', 60)
        macro_area = getattr(app, 'macro_area', 'Riparazione/Manutenzione')
        descrizione = getattr(app, 'descrizione', 'N/D')
        stato = str(getattr(app, 'stato', getattr(app, '_stato', 'N/D'))).strip()

        cliente = "N/D"
        targa = "N/D"
        note_lavoro = descrizione

        match = re.match(r"^\[(.*?)\] \[(.*?)\] - (.*)$", descrizione)
        if match:
            cliente = match.group(1).strip()
            targa = match.group(2).strip().upper()
            note_lavoro = match.group(3).strip()

        colore_stato = "#333333"
        if stato == "Completato":
            colore_stato = "#27ae60"
        elif stato == "In lavorazione":
            colore_stato = "#2980b9"
        elif stato == "In pausa":
            colore_stato = "#e67e22"
        elif stato == "Annullato":
            colore_stato = "#c0392b"

        self.lbl_app_cliente.setText(cliente)
        self.lbl_app_targa.setText(targa)
        self.lbl_app_data.setText(data_formattata)
        self.lbl_app_durata.setText(f"{durata} minuti")
        self.lbl_app_macro.setText(macro_area)
        self.lbl_app_note.setText(note_lavoro)

        self.lbl_app_stato.setText(stato)
        self.lbl_app_stato.setStyleSheet(f"font-weight: bold; color: {colore_stato}; font-size: 14px;")

        nome_meccanico = self._ottieni_nome_meccanico_appuntamento(app)
        if stato in ("In lavorazione", "In pausa"):
            self.lbl_app_meccanico_titolo.setText("<b>👷 Assegnato a:</b>")
            self.lbl_app_meccanico.setText(nome_meccanico or "In fase di assegnazione")
            self.lbl_app_meccanico.setStyleSheet(f"font-weight: bold; color: {colore_stato};")
            self.lbl_app_meccanico_titolo.setVisible(True)
            self.lbl_app_meccanico.setVisible(True)
        elif stato == "Completato" and nome_meccanico:
            self.lbl_app_meccanico_titolo.setText("<b>👷 Eseguito da:</b>")
            self.lbl_app_meccanico.setText(nome_meccanico)
            self.lbl_app_meccanico.setStyleSheet("color: #27ae60; font-weight: bold;")
            self.lbl_app_meccanico_titolo.setVisible(True)
            self.lbl_app_meccanico.setVisible(True)
        else:
            self.lbl_app_meccanico_titolo.setVisible(False)
            self.lbl_app_meccanico.setVisible(False)

        ordine = None
        if hasattr(self.sistema, 'operativa') and hasattr(self.sistema.operativa, 'trova_ordine_per_appuntamento'):
            ordine = self.sistema.operativa.trova_ordine_per_appuntamento(app.id)

        if ordine is not None:
            ore_registrate = float(getattr(ordine, 'tempo_impiegato', 0.0) or 0.0)
            self.lbl_app_ore.setText(f"{ore_registrate:.2f} ore")
            self.lbl_app_ore.setStyleSheet("font-weight: bold; color: #1E293B;")
            self.lbl_app_ore_titolo.setVisible(True)
            self.lbl_app_ore.setVisible(True)

            note_grezze = getattr(ordine, 'note_lavoro', '')
            if isinstance(note_grezze, list):
                testo_note = "\n".join(str(n).strip() for n in note_grezze if str(n).strip())
            else:
                testo_note = str(note_grezze or "").strip()

            if testo_note:
                self.lbl_app_note_tecniche.setText(testo_note)
                self.lbl_app_note_tecniche.setStyleSheet("color: #1E293B;")
            else:
                self.lbl_app_note_tecniche.setText("Nessuna nota tecnica registrata")
                self.lbl_app_note_tecniche.setStyleSheet("color: #64748B; font-style: italic;")

            self.lbl_app_note_tecniche_titolo.setVisible(True)
            self.lbl_app_note_tecniche.setVisible(True)
        else:
            self.lbl_app_ore_titolo.setVisible(False)
            self.lbl_app_ore.setVisible(False)
            self.lbl_app_note_tecniche_titolo.setVisible(False)
            self.lbl_app_note_tecniche.setVisible(False)

        self.pannello_dettagli_app.setVisible(True)

    def get_id_selezionato(self):
        riga = self.tabella_appuntamenti.currentRow()
        if riga < 0:
            QMessageBox.warning(self, "Attenzione", "Seleziona prima un appuntamento.")
            return None
        return int(self.tabella_appuntamenti.item(riga, 0).text())

    def _get_stato_riga_selezionata(self) -> str:
        riga = self.tabella_appuntamenti.currentRow()
        if riga < 0:
            return ""
        item_stato = self.tabella_appuntamenti.item(riga, 3)
        return item_stato.text().strip().lower() if item_stato else ""

    def azione_avvia_lavorazione(self):
        id_app = self.get_id_selezionato()
        if not id_app:
            return

        stato = self._get_stato_riga_selezionata()
        if stato == "completato":
            return QMessageBox.information(self, "Info", "Questo lavoro risulta già completato.")
        if stato == "annullato":
            return QMessageBox.warning(self, "Azione Negata", "Impossibile avviare un appuntamento annullato.")
        if stato == "in lavorazione":
            return QMessageBox.information(self, "Info", "La lavorazione per questo appuntamento è già avviata.")
        if stato == "in pausa":
            succ, msg = self.sistema.aggiorna_stato_lavorazione_appuntamento(id_app, "In lavorazione")
            if succ:
                self.popola_tabella_appuntamenti()
                QMessageBox.information(self, "▶️ Lavorazione Ripresa", msg)
            else:
                QMessageBox.warning(self, "Errore Ripresa", msg)
            return

        id_mec = self._get_id_meccanico_corrente()
        succ, msg = self.sistema.avvia_lavorazione_appuntamento(id_app, id_meccanico=id_mec)
        if succ:
            self.popola_tabella_appuntamenti()
            QMessageBox.information(self, "🔧 Lavorazione Avviata", msg)
        else:
            QMessageBox.warning(self, "Errore Avvio Lavorazione", msg)

    def azione_cambia_stato_lavorazione(self):
        id_app = self.get_id_selezionato()
        if not id_app:
            return

        stato = self._get_stato_riga_selezionata()
        if stato in ("completato", "annullato"):
            return QMessageBox.warning(
                self, "Azione Negata", f"Impossibile cambiare stato a un appuntamento '{stato}'."
            )

        app = next((a for a in self.sistema.appuntamenti._appuntamenti_db if int(a.id) == int(id_app)), None)
        ordine = self.sistema.operativa.trova_ordine_per_appuntamento(id_app)
        if not ordine:
            return QMessageBox.information(
                self, "Lavorazione non avviata",
                "Avvia prima la lavorazione ('🔧 Avvia Lavorazione') per poterla mettere in pausa o aggiornare."
            )

        info_ordine = {
            "id_app": id_app,
            "id_ordine": ordine.id,
            "cliente_veicolo": getattr(app, "descrizione", "N/D") if app else "N/D",
            "meccanico": self._ottieni_nome_meccanico_appuntamento(app) or "N/D",
            "stato_attuale": str(getattr(ordine, "stato", "In lavorazione")),
            "tempo_attuale": float(getattr(ordine, "tempo_impiegato", 0.0)),
        }

        dialog = DialogAggiornaStatoLavoro(info_ordine, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            nuovo_stato, ore_aggiuntive, note = dialog.get_dati()
            succ, msg = self.sistema.aggiorna_stato_lavorazione_appuntamento(
                id_app, nuovo_stato, ore_aggiuntive, note
            )
            if succ:
                self.popola_tabella_appuntamenti()
                QMessageBox.information(self, "🔄 Stato Aggiornato", msg)
            else:
                QMessageBox.warning(self, "Errore Aggiornamento Stato", msg)

    def azione_completa_lavoro(self):
        id_app = self.get_id_selezionato()
        if not id_app:
            return

        stato = self._get_stato_riga_selezionata()
        if stato == "completato":
            return QMessageBox.information(self, "Già Fatto", "Questo appuntamento risulta già completato con successo.")
        if stato == "annullato":
            return QMessageBox.warning(self, "Azione Negata", "Impossibile completare un appuntamento annullato.")

        riga = self.tabella_appuntamenti.currentRow()
        descrizione_cliente = self.tabella_appuntamenti.item(riga, 2).text()

        dialog = DialogCompletaLavoro(self.sistema, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            tempo_impiegato, ricambi_usati = dialog.get_dati()
            id_mec = self._get_id_meccanico_corrente()

            successo, msg = self.sistema.completa_prenotazione_con_dettagli(
                id_app, tempo_impiegato, ricambi_usati, id_meccanico=id_mec
            )

            if successo:
                self.popola_tabella_appuntamenti()
                QMessageBox.information(
                    self, "✅ Rapporto e Fattura Inviati", msg
                )

                app = next((a for a in self.sistema.appuntamenti._appuntamenti_db if a.id == id_app), None)
                tipo_lavoro = getattr(app, 'macro_area', 'Riparazione/Manutenzione') if app else 'Riparazione/Manutenzione'
                targa = ""
                match = re.match(r"^\[.*?\] \[(.*?)\]", descrizione_cliente)
                if match:
                    targa = match.group(1).strip().upper()

                if tipo_lavoro in ["Tagliando", "Revisione", "Cambio Pneumatici"] and targa:
                    QMessageBox.information(
                        self, "Registrazione Scadenza Necessaria",
                        f"Essendo un lavoro di tipo '{tipo_lavoro}', è necessario aggiornare lo scadenziario.\n\n"
                        f"Verrà ora aperto il pannello: ricordati di salvare la scadenza per la targa {targa}!"
                    )
                    finestra_scadenze = DialogGestioneScadenze(self.sistema, self)
                    finestra_scadenze.input_targa.setCurrentText(targa)
                    finestra_scadenze.input_tipo.setCurrentText(tipo_lavoro)
                    finestra_scadenze.exec()
            else:
                QMessageBox.warning(self, "Errore", msg)

    def azione_nuovo_appuntamento(self):
        if not self._is_titolare_loggato():
            return QMessageBox.warning(self, "Permesso Negato", "Solo il Titolare può inserire nuovi appuntamenti.")

        dialog = DialogGestioneAppuntamento(lista_clienti=self.sistema.ottieni_lista_clienti(), parent=self)
        dialog.bottoni.accepted.disconnect()

        def tenta_salvataggio():
            dati = dialog.get_dati()
            if not dati["nome_cliente"] or not dati["cognome_cliente"] or not dati["targa"]:
                return QMessageBox.warning(dialog, "Errore", "Nome, Cognome e Targa sono obbligatori.")

            succ, msg = self.sistema.registra_prenotazione_completa(
                int(time.time()), dati["data_ora"], dati["descrizione"], dati["durata"],
                dati["nome_cliente"], dati["cognome_cliente"], dati["telefono"],
                dati["targa"], dati["marca"], dati["modello"],
                dati.get("macro_area", "Riparazione/Manutenzione"),
                dati.get("anno_immatricolazione", 2020),
                dati.get("chilometraggio", 0),
                dati.get("note_veicolo", ""),
                dati.get("codice_fiscale", "")
            )
            if succ:
                self.popola_tabella_appuntamenti()
                QMessageBox.information(self, "✅ Appuntamento Creato", msg)
                dialog.accept()
            else:
                QMessageBox.warning(dialog, "Impossibile Creare Appuntamento", msg)

        dialog.bottoni.accepted.connect(tenta_salvataggio)
        dialog.exec()

    def azione_modifica_appuntamento(self):
        if not self._is_titolare_loggato():
            return QMessageBox.warning(self, "Permesso Negato", "Solo il Titolare può modificare gli appuntamenti.")

        id_app = self.get_id_selezionato()
        if not id_app:
            return

        stato = self._get_stato_riga_selezionata()
        if stato == "completato":
            return QMessageBox.warning(self, "Azione Negata", "Questo lavoro è già stato completato, non può essere modificato.")
        if stato == "annullato":
            return QMessageBox.warning(self, "Azione Negata", "Questo appuntamento è stato annullato, non può essere modificato.")

        appuntamento_reale = next((a for a in self.sistema.appuntamenti.visualizza_calendario() if a.id == id_app), None)
        if not appuntamento_reale:
            return

        nome, cognome, targa, desc_pura = "", "", "", appuntamento_reale.descrizione
        match_nuovo = re.match(r"^\[(.*?) (.*?)\] \[(.*?)\] - (.*)$", appuntamento_reale.descrizione)
        if match_nuovo:
            nome, cognome, targa, desc_pura = match_nuovo.groups()

        lista_clienti = self.sistema.ottieni_lista_clienti()
        veicolo_db = self.sistema._veicoli.get(targa.upper()) if targa else None
        telefono = next(
            (getattr(c, 'telefono', '') for c in lista_clienti
             if getattr(c, 'nome', '').lower() == nome.lower() and getattr(c, 'cognome', '').lower() == cognome.lower()),
            ""
        )

        dati_esistenti = {
            "nome": nome, "cognome": cognome, "telefono": telefono, "targa": targa,
            "marca": getattr(veicolo_db, 'marca', ''), "modello": getattr(veicolo_db, 'modello', ''),
            "anno_immatricolazione": int(getattr(veicolo_db, 'anno_immatricolazione', 2020)),
            "chilometraggio": int(getattr(veicolo_db, 'chilometraggio', 0)),
            "note_veicolo": getattr(veicolo_db, 'note', ''),
            "macro_area": getattr(appuntamento_reale, 'macro_area', 'Riparazione/Manutenzione'),
            "data_ora": appuntamento_reale.data_ora, "descrizione": desc_pura,
            "durata": getattr(appuntamento_reale, 'durata', 60)
        }

        dialog = DialogGestioneAppuntamento(lista_clienti=lista_clienti, dati_esistenti=dati_esistenti, parent=self)
        dialog.bottoni.accepted.disconnect()

        def tenta_salvataggio():
            dati = dialog.get_dati()
            succ, msg = self.sistema.modifica_prenotazione_completa(
                id_app, dati["data_ora"], dati["descrizione"], dati["durata"],
                dati["nome_cliente"], dati["cognome_cliente"], dati["telefono"],
                dati["targa"], dati["marca"], dati["modello"],
                dati.get("anno_immatricolazione", 2020),
                dati.get("chilometraggio", 0),
                dati.get("note_veicolo", ""),
                dati.get("codice_fiscale", "")
            )
            if succ:
                appuntamento_reale.macro_area = dati.get("macro_area", "Riparazione/Manutenzione")
                self.sistema.salva_appuntamenti_su_disco()
                self.popola_tabella_appuntamenti()
                QMessageBox.information(self, "✅ Appuntamento Modificato", msg)
                dialog.accept()
            else:
                QMessageBox.warning(dialog, "Errore Modifica", msg)

        dialog.bottoni.accepted.connect(tenta_salvataggio)
        dialog.exec()

    def azione_annulla_appuntamento(self):
        if not self._is_titolare_loggato():
            return QMessageBox.warning(self, "Permesso Negato", "Solo il Titolare può annullare gli appuntamenti.")

        id_app = self.get_id_selezionato()
        if not id_app:
            return

        stato = self._get_stato_riga_selezionata()
        if stato == "completato":
            return QMessageBox.warning(self, "Azione Negata", "Impossibile annullare un appuntamento già completato e registrato.")
        if stato == "annullato":
            return QMessageBox.information(self, "Info", "Questo appuntamento risulta già annullato.")

        if QMessageBox.question(
            self, "Conferma Annullamento", "Vuoi annullare questo appuntamento?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ) == QMessageBox.StandardButton.Yes:
            successo, msg = self.sistema.annulla_prenotazione(id_app)
            if successo:
                self.popola_tabella_appuntamenti()
                QMessageBox.information(self, "❌ Appuntamento Annullato", msg)
            else:
                QMessageBox.warning(self, "Errore", msg)

    def apri_gestione_amministrativa(self):
        DialogGestioneAmministrativa(sistema=self.sistema, parent=self).exec()

    def apri_menu_tasto_destro_app(self, posizione):
        riga = self.tabella_appuntamenti.rowAt(posizione.y())
        is_titolare = self._is_titolare_loggato()
        menu = QMenu(self)

        if is_titolare:
            azione_crea = menu.addAction("➕ Crea Appuntamento")
            azione_crea.triggered.connect(self.azione_nuovo_appuntamento)

        if riga >= 0:
            self.tabella_appuntamenti.selectRow(riga)
            item_stato = self.tabella_appuntamenti.item(riga, 3)
            stato = item_stato.text().strip().lower() if item_stato else ""

            if not menu.isEmpty():
                menu.addSeparator()

            if stato == "completato":
                azione_chiuso = menu.addAction("🔒 Pratica Completata")
                azione_chiuso.setEnabled(False)
            elif stato == "annullato":
                azione_annullata = menu.addAction("🚫 Pratica Annullata")
                azione_annullata.setEnabled(False)
            else:
                if stato != "in lavorazione":
                    testo_avvio = "▶️ Riprendi Lavorazione" if stato == "in pausa" else "🔧 Avvia Lavorazione"
                    azione_avvia = menu.addAction(testo_avvio)
                    azione_avvia.triggered.connect(self.azione_avvia_lavorazione)

                if stato in ("in lavorazione", "in pausa"):
                    azione_stato = menu.addAction("🔄 Cambia Stato / Pausa")
                    azione_stato.triggered.connect(self.azione_cambia_stato_lavorazione)

                if is_titolare:
                    azione_modifica = menu.addAction("✏️ Modifica Appuntamento")
                    azione_modifica.triggered.connect(self.azione_modifica_appuntamento)

                azione_completa = menu.addAction("✅ Completa Appuntamento")
                azione_completa.triggered.connect(self.azione_completa_lavoro)

                if is_titolare:
                    menu.addSeparator()
                    azione_annulla = menu.addAction("❌ Annulla")
                    azione_annulla.triggered.connect(self.azione_annulla_appuntamento)

        if not menu.isEmpty():
            menu.exec(self.tabella_appuntamenti.viewport().mapToGlobal(posizione))

    def apri_amministrazione_indipendente(self):
        self.finestra_admin = DialogGestioneAmministrativa(self.sistema, parent=None)
        self.finestra_admin.setWindowFlags(Qt.WindowType.Window)
        self.finestra_admin.show()
        self.finestra_admin.raise_()
        self.finestra_admin.activateWindow()

    def apri_magazzino_indipendente(self):
        self.finestra_magazzino = DialogGestioneMagazzino(self.sistema, parent=None)
        self.finestra_magazzino.setWindowFlags(Qt.WindowType.Window)
        self.finestra_magazzino.show()
        self.finestra_magazzino.raise_()
        self.finestra_magazzino.activateWindow()

    def apri_dipendenti_indipendente(self):
        self.finestra_dipendenti = DialogGestioneDipendenti(self.sistema, parent=None)
        self.finestra_dipendenti.setWindowFlags(Qt.WindowType.Window)
        self.finestra_dipendenti.show()
        self.finestra_dipendenti.raise_()
        self.finestra_dipendenti.activateWindow()

    def apri_menu_tasto_destro_bottone(self, posizione, bottone, nome_modulo):
        if not self._is_titolare_loggato():
            return

        menu = QMenu(self)
        azione_indipendente = menu.addAction("🪟 Apri in una nuova finestra")

        if nome_modulo == "magazzino":
            azione_indipendente.triggered.connect(self.apri_magazzino_indipendente)
        elif nome_modulo == "amministrazione":
            azione_indipendente.triggered.connect(self.apri_amministrazione_indipendente)
        elif nome_modulo == "dipendenti":
            azione_indipendente.triggered.connect(self.apri_dipendenti_indipendente)

        menu.exec(bottone.mapToGlobal(posizione))

    def mostra_notifiche_automazioni(self):
        """Mostra il riepilogo delle automazioni (SMS e Magazzino) sopra la Dashboard."""
        if hasattr(self.sistema, 'log_automazioni') and self.sistema.log_automazioni:
            testo_completo = "\n\n".join(self.sistema.log_automazioni)
            QMessageBox.information(self, "🤖 Automazioni Eseguite in Background", testo_completo)
            self.sistema.log_automazioni.clear()

    def esegui_controlli_periodici(self):
        """Esegue i controlli di scadenze, magazzino e backup in background mentre il software è aperto."""
        if not self.sistema.is_autenticato():
            return

        nuovi_messaggi = []

        # 1. Esegue i controlli periodici di manutenzione (scadenze e magazzino)
        msgs_manutenzione = self.sistema.esegui_manutenzione_automatica()
        if msgs_manutenzione:
            nuovi_messaggi.extend(msgs_manutenzione)

        # 2. Esegue il controllo del backup automatico giornaliero
        if hasattr(self.sistema, 'esegui_backup_automatico_se_necessario'):
            msg_bk = self.sistema.esegui_backup_automatico_se_necessario()
            if msg_bk:
                nuovi_messaggi.append(msg_bk)

        # 3. Se ci sono nuovi messaggi, li accoda ai log globali una sola volta
        if nuovi_messaggi:
            self.sistema.log_automazioni.extend(nuovi_messaggi)

        # 4. Mostra il popup se ci sono log accumulati da mostrare all'utente
        if hasattr(self.sistema, 'log_automazioni') and self.sistema.log_automazioni:
            testo_completo = "\n\n".join(self.sistema.log_automazioni)
            QMessageBox.information(
                self,
                "🤖 Aggiornamento Automatico",
                f"Mentre stavi lavorando, il sistema ha eseguito queste operazioni:\n\n{testo_completo}"
            )
            self.sistema.log_automazioni.clear()

    def closeEvent(self, event):
        """Esegue un backup automatico di sicurezza alla chiusura del software."""
        try:
            if hasattr(self.sistema, 'amministrazione') and hasattr(self.sistema.amministrazione, 'esegui_backup'):
                self.sistema.amministrazione.esegui_backup()
                print("💾 Backup di chiusura eseguito automaticamente.")
        except Exception as e:
            print(f"Impossibile completare il backup alla chiusura: {e}")
            
        event.accept()