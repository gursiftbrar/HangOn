import objc

from AppKit import NSStatusWindowLevel
from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import Qt, QRect, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QPainterPath
from ui.pomodoro import PomodoroWidget

class Notch(QWidget):

    # initializes the notch window
    def __init__(self):

        super().__init__()

        self.collapsed_width = 200
        self.collapsed_height = 32

        self.expanded_width = 420
        self.expanded_height = 390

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

        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setDuration(300)
        self.animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self.setGeometry(
            self.centered_geometry(
                self.collapsed_width,
                self.collapsed_height
            )
        )

        self.pomodoro = PomodoroWidget(self)
        self.pomodoro.setGeometry(15, 36, 390, 370)
        self.pomodoro.hide()

        self.animation.finished.connect(
            self.on_animation_finished
        )

    # positions the notch window in the top center of the screen
    def centered_geometry(self, width, height):
        x = self.screen.x() + (self.screen.width() - width) // 2
        y = self.screen.y()

        return QRect(x, y, width, height)

    # draws the black rounded background of the notch window
    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.setBrush(QColor("#000000"))
        painter.setPen(Qt.PenStyle.NoPen)

        width = self.width()
        height = self.height()
        radius = 15

        path = QPainterPath()

        path.moveTo(0, 0)
        path.lineTo(width, 0)
        path.lineTo(width, height - radius)

        path.quadTo(
            width, height,
            width - radius, height
        )

        path.lineTo(radius, height)

        path.quadTo(
            0, height,
            0, height - radius
        )

        path.closeSubpath()

        painter.drawPath(path)

    # smoothly changes the window dimentions when the mouse enters or leaves the notch window
    def animate(self, width, height):

        self.animation.stop()
        self.animation.setStartValue(self.geometry())
        self.animation.setEndValue(
            self.centered_geometry(width, height)
        )
        self.animation.start()

    # detects when the mouse enters
    def enterEvent(self, event):
        self.animate(self.expanded_width, self.expanded_height)

    # detects when the mouse leaves
    def leaveEvent(self, event):
        self.pomodoro.hide()
        self.animate(self.collapsed_width, self.collapsed_height)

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
                self.width(), self.height()
            ).topLeft()
        )

    def on_animation_finished(self):

        if self.height() >= self.expanded_height:
            self.pomodoro.show()
        else:
            self.pomodoro.hide()