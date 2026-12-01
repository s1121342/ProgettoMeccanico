from PyQt6.QtWidgets import (QDialog, QFormLayout, QDialogButtonBox, QSpinBox, QLineEdit)

class DialogFormRicambio(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuovo Ricambio")
        self.layout = QFormLayout(self)
        
        self.input_codice = QLineEdit()
        self.input_nome = QLineEdit()
        self.input_prezzo = QSpinBox()
        self.input_prezzo.setRange(1, 10000)
        self.input_giacenza = QSpinBox()
        self.input_soglia = QSpinBox()
        self.input_soglia.setValue(5)
        
        self.layout.addRow("Codice Articolo:", self.input_codice)
        self.layout.addRow("Nome Pezzo:", self.input_nome)
        self.layout.addRow("Prezzo Base (€):", self.input_prezzo)
        self.layout.addRow("Giacenza Attuale:", self.input_giacenza)
        self.layout.addRow("Soglia di Allarme:", self.input_soglia)
        
        self.bottoni = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.bottoni.accepted.connect(self.accept)
        self.bottoni.rejected.connect(self.reject)
        self.layout.addWidget(self.bottoni)

    def get_dati(self):
        return {
            "codice": self.input_codice.text().strip(),
            "nome": self.input_nome.text().strip(),
            "prezzo": float(self.input_prezzo.value()),
            "giacenza": self.input_giacenza.value(),
            "soglia": self.input_soglia.value()
        }