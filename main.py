import sys

from PySide6.QtWidgets import QApplication
from native.notch import Notch

# starts the application
def main():

    app = QApplication(sys.argv)

    # Keep HangOn running when popups close.
    app.setQuitOnLastWindowClosed(False)

    app.setApplicationName("HangOn")

    notch = Notch()
    notch.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()