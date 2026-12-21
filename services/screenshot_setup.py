import subprocess

from pathlib import Path
from PySide6.QtCore import QSettings


class ScreenshotSetup:

    def __init__(self):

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

        self.settings = QSettings(
            "HangOn",
            "ScreenshotCapture"
        )

    def current_location(self):

        result = subprocess.run(
            [
                "/usr/bin/defaults",
                "read",
                "com.apple.screencapture",
                "location"
            ],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            return result.stdout.strip()

        if "does not exist" in result.stderr.lower():
            return None

        raise RuntimeError(result.stderr.strip())

    def is_redirected(self):

        location = self.current_location()

        if location is None:
            return False

        return (
            Path(location).expanduser().resolve()
            == self.incoming_dir.resolve()
        )

    def is_enabled(self):

        return self.settings.value(
            "enabled",
            False,
            type=bool
        )

    def enable(self):

        if not self.is_redirected():

            previous = self.current_location()

            self.settings.setValue(
                "previous_location",
                previous or ""
            )

            self.settings.setValue(
                "has_previous_location",
                previous is not None
            )

            self.settings.sync()

            subprocess.run(
                [
                    "/usr/bin/defaults",
                    "write",
                    "com.apple.screencapture",
                    "location",
                    "-string",
                    str(self.incoming_dir)
                ],
                check=True
            )


        self.settings.setValue("enabled", True)

        self.settings.sync()

    def restore_location(self):

        # Respect any location manually changed by the user.
        if not self.is_redirected():
            return

        has_previous = self.settings.value(
            "has_previous_location",
            False,
            type=bool
        )

        if has_previous:

            previous = self.settings.value(
                "previous_location",
                "",
                type=str
            )

            subprocess.run(
                [
                    "/usr/bin/defaults",
                    "write",
                    "com.apple.screencapture",
                    "location",
                    "-string",
                    previous
                ],
                check=True
            )

        else:

            subprocess.run(
                [
                    "/usr/bin/defaults",
                    "delete",
                    "com.apple.screencapture",
                    "location"
                ],
                check=True
            )

    def disable(self):

            self.restore_location()

            self.settings.setValue(
                "enabled",
                False
            )

            self.settings.sync()

    def restore_on_quit(self):

        try:

            if self.is_enabled():
                self.restore_location()

        except Exception as error:

            print("Screenshot restoration failed:", error)
        