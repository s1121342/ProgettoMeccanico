from PyQt6.QtWidgets import (QDialog, QFormLayout, QDialogButtonBox, 
                             QDateTimeEdit, QSpinBox, QLineEdit, QLabel, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QComboBox)
from PyQt6.QtCore import QDateTime
from PyQt6.QtWidgets import QTableWidgetItem

class DialogFormPreventivo(QDialog):
    """Form avanzato per la stima dei costi: Manodopera + Ricambi dal magazzino."""
    def __init__(self, lista_clienti, sistema, parent=None):
        super().__init__(parent)
        self.sistema = sistema
        self.setWindowTitle("📝 Stima Preventivo Dettagliato")
        self.resize(550, 500)
        self.layout = QVBoxLayout(self)
        
        # --- Dati Cliente e Intervento ---
        form_layout = QFormLayout()
        
        # Layout orizzontale per affiancare Tendina e Bottone "Nuovo Cliente"
        layout_cliente = QHBoxLayout()
        self.combo_clienti = QComboBox()
        for c in lista_clienti:
            self.combo_clienti.addItem(f"{c.nome} {c.cognome}", getattr(c, 'id', getattr(c, 'id_utente', 0)))
        layout_cliente.addWidget(self.combo_clienti)
        
        btn_nuovo_cliente = QPushButton("➕ Nuovo")
        btn_nuovo_cliente.clicked.connect(self.aggiungi_cliente_rapido)
        layout_cliente.addWidget(btn_nuovo_cliente)
        
        # Queste erano le righe cancellate per sbaglio!
        self.input_intervento = QLineEdit()
        self.input_intervento.setPlaceholderText("Es: Tagliando e sostituzione freni")
        
        self.spin_ore = QSpinBox()
        self.spin_ore.setRange(1, 100)
        self.spin_ore.setValue(1)
        self.spin_ore.setSuffix(" ore")
        self.costo_orario = 45.0  # Costo orario standard dell'officina
        
        form_layout.addRow("Cliente:", layout_cliente)
        form_layout.addRow("Intervento Previsto:", self.input_intervento)
        form_layout.addRow(f"Manodopera Stimata ({self.costo_orario}€/h):", self.spin_ore)
        self.layout.addLayout(form_layout)

        # --- Stima Ricambi Necessari ---
        self.layout.addWidget(QLabel("<b>Ricambi Necessari (Stima):</b>"))
        row_layout = QHBoxLayout()
        self.combo_ricambi = QComboBox()
        
        for r in self.sistema.magazzino.ottieni_catalogo():
            codice = getattr(r, 'codice', getattr(r, '_codice', ''))
            nome = getattr(r, 'nome', getattr(r, '_nome', ''))
            prezzo = getattr(r, 'prezzo_unitario', getattr(r, '_prezzo', 0.0))
            self.combo_ricambi.addItem(f"[{codice}] {nome} - {prezzo}€", r)
            
        self.spin_qta = QSpinBox()
        self.spin_qta.setRange(1, 50)
        
        btn_aggiungi = QPushButton("Aggiungi Ricambio")
        btn_aggiungi.clicked.connect(self.aggiungi_alla_lista)
        
        row_layout.addWidget(self.combo_ricambi)
        row_layout.addWidget(self.spin_qta)
        row_layout.addWidget(btn_aggiungi)
        self.layout.addLayout(row_layout)
        
        # Tabella di Riepilogo Preventivo
        self.lista_ricambi = QTableWidget(0, 3)
        self.lista_ricambi.setHorizontalHeaderLabels(["Ricambio", "Q.tà", "Subtotale (€)"])
        self.lista_ricambi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.layout.addWidget(self.lista_ricambi)

        # Totale Automatico e Scadenza
        form_val = QFormLayout()
        self.label_totale = QLabel("0.00 €")
        self.label_totale.setStyleSheet("font-size: 18px; font-weight: bold; color: #c0392b;")
        
        self.input_scadenza = QDateTimeEdit(QDateTime.currentDateTime().addDays(30))
        self.input_scadenza.setCalendarPopup(True)
        data_standard = QDateTime.currentDateTime().addDays(14)
        self.input_scadenza.setDateTime(data_standard)
        
        form_val.addRow("<b>TOTALE PREVENTIVO:</b>", self.label_totale)
        form_val.addRow("Valido fino al:", self.input_scadenza)
        self.layout.addLayout(form_val)
        
        self.bottoni = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.bottoni.accepted.connect(self.accept)
        self.bottoni.rejected.connect(self.reject)
        self.layout.addWidget(self.bottoni)

        # Trigger per il calcolo automatico
        self.spin_ore.valueChanged.connect(self.aggiorna_totale)
        self.totale_calcolato = 0.0
        self.aggiorna_totale()

    def aggiungi_alla_lista(self):
        if self.combo_ricambi.count() == 0:
            return
        ricambio = self.combo_ricambi.currentData()
        qta = self.spin_qta.value()
        prezzo = float(getattr(ricambio, 'prezzo_unitario', getattr(ricambio, '_prezzo', 0.0)))
        nome = str(getattr(ricambio, 'nome', getattr(ricambio, '_nome', '')))
        subtotale = prezzo * qta

        riga = self.lista_ricambi.rowCount()
        self.lista_ricambi.insertRow(riga)
        self.lista_ricambi.setItem(riga, 0, QTableWidgetItem(nome))
        self.lista_ricambi.setItem(riga, 1, QTableWidgetItem(str(qta)))
        self.lista_ricambi.setItem(riga, 2, QTableWidgetItem(f"{subtotale:.2f}"))

        self.aggiorna_totale()

    def aggiorna_totale(self):
        """Ricalcola il totale in base alla manodopera e ai pezzi aggiunti."""
        totale = self.spin_ore.value() * self.costo_orario
        for i in range(self.lista_ricambi.rowCount()):
            totale += float(self.lista_ricambi.item(i, 2).text())
            
        self.label_totale.setText(f"{totale:.2f} €")
        self.totale_calcolato = totale

    def get_dati(self):
        testo_tendina = self.combo_clienti.currentText()
        parti = testo_tendina.split(" ", 1)
        nome = parti[0] if len(parti) > 0 else ""
        cognome = parti[1] if len(parti) > 1 else ""
        id_reale = self.combo_clienti.currentData()
        
        return {
            "id_cliente": id_reale if id_reale is not None else 1,
            "nome_cliente": nome,
            "cognome_cliente": cognome,
            "tipo_intervento": self.input_intervento.text(),
            "totale": getattr(self, 'totale_calcolato', 0.0),
            "data_valida": self.input_scadenza.dateTime().toPyDateTime()
        }

    def aggiungi_cliente_rapido(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Registrazione Rapida Cliente")
        from PyQt6.QtWidgets import QFormLayout, QLineEdit, QDialogButtonBox
        layout = QFormLayout(dialog)
        
        nome_input, cognome_input, tel_input, cf_input = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        cf_input.setPlaceholderText("Opzionale")
        
        layout.addRow("Nome:", nome_input)
        layout.addRow("Cognome:", cognome_input)
        layout.addRow("Telefono:", tel_input)
        layout.addRow("Cod. Fiscale:", cf_input)
        
        btn = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        btn.accepted.connect(dialog.accept)
        btn.rejected.connect(dialog.reject)
        layout.addWidget(btn)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            n, c, t = nome_input.text().strip(), cognome_input.text().strip(), tel_input.text().strip()
            cf = cf_input.text().strip().upper()

            if n and c:
                cliente_obj, _ = self.sistema._gestisci_anagrafica_cliente(n, c, t, cf)

                if hasattr(self.sistema, 'salva_clienti_su_disco'):
                    self.sistema.salva_clienti_su_disco()

                self.combo_clienti.addItem(f"{cliente_obj.nome} {cliente_obj.cognome}", cliente_obj.id)
                self.combo_clienti.setCurrentIndex(self.combo_clienti.count() - 1)