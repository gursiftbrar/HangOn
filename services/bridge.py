
import json

from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot, QUrl, QMimeData, Qt
from PySide6.QtGui import QDesktopServices, QDrag


class HangOnBridge(QObject):

    shelfChanged = Signal(str)
    itemReceived = Signal(str)
    errorOccurred = Signal(str)

    def __init__(self, shelf_manager, drag_source):

        super().__init__()

        self.manager = shelf_manager
        self.drag_source = drag_source

    @Slot(result=str)
    def getItems(self):

        return json.dumps(
            self.manager.get_items()
        )

    def refresh(self):

        self.shelfChanged.emit(
            self.getItems()
        )

    def add_native_file(self, path):

        try:

            item = self.manager.add_file(path)

            if item:
                self.refresh()

                self.itemReceived.emit(
                    item["name"]
                )

                return True

        except Exception as error:

            self.errorOccurred.emit(str(error))

        return False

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

            mime_data = QMimeData()

            mime_data.setUrls([
                QUrl.fromLocalFile(str(path.resolve()))
            ])

            drag = QDrag(self.drag_source)
            drag.setMimeData(mime_data)

            drag.exec(Qt.DropAction.CopyAction)

        except Exception as error:

            self.errorOccurred.emit(str(error))
