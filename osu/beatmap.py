from enum import Enum
from pathlib import Path
from osu.objects.Notes import Note, NoteType

BASE_DIR = Path(__file__).resolve().parent
MAPS_DIR = BASE_DIR / 'maps'
beatmapFile = MAPS_DIR / 'Raphlesia & BilliumMoto - My Love (Mao) [Easy].osu'

class Modifier(Enum):
    EASY = 1
    NO_FAIL = 2
    HALF_TIME = 3
    HARD_ROCK = 4
    SUDDEN_DEATH = 5
    PERFECT = 6
    DOUBLE_TIME = 7
    NIGHTCORE = 8
    HIDDEN = 9
    FADE_IN = 10
    FLASHLIGHT = 11
    RELAX = 12
    AUTOPILOT = 13
    SPUN_OUT = 14

class TimingPoint:
    def __init__(self, time: float, beatLength: float, meter: int, uninherited: bool):
        self.time = time
        self.beatLength = beatLength
        self.meter = meter
        self.uninherited = uninherited

    @classmethod
    def load_from_line(cls, line: str):
        parts = line.strip().split(',')
        time = float(parts[0])
        beatLength = float(parts[1])
        meter = int(parts[2]) if len(parts) > 2 else 4
        uninherited = parts[6] == '1' if len(parts) > 6 else beatLength > 0
        return cls(time, beatLength, meter, uninherited)

def read_sections(file_path: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current_section = None

    with open(file_path, 'r', encoding='utf-8') as file:
        for raw in file:
            line = raw.strip()
            if not line or line.startswith('//'):
                continue
            if line.startswith('[') and line.endswith(']'):
                current_section = line[1:-1]
                sections[current_section] = []
            elif current_section is not None:
                sections[current_section].append(line)
    return sections

def parse_beatmap(lines: list[str]) -> dict[str, str]:
    values = {}
    for line in lines:
        if ':' in line:
            key, value = line.split(':', 1)
            values[key.strip()] = value.strip()
    return values

class Beatmap:
    
    def __init__(self, filePath: str):
        self.circleSize: float = 0
        self.overallDifficulty: float = 0
        self.approachRate: float = 0
        self.sliderMultiplier: float = 1.4
        self.sliderTickRate: float = 1
        self.timingPoints: list[TimingPoint] = []
        self.notes: list[Note] = []
        self.modifiers: list[Modifier] = []
        self.load_from_file(filePath)
        

    def load_from_file(self, filePath: str):
        sections = read_sections(filePath)
        part = parse_beatmap(sections.get('Difficulty', []))
        self.circleSize = float(part['CircleSize'])
        self.overallDifficulty = float(part['OverallDifficulty'])
        self.approachRate = float(part.get('ApproachRate', self.overallDifficulty))
        self.sliderMultiplier = float(part['SliderMultiplier'])
        self.sliderTickRate = float(part['SliderTickRate'])

        self.timingPoints = [TimingPoint.load_from_line(line) for line in sections.get('TimingPoints', [])]

        self.notes = [Note.load_from_line(line) for line in sections.get('HitObjects', [])]
        self.notes.sort(key=lambda note: note.startTime)
        self.modifiers = []
        self._compute_slider_durations()

    def timing_at(self, time: float) -> tuple[float, float]:
        beatLength = None
        slider_velocity = 1.0

        for timingPoint in self.timingPoints:
            if timingPoint.time > time and beatLength is not None:
                break
            if timingPoint.uninherited:
                beatLength = timingPoint.beatLength
                slider_velocity = 1.0
            else:
                slider_velocity = 100.0 / min(max(-timingPoint.beatLength, 10.0), 1000.0)
        if beatLength is None:
            raise ValueError(f"Beatmap sem TimingPoint")
        return beatLength, slider_velocity

    def _compute_slider_durations(self):
        for note in self.notes:
            if note.noteType == NoteType.SLIDER:
                beatLength, sv = self.timing_at(note.startTime)
                span = note.length / (self.sliderMultiplier * 100.0 * sv) * beatLength
                note.set_end_time(span)
    
    @property
    def circleRadius(self) -> float:
        return 54.4 - 4.48 * self.circleSize

    @property
    def approachRateMs(self) -> float:
        approachRate = self.approachRate
        if approachRate < 5:
            return 1200.0 + 600.0 * (5 - approachRate) / 5
        elif approachRate > 5:
            return 1200.0 - 750.0 * (approachRate - 5) / 5
        else:
            return 1200.0
        
    @property
    def hitWindow(self) -> dict[int, float]:
        overallDifficulty = self.overallDifficulty
        return {
            300: 80.0 - 6.0 * overallDifficulty,
            100: 140.0 - 8.0 * overallDifficulty,
            50: 200.0 - 10.0 * overallDifficulty
        }

if __name__ == "__main__":
    beatmap = Beatmap(beatmapFile)
    print(f"Circle Size: {beatmap.circleSize}")
    print(f"Overall Difficulty: {beatmap.overallDifficulty}")
    print(f"Approach Rate: {beatmap.approachRate}")
    print(f"Slider Multiplier: {beatmap.sliderMultiplier}")
    print(f"Slider Tick Rate: {beatmap.sliderTickRate}")
    print(f"Timing Points: {len(beatmap.timingPoints)}")
    print(f"Notes: {len(beatmap.notes)}")