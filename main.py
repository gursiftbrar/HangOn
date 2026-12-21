import sys

from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory
)

from PySide6.QtWidgets import QApplication
from native.notch import Notch
from native.menu_bar import HangOnMenuBar
from PySide6.QtCore import QTimer
from services.screenshot_setup import ScreenshotSetup
from native.welcome import show_welcome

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

    screenshot_setup = ScreenshotSetup()
    app.aboutToQuit.connect(
        screenshot_setup.restore_on_quit
    )

    menu_bar = HangOnMenuBar(
        app,
        notch,
        screenshot_setup
    )

    def initialize_capture():

        try:

            if screenshot_setup.is_enabled():
                screenshot_setup.enable()

            else:
                show_welcome(screenshot_setup)

        except Exception as error:

            print("Screenshot setup error:", error)

        menu_bar.capture_action.setChecked(
            screenshot_setup.is_enabled()
        )

    QTimer.singleShot(300, initialize_capture)

    sys.exit(app.exec())

    

if __name__ == "__main__":
    main()

