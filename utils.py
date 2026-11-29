import sys
import ctypes
import pyautogui

if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass


SYSTEM_WIDTH, SYSTEM_HEIGHT = pyautogui.size()
OSU_WIDTH, OSU_HEIGHT = 640, 480
PLAYFIELD_WIDTH, PLAYFIELD_HEIGHT = 512, 384
PLAYFIELD_OFFSET_X = (OSU_WIDTH - PLAYFIELD_WIDTH) / 2
PLAYFIELD_OFFSET_Y = (OSU_HEIGHT - PLAYFIELD_HEIGHT) / 2

class Position:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y

def scale_position(position: Position, system_width: int = SYSTEM_WIDTH, system_height: int = SYSTEM_HEIGHT) -> Position:

    scale = SYSTEM_HEIGHT / OSU_HEIGHT
    marginX = (system_width - OSU_WIDTH * scale) / 2

    xOut = marginX + (PLAYFIELD_OFFSET_X + position.x) * scale
    yOut = (PLAYFIELD_OFFSET_Y + position.y) * scale

    return Position(xOut, yOut)
   