"""
Train the dispatch reliability agent with SB3 (PPO) using the OpenEnv-compatible environment.
Starts the mock API in a background thread so no separate process is needed.
Logs to Weights & Biases.
"""

import os
import threading
import time

from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv

from stable_baselines3.common.callbacks import BaseCallback

# Optional W&B
try:
    import wandb
    WANDB_AVAILABLE = True
except ImportError:
    WANDB_AVAILABLE = False


class WandbLoggingCallback(BaseCallback):
    """Log episode reward and length to W&B."""
    def _on_step(self) -> bool:
        if not WANDB_AVAILABLE:
            return True
        for info in self.locals.get("infos", []):
            if "episode" in info:
                wandb.log({
                    "episode_reward": info["episode"]["r"],
                    "episode_length": info["episode"]["l"],
                })
        return True


def make_env(base_url: str = "http://127.0.0.1:8000", drift_type=None, seed: int = 0):
    def _init():
        from backend.env.dispatch_env import DispatchEnv
        env = DispatchEnv(base_url=base_url, drift_type=drift_type, seed=seed)
        env = Monitor(env)
        return env
    return _init


def run_api_in_thread(port: int = 8000):
    """Run FastAPI app in a daemon thread."""
    import uvicorn
    def run():
        uvicorn.run(
            "backend.api.app:app",
            host="127.0.0.1",
            port=port,
            log_level="warning",
        )
    t = threading.Thread(target=run, daemon=True)
    t.start()
    time.sleep(1.5)
    return t


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=50_000)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--drift", type=str, default="schema", choices=["schema", "api", "policy", "none"])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-wandb", action="store_true", help="Disable W&B logging")
    args = parser.parse_args()

    base_url = f"http://127.0.0.1:{args.port}"
    run_api_in_thread(port=args.port)

    from backend.drift.engine import DriftType
    drift_type = None
    if args.drift != "none":
        drift_type = DriftType(args.drift)

    env_factory = make_env(base_url=base_url, drift_type=drift_type, seed=args.seed)
    env = DummyVecEnv([env_factory])

    callbacks = []
    if WANDB_AVAILABLE and not args.no_wandb and os.environ.get("WANDB_API_KEY"):
        wandb.init(project="openenv-dispatch", config={"drift": args.drift, "steps": args.steps})
        callbacks.append(WandbLoggingCallback())

    model = PPO(
        "MlpPolicy",
        env,
        verbose=1,
        learning_rate=3e-4,
        n_steps=128,
        batch_size=64,
        n_epochs=10,
        gamma=0.99,
        seed=args.seed,
    )

    model.learn(total_timesteps=args.steps, callback=callbacks if callbacks else None)
    os.makedirs("models", exist_ok=True)
    model.save("models/ppo_dispatch")
    env.close()
    print("Training done. Model saved to models/ppo_dispatch.zip")


if __name__ == "__main__":
    main()
