
import json

from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl


class HangOnBridge(QObject):

    shelfChanged = Signal(str)
    itemReceived = Signal(str)
    errorOccurred = Signal(str)

    def __init__(self, shelf_manager):

        super().__init__()

        self.manager = shelf_manager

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
