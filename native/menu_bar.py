from PySide6.QtWidgets import (
    QSystemTrayIcon,
    QMenu,
    QStyle
)

from PySide6.QtWidgets import QMessageBox


class HangOnMenuBar(QSystemTrayIcon):

    def __init__(self, app, notch, screenshot_setup):

        super().__init__(app)

        self.app = app
        self.notch = notch
        self.screenshot_setup = screenshot_setup

        icon = app.style().standardIcon(
            QStyle.StandardPixmap.SP_DirIcon
        )
        
        icon.setIsMask(True)
        self.setIcon(icon)

        self.setToolTip("HangOn")

        self.menu = QMenu()

        self.capture_action = self.menu.addAction(
            "Enable Screenshot Capture"
        )

        self.capture_action.setCheckable(True)

        self.capture_action.setChecked(
            self.screenshot_setup.is_enabled()
        )

        self.capture_action.triggered.connect(
            self.toggle_screenshot_capture
        )

        self.menu.addSeparator()

        self.menu.addAction(
            "Open Shelf Folder",
            self.notch.bridge.openShelfFolder
        )

        self.menu.addSeparator()

        self.menu.addAction(
            "Quit HangOn",
            self.app.quit
        )

        self.setContextMenu(self.menu)

        self.show()

    def toggle_screenshot_capture(self, checked):

        try:

            if checked:
                self.screenshot_setup.enable()

            else:
                self.screenshot_setup.disable()

        except Exception as error:

            QMessageBox.critical(
                None,
                "Screenshot Setup Failed",
                str(error)
            )

        self.capture_action.setChecked(
            self.screenshot_setup.is_enabled()
        )