
import objc

from AppKit import NSStatusWindowLevel

from PySide6.QtWidgets import (
    QWidget,
    QApplication,
    QPushButton,
    QHBoxLayout
)

from PySide6.QtCore import (
    Qt,
    QRect,
    QPropertyAnimation,
    QEasingCurve
)

from PySide6.QtGui import (
    QPainter,
    QColor,
    QPainterPath
)

from PySide6.QtGui import (
    QPainter,
    QColor,
    QPainterPath,
    QCursor
)

from ui.pomodoro import PomodoroWidget
from ui.shelf import ShelfWidget


class Notch(QWidget):

    def __init__(self):

        super().__init__()

        self.collapsed_width = 180
        self.collapsed_height = 32

        # Dimensions for each widget
        self.widget_sizes = {
            "pomodoro": (420, 420),
            "shelf": (620, 235)
        }

        self.current_widget = "pomodoro"
        self.is_expanded = False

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

        self.screen = QApplication.primaryScreen().geometry()

        # Window animation
        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setDuration(300)

        self.animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self.animation.finished.connect(
            self.on_animation_finished
        )

        self.setGeometry(
            self.centered_geometry(
                self.collapsed_width,
                self.collapsed_height
            )
        )

        # Initialize both widgets
        self.pomodoro = PomodoroWidget(self)
        self.pomodoro.hide()

        self.shelf = ShelfWidget(self)
        self.shelf.hide()

        self.widgets = {
            "pomodoro": self.pomodoro,
            "shelf": self.shelf
        }

        # Navigation bar
        self.navigation = QWidget(self)

        nav_layout = QHBoxLayout(self.navigation)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(8)

        self.pomodoro_button = QPushButton("Pomodoro")
        self.shelf_button = QPushButton("Shelf")

        self.pomodoro_button.clicked.connect(
            lambda: self.switch_widget("pomodoro")
        )

        self.shelf_button.clicked.connect(
            lambda: self.switch_widget("shelf")
        )

        nav_layout.addWidget(self.pomodoro_button)
        nav_layout.addWidget(self.shelf_button)

        self.navigation.hide()

        self.update_navigation()

    # Positions the notch at the top center
    def centered_geometry(self, width, height):

        x = self.screen.x() + (
            self.screen.width() - width
        ) // 2

        y = self.screen.y()

        return QRect(x, y, width, height)

    # Draws the notch background
    
    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.setPen(Qt.PenStyle.NoPen)

        w = self.width()
        h = self.height()

        path = QPainterPath()

        if (
            self.current_widget == "shelf"
            and w > self.collapsed_width + 20
            and h > 100
        ):

            center = w / 2

            neck_width = min(320, w - 60)

            left = center - neck_width / 2
            right = center + neck_width / 2

            shoulder = 78
            radius = 24

            path.moveTo(left, 0)
            path.lineTo(right, 0)

            path.lineTo(right, 32)

            path.cubicTo(
                right, shoulder,
                w, 32,
                w, shoulder
            )

            path.lineTo(w, h - radius)

            path.quadTo(w, h, w - radius, h)

            path.lineTo(radius, h)

            path.quadTo(0, h, 0, h - radius)

            path.lineTo(0, shoulder)

            path.cubicTo(
                0, 32,
                left, shoulder,
                left, 32
            )

            path.closeSubpath()

            painter.setBrush(QColor("#23212B"))

        else:

            radius = 15

            path.moveTo(0, 0)
            path.lineTo(w, 0)
            path.lineTo(w, h - radius)
            path.quadTo(w, h, w - radius, h)
            path.lineTo(radius, h)
            path.quadTo(0, h, 0, h - radius)
            path.closeSubpath()

            painter.setBrush(QColor("#000000"))

        painter.drawPath(path)

    def animate(self, width, height):

        self.animation.stop()

        self.animation.setStartValue(
            self.geometry()
        )

        self.animation.setEndValue(
            self.centered_geometry(width, height)
        )

        self.animation.start()

        
    # Expands when the mouse enters
    def enterEvent(self, event):

        self.is_expanded = True

        width, height = self.widget_sizes[
            self.current_widget
        ]

        self.animate(width, height)

    # Collapses when the mouse leaves
    def leaveEvent(self, event):

        if self.shelf.menu_open:
            return

        self.collapse_if_outside()

        for widget in self.widgets.values():
            widget.hide()

        self.animate(
            self.collapsed_width,
            self.collapsed_height
        )

    # Switches between Pomodoro and Shelf
    def switch_widget(self, name):

        if name not in self.widgets:
            return

        if name == self.current_widget:
            return

        for widget in self.widgets.values():
            widget.hide()

        self.current_widget = name

        self.update_navigation()

        if self.is_expanded:

            width, height = self.widget_sizes[name]

            self.animate(width, height)

    # Highlights the active navigation button
    def update_navigation(self):

        active_style = """
            QPushButton {
                background: rgba(255, 255, 255, 45);
                color: #B5E9E2;
                border: 1px solid rgba(255, 255, 255, 45);
                border-radius: 15px;
                font-size: 12px;
                font-weight: 600;
                padding: 7px 14px;
            }
        """

        inactive_style = """
            QPushButton {
                background: rgba(255, 255, 255, 15);
                color: #AAAAAA;
                border: 1px solid rgba(255, 255, 255, 20);
                border-radius: 15px;
                font-size: 12px;
                padding: 7px 14px;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 30);
                color: white;
            }
        """

        self.pomodoro_button.setStyleSheet(
            active_style
            if self.current_widget == "pomodoro"
            else inactive_style
        )

        self.shelf_button.setStyleSheet(
            active_style
            if self.current_widget == "shelf"
            else inactive_style
        )

    # Displays the selected widget after animation
    def on_animation_finished(self):

        if not self.is_expanded:
            return

        nav_width = 280

        self.navigation.setGeometry(
            (self.width() - nav_width) // 2,
            36,
            nav_width,
            30
        )

        self.navigation.show()

        for widget in self.widgets.values():
            widget.hide()

        active_widget = self.widgets[
            self.current_widget
        ]

        active_widget.setGeometry(
            15,
            82,
            self.width() - 30,
            self.height() - 97
        )

        active_widget.show()

    # Configures the native macOS window
    def showEvent(self, event):

        super().showEvent(event)

        native_view = objc.objc_object(
            c_void_p=int(self.winId())
        )

        native_window = native_view.window()

        native_window.setLevel_(NSStatusWindowLevel)
        native_window.setHasShadow_(False)

        self.move(
            self.centered_geometry(
                self.width(),
                self.height()
            ).topLeft()
        )

    def collapse_if_outside(self):

        if self.shelf.menu_open:
            return

        if self.geometry().contains(QCursor.pos()):
            return

        self.is_expanded = False

        self.navigation.hide()

        for widget in self.widgets.values():
            widget.hide()

        self.animate(
            self.collapsed_width,
            self.collapsed_height
        )