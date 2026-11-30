import ctypes
import time
import utils

user32 = ctypes.windll.user32
LEFTDOWN, LEFTUP = 0x0002, 0x0004


class MouseController:
    def __init__(self):
        point = ctypes.wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        self.x, self.y = float(point.x), float(point.y)
        self.pressed = False

    def move_to(self, x: float, y: float, duration: float):
        x0, y0 = self.x, self.y
        start = time.perf_counter()
        while True:
            progress = (time.perf_counter() - start) / duration if duration > 0 else 1.0
            if progress >= 1.0:
                break
            user32.SetCursorPos(int(x0 + (x - x0) * progress),
                                int(y0 + (y - y0) * progress))
            time.sleep(0.0005)
        user32.SetCursorPos(int(x), int(y))
        self.x, self.y = x, y

    def set_pressed(self, pressed: bool):
        if pressed and not self.pressed:
            user32.mouse_event(LEFTDOWN, 0, 0, 0, 0)
        elif not pressed and self.pressed:
            user32.mouse_event(LEFTUP, 0, 0, 0, 0)
        self.pressed = pressed