
import objc

from AppKit import NSStatusWindowLevel

from PySide6.QtWidgets import (
    QWidget,
    QApplication,
    QLabel,
    QPushButton,
    QHBoxLayout
)

from PySide6.QtCore import (
    Qt,
    QRect,
    QTimer,
    QPropertyAnimation,
    QEasingCurve, QBuffer, QByteArray, QIODevice, QSize, Slot
)

from PySide6.QtGui import (
    QPainter,
    QColor,
    QPainterPath,
    QCursor, QLinearGradient, QImageReader, QPixmap, QIcon, QPen
)

from native.pomodoro import PomodoroWidget
from native.webview import HangOnWebView

from services.shelf_manager import ShelfManager
from services.screenshot_manager import ScreenshotManager
from services.bridge import HangOnBridge


class ShelfBridge(HangOnBridge):
    @Slot(str, result=str)
    def getThumbnail(self, item_id):
        import base64
        from pathlib import Path
        try:
            item = self.manager.get_item(item_id)
            if not item:
                return ""
            path = Path(item["path"]).resolve()
            if not path.is_relative_to(self.manager.base_dir.resolve()):
                return ""
            if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".heic", ".tiff", ".bmp"}:
                return ""
            reader = QImageReader(str(path))
            reader.setAutoTransform(True)
            size = reader.size()
            if not size.isValid():
                return ""
            reader.setScaledSize(size.scaled(QSize(220, 120), Qt.AspectRatioMode.KeepAspectRatio))
            img = reader.read()
            if img.isNull():
                return ""
            data = QByteArray()
            buffer = QBuffer(data)
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            if not img.save(buffer, "PNG"):
                return ""
            return "data:image/png;base64," + base64.b64encode(bytes(data)).decode("ascii")
        except Exception as error:
            print("Thumbnail error:", error)
            return ""


class Notch(QWidget):

    def __init__(self):

        super().__init__()

        self.collapsed_width = 180
        self.collapsed_height = 32

        self.confirmation_width = 450

        self.shelf_width = 480
        self.shelf_body_height = 220
        self.drag_height = 42

        self.widget_sizes = {
            "pomodoro": (420, 420),
            "shelf": (480, 268)
        }

        self.current_widget = "shelf"
        self._shelf_shape = True

        self.state = "collapsed"

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
            | Qt.WindowType.BypassWindowManagerHint
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow,
            True
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_ShowWithoutActivating,
            True
        )

        self.setAcceptDrops(True)

        self.screen = QApplication.primaryScreen().geometry()

        # ---------------------------------
        # Shared storage backend
        # ---------------------------------

        self.manager = ShelfManager()

        self.bridge = ShelfBridge(self.manager, self)

        self.bridge.itemReceived.connect(
            self.on_item_received
        )

        self.bridge.errorOccurred.connect(
            lambda error: print("Shelf error:", error)
        )

        # ---------------------------------
        # Screenshot watcher
        # ---------------------------------

        self.screenshot_manager = ScreenshotManager(
            self.manager,
            self
        )

        self.screenshot_manager.screenshot_received.connect(
            self.on_screenshot_received
        )

        self.screenshot_manager.screenshot_error.connect(
            lambda error: print("Screenshot error:", error)
        )

        # ---------------------------------
        # Animation
        # ---------------------------------

        self.animation = QPropertyAnimation(
            self, b"geometry"
        )

        self.animation.setDuration(360)

        self.animation.setEasingCurve(
            QEasingCurve.Type.InOutCubic
)

        self.animation.finished.connect(
            self.on_animation_finished
        )

        self.animation.valueChanged.connect(
            lambda _: self.position_confirmation()
        )

        self.confirmation_timer = QTimer(self)

        self.confirmation_timer.setSingleShot(True)

        self.confirmation_timer.timeout.connect(
            self.collapse
        )

        self.drag_leave_timer = QTimer(self)
        self.drag_leave_timer.setSingleShot(True)

        self.drag_leave_timer.timeout.connect(
            self.check_drag_left
        )

        self.hover_timer = QTimer(self)

        self.hover_timer.timeout.connect(
            self.check_hover
        )

        self.hover_timer.start(50)
        # ---------------------------------
        # Native Pomodoro
        # ---------------------------------

        self.pomodoro = PomodoroWidget(self)

        self.pomodoro.hide()

        # ---------------------------------
        # React Shelf
        # ---------------------------------

        self.shelf = HangOnWebView(
            self.bridge,
            self
        )

        self.shelf.setGeometry(0, 0, 620, 230)
        self.shelf.hide()

        self.shelf.fileDragStarted.connect(
            self.expand_for_drop
        )

        self.shelf.fileDragEnded.connect(
            self.schedule_drag_leave
        )

        self.shelf.filesDropped.connect(
            self.receive_files
        )

        # ---------------------------------
        # Navigation
        # ---------------------------------

        self.navigation = QWidget(self)

        nav = QHBoxLayout(self.navigation)

        nav.setContentsMargins(0, 0, 0, 0)
        nav.setSpacing(10)

        self.buttons = {}

        for name in ["shelf"]:

            button = QPushButton()
            button.setFixedSize(40, 40)
            button.setToolTip(name.title())
            button.setAccessibleName(name.title())
            button.setCursor(Qt.CursorShape.PointingHandCursor)

            button.clicked.connect(
                lambda checked=False, n=name:
                    self.switch_widget(n)
            )

            nav.addWidget(button)

            self.buttons[name] = button

        self.navigation.hide()

        # ---------------------------------
        # Compact notification
        # ---------------------------------

        self.compact_title = QLabel("Shelf", self)

        self.compact_title.setStyleSheet("""
            color: white;
            background: transparent;
            font-size: 12px;
            font-weight: 500;
        """)

        self.compact_count = QLabel(self)

        self.compact_count.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.compact_count.setStyleSheet("""
            color: white;
            background: transparent;
            border: 1px solid #41D65F;
            border-radius: 10px;
            font-size: 9px;
        """)

        self.compact_title.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )

        self.compact_count.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )

        self.compact_title.hide()
        self.compact_count.hide()

        self.confirmation_label = QLabel(
            "✓ Saved to Shelf",
            self
        )

        self.confirmation_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.confirmation_label.setStyleSheet("""
            color: #B5E9E2;
            background: transparent;
            font-size: 10px;
            font-weight: 600;
        """)

        self.count_label = QLabel(self)

        self.count_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.count_label.setStyleSheet("""
            color: #EEEEEE;
            background: transparent;
            font-size: 10px;
        """)

        self.confirmation_label.hide()
        self.count_label.hide()

        self.setGeometry(
            self.centered_geometry(
                self.collapsed_width,
                self.collapsed_height
            )
        )

        self.update_navigation()

        self.animation.valueChanged.connect(
            self.update_content_geometry
        )

    # ---------------------------------
    # Native window positioning
    # ---------------------------------

    def centered_geometry(self, width, height):

        x = self.screen.x() + (
            self.screen.width() - width
        ) // 2

        return QRect(
            x,
            self.screen.y(),
            width,
            height
        )

    def showEvent(self, event):

        super().showEvent(event)

        native_view = objc.objc_object(
            c_void_p=int(self.winId())
        )

        native_window = native_view.window()

        native_window.setLevel_(NSStatusWindowLevel)

        native_window.setHidesOnDeactivate_(False)

        native_window.setHasShadow_(False)
        native_window.orderFrontRegardless()

    def check_hover(self):

        mouse_position = QCursor.pos()

        # Expand when the cursor enters the collapsed notch.
        if self.state == "collapsed":

            notch_geometry = self.centered_geometry(
                self.collapsed_width,
                self.collapsed_height
            )

            if notch_geometry.contains(mouse_position):
                self.expand()

        # Collapse when the cursor leaves the expanded Shelf.
        elif self.state == "expanded":

            shelf_geometry = self.centered_geometry(
                self.shelf_width,
                self.shelf_body_height
            )

            if not shelf_geometry.contains(mouse_position):
                self.collapse()
    # ---------------------------------
    # Notch background
    # ---------------------------------
    
    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setCompositionMode(
            QPainter.CompositionMode.CompositionMode_Source
        )

        painter.fillRect(
            self.rect(),
            Qt.GlobalColor.transparent
        )

        painter.setCompositionMode(
            QPainter.CompositionMode.CompositionMode_SourceOver
        )

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#000000"))

        w = self.width()
        h = self.height()

        if self._shelf_shape:
            body = min(h, self.shelf_body_height)
            radius = min(8, body / 2, w / 2)
        else:
            body = h
            radius = min(16, h / 2, w / 2)

        path = QPainterPath()

        path.moveTo(0, 0)
        path.lineTo(w, 0)
        path.lineTo(w, body - radius)
        path.quadTo(w, body, w - radius, body)
        path.lineTo(radius, body)
        path.quadTo(0, body, 0, body - radius)
        path.closeSubpath()

        painter.drawPath(path)

    # ---------------------------------
    # Animation
    # ---------------------------------

    def animate(self, width, height):
        self.animation.stop()
        self._shelf_shape = self.current_widget == "shelf" and self.state != "confirmation"
        self.animation.setDuration(360)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.animation.setStartValue(self.geometry())
        self.animation.setEndValue(self.centered_geometry(width, height))
        self.animation.start()
        self.update()

    def hide_content(self):

        self.shelf.hide()
        self.pomodoro.hide()
        self.navigation.hide()

        self.confirmation_label.hide()
        self.count_label.hide()

        self.compact_title.hide()
        self.compact_count.hide()

    def expand(self):

        self.confirmation_timer.stop()

        self.hide_content()

        self.state = "expanded"

        width, height = self.widget_sizes[
            self.current_widget
        ]

        self.animate(width, height)

    def collapse(self):

        self.confirmation_timer.stop()
        self.drag_leave_timer.stop()

        self.state = "collapsed"

        self.hide_content()

        self.animate(
            self.collapsed_width,
            self.collapsed_height
        )

    # ---------------------------------
    # Hover events
    # ---------------------------------

    def enterEvent(self, event):

        if self.state == "collapsed":
            self.expand()

    def leaveEvent(self, event):

        if self.state in (
            "confirmation", "dragging"
        ):
            return

        QTimer.singleShot(
            150,
            self.collapse_if_outside
        )

    def collapse_if_outside(self):

        if self.state != "expanded":
            return

        mouse_position = self.mapFromGlobal(QCursor.pos())

        if self.rect().contains(mouse_position):
            return

        self.collapse()

    # ---------------------------------
    # Widget navigation
    # ---------------------------------

    def switch_widget(self, name):

        self.current_widget = name

        self.update_navigation()

        self.expand()

    def update_navigation(self):
        for name, button in self.buttons.items():
            active = name == self.current_widget
            color = QColor("#B5E9E2" if active else "#A6A3B0")
            pix = QPixmap(22, 22)
            pix.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pix)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(color)
            pen.setWidthF(1.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            if name == "pomodoro":
                painter.drawEllipse(4, 5, 14, 14)
                painter.drawLine(11, 8, 11, 12)
                painter.drawLine(11, 12, 14, 14)
                painter.drawLine(9, 2, 13, 2)
            else:
                path = QPainterPath()
                path.moveTo(3, 6)
                path.lineTo(9, 6)
                path.lineTo(11, 9)
                path.lineTo(19, 9)
                path.lineTo(19, 18)
                path.lineTo(3, 18)
                path.closeSubpath()
                painter.drawPath(path)
            painter.end()
            button.setIcon(QIcon(pix))
            button.setIconSize(QSize(22, 22))
            background = "#35343F" if active else "#18171E"
            border = "rgba(181,233,226,90)" if active else "rgba(255,255,255,35)"
            button.setStyleSheet(f"""
                QPushButton {{ background: {background}; border: 1px solid {border}; border-radius: 20px; padding: 0; }}
                QPushButton:hover {{ background: #484650; }}
                QPushButton:pressed {{ background: #575561; }}
            """)

    def update_content_geometry(self, value=None):
        self.update()
        if self.state not in ("expanded", "dragging"):
            return
        w, h = self.width(), self.height()
        if self.current_widget == "shelf":
            # Keep WebEngine fixed-size and hidden until the native shape is ready.
            # Never resize the browser on every animation frame.
            return
        if w < 300 or h < 100:
            return
        self.pomodoro.setGeometry(15, 36, w-30, max(1, h-96))
        self.pomodoro.show()
        self.navigation.setGeometry((w-90)//2, h-50, 90, 40)
        self.navigation.hide()
        self.navigation.raise_()

    
    def on_animation_finished(self):

        if self.state == "dragging":

            self.compact_title.setGeometry(
                18, 10, 100, 22
            )

            self.compact_count.setGeometry(
                self.width() - 70,
                11,
                52,
                20
            )

            self.compact_title.show()
            self.compact_count.show()

            return

        if self.state != "expanded":
            return

        if self.current_widget == "shelf":

            self.shelf.setGeometry(
                0, 0, 480, 220
            )

            self.shelf.show()

            self.shelf.notify_frontend(
                "hangon-shelf-reveal"
            )

            self.navigation.setGeometry(
                (self.width() - 90) // 2,
                228,
                90,
                40
            )

            self.navigation.hide()
            self.navigation.raise_()

        else:

            self.update_content_geometry()


    # ---------------------------------
    # Screenshot confirmation
    # ---------------------------------

    def on_screenshot_received(self, name):

        print("Screenshot saved:", name)

        self.bridge.refresh()

        self.show_confirmation()

    def on_item_received(self, name):

        print("File saved:", name)

        # Files dropped into the tray receive
        # one confirmation after the entire drop.
        if self.state != "dragging":
            self.show_confirmation()

    def position_confirmation(self):

        if self.state != "confirmation":
            return

        side_width = max(
            0,
            (self.width() - self.collapsed_width) // 2
        )

        self.confirmation_label.setGeometry(
            0,
            0,
            side_width,
            32
        )

        self.count_label.setGeometry(
            self.width() - side_width,
            0,
            side_width,
            32
        )

        if side_width >= 110:
            self.confirmation_label.show()
            self.count_label.show()

    def show_confirmation(self):

        # Do not interrupt someone already
        # using the expanded interface.
        if self.state in (
            "expanded", "dragging"
        ):
            return

        self.confirmation_timer.stop()

        self.hide_content()

        self.state = "confirmation"

        count = len(self.manager.get_visible_items())

        self.count_label.setText(
            f"Shelf · {count}"
        )

        self.animate(
            self.confirmation_width,
            self.collapsed_height
        )

        self.confirmation_timer.start(2200)

    # ---------------------------------
    # Automatic drag expansion
    # ---------------------------------

    def expand_for_drop(self):

        self.drag_leave_timer.stop()

        if self.state == "dragging":
            return

        self.confirmation_timer.stop()

        self.hide_content()

        self.current_widget = "shelf"

        self.state = "dragging"

        self.update_navigation()

        count = len(self.manager.get_visible_items())

        self.compact_count.setText(
            f"{count} {'Item' if count == 1 else 'Items'}"
        )

        self.animate(
            self.shelf_width,
            self.drag_height
        )


    def schedule_drag_leave(self):

        self.drag_leave_timer.start(200)

    def check_drag_left(self):

        if self.state != "dragging":
            return

        if not self.geometry().contains(
            QCursor.pos()
        ):

            self.shelf.notify_frontend(
                "hangon-drag-end"
            )

            self.collapse()

        else:
            self.drag_leave_timer.start(200)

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

            self.expand_for_drop()

        else:
            event.ignore()

    def dragMoveEvent(self, event):

        if self.local_files(event):

            self.drag_leave_timer.stop()

            event.setDropAction(
                Qt.DropAction.CopyAction
            )

            event.accept()

    def dragLeaveEvent(self, event):

        self.schedule_drag_leave()
        event.accept()

    def dropEvent(self, event):

        paths = self.local_files(event)

        if not paths:
            event.ignore()
            return

        event.setDropAction(
            Qt.DropAction.CopyAction
        )

        event.accept()

        # Process files after the native drop event finishes.
        QTimer.singleShot(
            0,
            lambda: self.receive_files(paths)
        )

    def receive_files(self, paths):

        self.drag_leave_timer.stop()

        self.state = "dragging"

        successful = 0

        for path in paths:

            if self.bridge.add_native_file(path):
                successful += 1

        self.shelf.notify_frontend(
            "hangon-drag-end"
        )

        self.state = "collapsed"

        if successful:
            self.show_confirmation()
        else:
            self.collapse()
