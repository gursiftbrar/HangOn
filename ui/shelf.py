
from pathlib import Path

from PySide6.QtCore import (
    Qt, QSize, QMimeData, QUrl, QFileInfo
)

from PySide6.QtGui import (
    QIcon, QPixmap, QDrag, QDesktopServices
)

from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout,
    QHBoxLayout, QListWidget,
    QListWidgetItem, QListView,
    QPushButton, QFileIconProvider,
    QMessageBox, QMenu, QStackedWidget
)

from services.shelf_manager import ShelfManager


# -----------------------------------------
# Draggable file list
# -----------------------------------------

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


# -----------------------------------------
# Shelf widget
# -----------------------------------------

class ShelfWidget(QWidget):

    def __init__(self, parent=None):

        super().__init__(parent)

        self.manager = ShelfManager()
        self.icon_provider = QFileIconProvider()

        self.pinned_only = False
        self.menu_open = False
        self.setAcceptDrops(True)

        self.build_ui()
        self.refresh()

    # -----------------------------------------
    # Build interface
    # -----------------------------------------

    def build_ui(self):

        self.setStyleSheet("""
            QWidget {
                color: #F5F4F7;
                font-family: "Helvetica Neue";
            }

            QPushButton {
                background: rgba(255, 255, 255, 18);
                border: 1px solid rgba(255, 255, 255, 35);
                border-radius: 13px;
                padding: 5px 12px;
                font-size: 11px;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 35);
                border: 1px solid rgba(255, 255, 255, 65);
            }

            QListWidget {
                background: transparent;
                border: none;
                outline: none;
            }

            QListWidget::item {
                background: rgba(255, 255, 255, 12);
                border-radius: 12px;
                padding: 5px;
            }

            QListWidget::item:selected {
                background: rgba(181, 233, 226, 40);
                border: 1px solid #B5E9E2;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 0, 4, 4)
        layout.setSpacing(10)

        # -----------------------------------------
        # Narrow header
        # -----------------------------------------

        header_container = QWidget()

        header_container.setFixedWidth(310)
        header_container.setFixedHeight(34)

        header_layout = QHBoxLayout(header_container)
        header_layout.setContentsMargins(6, 0, 6, 0)
        header_layout.setSpacing(10)

        title = QLabel("Shelf")

        title.setStyleSheet("""
            font-size: 18px;
            font-weight: 600;
        """)

        self.count = QLabel("0 items")

        self.count.setStyleSheet("""
            background: rgba(181, 233, 226, 18);
            border: 1px solid rgba(181, 233, 226, 60);
            border-radius: 11px;
            padding: 4px 10px;
            color: #B5E9E2;
            font-size: 10px;
        """)

        self.manage_button = QPushButton("⋯")
        self.manage_button.setFixedSize(30, 28)
        self.manage_button.setToolTip("Manage Shelf")

        self.manage_button.clicked.connect(
            self.show_manage_menu
        )

        header_layout.addWidget(title)
        header_layout.addWidget(self.count)
        header_layout.addStretch()
        header_layout.addWidget(self.manage_button)

        layout.addWidget(
            header_container,
            alignment=Qt.AlignmentFlag.AlignHCenter
        )

        # -----------------------------------------
        # Wide glass body
        # -----------------------------------------

        self.body = QWidget()
        self.body.setObjectName("ShelfBody")

        self.body.setStyleSheet("""
            QWidget#ShelfBody {
                background: transparent;
                border: none;
            }
        """)    

        body_layout = QVBoxLayout(self.body)

        body_layout.setContentsMargins(12, 10, 12, 10)
        body_layout.setSpacing(6)

        # Switch between empty and populated states
        self.stack = QStackedWidget()

        # -----------------------------------------
        # Empty state
        # -----------------------------------------

        self.empty_state = QWidget()
        self.empty_state.setObjectName("EmptyDropZone")

        self.empty_layout = QVBoxLayout(
            self.empty_state
        )

        self.empty_layout.setContentsMargins(8, 8, 8, 8)
        self.empty_layout.setSpacing(5)

        plus = QLabel("+")

        plus.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        plus.setFixedSize(34, 34)

        plus.setStyleSheet("""
            background: rgba(255, 255, 255, 18);
            border: 1px solid rgba(255, 255, 255, 45);
            border-radius: 11px;
            font-size: 24px;
            font-weight: 300;
        """)

        self.drop_title = QLabel("Drop files here")

        self.drop_title.setStyleSheet("""
            font-size: 15px;
            font-weight: 600;
        """)

        self.drop_subtitle = QLabel(
            "Your temporary workspace"
        )

        self.drop_subtitle.setStyleSheet("""
            color: #AAA6B5;
            font-size: 11px;
        """)

        self.empty_layout.addStretch()

        for widget in [
            plus,
            self.drop_title,
            self.drop_subtitle
        ]:
            self.empty_layout.addWidget(
                widget,
                alignment=Qt.AlignmentFlag.AlignHCenter
            )

        self.empty_layout.addStretch()

        self.reset_drop_style()

        # -----------------------------------------
        # Populated state
        # -----------------------------------------

        self.file_list = ShelfList()

        self.file_list.setViewMode(
            QListView.ViewMode.IconMode
        )

        self.file_list.setFlow(
            QListView.Flow.LeftToRight
        )

        self.file_list.setWrapping(False)

        self.file_list.setMovement(
            QListView.Movement.Static
        )

        self.file_list.setIconSize(QSize(60, 48))
        self.file_list.setGridSize(QSize(100, 88))
        self.file_list.setSpacing(5)

        self.file_list.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.file_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.file_list.setAcceptDrops(False)
        self.file_list.viewport().setAcceptDrops(False)

        self.stack.addWidget(self.empty_state)
        self.stack.addWidget(self.file_list)

        body_layout.addWidget(self.stack)

        layout.addWidget(self.body, 1)

        # Right-click file options
        self.file_list.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.file_list.customContextMenuRequested.connect(
            self.show_item_menu
        )

    # -----------------------------------------
    # Floating Manage menu
    # -----------------------------------------

    def create_menu(self):

        menu = QMenu(self)

        menu.setStyleSheet("""
            QMenu {
                background-color: #292731;
                color: #F5F4F7;
                border: 1px solid #55515F;
                border-radius: 12px;
                padding: 7px;
            }

            QMenu::item {
                padding: 9px 24px;
                border-radius: 6px;
                font-size: 12px;
            }

            QMenu::item:selected {
                background: #45434F;
            }

            QMenu::separator {
                height: 1px;
                background: #484550;
                margin: 5px 8px;
            }
        """)

        return menu

    def show_manage_menu(self):

        menu = self.create_menu()

        menu.addAction(
            "Open Shelf Folder",
            self.open_shelf_folder
        )

        menu.addAction(
            "Show All Items"
            if self.pinned_only
            else "Pinned Items",
            self.toggle_pinned_filter
        )

        menu.addAction(
            "Archive Screenshots",
            self.archive_screenshots
        )

        menu.addSeparator()

        settings = menu.addAction("Settings")
        settings.setEnabled(False)

        self.menu_open = True

        try:

            # Position menu outside the right
            # edge of the entire notch window.
            window = self.window()

            position = window.mapToGlobal(
                window.rect().topRight()
            )

            position.setX(position.x() + 8)
            position.setY(position.y() + 38)

            menu.exec(position)

        finally:

            self.menu_open = False

            if hasattr(window, "collapse_if_outside"):
                window.collapse_if_outside()

    # -----------------------------------------
    # File context menu
    # -----------------------------------------

    def show_item_menu(self, position):

        item = self.file_list.itemAt(position)

        if not item:
            return

        data = item.data(Qt.ItemDataRole.UserRole)

        menu = self.create_menu()

        menu.addAction(
            "Unpin" if data["pinned"] else "Pin",
            lambda: self.pin_item(data["id"])
        )

        menu.addAction(
            "Open File",
            lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(data["path"])
            )
        )

        menu.addSeparator()

        menu.addAction(
            "Remove from Shelf",
            lambda: self.remove_item(data["id"])
        )

        self.menu_open = True

        try:

            menu.exec(
                self.file_list.viewport().mapToGlobal(
                    position
                )
            )

        finally:

            self.menu_open = False

            window = self.window()

            if hasattr(window, "collapse_if_outside"):
                window.collapse_if_outside()

    # -----------------------------------------
    # Manage actions
    # -----------------------------------------

    def open_shelf_folder(self):

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(self.manager.base_dir)
            )
        )

    def toggle_pinned_filter(self):

        self.pinned_only = not self.pinned_only
        self.refresh()

    def archive_screenshots(self):

        try:

            for item in self.manager.get_items():

                if (
                    item["type"] == "screenshot"
                    and not item["pinned"]
                ):
                    self.manager.archive_screenshot(
                        item["id"]
                    )

        except Exception as error:

            QMessageBox.warning(
                self, "Shelf", str(error)
            )

        self.refresh()

    def pin_item(self, item_id):

        self.manager.toggle_pin(item_id)
        self.refresh()

    def remove_item(self, item_id):

        try:
            self.manager.remove_item(item_id)

        except Exception as error:

            QMessageBox.warning(
                self, "Shelf", str(error)
            )

        self.refresh()

    # -----------------------------------------
    # Refresh file previews
    # -----------------------------------------

    def refresh(self):

        self.file_list.clear()

        items = [
            item for item in self.manager.get_items()
            if Path(item["path"]).is_file()
        ]

        self.count.setText(f"{len(items)} items")

        if self.pinned_only:

            items = [
                item for item in items
                if item["pinned"]
            ]

        for data in items:

            path = Path(data["path"])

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

        if items:

            self.stack.setCurrentWidget(
                self.file_list
            )

        else:

            self.drop_title.setText(
                "No pinned items"
                if self.pinned_only
                else "Drop files here"
            )

            self.stack.setCurrentWidget(
                self.empty_state
            )

    # -----------------------------------------
    # Drop zone appearance
    # -----------------------------------------

    def reset_drop_style(self):

        self.empty_state.setStyleSheet("""
            QWidget#EmptyDropZone {
                background: rgba(255, 255, 255, 5);
                border: 1px dashed #666270;
                border-radius: 17px;
            }
        """)

    def active_drop_style(self):

        self.empty_state.setStyleSheet("""
            QWidget#EmptyDropZone {
                background: rgba(181, 233, 226, 18);
                border: 1px solid #B5E9E2;
                border-radius: 17px;
            }
        """)

    # -----------------------------------------
    # File drag and drop
    # -----------------------------------------

    def dragEnterEvent(self, event):

        if event.mimeData().hasUrls():

            event.setDropAction(
                Qt.DropAction.CopyAction
            )

            event.accept()

            self.stack.setCurrentWidget(
                self.empty_state
            )

            self.drop_title.setText(
                "Release to add to Shelf"
            )

            self.active_drop_style()

        else:

            event.ignore()

    def dragMoveEvent(self, event):

        if event.mimeData().hasUrls():

            event.setDropAction(
                Qt.DropAction.CopyAction
            )

            event.accept()

    def dragLeaveEvent(self, event):

        self.reset_drop_style()
        self.refresh()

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

        self.pinned_only = False

        self.reset_drop_style()
        self.refresh()

        event.setDropAction(
            Qt.DropAction.CopyAction
        )

        event.accept()
