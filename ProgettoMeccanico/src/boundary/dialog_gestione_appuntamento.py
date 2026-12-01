from PyQt6.QtWidgets import (QCompleter, QDialog, QFormLayout, QDialogButtonBox, 
                             QDateTimeEdit, QSpinBox, QLineEdit, QLabel, QMessageBox, QComboBox)
from PyQt6.QtCore import QDateTime, Qt, QTimer

class DialogGestioneAppuntamento(QDialog):
    def __init__(self, lista_clienti=None, dati_esistenti=None, titolo_custom=None, parent=None):
        super().__init__(parent)
        self.sistema = parent.sistema if hasattr(parent, 'sistema') else None
        
        if titolo_custom:
            self.setWindowTitle(titolo_custom)
        else:
            self.setWindowTitle("Modifica Appuntamento" if dati_esistenti else "Nuovo Appuntamento")
            
        self.resize(450, 550)
        self.layout = QFormLayout(self)
        
        if lista_clienti is None: lista_clienti = []
        self.mappa_clienti = {f"{c.nome} {c.cognome}": c for c in lista_clienti}

        # --- DATI CLIENTE ---
        self.layout.addRow(QLabel("<b>👤 Dati Cliente</b>"))
        self.input_nome = QLineEdit()
        self.input_nome.setPlaceholderText("Inizia a digitare nome o cognome...")
        
        self.completer = QCompleter(list(self.mappa_clienti.keys()), self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchContains) 
        self.input_nome.setCompleter(self.completer)
        self.completer.activated.connect(self.autocompleta_campi)
        
        self.input_cognome = QLineEdit()
        self.input_telefono = QLineEdit()
        self.input_cf = QLineEdit()
        self.input_cf.setPlaceholderText("Opzionale")

        self.layout.addRow("Nome:", self.input_nome)
        self.layout.addRow("Cognome:", self.input_cognome)
        self.layout.addRow("Telefono:", self.input_telefono)
        self.layout.addRow("Cod. Fiscale:", self.input_cf)

        # --- DATI VEICOLO ---
        self.layout.addRow(QLabel("<b>🚗 Dati Veicolo</b>"))
        self.input_targa = QComboBox()
        self.input_targa.setEditable(True)
        self.input_targa.setPlaceholderText("Seleziona targa o digitane una nuova...")
        self.input_targa.currentTextChanged.connect(self.autocompleta_veicolo)
        
        self.input_marca = QLineEdit()
        self.input_modello = QLineEdit()
        self.input_anno = QSpinBox()
        self.input_anno.setRange(1950, 2030)
        self.input_anno.setValue(2020)
        self.input_km = QSpinBox()
        self.input_km.setRange(0, 999999)
        self.input_km.setSingleStep(1000)
        self.input_km.setSuffix(" km")
        self.input_note_veicolo = QLineEdit()
        self.input_note_veicolo.setPlaceholderText("Es. Graffio paraurti, impianto GPL...")
        
        self.layout.addRow("Targa:", self.input_targa)
        self.layout.addRow("Marca:", self.input_marca)
        self.layout.addRow("Modello:", self.input_modello)
        self.layout.addRow("Anno Immatr.:", self.input_anno)
        self.layout.addRow("Chilometraggio:", self.input_km)
        self.layout.addRow("Note Veicolo:", self.input_note_veicolo)

        # --- DATI INTERVENTO E CAMPI UI ---
        self.layout.addRow(QLabel("<b>🔧 Dati Intervento</b>"))
        self.input_macro_area = QComboBox()
        self.input_macro_area.addItems(["Riparazione/Manutenzione", "Tagliando", "Revisione", "Cambio Pneumatici"])
        self.input_data_ora = QDateTimeEdit()
        self.input_data_ora.setCalendarPopup(True)
        self.input_descrizione = QLineEdit()
        self.input_durata = QSpinBox()
        self.input_durata.setRange(15, 480)
        self.input_durata.setValue(60)

        # --- LOGICA DEL TIMER E DELL'ORARIO ---
        adesso = QDateTime.currentDateTime()
        is_template = dati_esistenti.get("is_template", False) if dati_esistenti else False
        
        if dati_esistenti and not is_template:
            if dati_esistenti["data_ora"] < adesso.toPyDateTime():
                self.input_data_ora.setMinimumDateTime(QDateTime(dati_esistenti["data_ora"]))
            else:
                self.input_data_ora.setMinimumDateTime(adesso)
            self.timer_orario = None 
        else:
            self.input_data_ora.setMinimumDateTime(adesso)
            self.input_data_ora.blockSignals(True)
            self.input_data_ora.setDateTime(adesso.addSecs(60))
            self.input_data_ora.blockSignals(False)
            self.timer_orario = QTimer(self)
            self.timer_orario.timeout.connect(self.aggiorna_orario_live)
            self.timer_orario.start(1000) 
            self.input_data_ora.dateTimeChanged.connect(self.ferma_timer_orario)

        self.layout.addRow("Macro Area:", self.input_macro_area)
        self.layout.addRow("Data e Ora:", self.input_data_ora)
        self.layout.addRow("Descrizione:", self.input_descrizione)
        self.layout.addRow("Durata:", self.input_durata)

        # --- PRECOMPILAZIONE DATI ESISTENTI O TEMPLATE ---
        if dati_esistenti:
            self.input_nome.setText(dati_esistenti.get("nome", ""))
            self.input_cognome.setText(dati_esistenti.get("cognome", ""))
            self.input_telefono.setText(dati_esistenti.get("telefono", ""))
            
            nome_completo = f"{dati_esistenti.get('nome', '')} {dati_esistenti.get('cognome', '')}".strip()
            cliente_trovato = self.mappa_clienti.get(nome_completo)
            if cliente_trovato:
                self.carica_targhe_cliente(cliente_trovato)
                cf_trovato = getattr(cliente_trovato, 'codice_fiscale', getattr(cliente_trovato, 'cf', ''))
                if cf_trovato == "CF_NON_INSERITO": cf_trovato = ""
                self.input_cf.setText(cf_trovato)

            self.input_targa.setCurrentText(dati_esistenti.get("targa", ""))
            self.input_marca.setText(dati_esistenti.get("marca", ""))
            self.input_modello.setText(dati_esistenti.get("modello", ""))
            self.input_anno.setValue(int(dati_esistenti.get("anno_immatricolazione", 2020)))
            self.input_km.setValue(int(dati_esistenti.get("chilometraggio", 0)))
            self.input_note_veicolo.setText(dati_esistenti.get("note_veicolo", ""))
            
            if "macro_area" in dati_esistenti:
                self.input_macro_area.setCurrentText(dati_esistenti.get("macro_area"))
            if not is_template:
                self.input_data_ora.setDateTime(QDateTime(dati_esistenti["data_ora"]))
            
            self.input_descrizione.setText(dati_esistenti.get("descrizione", ""))
            self.input_durata.setValue(dati_esistenti.get("durata", 60))

        # --- BOTTONI DI SALVATAGGIO ---
        self.bottoni = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.bottoni.accepted.connect(self.valida_e_salva)
        self.bottoni.rejected.connect(self.reject)
        self.layout.addWidget(self.bottoni)

    def aggiorna_orario_live(self):
        adesso = QDateTime.currentDateTime()
        self.input_data_ora.blockSignals(True)
        self.input_data_ora.setMinimumDateTime(adesso) 
        self.input_data_ora.setDateTime(adesso.addSecs(60))
        self.input_data_ora.blockSignals(False)

    def ferma_timer_orario(self):
        if hasattr(self, 'timer_orario') and self.timer_orario and self.timer_orario.isActive():
            self.timer_orario.stop()

    def carica_targhe_cliente(self, cliente):
        self.input_targa.clear()
        if self.sistema:
            targhe_suggerite = set()
            c_id_reale = int(getattr(cliente, 'id', getattr(cliente, 'id_utente', -2)))
            
            if hasattr(self.sistema, '_veicoli'):
                for targa, veicolo in self.sistema._veicoli.items():
                    v_id = int(getattr(veicolo, 'id_cliente', getattr(veicolo, '_id_cliente', -1)))
                    if v_id == c_id_reale:
                        targhe_suggerite.add(targa.upper())
            
            if hasattr(self.sistema, 'appuntamenti'):
                import re
                for app in self.sistema.appuntamenti.visualizza_calendario():
                    desc = getattr(app, 'descrizione', '')
                    match = re.match(r"^\[(.*?) (.*?)\] \[(.*?)\]", desc)
                    if match:
                        n, c, t = match.groups()
                        if n.lower() == getattr(cliente, 'nome', '').lower() and c.lower() == getattr(cliente, 'cognome', '').lower():
                            targhe_suggerite.add(t.upper())
            
            if targhe_suggerite:
                self.input_targa.addItems(list(targhe_suggerite))
                self.input_targa.setCurrentText("")

    def autocompleta_campi(self, testo_selezionato):
        cliente = self.mappa_clienti.get(testo_selezionato)
        if cliente:
            QTimer.singleShot(0, lambda: self.input_nome.setText(getattr(cliente, 'nome', '')))
            self.input_cognome.setText(getattr(cliente, 'cognome', ''))
            self.input_telefono.setText(getattr(cliente, 'telefono', ''))
            cf_trovato = getattr(cliente, 'codice_fiscale', getattr(cliente, 'cf', ''))
            if cf_trovato == "CF_NON_INSERITO": cf_trovato = ""
            self.input_cf.setText(cf_trovato)
            self.carica_targhe_cliente(cliente)

    def autocompleta_veicolo(self, testo_targa):
        targa = testo_targa.strip().upper()
        if self.sistema and hasattr(self.sistema, '_veicoli') and targa in self.sistema._veicoli:
            veicolo = self.sistema._veicoli[targa]
            self.input_marca.setText(getattr(veicolo, 'marca', ''))
            self.input_modello.setText(getattr(veicolo, 'modello', ''))
            self.input_anno.setValue(int(getattr(veicolo, 'anno_immatricolazione', 2020)))
            self.input_km.setValue(int(getattr(veicolo, 'chilometraggio', 0)))
            self.input_note_veicolo.setText(getattr(veicolo, 'note', ''))
        else:
            if not self.input_marca.isModified() and not self.input_modello.isModified():
                self.input_marca.clear()
                self.input_modello.clear()
                self.input_note_veicolo.clear()

    def valida_e_salva(self):
        nome = self.input_nome.text().strip()
        cognome = self.input_cognome.text().strip()
        telefono = self.input_telefono.text().strip()
        targa = self.input_targa.currentText().strip()
        marca = self.input_marca.text().strip()
        modello = self.input_modello.text().strip()

        if not nome or not cognome or not telefono or not targa or not marca or not modello:
            QMessageBox.warning(self, "Campi Incompleti", "⚠️ Impossibile salvare l'appuntamento.\n\nDevi compilare tutti i campi di Anagrafica Cliente e Veicolo.")
            return
        self.accept()

    def get_dati(self):
        return {
            "nome_cliente": self.input_nome.text().strip(), 
            "cognome_cliente": self.input_cognome.text().strip(),
            "telefono": self.input_telefono.text().strip(),
            "codice_fiscale": self.input_cf.text().strip().upper(),
            "targa": self.input_targa.currentText().strip().upper().replace(" ", ""), 
            "marca": self.input_marca.text().strip(), 
            "modello": self.input_modello.text().strip(),
            "anno_immatricolazione": self.input_anno.value(),
            "chilometraggio": self.input_km.value(),
            "note_veicolo": self.input_note_veicolo.text().strip(),
            "data_ora": self.input_data_ora.dateTime().toPyDateTime(), 
            "descrizione": self.input_descrizione.text().strip(),
            "durata": self.input_durata.value(),
            "macro_area": self.input_macro_area.currentText()
        }