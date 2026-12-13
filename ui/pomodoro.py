
import math
import time

from PySide6.QtCore import Qt, QTimer, QRectF, QObject, Signal
from PySide6.QtGui import (
    QPainter, QColor, QPen, QFont, QLinearGradient
)
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout
)


# ------------------------------------
# Timer logic
# ------------------------------------

class PomodoroTimer(QObject):

    updated = Signal()
    completed = Signal()

    def __init__(self):
        super().__init__()

        self.durations = {
            "Focus": 25 * 60,
            "Short break": 5 * 60,
            "Long break": 15 * 60
        }

        self.mode = "Focus"
        self.remaining = self.durations[self.mode]
        self.running = False
        self.session = 1
        self.deadline = None

        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.tick)

    def toggle(self):
        if self.running:
            self.pause()
        else:
            self.start()

    def start(self):
        self.deadline = time.monotonic() + self.remaining
        self.running = True
        self.timer.start()
        self.updated.emit()

    def pause(self):
        if self.running:
            self.remaining = max(
                0, self.deadline - time.monotonic()
            )

        self.running = False
        self.timer.stop()
        self.updated.emit()

    def tick(self):
        self.remaining = max(
            0, self.deadline - time.monotonic()
        )

        if self.remaining <= 0:
            self.skip()
            self.completed.emit()

        self.updated.emit()

    def reset(self):
        self.timer.stop()
        self.running = False
        self.remaining = self.durations[self.mode]
        self.updated.emit()

    def set_mode(self, mode):
        self.mode = mode
        self.reset()

    def skip(self):
        if self.mode == "Focus":
            if self.session == 4:
                self.set_mode("Long break")
            else:
                self.set_mode("Short break")
        else:
            self.session = self.session % 4 + 1
            self.set_mode("Focus")

    @property
    def display_time(self):
        minutes, seconds = divmod(
            math.ceil(self.remaining), 60
        )

        return f"{minutes:02d}:{seconds:02d}"

    @property
    def progress(self):
        return self.remaining / self.durations[self.mode]


# ------------------------------------
# Circular progress ring
# ------------------------------------

class ProgressRing(QWidget):

    def __init__(self, timer):
        super().__init__()

        self.timer = timer
        self.setFixedSize(210, 210)

        self.timer.updated.connect(self.update)

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        ring = QRectF(12, 12, 186, 186)

        # Background circle
        painter.setPen(
            QPen(QColor("#292929"), 3)
        )

        painter.setBrush(QColor("#101010"))
        painter.drawEllipse(ring)

        # Gradient progress ring
        gradient = QLinearGradient(0, 0, 210, 210)

        if self.timer.mode == "Focus":
            gradient.setColorAt(0, QColor("#FFC5AE"))
            gradient.setColorAt(1, QColor("#E87867"))
            accent = QColor("#EFAA94")
        else:
            gradient.setColorAt(0, QColor("#BAE8C8"))
            gradient.setColorAt(1, QColor("#72B89A"))
            accent = QColor("#BAE8C8")

        pen = QPen()
        pen.setBrush(gradient)
        pen.setWidthF(4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        painter.setPen(pen)

        painter.drawArc(
            ring,
            90 * 16,
            int(-360 * 16 * self.timer.progress)
        )

        # Session label
        painter.setPen(accent)

        font = QFont("Helvetica Neue", 10)
        font.setLetterSpacing(
            QFont.SpacingType.AbsoluteSpacing, 2
        )

        painter.setFont(font)

        label = (
            "TIME TO FOCUS"
            if self.timer.mode == "Focus"
            else "TAKE A BREAK"
        )

        painter.drawText(
            QRectF(0, 52, 210, 25),
            Qt.AlignmentFlag.AlignCenter,
            label
        )

        # Main countdown
        painter.setPen(QColor("#F5F5F5"))

        font = QFont("Helvetica Neue", 42)
        font.setWeight(QFont.Weight.Light)

        painter.setFont(font)

        painter.drawText(
            QRectF(0, 78, 210, 58),
            Qt.AlignmentFlag.AlignCenter,
            self.timer.display_time
        )

        # Subtitle
        painter.setFont(QFont("Helvetica Neue", 10))
        painter.setPen(QColor("#808080"))

        subtitle = (
            "One thing at a time."
            if self.timer.mode == "Focus"
            else "A moment to recharge."
        )

        painter.drawText(
            QRectF(0, 137, 210, 25),
            Qt.AlignmentFlag.AlignCenter,
            subtitle
        )


# ------------------------------------
# Pomodoro user interface
# ------------------------------------

class PomodoroWidget(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.timer = PomodoroTimer()

        self.setStyleSheet("""
            QLabel {
                color: #999999;
                font-family: "Helvetica Neue";
            }

            QPushButton {
                color: #999999;
                background: #191919;
                border: none;
                border-radius: 15px;
                padding: 8px 15px;
                font-size: 12px;
            }

            QPushButton:hover {
                background: #303030;
                color: white;
            }

            QPushButton:checked {
                background: #353535;
                color: white;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 4, 16, 4)
        layout.setSpacing(10)

        # Header
        header = QLabel("P O M O D O R O")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header)

        # Session selector
        modes = QHBoxLayout()
        modes.setSpacing(5)

        self.mode_buttons = {}

        for mode in self.timer.durations:
            button = QPushButton(mode)
            button.setCheckable(True)

            button.clicked.connect(
                lambda checked=False, m=mode:
                self.timer.set_mode(m)
            )

            modes.addWidget(button)
            self.mode_buttons[mode] = button

        layout.addLayout(modes)

        # Progress ring
        self.ring = ProgressRing(self.timer)

        layout.addWidget(
            self.ring,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        # Playback controls
        controls = QHBoxLayout()
        controls.setSpacing(18)

        self.reset_button = QPushButton("↺")
        self.start_button = QPushButton("▶")
        self.skip_button = QPushButton("⏭")

        self.reset_button.setToolTip("Reset timer")
        self.skip_button.setToolTip("Next session")

        for button in [
            self.reset_button,
            self.skip_button
        ]:
            button.setFixedSize(40, 40)

            button.setStyleSheet("""
                QPushButton {
                    background: #191919;
                    border-radius: 20px;
                    font-size: 20px;
                    padding: 0;
                }

                QPushButton:hover {
                    background: #303030;
                }
            """)

        self.start_button.setFixedSize(54, 54)

        self.reset_button.clicked.connect(self.timer.reset)
        self.start_button.clicked.connect(self.timer.toggle)
        self.skip_button.clicked.connect(self.timer.skip)

        controls.addStretch()
        controls.addWidget(self.reset_button)
        controls.addWidget(self.start_button)
        controls.addWidget(self.skip_button)
        controls.addStretch()

        layout.addLayout(controls)

        self.timer.updated.connect(self.refresh)

        self.refresh()

    def refresh(self):

        self.start_button.setText(
            "Ⅱ" if self.timer.running else "▶"
        )

        self.start_button.setToolTip(
            "Pause" if self.timer.running else "Start"
        )

        accent = (
            "#EFAA94"
            if self.timer.mode == "Focus"
            else "#BAE8C8"
        )

        self.start_button.setStyleSheet(f"""
            QPushButton {{
                background: {accent};
                color: #211713;
                border-radius: 27px;
                font-size: 23px;
                padding: 0;
            }}

            QPushButton:hover {{
                background: #F8D1C2;
            }}
        """)

        for mode, button in self.mode_buttons.items():
            button.setChecked(mode == self.timer.mode)