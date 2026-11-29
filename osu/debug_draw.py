import cv2
import numpy as np
from osu.beatmap import Beatmap, beatmapFile
from osu.curves import path_length
from osu.objects.Notes import SimpleNote, SliderNote

ZOOM = 2


def zoom_point(p):
    return int((p.x + 64) * ZOOM), int((p.y + 48) * ZOOM)


beatmap = Beatmap(beatmapFile)
canvas = np.zeros((480 * ZOOM, 640 * ZOOM, 3), np.uint8)

for note in beatmap.notes:
    if isinstance(note, SliderNote):
        points = np.array([zoom_point(point) for point in note.path], np.int32)
        cv2.polylines(canvas, [points], False, (0, 255, 0), 2)
        cv2.circle(canvas, zoom_point(note.position), 14, (255, 255, 255), 1)
        diff = abs(path_length(note.path) - note.length)
        if diff > 1:
            print(f"slider em {note.startTime}ms: length {note.length:.1f} "
                  f"vs caminho {path_length(note.path):.1f}")
    elif isinstance(note, SimpleNote):
        cv2.circle(canvas, zoom_point(note.position), 14, (255, 255, 255), 1)

cv2.imshow("beatmap", canvas)
cv2.waitKey(0)
cv2.destroyAllWindows()