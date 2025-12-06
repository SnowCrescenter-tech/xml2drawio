import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTextEdit, QPushButton, QFileDialog, 
                             QLabel, QMessageBox)
from converter import PlantUMLToDrawio

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PlantUML to Draw.io Converter")
        self.resize(800, 600)
        
        self.converter = PlantUMLToDrawio()
        
        self.setup_ui()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        
        # Header
        header_label = QLabel("Paste PlantUML Code (Activity Beta / Class Diagram):")
        layout.addWidget(header_label)
        
        # Input Area
        self.input_text = QTextEdit()
        self.input_text.setPlaceholderText("Try Activity:\nstart\n:Action #red;\nstop\n\nOr Class:\nclass User\nclass Order\nUser --> Order")
        layout.addWidget(self.input_text)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        self.btn_convert = QPushButton("Convert to Draw.io XML")
        self.btn_convert.setMinimumHeight(40)
        self.btn_convert.clicked.connect(self.convert_and_save)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_convert)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        # Status
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

    def convert_and_save(self):
        puml_code = self.input_text.toPlainText()
        if not puml_code.strip():
            QMessageBox.warning(self, "Warning", "Please enter PlantUML code first.")
            return
            
        try:
            xml_output = self.converter.convert(puml_code)
            
            file_path, _ = QFileDialog.getSaveFileName(
                self, 
                "Save Draw.io File", 
                os.path.join(os.getcwd(), "diagram.drawio"), 
                "Draw.io Files (*.drawio *.xml)"
            )
            
            if file_path:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(xml_output)
                self.status_label.setText(f"Saved to {file_path}")
                QMessageBox.information(self, "Success", "Conversion successful!")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An error occurred: {str(e)}")
            self.status_label.setText("Error occurred")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
