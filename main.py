import sys

from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory
)

from PySide6.QtWidgets import QApplication
from native.notch import Notch
from native.menu_bar import HangOnMenuBar

# starts the application
def main():

    app = QApplication(sys.argv)

    # Keep HangOn running when popups close.
    app.setQuitOnLastWindowClosed(False)

    app.setApplicationName("HangOn")

    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory
    )
    notch = Notch()
    notch.show()

    menu_bar = HangOnMenuBar(app, notch)

    sys.exit(app.exec())

    

if __name__ == "__main__":
    main()

