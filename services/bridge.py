
import json

from os import path
from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot, QUrl, QMimeData, Qt, QTimer
from PySide6.QtGui import QDesktopServices, QDrag
from PySide6.QtWidgets import QMessageBox
from PySide6.QtGui import QDesktopServices, QDrag, QCursor
from native.screenshot_drag import ScreenshotDragController
from PySide6.QtCore import QCoreApplication

class HangOnBridge(QObject):

    shelfChanged = Signal(str)
    itemReceived = Signal(str)
    errorOccurred = Signal(str)

    def __init__(self, shelf_manager, drag_source):

        super().__init__()

        self.manager = shelf_manager
        self.drag_source = drag_source

        self.screenshot_drag = ScreenshotDragController(
            self.drag_source
        )

        QCoreApplication.instance().aboutToQuit.connect(
            self.screenshot_drag.close
        )
        # Synchronize Shelf metadata with stored files.
        self.sync_timer = QTimer(self)
        self.sync_timer.timeout.connect(self.sync_shelf)
        self.sync_timer.start(1000)  # Sync every 1 second

        # Check for expired files every 30 minutes.
        self.cleanup_timer = QTimer(self)

        self.cleanup_timer.timeout.connect(
            self.cleanup_shelf
        )

        self.cleanup_timer.start(30 * 60 * 1000)

        # Check for expired files when HangOn starts.
        QTimer.singleShot(0, self.cleanup_shelf)


    @Slot(result=str)
    def getItems(self):

        return json.dumps(
            self.manager.get_visible_items()
        )

    def cleanup_shelf(self):

        try:

            removed, errors = (
                self.manager.cleanup_expired_items()
            )

            if removed:

                self.refresh()

                print(f"Shelf cleanup: {removed} expired files removed.")

            for error in errors:

                self.errorOccurred.emit(error)

        except Exception as error:

            self.errorOccurred.emit(str(error))

    def sync_shelf(self):

        try:

            if self.manager.remove_missing_items():
                self.refresh()

        except Exception as error:

            self.errorOccurred.emit(str(error))

    def refresh(self):

        self.shelfChanged.emit(
            self.getItems()
        )

    def confirm_duplicate(self, source, existing):

        dialog = QMessageBox(self.drag_source)

        dialog.setAttribute(
            Qt.WidgetAttribute.WA_QuitOnClose,
            False
        )

        dialog.setWindowTitle("File Already Exists")
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setTextFormat(Qt.TextFormat.PlainText)

        dialog.setText(
            f'"{Path(source).name}" conflicts with '
            f'"{existing["name"]}" in your Shelf.'
        )

        dialog.setInformativeText(
            "Would you like to replace it or keep both files?"
        )

        replace = dialog.addButton(
            "Replace",
            QMessageBox.ButtonRole.DestructiveRole
        )

        rename = dialog.addButton(
            "Rename & Keep Both",
            QMessageBox.ButtonRole.AcceptRole
        )

        cancel = dialog.addButton(
            QMessageBox.StandardButton.Cancel
        )

        dialog.setDefaultButton(cancel)
        dialog.setEscapeButton(cancel)

        dialog.exec()

        clicked = dialog.clickedButton()

        if clicked == replace:
            return "replace"

        if clicked == rename:
            return "rename"

        return "cancel"

    def add_native_file(self, path):

        try:

            source = Path(path)

            if not source.is_file():
                return False

            # Ignore files dragged back into the same Shelf.
            if source.resolve().is_relative_to(
                self.manager.base_dir.resolve()
            ):
                return False

            existing = self.manager.find_duplicate(source)

            filename = source.name
            replace_id = None

            if existing:

                decision = self.confirm_duplicate(
                    source,
                    existing
                )

                if decision == "cancel":
                    return False

                elif decision == "rename":

                    filename = self.manager.unique_name(
                        source.name
                    )

                elif decision == "replace":

                    replace_id = existing["id"]
                    filename = existing["name"]

                else:
                    return False

            item = self.manager.add_file(
                source,
                move=True,
                name=filename,
                replace_id=replace_id
            )

            if item:

                self.refresh()

                self.itemReceived.emit(
                    item["name"]
                )

                if item.get("warning"):
                    self.errorOccurred.emit(
                        item["warning"]
                    )

                return True

        except Exception as error:

            self.errorOccurred.emit(str(error))

        return False

    def remove_missing_item(self, item_id):

        item = self.manager.get_item(item_id)

        if not item:
            return

        path = Path(item["path"])

        print(f"Outgoing file: {path}")
        print(f"File exists: {path.exists()}")

        if not path.exists():

            if self.manager.remove_item(item_id):
                self.refresh()


    @Slot(str)
    def removeItem(self, item_id):

        try:

            self.manager.remove_item(item_id)
            self.refresh()

        except Exception as error:

            self.errorOccurred.emit(str(error))

    @Slot(str)
    def togglePin(self, item_id):

        self.manager.toggle_pin(item_id)
        self.refresh()

    @Slot()
    def openShelfFolder(self):

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(self.manager.base_dir)
            )
        )

    def finish_screenshot_drag(self, item_id, successful):

        if not successful:
            return

        try:

            item = self.manager.get_item(item_id)

            if not item:
                return

            if not item.get("pinned", False):

                self.manager.mark_used(item_id)

                self.refresh()

        except Exception as error:

            self.errorOccurred.emit(str(error))

    @Slot(str)
    def startFileDrag(self, item_id):

        try:

            item = next(
                (
                    item
                    for item in self.manager.get_items()
                    if item["id"] == item_id
                ),
                None
            )

            if not item:
                return

            path = Path(item["path"])

            if not path.is_file():
                return

            # Use native macOS dragging for screenshots.
            if item["type"] == "screenshot":

                started = self.screenshot_drag.start(
                    path,
                    lambda successful: self.finish_screenshot_drag(
                        item_id,
                        successful
                    )
                )

                if started:
                    return

                print("Native drag unavailable; using Qt fallback.")
            
            mime_data = QMimeData()

            mime_data.setUrls([
                QUrl.fromLocalFile(str(path.resolve()))
            ])

            drag = QDrag(self.drag_source)
            drag.setMimeData(mime_data)

            default_action = (
                Qt.DropAction.CopyAction
                if item["type"] == "screenshot"
                else Qt.DropAction.MoveAction
            )

            result = drag.exec(
                Qt.DropAction.CopyAction
                | Qt.DropAction.MoveAction,
                default_action
            )
            print("Drag result:", result)
            print("File type:", item["type"])
            print("Pinned:", item.get("pinned", False))

            # Remove from Shelf after a successful move.
            if (
                result == Qt.DropAction.MoveAction
                or not path.exists()
            ):

                if self.manager.remove_item(item_id):
                    self.refresh()
            else:
                # Hide successfully copied, unpinned screenshots.
                if (
                    result == Qt.DropAction.CopyAction
                    and item["type"] == "screenshot"
                    and not item.get("pinned", False)
                    and not self.drag_source.geometry().contains(
                        QCursor.pos()
                    )
                ):
                    self.manager.mark_used(item_id)
                    self.refresh()

                QTimer.singleShot(
                    500,
                    lambda: self.remove_missing_item(item_id)
                )

                QTimer.singleShot(
                    1500,
                    lambda: self.remove_missing_item(item_id)
                )

        except Exception as error:

            self.errorOccurred.emit(str(error))
