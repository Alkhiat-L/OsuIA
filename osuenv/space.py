import numpy as np

class MouseMovement():
    def __init__(self, x: int, y: int, click: bool):
        self.x = x
        self.y = y
        self.click = click

class InputState():
    HISTORY_SIZE = 10
    def __init__(self):
        self.lastMouseMovements: list[MouseMovement] = []
        self.lastScreens: list[np.ndarray] = []

    def to_dict(self):
        return {
            "lastMouseMovements": [vars(movement) for movement in self.lastMouseMovements],
            "lastScreens": self.lastScreens
        }
    
    def insert_mouse_movement(self, x: int, y: int, click: bool):
        if len(self.lastMouseMovements) >= self.HISTORY_SIZE:
            self.lastMouseMovements.pop(0)
        self.lastMouseMovements.append(MouseMovement(x, y, click))

    def insert_screen(self, screen: np.array):
        if len(self.lastScreens) >= self.HISTORY_SIZE:
            self.lastScreens.pop(0)
        self.lastScreens.append(screen)

class ActionSpace():
    def __init__(self, x: int, y: int, click: bool):
        self.x = x
        self.y = y
        self.click = click