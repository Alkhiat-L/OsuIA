from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback, CheckpointCallback
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv

from osu.beatmap import MAPS_DIR
from osuenv.osu_env import OsuEnv

N_ENVS = 8
TOTAL_STEPS = 10_000_000


class HitStatsCallback(BaseCallback):
    def _on_step(self) -> bool:
        for info, done in zip(self.locals["infos"], self.locals["dones"]):
            if not done:
                continue
            counts = info["counts"]
            total = max(sum(counts.values()), 1)
            self.logger.record("osu/prop_300", counts[300] / total)
            self.logger.record("osu/prop_100", counts[100] / total)
            self.logger.record("osu/prop_50", counts[50] / total)
            self.logger.record("osu/prop_miss", counts[0] / total)
        return True


import sys

if __name__ == "__main__":   
    vecEnv = make_vec_env(
        OsuEnv, n_envs=N_ENVS, vec_env_cls=SubprocVecEnv,
        env_kwargs=dict(maps=MAPS_DIR, segment_notes=40, min_gap=250),
    )

    resumeFrom = sys.argv[1] if len(sys.argv) > 1 else None

    def lr_schedule(progress_remaining: float) -> float:
        return 3e-4 * progress_remaining
    
    if resumeFrom:
        model = PPO.load(resumeFrom, env=vecEnv, tensorboard_log="runs", learning_rate=lr_schedule, ent_coef=0.01, target_kl=0.03)
        print(f"Retomando de {resumeFrom} (já tem {model.num_timesteps} passos)")
    else:
        model = PPO(
            "CnnPolicy",
            vecEnv,
            learning_rate=lr_schedule,
            n_steps=1024,
            batch_size=256,
            n_epochs=4,
            gamma=0.995,
            ent_coef=0.01,
            target_kl=0.03,
            policy_kwargs=dict(log_std_init=-1.0),
            tensorboard_log="runs",
            verbose=1,
        )

    callbacks = [
        HitStatsCallback(),
        CheckpointCallback(save_freq=100_000 // N_ENVS, save_path="checkpoints",
                           name_prefix="osu_ppo"),
    ]

    try:
        model.learn(total_timesteps=TOTAL_STEPS, callback=callbacks,
                    reset_num_timesteps=False)
    except KeyboardInterrupt:
        print("Interrompido, salvando...")
    model.save("osu_ppo_final")