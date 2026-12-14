
import json
import shutil
import uuid

from pathlib import Path
from datetime import datetime
from send2trash import send2trash


class ShelfManager:

    def __init__(self):

        self.base_dir = (
            Path.home()
            / "Library"
            / "Application Support"
            / "HangOn"
            / "shelf"
        )

        self.files_dir = self.base_dir / "files"
        self.screenshots_dir = self.base_dir / "screenshots"
        self.metadata_file = self.base_dir / "metadata.json"

        self.archive_dir = (
            Path.home() / "Pictures" / "Screenshots"
        )

        self.files_dir.mkdir(parents=True, exist_ok=True)
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

        self.items = self.load_items()

    def load_items(self):

        if self.metadata_file.exists():
            with open(self.metadata_file, "r") as file:
                return json.load(file)

        return []

    def save_items(self):

        temporary = self.metadata_file.with_suffix(".tmp")

        with open(temporary, "w") as file:
            json.dump(self.items, file, indent=4)

        temporary.replace(self.metadata_file)

    def add_file(self, source, screenshot=False):

        source = Path(source).resolve()

        if not source.is_file():
            return None

        item_id = uuid.uuid4().hex

        destination_dir = (
            self.screenshots_dir
            if screenshot
            else self.files_dir
        )

        destination = (
            destination_dir
            / f"{item_id}_{source.name}"
        )

        # Preserve the original file
        shutil.copy2(source, destination)

        item = {
            "id": item_id,
            "name": source.name,
            "path": str(destination),
            "original_path": str(source),
            "type": "screenshot" if screenshot else "file",
            "extension": source.suffix.lower(),
            "size": destination.stat().st_size,
            "created_at": datetime.now().isoformat(),
            "pinned": False,
            "used": False
        }

        self.items.insert(0, item)
        self.save_items()

        return item

    def get_items(self):

        return self.items.copy()

    def get_item(self, item_id):

        return next(
            (
                item for item in self.items
                if item["id"] == item_id
            ),
            None
        )

    def toggle_pin(self, item_id):

        item = self.get_item(item_id)

        if item:
            item["pinned"] = not item["pinned"]
            self.save_items()

    def mark_used(self, item_id):

        item = self.get_item(item_id)

        if item:
            item["used"] = True
            self.save_items()

    def remove_item(self, item_id):

        item = self.get_item(item_id)

        if not item:
            return False

        path = Path(item["path"]).resolve()

        # Never delete files outside HangOn storage
        if not path.is_relative_to(
            self.base_dir.resolve()
        ):
            return False

        if path.exists():
            send2trash(str(path))

        self.items.remove(item)
        self.save_items()

        return True

    def archive_screenshot(self, item_id):

        item = self.get_item(item_id)

        if not item or item["type"] != "screenshot":
            return None

        source = Path(item["path"])

        if not source.is_file():
            return None

        destination = self.archive_dir / item["name"]

        # Avoid overwriting an existing screenshot
        if destination.exists():
            destination = self.archive_dir / (
                f"{item_id[:8]}_{item['name']}"
            )

        shutil.move(str(source), str(destination))

        self.items.remove(item)
        self.save_items()

        return destination
