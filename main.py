import sys
from PySide6.QtWidgets import QApplication
from app.ui.main_window import MainWindow


def main() -> None:
    """
    Entry point for the Greedy Cat Result Logger application.
    Initializes the Qt Application and displays the main window.
    """
    # PySide6 uygulamasını başlat
    app = QApplication(sys.argv)

    # Modern bir tema görünümü (Opsiyonel ama şık durur)
    app.setStyle("Fusion")

    # Ana pencereyi oluştur ve göster
    window = MainWindow()
    window.show()

    # Uygulama döngüsünü başlat ve çıkış kodunu yakala
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
