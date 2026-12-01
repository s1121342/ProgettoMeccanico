from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QDialogButtonBox, QSpinBox, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QVBoxLayout, QHBoxLayout,
    QPushButton, QComboBox, QMessageBox
)


class DialogCompletaLavoro(QDialog):
    """Pop-up per il meccanico: inserimento tempi e materiali a fine intervento."""
    def __init__(self, sistema, parent=None):
        super().__init__(parent)
        self.setWindowTitle("✅ Rapporto di Fine Lavoro")
        self.resize(500, 400)
        self.sistema = sistema
        self.layout = QVBoxLayout(self)

        # 1. Sezione Tempo
        form_layout = QFormLayout()
        self.spin_tempo = QSpinBox()
        self.spin_tempo.setRange(5, 1440)  # Da 5 minuti a 24 ore
        self.spin_tempo.setValue(60)
        self.spin_tempo.setSuffix(" minuti")
        form_layout.addRow("Tempo Reale Impiegato:", self.spin_tempo)
        self.layout.addLayout(form_layout)

        # 2. Sezione Ricambi Utilizzati
        self.layout.addWidget(QLabel("<b>Ricambi Utilizzati in questo intervento:</b>"))

        row_layout = QHBoxLayout()
        self.combo_ricambi = QComboBox()
        for r in self.sistema.magazzino.ottieni_catalogo():
            codice = getattr(r, 'codice', getattr(r, '_codice', ''))
            nome = getattr(r, 'nome', getattr(r, '_nome', ''))
            giacenza = getattr(r, 'giacenza_attuale', getattr(r, '_giacenza', 0))
            self.combo_ricambi.addItem(f"[{codice}] {nome} (Disp: {giacenza})", (r.id, giacenza))

        self.spin_qta = QSpinBox()
        self.spin_qta.setRange(1, 50)

        btn_aggiungi = QPushButton("Aggiungi al Carrello")
        btn_aggiungi.clicked.connect(self.aggiungi_alla_lista)

        row_layout.addWidget(self.combo_ricambi)
        row_layout.addWidget(self.spin_qta)
        row_layout.addWidget(btn_aggiungi)
        self.layout.addLayout(row_layout)

        # 3. Tabella Riepilogo Pezzi Usati
        self.lista_ricambi = QTableWidget(0, 3)
        self.lista_ricambi.setHorizontalHeaderLabels(["ID", "Ricambio", "Quantità Usata"])
        self.lista_ricambi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.layout.addWidget(self.lista_ricambi)

        self.bottoni = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.bottoni.button(QDialogButtonBox.StandardButton.Save).setText("Conferma Chiusura Lavoro")
        self.bottoni.accepted.connect(self.accept)
        self.bottoni.rejected.connect(self.reject)
        self.layout.addWidget(self.bottoni)

    def aggiungi_alla_lista(self):
        dati_combo = self.combo_ricambi.currentData()
        if dati_combo is None:
            QMessageBox.warning(self, "Attenzione", "Nessun ricambio selezionabile nel catalogo.")
            return

        id_r, giacenza_disp = dati_combo
        nome_r = self.combo_ricambi.currentText().split(" (Disp:")[0]
        qta_nuova = self.spin_qta.value()

        # Se il ricambio è già nel carrello, aggiorna la quantità verificando la giacenza
        for riga in range(self.lista_ricambi.rowCount()):
            if int(self.lista_ricambi.item(riga, 0).text()) == int(id_r):
                qta_attuale = int(self.lista_ricambi.item(riga, 2).text())
                if qta_attuale + qta_nuova > giacenza_disp:
                    QMessageBox.warning(
                        self,
                        "Giacenza Insufficiente",
                        f"Disponibilità massima per {nome_r}: {giacenza_disp} pezzi."
                    )
                    return
                self.lista_ricambi.item(riga, 2).setText(str(qta_attuale + qta_nuova))
                return

        if qta_nuova > giacenza_disp:
            QMessageBox.warning(
                self,
                "Giacenza Insufficiente",
                f"Disponibilità massima per {nome_r}: {giacenza_disp} pezzi."
            )
            return

        riga = self.lista_ricambi.rowCount()
        self.lista_ricambi.insertRow(riga)
        self.lista_ricambi.setItem(riga, 0, QTableWidgetItem(str(id_r)))
        self.lista_ricambi.setItem(riga, 1, QTableWidgetItem(nome_r))
        self.lista_ricambi.setItem(riga, 2, QTableWidgetItem(str(qta_nuova)))

    def get_dati(self):
        """Restituisce il tempo e una lista di tuple (id_ricambio, quantita_usata)."""
        ricambi_usati = []
        for i in range(self.lista_ricambi.rowCount()):
            id_r = int(self.lista_ricambi.item(i, 0).text())
            qta = int(self.lista_ricambi.item(i, 2).text())
            ricambi_usati.append((id_r, qta))
        return self.spin_tempo.value(), ricambi_usati