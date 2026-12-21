import os
import sys

from pathlib import Path

from PySide6.QtCore import Qt, Signal, QFile, QIODevice, QUrl
from PySide6.QtGui import QColor
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView


from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from PySide6.QtCore import QCoreApplication


class HangOnWebView(QWebEngineView):

    fileDragStarted = Signal()
    fileDragEnded = Signal()
    filesDropped = Signal(list)

    def __init__(self, bridge, parent=None):

        super().__init__(parent)

        self.bridge = bridge

        self.setAcceptDrops(True)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.setStyleSheet("background: transparent;")

        self.page().setBackgroundColor(
            QColor(0, 0, 0, 0)
        )

        self.channel = QWebChannel(self)

        self.channel.registerObject(
            "hangon",
            self.bridge
        )

        self.page().setWebChannel(self.channel)

        self.loadFinished.connect(
            self.initialize_bridge
        )

        if (
            os.environ.get("HANGON_DEV") == "1"
            and not getattr(sys, "frozen", False)
        ):

            self.load(
                QUrl("http://localhost:5173")
            )

        else:

            frontend_dir = (
                Path(__file__).resolve().parents[1]
                / "frontend"
                / "dist"
            )

            handler = partial(
                SimpleHTTPRequestHandler,
                directory=str(frontend_dir)
            )

            self.frontend_server = ThreadingHTTPServer(
                ("127.0.0.1", 0),
                handler
            )

            self.server_thread = Thread(
                target=self.frontend_server.serve_forever,
                daemon=True
            )

            self.server_thread.start()

            port = self.frontend_server.server_address[1]

            QCoreApplication.instance().aboutToQuit.connect(
                self.stop_frontend_server
            )

            self.load(
                QUrl(f"http://127.0.0.1:{port}/")
            )

    def stop_frontend_server(self):

        if hasattr(self, "frontend_server"):

            self.frontend_server.shutdown()
            self.frontend_server.server_close()
            
    def initialize_bridge(self, success):

        if not success:
            print("Could not load React frontend")
            return

        script_file = QFile(
            ":/qtwebchannel/qwebchannel.js"
        )

        if not script_file.open(
            QIODevice.OpenModeFlag.ReadOnly
        ):
            print("Could not load QWebChannel script")
            return

        script = bytes(
            script_file.readAll()
        ).decode("utf-8")

        script_file.close()

        script += """
            new QWebChannel(
                qt.webChannelTransport,
                function(channel) {
                    window.hangonBridge =
                        channel.objects.hangon;

                    window.dispatchEvent(
                        new Event("hangon-ready")
                    );
                }
            );
        """

        self.page().runJavaScript(script)

    def notify_frontend(self, event_name):

        self.page().runJavaScript(
            f'window.dispatchEvent(new Event("{event_name}"));'
        )

    def local_files(self, event):

        return [
            url.toLocalFile()
            for url in event.mimeData().urls()
            if url.isLocalFile()
        ]

    def dragEnterEvent(self, event):

        if self.local_files(event):

            event.setDropAction(
                Qt.DropAction.CopyAction
            )

            event.accept()

            self.fileDragStarted.emit()

        else:
            event.ignore()

    def dragMoveEvent(self, event):

        if self.local_files(event):

            event.setDropAction(
                Qt.DropAction.CopyAction
            )

            event.accept()

        else:
            event.ignore()

    def dragLeaveEvent(self, event):

        self.fileDragEnded.emit()
        event.accept()

    def dropEvent(self, event):

        paths = self.local_files(event)

        if not paths:
            event.ignore()
            return

        self.filesDropped.emit(paths)

        event.setDropAction(
            Qt.DropAction.CopyAction
        )

        event.accept()
