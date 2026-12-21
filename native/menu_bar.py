from PySide6.QtWidgets import (
    QSystemTrayIcon,
    QMenu,
    QStyle
)

from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPainterPath



def create_menu_icon():

    pixmap = QPixmap(48, 48)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)

    painter.setRenderHint(
        QPainter.RenderHint.Antialiasing
    )

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(Qt.GlobalColor.black)

    # Upper notch
    painter.drawRoundedRect(
        QRectF(7, 4, 10, 4), 2, 2
    )

    # Connecting stem
    painter.drawRect(
        QRectF(11, 7, 2, 6)
    )

    # Hanging shelf
    path = QPainterPath()
    path.moveTo(2, 12)
    path.lineTo(22, 12)
    path.lineTo(22, 14)
    path.quadTo(22, 19, 17, 19)
    path.lineTo(7, 19)
    path.quadTo(2, 19, 2, 14)
    path.closeSubpath()

    painter.drawPath(path)
    painter.end()

    icon = QIcon(pixmap)
    icon.setIsMask(True)

    return icon

class HangOnMenuBar(QSystemTrayIcon):

    def __init__(self, app, notch, screenshot_setup):

        super().__init__(app)

        self.app = app
        self.notch = notch
        self.screenshot_setup = screenshot_setup

        icon = create_menu_icon()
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