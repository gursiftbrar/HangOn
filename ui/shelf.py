
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QMimeData, QUrl
from PySide6.QtGui import QIcon, QPixmap, QDrag
from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout,
    QHBoxLayout, QListWidget,
    QListWidgetItem, QListView,
    QPushButton, QFileIconProvider,
    QMessageBox
)
from PySide6.QtCore import QFileInfo

from services.shelf_manager import ShelfManager


class ShelfList(QListWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragEnabled(True)

    def startDrag(self, supportedActions):

        items = self.selectedItems()

        if not items:
            return

        mime = QMimeData()

        mime.setUrls([
            QUrl.fromLocalFile(
                item.data(Qt.ItemDataRole.UserRole)["path"]
            )
            for item in items
        ])

        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.CopyAction)


class ShelfWidget(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.manager = ShelfManager()
        self.icon_provider = QFileIconProvider()

        self.setAcceptDrops(True)

        self.setStyleSheet("""
            QWidget {
                color: #F5F5F5;
                font-family: "Helvetica Neue";
            }

            QPushButton {
                background: rgba(255, 255, 255, 22);
                border: 1px solid rgba(255, 255, 255, 30);
                border-radius: 14px;
                padding: 8px 14px;
                color: #EEEEEE;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 45);
            }

            QListWidget {
                background: transparent;
                border: none;
                outline: none;
            }

            QListWidget::item {
                background: rgba(255, 255, 255, 12);
                border-radius: 12px;
                padding: 6px;
            }

            QListWidget::item:selected {
                background: rgba(181, 233, 226, 45);
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)

        # Header
        header = QHBoxLayout()

        title = QLabel("Shelf")
        title.setStyleSheet("""
            font-size: 20px;
            font-weight: 600;
        """)

        self.count = QLabel()
        self.count.setStyleSheet("color: #B5E9E2;")

        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.count)

        layout.addLayout(header)

        # File previews
        self.file_list = ShelfList()

        self.file_list.setViewMode(
            QListView.ViewMode.IconMode
        )

        self.file_list.setResizeMode(
            QListView.ResizeMode.Adjust
        )

        self.file_list.setIconSize(QSize(72, 60))
        self.file_list.setGridSize(QSize(105, 100))
        self.file_list.setSpacing(5)
        self.file_list.setWordWrap(True)
        self.file_list.setAcceptDrops(False)

        layout.addWidget(self.file_list)

        # Drop target
        self.drop_zone = QLabel(
            "+  Drop files here\n"
            "Keep everything within reach"
        )

        self.drop_zone.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.drop_zone.setFixedHeight(75)

        self.reset_drop_style()

        layout.addWidget(self.drop_zone)

        # Controls
        controls = QHBoxLayout()

        self.pin_button = QPushButton("Pin / Unpin")
        self.remove_button = QPushButton("Remove")

        self.pin_button.clicked.connect(self.pin_selected)
        self.remove_button.clicked.connect(self.remove_selected)

        controls.addWidget(self.pin_button)
        controls.addStretch()
        controls.addWidget(self.remove_button)

        layout.addLayout(controls)

        self.refresh()

    def reset_drop_style(self):

        self.drop_zone.setStyleSheet("""
            background: rgba(255, 255, 255, 8);
            border: 1px dashed #555555;
            border-radius: 14px;
            color: #AAAAAA;
            font-size: 12px;
        """)

    def refresh(self):

        self.file_list.clear()

        items = self.manager.get_items()

        self.count.setText(f"{len(items)} items")

        for data in items:

            path = Path(data["path"])

            if not path.exists():
                continue

            name = data["name"]

            if data["pinned"]:
                name = "📌 " + name

            item = QListWidgetItem(name)

            pixmap = QPixmap(str(path))

            if not pixmap.isNull():
                item.setIcon(QIcon(pixmap))
            else:
                item.setIcon(
                    self.icon_provider.icon(
                        QFileInfo(str(path))
                    )
                )

            item.setData(
                Qt.ItemDataRole.UserRole,
                data
            )

            item.setToolTip(data["name"])

            self.file_list.addItem(item)

    def dragEnterEvent(self, event):

        if event.mimeData().hasUrls():

            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()

            self.drop_zone.setText(
                "Release to add to Shelf"
            )

            self.drop_zone.setStyleSheet("""
                background: rgba(181, 233, 226, 25);
                border: 1px solid #B5E9E2;
                border-radius: 14px;
                color: #B5E9E2;
            """)
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()

    def dragLeaveEvent(self, event):

        self.reset_drop_style()
        self.drop_zone.setText("+  Drop files here")

    def dropEvent(self, event):

        for url in event.mimeData().urls():

            if url.isLocalFile():
                try:
                    self.manager.add_file(
                        url.toLocalFile()
                    )
                except Exception as error:
                    QMessageBox.warning(
                        self, "Shelf", str(error)
                    )

        self.reset_drop_style()
        self.drop_zone.setText("+  Drop files here")

        self.refresh()

        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

    def pin_selected(self):

        for item in self.file_list.selectedItems():

            data = item.data(Qt.ItemDataRole.UserRole)

            self.manager.toggle_pin(data["id"])

        self.refresh()

    def remove_selected(self):

        for item in self.file_list.selectedItems():

            data = item.data(Qt.ItemDataRole.UserRole)

            try:
                self.manager.remove_item(data["id"])
            except Exception as error:
                QMessageBox.warning(
                    self, "Shelf", str(error)
                )

        self.refresh()
