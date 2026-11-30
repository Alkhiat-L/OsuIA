from enum import Enum
from osu.curves import (bezier_curve, circle_curve, linear_curve, catmull_curve, fit_to_length, cumulative_lengths, point_at_distance)
from utils import Position, scale_position

class NoteType(Enum):
    SIMPLE = 0
    SPINNER = 1
    SLIDER = 2

class SliderType(Enum):
    BEZIER = 0
    CIRCLE = 1
    LINEAR = 2
    CATMULL = 3

IS_SIMPLE_NOTE = 0b0001
IS_SLIDER = 0b0010
IS_NEW_COMBO = 0b0100
IS_SPINNER = 0b1000

SLIDER_LETTERS = {
    'B': SliderType.BEZIER,
    'C': SliderType.CATMULL,
    'L': SliderType.LINEAR,
    'P': SliderType.CIRCLE,
}

CURVE_FUNCTIONS = {
    SliderType.BEZIER: bezier_curve,
    SliderType.CIRCLE: circle_curve,
    SliderType.LINEAR: linear_curve,
    SliderType.CATMULL: catmull_curve,
}

class Note:
    noteType: NoteType

    def __init__(self, position: Position, startTime: int):
        self.position = position
        self.startTime = startTime
        self.endTime = startTime

    def get_position(self):
        newPosition = scale_position(self.position)
        return newPosition.x, newPosition.y

    @staticmethod
    def load_from_line(line: str) -> 'Note':
        parts = line.split(',')
        flags = int(parts[3])

        if flags & IS_SIMPLE_NOTE:
            return SimpleNote.load_from_line(line)
        if flags & IS_SLIDER:
            return SliderNote.load_from_line(line)
        if flags & IS_SPINNER:
            return SpinnerNote.load_from_line(line)

        raise ValueError(f"Tipo de Note desconhecido: {line}")

class SimpleNote(Note):
    noteType = NoteType.SIMPLE

    def __init__(self, position: Position, startTime: int):
        super().__init__(position, startTime)
        self.hit = False

    @classmethod
    def load_from_line(cls, line: str):
        parts = line.strip().split(',')
        x = int(parts[0])
        y = int(parts[1])
        startTime = int(parts[2])
        position = Position(x, y)
        return cls(position, startTime)

class SpinnerNote(Note):
    noteType = NoteType.SPINNER
    def __init__(self, position: Position, startTime: int, endTime: int = 0):
        super().__init__(position, startTime) 
        self.endTime = endTime
        self.started = False
        self.finished = False

    @classmethod
    def load_from_line(cls, line: str):
        parts = line.strip().split(',')
        x = int(parts[0])
        y = int(parts[1])
        startTime = int(parts[2])
        endTime = int(parts[5])
        position = Position(x, y)
        return cls(position, startTime, endTime)
        

class SliderNote(Note):
    noteType = NoteType.SLIDER
    def __init__(self, position: Position, startTime: int, curvePoints: list[Position], sliderType: SliderType, repeats: int = 1, length: float = 0):
        super().__init__(position, startTime)
        self.sliderType = sliderType
        self.repeats = repeats
        self.length = length
        self.started = False
        self.finished = False
        self.path = fit_to_length(CURVE_FUNCTIONS[sliderType](curvePoints, length), length)
        self._cumulative_lengths = cumulative_lengths(self.path)
        self.duration = 0.0

    @classmethod
    def load_from_line(cls, line: str):
        parts = line.strip().split(',')
        x = int(parts[0])
        y = int(parts[1])
        startTime = int(parts[2])
        position = Position(x, y)

        curveData = parts[5].split('|')
        if curveData[0] not in SLIDER_LETTERS:
            raise ValueError(f"Tipo de Slider desconhecido: {curveData[0]}")
        sliderType = SLIDER_LETTERS[curveData[0]]

        curvePoints = [position]
        for item in curveData[1:]:
            xPoint, yPoint = item.split(':')
            curvePoints.append(Position(int(xPoint), int(yPoint)))

        if sliderType == SliderType.CIRCLE and len(curvePoints) != 3:
            sliderType = SliderType.BEZIER

        repeats = int(parts[6])
        length = float(parts[7])        
        return cls(position, startTime, curvePoints, sliderType, repeats, length)

    def set_end_time(self, duration: float):
        self.duration = duration
        self.endTime = self.startTime + duration * self.repeats

    def position_at(self, time: float) -> Position:
        if self.duration <= 0:
            return self.position
        progress = (time - self.startTime) / self.duration
        progress = min(max(progress, 0.0), float(self.repeats))
        span = min(int(progress), self.repeats - 1)
        local = progress - span
        if span % 2 == 1:
            local = 1.0 - local
        return point_at_distance(self.path, self._cumulative_lengths, local * self._cumulative_lengths[-1])

    def get_position(self, time: float) -> Position:
        position  = scale_position(self.position_at(time))
        return position.x, position.y