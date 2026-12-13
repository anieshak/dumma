"""
Interactive Windows Desktop Cat Companion
Uses PyQt6 + Windows Win32 APIs for a frameless, always-on-top, transparent,
non-intrusive desktop pet extracted from your custom cat sprite sheet.
"""

import json
import math
import os
import random
import sys
import ctypes
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from PyQt6.QtCore import QPoint, QRect, QSize, Qt, QTimer
from PyQt6.QtGui import QAction, QCursor, QIcon, QImage, QPainter, QPixmap, QTransform
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

# Enable crisp High-DPI scaling on Windows
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


@dataclass
class AnimConfig:
    frames: List[QPixmap]
    fps: float
    loop: bool = True


class DesktopCat(QWidget):
    def __init__(self, base_dir: str):
        super().__init__()
        self.base_dir = base_dir
        self.scale_factor = 0.48  # Crisp ~211x115 px default size on desktop (adjustable via tray)
        self.facing_right = True
        self.current_state = "idle"
        self.frame_index = 0
        self.frame_timer_acc = 0.0

        # Physics & movement state
        self.pos_x = 400.0
        self.pos_y = 400.0
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.gravity = 1650.0
        self.is_grounded = True

        # Autonomous AI behavior state
        self.state_timer = 0.0
        self.state_duration = 3.0
        self.target_x: Optional[float] = None
        self.chase_cursor_enabled = True
        self.stay_on_taskbar = False
        self.sound_effects_enabled = False
        self.is_dragging = False
        self.drag_offset = QPoint(0, 0)
        self.click_count = 0
        self.last_click_time = 0.0
        self.cursor_still_timer = 0.0
        self.last_cursor_pos = QCursor.pos()
        self.heart_particles: List[dict] = []

        # Load extracted animation frames
        self.animations: Dict[str, AnimConfig] = {}
        self.animations_flipped: Dict[str, AnimConfig] = {}
        self._load_sprites()

        # Configure transparent, frameless, always-on-top, non-activating window
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        if hasattr(Qt.WindowType, "WindowDoesNotAcceptFocus"):
            flags |= Qt.WindowType.WindowDoesNotAcceptFocus
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)

        # Apply Windows WS_EX_NOACTIVATE so clicking the cat never steals focus from active work
        if sys.platform == "win32":
            self._apply_win32_no_activate()

        # Place initially on the Windows taskbar
        self._update_window_size()
        screen_rect = self._get_work_area()
        self.pos_x = float(screen_rect.center().x() - self.width() // 2)
        self.pos_y = float(screen_rect.bottom() - self.height() + 4)
        self.move(int(self.pos_x), int(self.pos_y))

        # System Tray Icon for non-intrusive controls
        self._setup_tray()

        # Main 60 FPS simulation & animation loop
        self.dt = 1.0 / 60.0
        self.loop_timer = QTimer(self)
        self.loop_timer.timeout.connect(self._tick)
        self.loop_timer.start(int(self.dt * 1000))

        self._enter_state("idle", duration=2.5)

    def _apply_win32_no_activate(self):
        try:
            hwnd = int(self.winId())
            GWL_EXSTYLE = -20
            WS_EX_NOACTIVATE = 0x08000000
            WS_EX_TOOLWINDOW = 0x00000080
            WS_EX_TOPMOST = 0x00000008
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ctypes.windll.user32.SetWindowLongW(
                hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST
            )
        except Exception:
            pass

    def _load_sprites(self):
        manifest_path = os.path.join(self.base_dir, "sprites", "frames.json")
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        # Natural FPS and custom frame sequencing for smooth, lifelike motion
        anim_specs = {
            "idle": {"order": [0, 0, 0, 1, 2, 1, 0, 3, 3, 0], "fps": 5.5, "loop": True},
            "walk": {"order": [0, 1, 2, 3], "fps": 8.0, "loop": True},
            "run": {"order": [0, 1, 2, 3], "fps": 12.5, "loop": True},
            "sit": {"order": [0, 1, 2, 1, 3, 0], "fps": 4.5, "loop": True},
            "sleep": {"order": [0, 1, 2, 3, 2, 1], "fps": 2.4, "loop": True},
            "jump": {"order": [0, 1, 2, 3], "fps": 8.5, "loop": False},
            "play": {"order": [0, 1, 2, 1, 2, 3, 0], "fps": 7.5, "loop": True},
            "stretch": {"order": [0, 1, 1, 2, 2, 3, 3], "fps": 4.2, "loop": False},
        }

        for anim_name, paths in manifest["animations"].items():
            raw_frames = []
            flipped_frames = []
            for rel_path in paths:
                full_path = os.path.join(self.base_dir, rel_path)
                pix = QPixmap(full_path)
                raw_frames.append(pix)
                flipped_pix = pix.transformed(QTransform().scale(-1, 1))
                flipped_frames.append(flipped_pix)

            spec = anim_specs.get(anim_name, {"order": list(range(len(raw_frames))), "fps": 6.0, "loop": True})
            ordered_normal = [raw_frames[i] for i in spec["order"]]
            ordered_flipped = [flipped_frames[i] for i in spec["order"]]

            self.animations[anim_name] = AnimConfig(ordered_normal, spec["fps"], spec["loop"])
            self.animations_flipped[anim_name] = AnimConfig(ordered_flipped, spec["fps"], spec["loop"])

    def _update_window_size(self):
        base_w, base_h = 440, 240
        w = max(88, int(base_w * self.scale_factor))
        h = max(48, int(base_h * self.scale_factor))
        self.setFixedSize(w, h)

    def _get_work_area(self) -> QRect:
        """Returns the usable desktop area above the Windows taskbar."""
        screen = QApplication.screenAt(QPoint(int(self.pos_x + self.width() / 2), int(self.pos_y + self.height() / 2)))
        if screen is None:
            screen = QApplication.primaryScreen()
        return screen.availableGeometry()

    def _get_full_screen_area(self) -> QRect:
        screen = QApplication.screenAt(QPoint(int(self.pos_x + self.width() / 2), int(self.pos_y + self.height() / 2)))
        if screen is None:
            screen = QApplication.primaryScreen()
        return screen.geometry()

    def _setup_tray(self):
        icon_pix = self.animations["idle"].frames[0]
        self.tray = QSystemTrayIcon(QIcon(icon_pix), self)
        self.tray.setToolTip("Desktop Cat Companion")

        menu = QMenu()

        # Behavior triggers
        act_come = QAction("Call Cat to Cursor", self)
        act_come.triggered.connect(self._call_to_cursor)
        menu.addAction(act_come)

        act_play = QAction("Play!", self)
        act_play.triggered.connect(lambda: self._enter_state("play", duration=3.5))
        menu.addAction(act_play)

        act_stretch = QAction("Stretch", self)
        act_stretch.triggered.connect(lambda: self._enter_state("stretch", duration=2.2))
        menu.addAction(act_stretch)

        act_sleep = QAction("Nap on Taskbar", self)
        act_sleep.triggered.connect(self._go_sleep_on_taskbar)
        menu.addAction(act_sleep)

        menu.addSeparator()

        # Toggles
        self.act_chase = QAction("Chase Mouse Cursor", self, checkable=True)
        self.act_chase.setChecked(self.chase_cursor_enabled)
        self.act_chase.triggered.connect(self._toggle_chase)
        menu.addAction(self.act_chase)

        self.act_taskbar_only = QAction("Stay on Taskbar Only", self, checkable=True)
        self.act_taskbar_only.setChecked(self.stay_on_taskbar)
        self.act_taskbar_only.triggered.connect(self._toggle_taskbar_only)
        menu.addAction(self.act_taskbar_only)

        # Size submenu
        size_menu = menu.addMenu("Cat Size")
        for label, scale in [("Small (75%)", 0.36), ("Normal (100%)", 0.48), ("Large (130%)", 0.62)]:
            act_s = QAction(label, self)
            act_s.triggered.connect(lambda checked=False, s=scale: self._set_scale(s))
            size_menu.addAction(act_s)

        menu.addSeparator()

        act_quit = QAction("Quit Desktop Cat", self)
        act_quit.triggered.connect(QApplication.instance().quit)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)
        self.tray.show()

    def _toggle_chase(self, checked: bool):
        self.chase_cursor_enabled = checked

    def _toggle_taskbar_only(self, checked: bool):
        self.stay_on_taskbar = checked
        if checked:
            work = self._get_work_area()
            self.pos_y = float(work.bottom() - self.height() + 4)
            self.vel_y = 0.0
            self.is_grounded = True

    def _set_scale(self, scale: float):
        old_bottom = self.pos_y + self.height()
        old_center_x = self.pos_x + self.width() / 2.0
        self.scale_factor = scale
        self._update_window_size()
        self.pos_x = old_center_x - self.width() / 2.0
        self.pos_y = old_bottom - self.height()

    def _call_to_cursor(self):
        cursor = QCursor.pos()
        self.target_x = float(cursor.x() - self.width() // 2)
        self._enter_state("run", duration=4.0)

    def _go_sleep_on_taskbar(self):
        work = self._get_work_area()
        self.pos_y = float(work.bottom() - self.height() + 4)
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.is_grounded = True
        self._enter_state("sleep", duration=14.0)

    def _enter_state(self, state: str, duration: Optional[float] = None):
        if state not in self.animations:
            state = "idle"
        self.current_state = state
        self.frame_index = 0
        self.frame_timer_acc = 0.0
        self.state_timer = 0.0
        if duration is not None:
            self.state_duration = duration
        else:
            defaults = {
                "idle": random.uniform(2.0, 4.5),
                "sit": random.uniform(2.5, 5.0),
                "walk": random.uniform(2.5, 5.5),
                "run": random.uniform(1.8, 3.5),
                "sleep": random.uniform(8.0, 18.0),
                "play": random.uniform(2.2, 4.0),
                "stretch": 1.8,
                "jump": 1.2,
            }
            self.state_duration = defaults.get(state, 3.0)

        if state == "jump" and self.is_grounded:
            self.is_grounded = False
            self.vel_y = random.uniform(-680.0, -520.0)
            jump_dir = 1 if self.facing_right else -1
            self.vel_x = jump_dir * random.uniform(160.0, 260.0)

    def _spawn_hearts(self, count: int = 3):
        for _ in range(count):
            self.heart_particles.append({
                "x": self.width() * 0.5 + random.uniform(-24, 24),
                "y": self.height() * 0.25 + random.uniform(-10, 10),
                "vx": random.uniform(-18, 18),
                "vy": random.uniform(-55, -30),
                "alpha": 1.0,
                "size": random.uniform(9, 14),
            })

    def _choose_next_behavior(self):
        work = self._get_work_area()
        taskbar_y = work.bottom() - self.height() + 4
        on_taskbar = abs(self.pos_y - taskbar_y) < 12

        # If just stretched, transition naturally into walking or sitting
        if self.current_state == "stretch":
            self._enter_state(random.choice(["walk", "sit", "idle"]))
            return

        # If sleeping on taskbar, wake up with a cute stretch!
        if self.current_state == "sleep":
            self._enter_state("stretch", duration=1.9)
            return

        # Weighted organic cat behavior choices
        choices = [
            ("idle", 22),
            ("sit", 20),
            ("walk", 28),
            ("run", 10),
            ("play", 12),
            ("stretch", 8),
        ]
        if not self.stay_on_taskbar:
            choices.append(("jump", 12))
        if on_taskbar:
            choices.append(("sleep", 16))

        states, weights = zip(*choices)
        chosen = random.choices(states, weights=weights, k=1)[0]

        if chosen in ("walk", "run"):
            margin = 40
            self.target_x = random.uniform(work.left() + margin, max(work.left() + margin + 10, work.right() - self.width() - margin))
            self.facing_right = self.target_x >= self.pos_x

        self._enter_state(chosen)

    def _tick(self):
        self.state_timer += self.dt
        work = self._get_work_area()
        taskbar_y = float(work.bottom() - self.height() + 4)

        # Update floating heart particles when petted
        for p in self.heart_particles[:]:
            p["x"] += p["vx"] * self.dt
            p["y"] += p["vy"] * self.dt
            p["alpha"] -= 0.85 * self.dt
            if p["alpha"] <= 0:
                self.heart_particles.remove(p)

        # Track mouse cursor movement for playful chasing
        cursor_pos = QCursor.pos()
        cursor_delta = (cursor_pos - self.last_cursor_pos).manhattanLength()
        self.last_cursor_pos = cursor_pos

        if cursor_delta > 4:
            self.cursor_still_timer = 0.0
        else:
            self.cursor_still_timer += self.dt

        if not self.is_dragging:
            cat_center_x = self.pos_x + self.width() / 2.0
            cat_center_y = self.pos_y + self.height() / 2.0
            dx_cursor = cursor_pos.x() - cat_center_x
            dy_cursor = cursor_pos.y() - cat_center_y
            dist_cursor = math.hypot(dx_cursor, dy_cursor)

            # Playfully chase active cursor when nearby (unless sleeping deeply)
            if (
                self.chase_cursor_enabled
                and self.current_state not in ("sleep", "jump", "stretch")
                and self.cursor_still_timer < 1.2
                and 95 < dist_cursor < 420
            ):
                self.target_x = float(cursor_pos.x() - self.width() / 2.0)
                desired_state = "run" if dist_cursor > 210 else "walk"
                if self.current_state != desired_state:
                    self._enter_state(desired_state, duration=1.5)

            # State movement & physics
            if self.current_state in ("walk", "run"):
                speed = 135.0 if self.current_state == "walk" else 310.0
                if self.target_x is not None:
                    diff_x = self.target_x - self.pos_x
                    if abs(diff_x) < 12.0:
                        self.target_x = None
                        # If close to cursor, bat playfully with paws!
                        if dist_cursor < 130 and self.cursor_still_timer < 2.0:
                            self._enter_state("play", duration=2.4)
                        else:
                            self._enter_state(random.choice(["sit", "idle"]))
                    else:
                        self.facing_right = diff_x > 0
                        direction = 1.0 if self.facing_right else -1.0
                        self.pos_x += direction * speed * self.dt
                else:
                    direction = 1.0 if self.facing_right else -1.0
                    self.pos_x += direction * speed * self.dt

                # Gently drift toward taskbar floor if walking in mid-air
                if not self.stay_on_taskbar and self.pos_y < taskbar_y - 4:
                    self.pos_y = min(taskbar_y, self.pos_y + 70.0 * self.dt)

            elif self.current_state == "jump":
                self.pos_x += self.vel_x * self.dt
                self.pos_y += self.vel_y * self.dt
                self.vel_y += self.gravity * self.dt

                if self.pos_y >= taskbar_y:
                    self.pos_y = taskbar_y
                    self.vel_y = 0.0
                    self.vel_x = 0.0
                    self.is_grounded = True
                    self._enter_state("sit", duration=1.8)

            else:
                # Stationary states: idle, sit, sleep, play, stretch
                if self.stay_on_taskbar or self.current_state == "sleep":
                    # Smoothly settle onto taskbar
                    if abs(self.pos_y - taskbar_y) > 1.0:
                        self.pos_y += (taskbar_y - self.pos_y) * min(1.0, 8.0 * self.dt)
                    else:
                        self.pos_y = taskbar_y
                    self.is_grounded = True

                # Face toward cursor subtly when sitting or idle
                if self.current_state in ("idle", "sit") and dist_cursor < 350 and abs(dx_cursor) > 35:
                    self.facing_right = dx_cursor > 0

            # Keep cat within screen bounds
            min_x = float(work.left() - 10)
            max_x = float(work.right() - self.width() + 10)
            if self.pos_x < min_x:
                self.pos_x = min_x
                self.facing_right = True
                if self.target_x is not None:
                    self.target_x = min_x + 180
            elif self.pos_x > max_x:
                self.pos_x = max_x
                self.facing_right = False
                if self.target_x is not None:
                    self.target_x = max_x - 180

            min_y = float(work.top())
            if self.pos_y < min_y:
                self.pos_y = min_y
                if self.vel_y < 0:
                    self.vel_y = 0.0
            if self.pos_y > taskbar_y:
                self.pos_y = taskbar_y
                self.is_grounded = True

            self.move(int(round(self.pos_x)), int(round(self.pos_y)))

            # Transition to next natural behavior when timer expires
            if self.state_timer >= self.state_duration and self.current_state != "jump":
                self._choose_next_behavior()

        # Advance sprite animation frame
        anim_set = self.animations if self.facing_right else self.animations_flipped
        cfg = anim_set[self.current_state]
        self.frame_timer_acc += self.dt
        frame_step = 1.0 / max(0.1, cfg.fps)
        if self.frame_timer_acc >= frame_step:
            self.frame_timer_acc -= frame_step
            if cfg.loop:
                self.frame_index = (self.frame_index + 1) % len(cfg.frames)
            else:
                if self.frame_index < len(cfg.frames) - 1:
                    self.frame_index += 1

        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.vel_x = 0.0
            self.vel_y = 0.0
            self._spawn_hearts(4)
            # Cute reaction when clicked/petted
            if self.current_state == "sleep":
                self._enter_state("stretch", duration=1.8)
            else:
                self._enter_state("play", duration=2.4)
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self.tray.contextMenu().popup(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_dragging:
            new_pos = event.globalPosition().toPoint() - self.drag_offset
            dx = new_pos.x() - self.pos_x
            if abs(dx) > 1.5:
                self.facing_right = dx > 0
            self.pos_x = float(new_pos.x())
            self.pos_y = float(new_pos.y())
            self.move(int(self.pos_x), int(self.pos_y))
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_dragging:
            self.is_dragging = False
            work = self._get_work_area()
            taskbar_y = float(work.bottom() - self.height() + 4)
            # If dropped near the taskbar, land softly; otherwise perch on windows or hop down
            if self.stay_on_taskbar or abs(self.pos_y - taskbar_y) < 60:
                self.pos_y = taskbar_y
                self.is_grounded = True
                self._enter_state("sit", duration=2.5)
            else:
                self.is_grounded = False
                self.vel_y = 0.0
                self._enter_state("jump", duration=1.5)
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._spawn_hearts(6)
            if not self.stay_on_taskbar:
                self.is_grounded = True
                self._enter_state("jump", duration=1.2)
            else:
                self._enter_state("play", duration=3.0)
            event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        # Keep crisp pixel-art edges without blurry bilinear smoothing
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)

        anim_set = self.animations if self.facing_right else self.animations_flipped
        cfg = anim_set[self.current_state]
        pixmap = cfg.frames[self.frame_index % len(cfg.frames)]

        painter.drawPixmap(0, 0, self.width(), self.height(), pixmap)

        # Draw tiny floating pixel hearts when petted
        for p in self.heart_particles:
            painter.save()
            painter.setOpacity(max(0.0, min(1.0, p["alpha"])))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(Qt.GlobalColor.red)
            s = int(p["size"])
            cx, cy = int(p["x"]), int(p["y"])
            # Crisp pixel heart shape
            r = max(2, s // 3)
            painter.fillRect(cx - r, cy - r, r, r, Qt.GlobalColor.red)
            painter.fillRect(cx + 1, cy - r, r, r, Qt.GlobalColor.red)
            painter.fillRect(cx - r - 1, cy, r * 2 + 3, r, Qt.GlobalColor.red)
            painter.fillRect(cx - r + 1, cy + r, r * 2 - 1, max(1, r - 1), Qt.GlobalColor.red)
            painter.fillRect(cx, cy + r * 2 - 1, 2, 2, Qt.GlobalColor.red)
            painter.restore()


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    cat = DesktopCat(base_dir)
    cat.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
