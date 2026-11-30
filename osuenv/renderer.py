import cv2
import numpy as np
from osu.objects.Notes import NoteType

PENDING, HIT, MISSED = 0, 1, 2
OFFSET_X, OFFSET_Y = 64, 48
FOLLOW_CIRCLE_SCALE = 2.4

def frame_size(scale: float) -> tuple[int, int]:
    height = int(480 * scale)
    width = int(640 * scale)
    return height, width

def render_frame(beatmap, statuses, time, cursor, active, scale) -> np.ndarray:
    height, width = frame_size(scale)
    frame = np.zeros((height, width), np.uint8)
    radius_pixel = max(2, int(beatmap.circleRadius * scale))
    approach_rate = beatmap.approachRateMs
    notes = beatmap.notes

    def pixel_position(position):
        return int(round((position.x + OFFSET_X) * scale)), int(round((position.y + OFFSET_Y) * scale))

    for i in range(len(notes) - 1, -1, -1):
        note = notes[i]
        if note.noteType == NoteType.SPINNER:
            continue
        isActive = note is active
        if statuses[i] != PENDING and not isActive:
            continue
        if time < note.startTime - approach_rate:
            continue

        if note.noteType == NoteType.SLIDER:
            points = np.array([pixel_position(position) for position in note.path], np.int32).reshape(-1, 1, 2)
            cv2.polylines(frame, [points], False, 70, thickness=2 * radius_pixel)

        center = pixel_position(active.position_at(time)) if isActive else pixel_position(note.position)
        cv2.circle(frame, center, radius_pixel, 130, -1)
        cv2.circle(frame, center, radius_pixel, 200, 1)

        if time < note.startTime:
            approach = radius_pixel * (1 + 2 * (note.startTime - time) / approach_rate)
            cv2.circle(frame, pixel_position(note.position), int(approach), 255, 1)

    if active is not None:
        cv2.circle(frame, pixel_position(active.position_at(time)), int(radius_pixel * FOLLOW_CIRCLE_SCALE), 255, 1)

    cv2.circle(frame, pixel_position(cursor), max(2, int(10 * scale)), 255, -1)
    return frame

