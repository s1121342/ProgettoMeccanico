from PyQt6.QtWidgets import (QDialog, QFormLayout, QDialogButtonBox, QSpinBox, QLineEdit, QComboBox, QDateEdit)
from PyQt6.QtCore import QDate

class DialogFormDipendente(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuovo Dipendente")
        self.layout = QFormLayout(self)
        self.input_nome = QLineEdit()
        self.input_cognome = QLineEdit()
        self.input_email = QLineEdit()
        self.input_password = QLineEdit()
        self.input_password.setEchoMode(QLineEdit.EchoMode.Password)
        
        # 🚀 NUOVO CAMPO: Data di Nascita
        self.input_data_nascita = QDateEdit(QDate(1990, 1, 1))
        self.input_data_nascita.setCalendarPopup(True)
        self.input_data_nascita.setDisplayFormat("dd/MM/yyyy")
        
        self.input_ruolo = QComboBox()
        self.input_ruolo.addItems(["Meccanico", "Titolare"])
        
        self.input_piva = QLineEdit()
        self.input_livello = QComboBox()
        self.input_livello.addItems(["Admin", "SuperVisore"])
        
        self.input_specializzazione = QLineEdit()
        self.input_prezzo_ora = QSpinBox()
        self.input_prezzo_ora.setRange(10, 100)
        self.input_prezzo_ora.setValue(35)

        self.layout.addRow("Nome:", self.input_nome)
        self.layout.addRow("Cognome:", self.input_cognome)
        self.layout.addRow("Email:", self.input_email)
        self.layout.addRow("Password:", self.input_password)
        self.layout.addRow("Data di Nascita:", self.input_data_nascita) # Aggiunto al layout
        self.layout.addRow("Ruolo:", self.input_ruolo)
        
        self.layout.addRow("Partita IVA:", self.input_piva)
        self.layout.addRow("Livello Accesso:", self.input_livello)
        self.layout.addRow("Specializzazione:", self.input_specializzazione)
        self.layout.addRow("Costo Orario (€):", self.input_prezzo_ora)
        
        self.input_ruolo.currentTextChanged.connect(self.aggiorna_campi_visibili)
        self.aggiorna_campi_visibili(self.input_ruolo.currentText())
        
        self.bottoni = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.bottoni.accepted.connect(self.accept)
        self.bottoni.rejected.connect(self.reject)
        self.layout.addWidget(self.bottoni)

    def aggiorna_campi_visibili(self, ruolo):
        is_titolare = (ruolo == "Titolare")
        self.layout.labelForField(self.input_piva).setVisible(is_titolare)
        self.input_piva.setVisible(is_titolare)
        self.layout.labelForField(self.input_livello).setVisible(is_titolare)
        self.input_livello.setVisible(is_titolare)
        
        self.layout.labelForField(self.input_specializzazione).setVisible(not is_titolare)
        self.input_specializzazione.setVisible(not is_titolare)
        self.layout.labelForField(self.input_prezzo_ora).setVisible(not is_titolare)
        self.input_prezzo_ora.setVisible(not is_titolare)

    def get_dati(self):
        return {
            "nome": self.input_nome.text().strip(), 
            "cognome": self.input_cognome.text().strip(),
            "email": self.input_email.text().strip(), 
            "password": self.input_password.text().strip(),
            "data_nascita": self.input_data_nascita.dateTime().toPyDateTime(), # 🚀 RECUPERO DATA
            "ruolo": self.input_ruolo.currentText(),
            "partita_iva": self.input_piva.text().strip(),
            "livello_accesso": self.input_livello.currentText(),
            "specializzazione": self.input_specializzazione.text().strip(),
            "prezzo_ora": float(self.input_prezzo_ora.value())
        }