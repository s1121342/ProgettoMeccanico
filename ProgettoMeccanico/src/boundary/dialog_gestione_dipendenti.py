from PyQt6.QtWidgets import (QDialog)

from src.boundary.dialog_form_dipendente import DialogFormDipendente

class DialogGestioneDipendenti(QDialog):
    def __init__(self, sistema, parent=None):
        super().__init__(parent)
        self.sistema = sistema
        self.setWindowTitle("Gestione Dipendenti")
        self.resize(600, 400)
        
        from PyQt6.QtWidgets import QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QHeaderView, QAbstractItemView
        from PyQt6.QtCore import Qt
        
        self.layout = QVBoxLayout(self)
        self.tabella = QTableWidget(0, 4)
        self.tabella.setHorizontalHeaderLabels(["Nome", "Cognome", "Email", "Ruolo"])
        self.tabella.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        # --- SICUREZZA E MENU TENDINA ---
        # 1. Impedisce di scrivere per sbaglio dentro le celle
        self.tabella.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        # 2. Seleziona l'intera riga quando si clicca (migliore impatto visivo)
        self.tabella.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        # 3. Abilita il segnale del tasto destro
        self.tabella.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabella.customContextMenuRequested.connect(self.apri_menu_dipendenti)
        
        self.layout.addWidget(self.tabella)
        
        bottoni_layout = QHBoxLayout()
        btn_aggiungi = QPushButton("Aggiungi Dipendente")
        btn_aggiungi.clicked.connect(self.azione_aggiungi)
        btn_elimina = QPushButton("Licenzia Selezionato")
        btn_elimina.clicked.connect(self.azione_elimina)
        
        bottoni_layout.addWidget(btn_aggiungi)
        bottoni_layout.addWidget(btn_elimina)
        self.layout.addLayout(bottoni_layout)
        
        self.aggiorna_tabella()

    def aggiorna_tabella(self):
        from PyQt6.QtWidgets import QTableWidgetItem
        self.tabella.setRowCount(0)
        for riga, u in enumerate(self.sistema.ottieni_lista_dipendenti()):
            self.tabella.insertRow(riga)
            self.tabella.setItem(riga, 0, QTableWidgetItem(getattr(u, 'nome', '')))
            self.tabella.setItem(riga, 1, QTableWidgetItem(getattr(u, 'cognome', '')))
            self.tabella.setItem(riga, 2, QTableWidgetItem(getattr(u, 'email', '')))
            self.tabella.setItem(riga, 3, QTableWidgetItem(getattr(u, 'ruolo', 'Utente')))

    # =========================================================
    # 🎯 MENU TENDINA TASTO DESTRO
    # =========================================================
    def apri_menu_dipendenti(self, pos):
        """Mostra il menu a tendina cliccando col tasto destro sulla tabella"""
        from PyQt6.QtWidgets import QMenu
        
        # Capisce su quale riga abbiamo cliccato (-1 se clicchiamo su una parte vuota)
        riga = self.tabella.rowAt(pos.y())
        
        menu = QMenu(self)
        
        # L'opzione Aggiungi la mostriamo sempre, anche se clicca nel vuoto
        azione_aggiungi = menu.addAction("➕ Aggiungi Dipendente")
        
        azione_elimina = None
        # Se ha cliccato esattamente su un dipendente, evidenzia la riga e aggiunge l'opzione Elimina
        if riga >= 0:
            self.tabella.selectRow(riga)
            menu.addSeparator()
            azione_elimina = menu.addAction("🗑️ Licenzia Selezionato")
            
        # Mostra il menu alla posizione del mouse (exec al posto di exec_ per PyQt6)
        azione_scelta = menu.exec(self.tabella.viewport().mapToGlobal(pos))
        
        # Smista l'azione scelta verso i bottoni già esistenti
        if azione_scelta == azione_aggiungi:
            self.azione_aggiungi()
        elif azione_elimina and azione_scelta == azione_elimina:
            self.azione_elimina()

    # =========================================================
    # AZIONI DEI BOTTONI (Rimaste invariate)
    # =========================================================
    def azione_aggiungi(self):
        from PyQt6.QtWidgets import QDialog, QMessageBox
        
        dialog = DialogFormDipendente(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            d = dialog.get_dati()
            if not d["email"] or not d["password"]: 
                return QMessageBox.warning(self, "Errore", "Email e Password obbligatorie.")
            
            # ⚠️ ALLINEAMENTO UML: Passiamo l'intero dizionario per creare l'oggetto corretto
            succ, msg = self.sistema.aggiungi_dipendente(d)
            if succ: 
                self.aggiorna_tabella()
            else: 
                QMessageBox.warning(self, "Errore", msg)

    def azione_elimina(self):
        from PyQt6.QtWidgets import QMessageBox
        
        riga = self.tabella.currentRow()
        if riga < 0: 
            return
            
        email = self.tabella.item(riga, 2).text()
        
        # Controllo di sicurezza prima di eliminare
        risposta = QMessageBox.question(
            self, 
            "Conferma Licenziamento", 
            f"Sei sicuro di voler rimuovere l'accesso a:\n{email}?", 
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if risposta == QMessageBox.StandardButton.Yes:
            succ, msg = self.sistema.elimina_dipendente(email)
            if succ: 
                self.aggiorna_tabella()
            else: 
                QMessageBox.warning(self, "Errore", msg)