
import json
import shutil
import uuid
import hashlib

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

    def file_hash(self, path):

        sha256 = hashlib.sha256()

        with open(path, "rb") as file:
            for chunk in iter(
                lambda: file.read(65536), b""
            ):
                sha256.update(chunk)

        return sha256.hexdigest()

    def find_duplicate(self, source):

        source = Path(source)

        if not source.is_file():
            return None

        source_size = source.stat().st_size
        source_hash = None

        for item in self.get_visible_items():

            existing = Path(item["path"])

            if not existing.is_file():
                continue

            # Check for matching filenames.
            if item["name"].casefold() == source.name.casefold():
                return item

            # Different file sizes cannot be identical.
            if existing.stat().st_size != source_size:
                continue

            # Check for identical file contents.
            if source_hash is None:
                source_hash = self.file_hash(source)

            if self.file_hash(existing) == source_hash:
                return item

        return None

    def unique_name(self, filename):

        existing_names = {
            item["name"].casefold()
            for item in self.items
        }

        if filename.casefold() not in existing_names:
            return filename

        path = Path(filename)

        counter = 1

        while True:

            new_name = (
                f"{path.stem} ({counter}){path.suffix}"
            )

            if new_name.casefold() not in existing_names:
                return new_name

            counter += 1

    def add_file(
        self,
        source,
        screenshot=False,
        move=False,
        name=None,
        replace_id=None
    ):

        source = Path(source).expanduser().absolute()

        if not source.is_file():
            return None

        # Prevent moving files already stored inside HangOn.
        if move and source.resolve().is_relative_to(
            self.base_dir.resolve()
        ):
            return None

        if move and source.is_symlink():
            raise ValueError("Cannot move a symbolic link.")

        existing = (
            self.get_item(replace_id)
            if replace_id
            else None
        )

        filename = name or source.name
        item_id = uuid.uuid4().hex

        destination_dir = (
            self.screenshots_dir
            if screenshot
            else self.files_dir
        )

        # Give each file its own storage directory.
        item_directory = destination_dir / item_id

        item_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        destination = item_directory / filename

        previous_items = self.items.copy()

        try:

            # Safely store the incoming file first.
            shutil.copy2(source, destination)

            # Verify the file before removing the original.
            if move:
                if self.file_hash(source) != self.file_hash(destination):
                    raise IOError("File verification failed.")

            item = {
                "id": item_id,
                "name": filename,
                "path": str(destination),
                "original_path": str(source),
                "type": "screenshot" if screenshot else "file",
                "extension": source.suffix.lower(),
                "size": destination.stat().st_size,
                "created_at": datetime.now().isoformat(),
                "pinned": existing["pinned"] if existing else False,
                "used": False
            }

            if existing:
                self.items.remove(existing)

            self.items.insert(0, item)

            # Save metadata before removing any original files.
            self.save_items()

        except Exception:

            self.items = previous_items

            if destination.exists():
                destination.unlink()

            raise

        warnings = []

        # Remove the original only after successful storage.
        if move:
            try:
                send2trash(str(source))
            except Exception:
                warnings.append(
                    "File saved, but the original could not be removed."
                )

        # Remove the replaced Shelf file safely.
        if existing:

            old_path = Path(existing["path"]).resolve()

            if (
                old_path.exists()
                and old_path.is_relative_to(
                    self.base_dir.resolve()
                )
            ):
                try:
                    send2trash(str(old_path))
                except Exception:
                    warnings.append(
                        "The previous file could not be removed."
                    )

        if warnings:
            return {
                **item,
                "warning": " ".join(warnings)
            }

        return item

    def cleanup_expired_items(self):

        cutoff = datetime.now().timestamp() - (72 * 60 * 60)

        removed = 0
        errors = []

        for item in self.items.copy():

            # Protect pinned files.
            if item.get("pinned", False):
                continue

            try:

                created = datetime.fromisoformat(
                    item.get("used_at") or item["created_at"]
                )

                if created.timestamp() <= cutoff:

                    if self.remove_item(item["id"]):
                        removed += 1

            except Exception as error:

                errors.append(
                    f'{item["name"]}: {error}'
                )

        return removed, errors

    def remove_missing_items(self):

        previous_items = self.items.copy()

        self.items = [
            item for item in self.items
            if Path(item["path"]).exists()
        ]

        if len(previous_items) == len(self.items):
            return False

        try:
            self.save_items()
        except Exception:
            self.items = previous_items
            raise

        return True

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

    def get_visible_items(self):

        return [
            item
            for item in self.items
            if not (
                item["type"] == "screenshot"
                and item.get("used", False)
                and not item.get("pinned", False)
            )
        ]

    def toggle_pin(self, item_id):

        item = self.get_item(item_id)

        if item:
            item["pinned"] = not item["pinned"]
            self.save_items()

    def mark_used(self, item_id):

        item = self.get_item(item_id)

        if item:

            item["used"] = True

            item["used_at"] = datetime.now().isoformat()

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
