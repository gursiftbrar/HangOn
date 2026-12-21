
import time
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QImage


class ScreenshotManager(QObject):

    screenshot_received = Signal(str)
    screenshot_error = Signal(str)

    def __init__(self, shelf_manager, parent=None):

        super().__init__(parent)

        self.shelf_manager = shelf_manager

        self.incoming_dir = (
            Path.home()
            / "Library"
            / "Application Support"
            / "HangOn"
            / "incoming"
        )
        
        self.incoming_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.processed = set()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.scan)
        self.timer.start(750)

    def scan(self):

        for path in self.incoming_dir.iterdir():

            if not path.is_file():
                continue

            if path.suffix.lower() not in {
                ".png", ".jpg", ".jpeg",
                ".heic", ".tiff", ".pdf"
            }:
                continue

            try:

                stat = path.stat()

                # Wait until macOS finishes writing.
                if time.time() - stat.st_mtime < 1.5:
                    continue

                key = (
                    str(path),
                    stat.st_mtime_ns,
                    stat.st_size
                )

                if key in self.processed:
                    continue

                if stat.st_size == 0:
                    continue

                existing = next(
                    (
                        item
                        for item in self.shelf_manager.get_items()
                        if item["original_path"] == str(path)
                        and Path(item["path"]).is_file()
                        and item["size"] == stat.st_size
                    ),
                    None
                )

                if existing:
                    item = existing
                else:
                    item = self.shelf_manager.add_file(
                        path,
                        screenshot=True
                    )

                if item and Path(item["path"]).is_file():

                    # Remove the incoming copy only after
                    # storage and metadata have succeeded.
                    path.unlink()

                    self.processed.add(key)

                    # Automatically copy the screenshot to the clipboard.
                    image = QImage(str(item["path"]))

                    if not image.isNull():
                        app = QGuiApplication.instance()

                        if isinstance(app, QGuiApplication):
                            app.clipboard().setImage(image)

                    self.screenshot_received.emit(
                        item["name"]
                    )

            except Exception as error:

                self.screenshot_error.emit(str(error))
