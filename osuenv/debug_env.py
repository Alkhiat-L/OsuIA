import cv2
import numpy as np

from osuenv.osu_env import OsuEnv, PLAYFIELD_HEIGHT, PLAYFIELD_WIDTH

SHOW = True


def bot_action(env: OsuEnv) -> np.ndarray:
    notes = env.beatmap.notes
    timeNext = env.time + env.dt
    if env.active is not None:
        position, click = env.active.position_at(timeNext), True
    elif env.index < len(notes):
        note = notes[env.index]
        position = note.position
        click = timeNext >= note.startTime and not env.clickHeld
    else:
        position, click = env.cursor, False

    dx = (position.x - env.cursor.x) / env.maxStep
    dy = (position.y - env.cursor.y) / env.maxStep
    return np.array([np.clip(dx, -1, 1), np.clip(dy, -1, 1),
                     1.0 if click else -1.0], np.float32)


def run(name, policy):
    env = OsuEnv()
    obs, info = env.reset(seed=0)
    total, steps, done = 0.0, 0, False
    while not done:
        obs, reward, done, _, info = env.step(policy(env))
        total += reward
        steps += 1
        if SHOW:
            cv2.imshow("osu sim", cv2.resize(env.render(), None, fx=4, fy=4,
                                             interpolation=cv2.INTER_NEAREST))
            cv2.waitKey(int(env.dt))
    print(f"{name}: recompensa={total:.1f}  passos={steps}  resultados={info['counts']}")
    print(f"  obs shape={obs.shape} dtype={obs.dtype}")
    cv2.destroyAllWindows()


if __name__ == "__main__":
    run("bot", bot_action)
    rng = np.random.default_rng(0)
    run("aleatório", lambda env: rng.uniform(-1, 1, 3).astype(np.float32))