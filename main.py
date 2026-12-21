import sys

from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory
)

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtWidgets import QApplication
from native.notch import Notch
from native.menu_bar import HangOnMenuBar
from PySide6.QtCore import QTimer
from services.screenshot_setup import ScreenshotSetup
from native.welcome import show_welcome

from pathlib import Path
from PySide6.QtCore import QLockFile

# starts the application
def main():

    app = QApplication(sys.argv)

    # Keep HangOn running when popups close.
    app.setQuitOnLastWindowClosed(False)

    app.setApplicationName("HangOn")

    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory
    )

    # Prevent multiple instances of HangOn
    lock_path = (
        Path.home()
        / "Library"
        / "Application Support"
        / "HangOn"
        / "hangon.lock"
    )

    lock_path.parent.mkdir(parents=True, exist_ok=True)

    lock = QLockFile(str(lock_path))
    lock.setStaleLockTime(0)

    if not lock.tryLock(0):

        if lock.error() == QLockFile.LockError.LockFailedError:
            QMessageBox.information(
                None,
                "HangOn",
                "HangOn is already running. Check your menu bar."
            )
        else:
            QMessageBox.warning(
                None,
                "HangOn",
                "Unable to acquire the application lock."
            )

        return
    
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

