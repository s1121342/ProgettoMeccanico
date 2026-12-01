from datetime import datetime
from PyQt6.QtWidgets import (QAbstractItemView, QDialog, 
                             QDateTimeEdit, QLineEdit, QLabel, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QMessageBox, QComboBox)
from PyQt6.QtCore import QDateTime
from PyQt6.QtWidgets import QTableWidgetItem

class DialogGestioneScadenze(QDialog):
    """Pannello per monitorare Bollo, Revisione e Tagliando dei clienti."""
    def __init__(self, sistema, parent=None):
        super().__init__(parent)
        self.sistema = sistema
        self.setWindowTitle("⏳ Monitoraggio Scadenze Veicoli")
        self.resize(750, 450)
        self.layout = QVBoxLayout(self)
        
        # 1. Tabella delle scadenze
        self.tabella = QTableWidget(0, 4)
        self.tabella.setHorizontalHeaderLabels(["Targa Veicolo", "Tipo Scadenza", "Data Limite", "Descrizione/Note"])
        self.tabella.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.layout.addWidget(self.tabella)
        
        # 2. Form per inserire una nuova scadenza rapida
        from PyQt6.QtWidgets import QGroupBox
        gruppo_form = QGroupBox("➕ Registra Nuova Scadenza")
        form_layout = QHBoxLayout(gruppo_form)
        
        # Tendina dinamica per le targhe
        self.input_targa = QComboBox()
        self.input_targa.setEditable(True)
        self.input_targa.setPlaceholderText("Es. AB123CD")
        for targa in self.sistema._veicoli.keys():
            self.input_targa.addItem(targa)
            
        self.input_tipo = QComboBox()
        self.input_tipo.addItems(["Revisione", "Tagliando", "Cambio Pneumatici"])
        
        self.input_data = QDateTimeEdit(QDateTime.currentDateTime().addDays(365))
        self.input_data.setCalendarPopup(True)
        self.input_data.setDisplayFormat("dd/MM/yyyy")
        
        self.input_desc = QLineEdit()
        self.input_desc.setPlaceholderText("Es. Da richiamare tra 1 anno")
        
        btn_salva = QPushButton("Salva Scadenza")
        btn_salva.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold;")
        btn_salva.clicked.connect(self.azione_salva_scadenza)
        
        form_layout.addWidget(QLabel("Targa:"))
        form_layout.addWidget(self.input_targa)
        form_layout.addWidget(QLabel("Tipo:"))
        form_layout.addWidget(self.input_tipo)
        form_layout.addWidget(QLabel("Scadenza:"))
        form_layout.addWidget(self.input_data)
        form_layout.addWidget(self.input_desc)
        form_layout.addWidget(btn_salva)
        
        self.layout.addWidget(gruppo_form)
        self.aggiorna_tabella()

    def aggiorna_tabella(self):
        """Disegna la tabella colorando di rosso le scadenze superate."""
        from PyQt6.QtGui import QColor
        
        lista_scadenze = self.sistema.operativa._scadenze_veicoli
        self.tabella.setRowCount(0)
        
        # Ordina per data (le più imminenti prima)
        scadenze_ordinate = sorted(lista_scadenze, key=lambda x: getattr(x, 'data_scadenza', getattr(x, '_data_scadenza', datetime.now())))
        
        for riga, sc in enumerate(scadenze_ordinate):
            self.tabella.insertRow(riga)
            
            targa = getattr(sc, 'targa_rif', 'Sconosciuta')
            tipo = getattr(sc, 'tipo', getattr(sc, '_tipo', ''))
            desc = getattr(sc, 'descrizione', getattr(sc, '_descrizione', ''))
            data_scad = getattr(sc, 'data_scadenza', getattr(sc, '_data_scadenza', datetime.now()))
            
            # Gestione sicura della formattazione della data
            if isinstance(data_scad, str): testo_data = data_scad[:10]
            else:
                try: testo_data = data_scad.strftime('%d/%m/%Y')
                except: testo_data = str(data_scad)
            
            self.tabella.setItem(riga, 0, QTableWidgetItem(targa))
            self.tabella.setItem(riga, 1, QTableWidgetItem(tipo))
            
            item_data = QTableWidgetItem(testo_data)
            # Logica di Allarme: Se la scadenza è passata o manca meno di 1 mese, si colora!
            if isinstance(data_scad, datetime) and data_scad < datetime.now():
                item_data.setBackground(QColor(255, 150, 150)) # Rosso (Scaduto)
            self.tabella.setItem(riga, 2, item_data)
            
            self.tabella.setItem(riga, 3, QTableWidgetItem(desc))

    def azione_salva_scadenza(self):
        targa = self.input_targa.currentText().strip()
        tipo = self.input_tipo.currentText()
        data = self.input_data.dateTime().toPyDateTime()
        desc = self.input_desc.text().strip()
        
        if not targa:
            return QMessageBox.warning(self, "Attenzione", "Devi inserire o selezionare una targa.")
            
        succ, msg = self.sistema.aggiungi_scadenza_veicolo(targa, tipo, data, desc)
        if succ:
            self.aggiorna_tabella()
            self.input_desc.clear()
        else:
            QMessageBox.warning(self, "Errore", msg)