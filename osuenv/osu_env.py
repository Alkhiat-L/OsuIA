import math
from collections import deque
from pathlib import Path

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from osuenv.renderer import FOLLOW_CIRCLE_SCALE, HIT, MISSED, PENDING, frame_size, render_frame
from osu.beatmap import Beatmap, parse_beatmap, read_sections, MAPS_DIR
from osu.objects.Notes import NoteType
from utils import Position

PLAYFIELD_WIDTH, PLAYFIELD_HEIGHT = 512, 384
PRESS_PENALTY = 0.05
JERK_PENALTY = 0.002
SHAPING = 0.3



def _dist(a: Position, b: Position) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


class OsuEnv(gym.Env):

    def __init__(self, maps=MAPS_DIR, fps: int = 30, scale: float = 0.25,
                 frame_stack: int = 4, max_speed: float = 2500.0,
                 segment_notes: int | None = None, min_gap: float | None = None):
        super().__init__()
        path = Path(maps)
        self.mapFiles = sorted(path.rglob("*.osu")) if path.is_dir() else [path]
        if not self.mapFiles:
            raise FileNotFoundError(f"Nenhum .osu encontrado em {path}")
        self._cache: dict[Path, Beatmap | None] = {}
        self.segment_notes = segment_notes
        self.min_gap = min_gap

        self.dt = 1000.0 / fps
        self.scale = scale
        self.frame_stack = frame_stack
        self.maxStep = max_speed * self.dt / 1000.0

        height, width = frame_size(scale)
        self.observation_space = spaces.Box(0, 255, (frame_stack, height, width), np.uint8)
        self.action_space = spaces.Box(-1.0, 1.0, (3,), np.float32)
        self._frames: deque = deque(maxlen=frame_stack)

    def _load(self, path: Path):
        try:
            general = parse_beatmap(read_sections(path).get("General", []))
            if general.get("Mode", "0") != "0":
                return None
            beatmap = Beatmap(path)
            notes = beatmap.notes
            if len(notes) < 2:
                return None
            if self.min_gap is not None:
                gaps = [b.startTime - a.endTime for a, b in zip(notes, notes[1:])]
                if min(gaps) < self.min_gap:
                    return None
            return beatmap
        except Exception as error:
            print(f"[OsuEnv] mapa ignorado ({path.name}): {error}")
            return None

    def _choose_map(self, forced=None):
        for _ in range(100):
            path = Path(forced) if forced else \
                self.mapFiles[int(self.np_random.integers(len(self.mapFiles)))]
            if path not in self._cache:
                self._cache[path] = self._load(path)
            if self._cache[path] is not None:
                return path, self._cache[path]
            if forced:
                break
        raise RuntimeError("Nenhum mapa válido encontrado")

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        path, beatmap = self._choose_map((options or {}).get("map"))
        self.beatmap = beatmap
        self.mapName = path.name
        self.windows = beatmap.hitWindow
        self.radius = beatmap.circleRadius
        self.approachingTime = beatmap.approachRateMs

        notes = beatmap.notes
        first, last = 0, len(notes)
        if self.segment_notes and len(notes) > self.segment_notes:
            first = int(self.np_random.integers(0, len(notes) - self.segment_notes + 1))
            last = first + self.segment_notes
        self.lastIndex = last
        self.statuses = [HIT] * first + [PENDING] * (last - first) + [HIT] * (len(notes) - last)
        self.index = first
        self.time = notes[first].startTime - self.approachingTime - 500.0
        self.endOfMap = max(n.endTime for n in notes[first:last]) + self.windows[50] + 500.0

        self.active = None
        self.tracked = 0
        self.total = 0
        self.cursor = Position(PLAYFIELD_WIDTH / 2, PLAYFIELD_HEIGHT / 2)
        self.clickHeld = False
        self.prevTarget = None
        self.prevAction = np.zeros(2, np.float32)
        self.counts = {300: 0, 100: 0, 50: 0, 0: 0}
        self.presses = 0
        self.heldSteps = 0
        self.steps = 0
        self.distSum = 0.0
        self.distN = 0

        frame = self._render()
        self._frames.clear()
        for _ in range(self.frame_stack):
            self._frames.append(frame)
        return self._observation(), self._info()

    def step(self, action):
        action = np.clip(np.asarray(action, dtype=np.float32), -1.0, 1.0)
        self.time += self.dt
        self.cursor = Position(
            min(max(self.cursor.x + action[0] * self.maxStep, 0.0), PLAYFIELD_WIDTH),
            min(max(self.cursor.y + action[1] * self.maxStep, 0.0), PLAYFIELD_HEIGHT),
        )
        held = bool(action[2] > 0)
        pressed = held and not self.clickHeld
        self.clickHeld = held
        self.steps += 1
        self.heldSteps += int(held)
        self.presses += int(pressed)

        reward = 0.0
        if pressed:
            reward += self._handle_press()
        reward += self._update_slider(held)
        reward += self._settle_misses()
        reward += self._shaping()
        reward -= JERK_PENALTY * float(np.linalg.norm(action[:2] - self.prevAction))
        self.prevAction = action[:2].copy()

        terminated = self.time > self.endOfMap
        self._frames.append(self._render())
        return self._observation(), reward, terminated, False, self._info()

    def render(self):
        return self._frames[-1]

    def _handle_press(self) -> float:
        if self.index >= self.lastIndex:
            return -PRESS_PENALTY
        note = self.beatmap.notes[self.index]
        if note.noteType == NoteType.SPINNER:
            return -PRESS_PENALTY

        delta = abs(self.time - note.startTime)
        inside = _dist(self.cursor, note.position) <= self.radius
        if not inside or delta > self.windows[50]:
            return -PRESS_PENALTY

        if delta <= self.windows[300]:
            judgment = 300
        elif delta <= self.windows[100]:
            judgment = 100
        else:
            judgment = 50
        self.counts[judgment] += 1
        self.statuses[self.index] = HIT
        if note.noteType == NoteType.SLIDER and self.active is None:
            self.active = note
            self.tracked = 0
            self.total = 0
        self.index += 1
        return {300: 1.0, 100: 0.5, 50: 0.2}[judgment]

    def _update_slider(self, held: bool) -> float:
        slider = self.active
        if slider is None:
            return 0.0
        if self.time <= slider.endTime:
            follows = held and _dist(self.cursor, slider.position_at(self.time)) \
                <= self.radius * FOLLOW_CIRCLE_SCALE
            self.total += 1
            self.tracked += int(follows)
            return 0.02 if follows else -0.02

        ratio = self.tracked / max(self.total, 1)
        self.active = None
        if ratio >= 0.9:
            return 1.0
        return 0.3 if ratio >= 0.5 else -0.5

    def _settle_misses(self) -> float:
        notes = self.beatmap.notes
        reward = 0.0
        while self.index < self.lastIndex:
            note = notes[self.index]
            if note.noteType == NoteType.SPINNER:
                if self.time >= note.startTime:
                    self.statuses[self.index] = HIT
                    self.index += 1
                    continue
                break
            if self.time > note.startTime + self.windows[50]:
                self.statuses[self.index] = MISSED
                self.counts[0] += 1
                reward -= 1.0
                self.index += 1
                continue
            break
        return reward

    def _target(self):
        if self.active is not None:
            return ("slider", self.index), self.active.position_at(self.time)
        if self.index < self.lastIndex:
            note = self.beatmap.notes[self.index]
            if note.noteType != NoteType.SPINNER and \
                    note.startTime - self.time <= self.approachingTime:
                return ("note", self.index), note.position
        return None

    def _shaping(self) -> float:
        target = self._target()
        if target is None:
            self.prevTarget = None
            return 0.0
        key, position = target
        distance = _dist(self.cursor, position)
        self.distSum += distance
        self.distN += 1
        reward = 0.0
        if self.prevTarget is not None and self.prevTarget[0] == key:
            reward = SHAPING * (self.prevTarget[1] - distance) / PLAYFIELD_WIDTH
        self.prevTarget = (key, distance)
        return reward

    def _render(self):
        return render_frame(self.beatmap, self.statuses, self.time, self.cursor,
                            self.active, self.scale)

    def _observation(self):
        return np.array(self._frames, dtype=np.uint8)

    def _info(self):
        return {"time": self.time, "index": self.index, "map": self.mapName,
                "counts": dict(self.counts),
                "presses": self.presses,
                "heldFrac": self.heldSteps / max(self.steps, 1),
                "meanDist": self.distSum / max(self.distN, 1)}