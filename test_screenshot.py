
from PySide6.QtCore import QCoreApplication

from services.shelf_manager import ShelfManager
from services.screenshot_manager import ScreenshotManager


app = QCoreApplication([])

manager = ShelfManager()

watcher = ScreenshotManager(manager)

watcher.screenshot_received.connect(
    lambda name: print("Saved to Shelf:", name)
)

watcher.screenshot_error.connect(
    lambda error: print("Error:", error)
)

print("Watching for screenshots...")

app.exec()
