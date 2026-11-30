import math
import sys
import cv2
from stable_baselines3 import PPO

from osuenv.osu_env import OsuEnv
from osu.beatmap import beatmapFile, BASE_DIR

path = sys.argv[1] if len(sys.argv) > 1 else "osu_ppo_final"
model = PPO.load(path)
maps = sys.argv[2] if len(sys.argv) > 2 else BASE_DIR / 'maps_val'
env = OsuEnv(maps=maps)
obs, info = env.reset()

done = False
steps = held = presses = 0
distSum, distN = 0.0, 0
wasHeld = False

while not done:
    action, _ = model.predict(obs, deterministic=True)
    isHeld = bool(action[2] > 0)
    held += int(isHeld)
    presses += int(isHeld and not wasHeld)
    wasHeld = isHeld

    obs, reward, done, _, info = env.step(action)
    steps += 1

    target = env._target()
    if target is not None:
        position = target[1]
        distSum += math.hypot(env.cursor.x - position.x, env.cursor.y - position.y)
        distN += 1

    cv2.imshow("modelo", cv2.resize(env.render(), None, fx=4, fy=4,
                                    interpolation=cv2.INTER_NEAREST))
    cv2.waitKey(int(env.dt))

print(info["counts"])
print(f"cliques={presses}  fração segurando={held / steps:.2f}  "
      f"distância média ao alvo={distSum / max(distN, 1):.0f} (raio do círculo={env.radius:.0f})")
cv2.destroyAllWindows()