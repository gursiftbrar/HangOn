from PySide6.QtWidgets import (
    QSystemTrayIcon,
    QMenu,
    QStyle
)


class HangOnMenuBar(QSystemTrayIcon):

    def __init__(self, app, notch):

        super().__init__(app)

        self.app = app
        self.notch = notch

        icon = app.style().standardIcon(
            QStyle.StandardPixmap.SP_DirIcon
        )
        
        icon.setIsMask(True)
        self.setIcon(icon)
        
        self.setToolTip("HangOn")

        self.menu = QMenu()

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