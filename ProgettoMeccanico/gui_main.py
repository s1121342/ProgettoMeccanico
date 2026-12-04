import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from src.boundary.finestra_principale import OfficinaApp

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion") 
    app.setWindowIcon(QIcon("img/logo.ico"))
    
    # Istanziamo e mostriamo la finestra principale importata dal package boundary
    finestra = OfficinaApp()
    finestra.show()
    
    sys.exit(app.exec())