import time

from PyQt6.QtWidgets import (
    QDialog, QSpinBox, QDoubleSpinBox, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QVBoxLayout, QHBoxLayout,
    QPushButton, QMessageBox, QTabWidget, QInputDialog,
    QComboBox, QWidget, QFormLayout, QLineEdit, QDialogButtonBox, QGroupBox
)
from PyQt6.QtGui import QColor

from src.boundary.dialog_form_ricambio import DialogFormRicambio


class DialogFormFornitore(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuovo Fornitore")
        self.resize(380, 200)
        self.layout = QFormLayout(self)

        self.input_nome = QLineEdit()
        self.input_indirizzo = QLineEdit()
        self.input_telefono = QLineEdit()
        self.input_email = QLineEdit()

        self.layout.addRow("Ragione Sociale / Nome:", self.input_nome)
        self.layout.addRow("Indirizzo:", self.input_indirizzo)
        self.layout.addRow("Telefono:", self.input_telefono)
        self.layout.addRow("Email:", self.input_email)

        self.bottoni = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.bottoni.accepted.connect(self.accept)
        self.bottoni.rejected.connect(self.reject)
        self.layout.addWidget(self.bottoni)

    def get_dati(self) -> dict:
        return {
            "nome": self.input_nome.text().strip(),
            "indirizzo": self.input_indirizzo.text().strip(),
            "telefono": self.input_telefono.text().strip(),
            "email": self.input_email.text().strip(),
        }


class DialogGestioneMagazzino(QDialog):
    """Pannello Titolare per RF18, RF19, RF20, RF21, RF22, RF23."""
    def __init__(self, sistema, parent=None):
        super().__init__(parent)
        self.sistema = sistema
        self.setWindowTitle("📦 Gestione Magazzino e Fornitori")
        self.resize(850, 560)
        self.layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)

        self.crea_tab_ricambi()
        self.crea_tab_confronto_ordini()
        self.crea_tab_fornitori()

    # --- TAB 1: RICAMBI E GIACENZE ---
    def crea_tab_ricambi(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tabella_ricambi = QTableWidget(0, 5)
        self.tabella_ricambi.setHorizontalHeaderLabels(["ID", "Codice", "Nome Articolo", "Giacenza", "Soglia Allarme"])
        self.tabella_ricambi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabella_ricambi)

        layout_btn = QHBoxLayout()
        btn_nuovo = QPushButton("➕ Aggiungi Ricambio")
        btn_nuovo.clicked.connect(self.azione_nuovo_ricambio)
        btn_modifica_qta = QPushButton("📦 Carico/Scarico Selezionato")
        btn_modifica_qta.clicked.connect(self.azione_modifica_giacenza)

        layout_btn.addWidget(btn_nuovo)
        layout_btn.addWidget(btn_modifica_qta)
        layout.addLayout(layout_btn)

        self.tabs.addTab(tab, "⚙️ Inventario Ricambi")
        self.aggiorna_tabella_ricambi()

    def aggiorna_tabella_ricambi(self):
        ricambi = self.sistema.magazzino.ottieni_catalogo()
        self.tabella_ricambi.setRowCount(0)
        for riga, r in enumerate(ricambi):
            self.tabella_ricambi.insertRow(riga)
            self.tabella_ricambi.setItem(riga, 0, QTableWidgetItem(str(r.id)))

            codice = getattr(r, 'codice', getattr(r, '_codice', ''))
            giacenza = getattr(r, 'giacenza_attuale', getattr(r, '_giacenza', 0))
            soglia = getattr(r, 'soglia_avviso', getattr(r, '_soglia_minima', 0))
            nome = getattr(r, 'nome', getattr(r, '_nome', ''))

            self.tabella_ricambi.setItem(riga, 1, QTableWidgetItem(codice))
            self.tabella_ricambi.setItem(riga, 2, QTableWidgetItem(nome))

            item_giacenza = QTableWidgetItem(str(giacenza))
            if giacenza <= soglia:
                item_giacenza.setBackground(QColor(255, 150, 150))
                item_giacenza.setToolTip("⚠️ SCORTA IN ESAURIMENTO!")

            self.tabella_ricambi.setItem(riga, 3, item_giacenza)
            self.tabella_ricambi.setItem(riga, 4, QTableWidgetItem(str(soglia)))

    def azione_nuovo_ricambio(self):
        dialog = DialogFormRicambio(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            dati = dialog.get_dati()
            if not dati["codice"] or not dati["nome"]:
                return QMessageBox.warning(self, "Errore", "Codice e Nome sono obbligatori.")

            id_univoco = int(time.time())
            succ, msg = self.sistema.magazzino.registra_ricambio(
                id_univoco, dati["codice"], dati["nome"], "", dati["prezzo"], dati["giacenza"], dati["soglia"]
            )
            if succ:
                self.sistema.salva_magazzino_su_disco()
                self.aggiorna_tabella_ricambi()
                self.popola_combo_ricambi()
            else:
                QMessageBox.warning(self, "Errore", msg)

    def azione_modifica_giacenza(self):
        riga = self.tabella_ricambi.currentRow()
        if riga < 0:
            return QMessageBox.warning(self, "Attenzione", "Seleziona un ricambio.")

        id_ricambio = int(self.tabella_ricambi.item(riga, 0).text())
        nome = self.tabella_ricambi.item(riga, 2).text()

        variazione, ok = QInputDialog.getInt(
            self, "Carico/Scarico",
            f"Inserisci la variazione per '{nome}':\n(Usa il segno - per scaricare)", 0, -1000, 1000
        )
        if ok and variazione != 0:
            succ, msg, msg_allarme = self.sistema.magazzino.aggiorna_giacenza(id_ricambio, variazione)
            if succ:
                self.sistema.salva_magazzino_su_disco()
                self.aggiorna_tabella_ricambi()
                if msg_allarme:
                    msg += f"\n\n{msg_allarme}"
                QMessageBox.information(self, "Successo", msg)
            else:
                QMessageBox.warning(self, "Errore", msg)

    # --- TAB 2: ORDINI E CONFRONTO PREZZI (RF22 e RF23) ---
    def crea_tab_confronto_ordini(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        layout_top = QHBoxLayout()
        layout_top.addWidget(QLabel("Seleziona Ricambio da Acquistare:"))
        self.combo_ricambi = QComboBox()
        layout_top.addWidget(self.combo_ricambi)

        btn_cerca = QPushButton("🔍 Confronta Prezzi Fornitori")
        btn_cerca.clicked.connect(self.azione_confronta)
        layout_top.addWidget(btn_cerca)
        layout.addLayout(layout_top)

        self.tabella_confronto = QTableWidget(0, 3)
        self.tabella_confronto.setHorizontalHeaderLabels(["ID Fornitore", "Azienda Fornitrice", "Prezzo Offerto (€)"])
        self.tabella_confronto.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabella_confronto)

        layout_bot = QHBoxLayout()
        layout_bot.addWidget(QLabel("Quantità da ordinare:"))
        self.spin_qta = QSpinBox()
        self.spin_qta.setRange(1, 1000)
        layout_bot.addWidget(self.spin_qta)

        btn_ordina = QPushButton("🛒 Invia Ordine al Fornitore Selezionato")
        btn_ordina.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold;")
        btn_ordina.clicked.connect(self.azione_effettua_ordine)
        layout_bot.addWidget(btn_ordina)
        layout.addLayout(layout_bot)

        self.tabs.addTab(tab, "📊 Acquisti e Confronto Prezzi")
        self.popola_combo_ricambi()

    def popola_combo_ricambi(self):
        catalogo = self.sistema.magazzino.ottieni_catalogo()
        self.combo_ricambi.clear()
        for r in catalogo:
            codice = getattr(r, 'codice', getattr(r, '_codice', ''))
            nome = getattr(r, 'nome', getattr(r, '_nome', ''))
            self.combo_ricambi.addItem(f"[{codice}] - {nome}", r)

        if hasattr(self, "combo_ricambi_listino"):
            self.combo_ricambi_listino.clear()
            for r in catalogo:
                codice = getattr(r, 'codice', getattr(r, '_codice', ''))
                nome = getattr(r, 'nome', getattr(r, '_nome', ''))
                self.combo_ricambi_listino.addItem(f"[{codice}] - {nome}", codice)

    def azione_confronta(self):
        ricambio = self.combo_ricambi.currentData()
        if not ricambio:
            return

        codice = getattr(ricambio, 'codice', getattr(ricambio, '_codice', ''))
        offerte = self.sistema.magazzino.confronta_prezzi(codice)
        self.tabella_confronto.setRowCount(0)

        if not offerte:
            QMessageBox.information(self, "Info", "Nessun fornitore ha a listino questo ricambio.")
            return

        for riga, (forn, prezzo) in enumerate(offerte):
            self.tabella_confronto.insertRow(riga)

            id_forn = getattr(forn, 'id', getattr(forn, 'id_f', 0))
            self.tabella_confronto.setItem(riga, 0, QTableWidgetItem(str(id_forn)))
            self.tabella_confronto.setItem(riga, 1, QTableWidgetItem(getattr(forn, 'nome', '')))

            item_prezzo = QTableWidgetItem(f"{prezzo:.2f}")
            if riga == 0:
                item_prezzo.setBackground(QColor(150, 255, 150))
                item_prezzo.setToolTip("Miglior Prezzo!")
            self.tabella_confronto.setItem(riga, 2, item_prezzo)

    def azione_effettua_ordine(self):
        riga = self.tabella_confronto.currentRow()
        if riga < 0:
            return QMessageBox.warning(self, "Errore", "Seleziona un fornitore dalla tabella.")

        id_f = int(self.tabella_confronto.item(riga, 0).text())
        nome_f = self.tabella_confronto.item(riga, 1).text()
        ricambio = self.combo_ricambi.currentData()
        qta = self.spin_qta.value()

        id_ordine = int(time.time())
        succ, msg = self.sistema.magazzino.inserisci_ordine(id_ordine, id_f, [(ricambio.id, qta)])

        if succ:
            self.sistema.magazzino.aggiorna_giacenza(ricambio.id, qta)
            self.sistema.salva_magazzino_su_disco()
            self.aggiorna_tabella_ricambi()
            QMessageBox.information(self, "Ordine Inviato!", f"{msg}\n\nL'ordine è stato trasmesso a {nome_f}.")
        else:
            QMessageBox.warning(self, "Errore", msg)

    # --- TAB 3: ANAGRAFICA FORNITORI E LISTINI PREZZI ---
    def crea_tab_fornitori(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tabella_fornitori = QTableWidget(0, 5)
        self.tabella_fornitori.setHorizontalHeaderLabels(["ID", "Nome Azienda", "Indirizzo", "Telefono", "Email"])
        self.tabella_fornitori.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabella_fornitori)

        btn_nuovo_forn = QPushButton("➕ Aggiungi Fornitore")
        btn_nuovo_forn.clicked.connect(self.azione_nuovo_fornitore)
        layout.addWidget(btn_nuovo_forn)

        box_listino = QGroupBox("Associa Prezzo Ricambio a Listino Fornitore")
        layout_listino = QHBoxLayout(box_listino)

        self.combo_fornitori = QComboBox()
        self.combo_ricambi_listino = QComboBox()
        self.spin_prezzo_listino = QDoubleSpinBox()
        self.spin_prezzo_listino.setRange(0.01, 100000.0)
        self.spin_prezzo_listino.setDecimals(2)
        self.spin_prezzo_listino.setSuffix(" €")

        btn_salva_listino = QPushButton("💾 Salva Prezzo a Listino")
        btn_salva_listino.clicked.connect(self.azione_aggiorna_listino)

        layout_listino.addWidget(QLabel("Fornitore:"))
        layout_listino.addWidget(self.combo_fornitori)
        layout_listino.addWidget(QLabel("Ricambio:"))
        layout_listino.addWidget(self.combo_ricambi_listino)
        layout_listino.addWidget(QLabel("Prezzo:"))
        layout_listino.addWidget(self.spin_prezzo_listino)
        layout_listino.addWidget(btn_salva_listino)
        layout.addWidget(box_listino)

        self.tabella_listini = QTableWidget(0, 4)
        self.tabella_listini.setHorizontalHeaderLabels(["Fornitore", "Codice Ricambio", "Nome Ricambio", "Prezzo Offerto (€)"])
        self.tabella_listini.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabella_listini)

        self.tabs.addTab(tab, "🚚 Fornitori e Listini")
        self.popola_combo_ricambi()
        self.aggiorna_tabella_fornitori()
        self.aggiorna_tabella_listini()

    def aggiorna_tabella_fornitori(self):
        fornitori = list(self.sistema.magazzino._anagrafica_fornitori.values())
        self.tabella_fornitori.setRowCount(0)
        self.combo_fornitori.clear()

        for riga, f in enumerate(fornitori):
            id_f = getattr(f, "id", getattr(f, "id_f", 0))
            nome = getattr(f, "nome", "")
            indirizzo = getattr(f, "indirizzo", getattr(f, "ind", ""))
            telefono = getattr(f, "telefono", getattr(f, "tel", ""))
            email = getattr(f, "email", "")

            self.tabella_fornitori.insertRow(riga)
            self.tabella_fornitori.setItem(riga, 0, QTableWidgetItem(str(id_f)))
            self.tabella_fornitori.setItem(riga, 1, QTableWidgetItem(nome))
            self.tabella_fornitori.setItem(riga, 2, QTableWidgetItem(indirizzo))
            self.tabella_fornitori.setItem(riga, 3, QTableWidgetItem(telefono))
            self.tabella_fornitori.setItem(riga, 4, QTableWidgetItem(email))

            self.combo_fornitori.addItem(f"[{id_f}] - {nome}", int(id_f))

    def aggiorna_tabella_listini(self):
        nomi_ricambi = {
            getattr(r, "codice", getattr(r, "_codice", "")): getattr(r, "nome", getattr(r, "_nome", ""))
            for r in self.sistema.magazzino.ottieni_catalogo()
        }
        self.tabella_listini.setRowCount(0)
        riga = 0
        for id_f, listino in self.sistema.magazzino._listini_fornitori.items():
            forn = self.sistema.magazzino._anagrafica_fornitori.get(id_f)
            nome_forn = getattr(forn, "nome", f"ID {id_f}") if forn else f"ID {id_f}"
            for codice, prezzo in listino.items():
                self.tabella_listini.insertRow(riga)
                self.tabella_listini.setItem(riga, 0, QTableWidgetItem(nome_forn))
                self.tabella_listini.setItem(riga, 1, QTableWidgetItem(codice))
                self.tabella_listini.setItem(riga, 2, QTableWidgetItem(nomi_ricambi.get(codice, "-")))
                self.tabella_listini.setItem(riga, 3, QTableWidgetItem(f"{float(prezzo):.2f}"))
                riga += 1

    def azione_nuovo_fornitore(self):
        dialog = DialogFormFornitore(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            dati = dialog.get_dati()
            if not dati["nome"]:
                return QMessageBox.warning(self, "Errore", "Il nome del fornitore è obbligatorio.")

            id_univoco = self.sistema._genera_id_univoco(
                self.sistema.magazzino._anagrafica_fornitori.keys()
            )
            succ, msg = self.sistema.magazzino.aggiungi_fornitore(
                id_univoco, dati["nome"], dati["indirizzo"], dati["telefono"], dati["email"]
            )
            if succ:
                self.sistema.salva_magazzino_su_disco()
                self.aggiorna_tabella_fornitori()
                QMessageBox.information(self, "Successo", msg)
            else:
                QMessageBox.warning(self, "Errore", msg)

    def azione_aggiorna_listino(self):
        id_f = self.combo_fornitori.currentData()
        codice_ricambio = self.combo_ricambi_listino.currentData()
        prezzo = float(self.spin_prezzo_listino.value())

        if id_f is None or not codice_ricambio:
            return QMessageBox.warning(self, "Attenzione", "Seleziona sia un fornitore che un ricambio.")

        succ, msg = self.sistema.magazzino.aggiorna_listino_fornitore(int(id_f), codice_ricambio, prezzo)
        if succ:
            self.sistema.salva_magazzino_su_disco()
            self.aggiorna_tabella_listini()
            QMessageBox.information(self, "Successo", msg)
        else:
            QMessageBox.warning(self, "Errore", msg)