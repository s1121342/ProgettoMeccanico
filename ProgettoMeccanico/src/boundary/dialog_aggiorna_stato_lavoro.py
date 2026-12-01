from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QGroupBox, QLabel,
    QComboBox, QDoubleSpinBox, QTextEdit, QDialogButtonBox
)


class DialogAggiornaStatoLavoro(QDialog):
    """Pop-up per il cambio stato lavorazione (In pausa / In lavorazione), ore e note."""
    def __init__(self, info_ordine: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🔄 Aggiorna Stato Lavorazione")
        self.resize(460, 400)
        self.layout = QVBoxLayout(self)

        # --- RIEPILOGO ORDINE CORRENTE ---
        box_dettagli = QGroupBox("📋 Dettagli Lavorazione")
        form_dettagli = QFormLayout(box_dettagli)

        stato_attuale = info_ordine.get("stato_attuale", "In lavorazione")
        ore_registrate = float(info_ordine.get("tempo_attuale", 0.0))

        form_dettagli.addRow("<b>Ordine di Lavoro:</b>", QLabel(f"#{info_ordine.get('id_ordine', 'N/D')}"))
        form_dettagli.addRow("<b>Intervento:</b>", QLabel(info_ordine.get("cliente_veicolo", "N/D")))
        form_dettagli.addRow("<b>Meccanico:</b>", QLabel(info_ordine.get("meccanico", "N/D")))
        form_dettagli.addRow("<b>Stato Attuale:</b>", QLabel(stato_attuale))
        form_dettagli.addRow("<b>Ore già registrate:</b>", QLabel(f"{ore_registrate:.2f} ore"))
        self.layout.addWidget(box_dettagli)

        # --- NUOVO STATO, TEMPO E NOTE ---
        box_modifica = QGroupBox("⚙️ Nuovo Stato e Avanzamento")
        form_modifica = QFormLayout(box_modifica)

        self.combo_stato = QComboBox()
        self.combo_stato.addItems(["In pausa", "In lavorazione"])
        if stato_attuale == "In pausa":
            self.combo_stato.setCurrentText("In lavorazione")
        else:
            self.combo_stato.setCurrentText("In pausa")

        self.spin_ore = QDoubleSpinBox()
        self.spin_ore.setRange(0.0, 24.0)
        self.spin_ore.setDecimals(2)
        self.spin_ore.setSingleStep(0.25)
        self.spin_ore.setSuffix(" ore")
        self.spin_ore.setValue(0.0)

        self.input_note = QTextEdit()
        self.input_note.setPlaceholderText("Es. In attesa ricambio dal fornitore, diagnosi completata...")
        self.input_note.setMaximumHeight(90)

        form_modifica.addRow("Nuovo Stato:", self.combo_stato)
        form_modifica.addRow("Ore aggiuntive:", self.spin_ore)
        form_modifica.addRow("Note tecniche:", self.input_note)
        self.layout.addWidget(box_modifica)

        self.bottoni = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.bottoni.button(QDialogButtonBox.StandardButton.Save).setText("Conferma Aggiornamento")
        self.bottoni.accepted.connect(self.accept)
        self.bottoni.rejected.connect(self.reject)
        self.layout.addWidget(self.bottoni)

    def get_dati(self) -> tuple[str, float, str]:
        return (
            self.combo_stato.currentText(),
            float(self.spin_ore.value()),
            self.input_note.toPlainText().strip(),
        )