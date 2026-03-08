"""OpenEnv adapter: expose DispatchEnv via OpenEnv-compatible interface (reset, step, state)."""

from typing import Any, Optional

from backend.env.dispatch_env import DispatchEnv
from backend.drift.engine import DriftType


class DispatchOpenEnvAdapter:
    """
    Wraps DispatchEnv so it can be used with OpenEnv tooling.
    Implements reset(), step(), state() as required by OpenEnv.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        drift_type: Optional[DriftType] = None,
        seed: Optional[int] = None,
    ):
        self._env = DispatchEnv(base_url=base_url, drift_type=drift_type, seed=seed)

    def reset(self, seed: Optional[int] = None, options: Optional[dict] = None) -> tuple[Any, dict]:
        """OpenEnv reset: returns (observation, info)."""
        return self._env.reset(seed=seed, options=options)

    def step(self, action: int) -> tuple[Any, float, bool, bool, dict]:
        """OpenEnv step: returns (observation, reward, terminated, truncated, info)."""
        return self._env.step(action)

    def state(self) -> dict:
        """OpenEnv state: current environment state."""
        return self._env.state()

    @property
    def observation_space(self):
        return self._env.observation_space

    @property
    def action_space(self):
        return self._env.action_space

    def close(self) -> None:
        self._env.close()
