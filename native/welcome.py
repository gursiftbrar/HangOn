from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox


def show_welcome(setup):

    if setup.settings.value(
        "onboarding_completed",
        False,
        type=bool
    ):
        return

    dialog = QMessageBox()

    dialog.setWindowTitle("Welcome to HangOn")

    dialog.setIcon(
        QMessageBox.Icon.Information
    )

    dialog.setAttribute(
        Qt.WidgetAttribute.WA_QuitOnClose,
        False
    )

    dialog.setText("Keep your screenshots within reach.")

    dialog.setInformativeText(
        "HangOn can automatically store your screenshots "
        "in the Shelf and copy them to your clipboard.\n\n"
        "Unpinned files are moved to Trash after 72 hours.\n\n"
        "Enabling this feature changes your Mac's screenshot "
        "and screen recording save location while HangOn runs. "
        "You can disable it at any time."
    )

    enable = dialog.addButton(
        "Enable Screenshot Capture",
        QMessageBox.ButtonRole.AcceptRole
    )

    skip = dialog.addButton(
        "Not Now",
        QMessageBox.ButtonRole.RejectRole
    )

    dialog.setDefaultButton(skip)
    dialog.setEscapeButton(skip)

    dialog.exec()

    if dialog.clickedButton() == enable:

        try:

            setup.enable()

        except Exception as error:

            QMessageBox.critical(
                None,
                "Screenshot Setup Failed",
                str(error)
            )

            return

    setup.settings.setValue(
        "onboarding_completed",
        True
    )

    setup.settings.sync()