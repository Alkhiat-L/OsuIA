import time
import cv2
import dxcam

from osuenv.space import InputState
from utils import SYSTEM_WIDTH, SYSTEM_HEIGHT

IMAGE_SCALE = 0.3

if __name__ == "__main__":
    inputs = InputState()
    camera = dxcam.create(region=(0, 0, SYSTEM_WIDTH, SYSTEM_HEIGHT), output_color="GRAY")
    camera.start(target_fps=60)
    try:
        while len(inputs.lastScreens) < InputState.HISTORY_SIZE:
            screen = camera.get_latest_frame()
            if screen is None:
                time.sleep(0.01)
                continue
            resizedScreen = cv2.resize(screen, (0, 0), fx=IMAGE_SCALE, fy=IMAGE_SCALE)
            inputs.insert_screen(resizedScreen)
            time.sleep(1/60)

        cv2.imshow("screen", inputs.lastScreens[-1])
        cv2.waitKey(0)
    finally:
        camera.stop()
        cv2.destroyAllWindows()