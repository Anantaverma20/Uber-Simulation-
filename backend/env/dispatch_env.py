"""OpenEnv-compatible Gymnasium environment for ride-dispatch reliability.

Implements reset(), step(), and state() for OpenEnv. Uses Gymnasium observation/action
spaces so SB3 can train. Calls FastAPI mock APIs (match, fare, confirm, payment);
drift is applied via store config; agent repairs via actions.
"""

from typing import Any, Optional, Tuple

import gymnasium as gym
import httpx
import numpy as np
from gymnasium import spaces

from backend.api.store import get_config
from backend.drift.engine import DriftEngine, DriftType, clear_drift

# Workflow phases
PHASE_REQUEST = 0
PHASE_MATCHED = 1
PHASE_FARE_DONE = 2
PHASE_CONFIRMED = 3
PHASE_PAID = 4
PHASE_FAILED = 5
MAX_PHASE = 5

# Actions
ACTION_NOOP = 0
ACTION_REMAP_BASE_FARE = 1
ACTION_USE_DISPATCH_V2 = 2
ACTION_RECALC_FARE = 3
ACTION_RETRY_POLICY = 4
ACTION_NEW_DRIVER = 5
N_ACTIONS = 6

# Reward
REWARD_SUCCESS = 1.0
REWARD_FAIL = -0.5
REWARD_STEP = -0.01
MAX_STEPS_PER_EPISODE = 50


class DispatchEnv(gym.Env):
    """Ride-dispatch reliability env: complete workflow with drift and repair actions."""

    metadata = {"render_modes": []}

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        drift_type: Optional[DriftType] = None,
        seed: Optional[int] = None,
    ):
        super().__init__()
        self.base_url = base_url.rstrip("/")
        self.drift_type = drift_type
        self._seed = seed
        self._rng = np.random.default_rng(seed)
        # Observation: phase (6), last_error (4: none/400/404/503), drift_applied (1), steps (1) -> flatten
        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(12,),
            dtype=np.float32,
        )
        self.action_space = spaces.Discrete(N_ACTIONS)
        # State for OpenEnv state()
        self._phase = PHASE_REQUEST
        self._trip_id: Optional[str] = None
        self._driver_id: Optional[str] = None
        self._fare_total: Optional[float] = None
        self._last_error_code = 0
        self._steps = 0
        self._drift_applied = False
        self._repaired = False
        self._client: Optional[httpx.Client] = None
        self._drift_engine: Optional[DriftEngine] = None
        # Client-side repair state (env uses legacy until agent repairs)
        self._client_match_path = "/match_driver"
        self._client_fare_key = "base_fare"

    def _client_get(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(base_url=self.base_url, timeout=10.0)
        return self._client

    def _post(self, path: str, json: dict) -> Tuple[Optional[dict], int, Optional[str]]:
        try:
            r = self._client_get().post(path, json=json)
            if r.is_success:
                return r.json(), r.status_code, None
            return None, r.status_code, r.text
        except Exception as e:
            return None, -1, str(e)

    def _apply_drift(self) -> None:
        if self._drift_engine is not None or self.drift_type is None:
            return
        # Apply drift on the server (works in-process AND across containers)
        self._post("/internal/apply_drift", {"drift_type": self.drift_type.value})
        # Also apply in-process for direct config access
        self._drift_engine = DriftEngine(seed=self._seed)
        self._drift_engine.apply_drift_type(self.drift_type)
        self._drift_applied = True

    def _obs(self) -> np.ndarray:
        phase_one_hot = np.zeros(6, dtype=np.float32)
        if 0 <= self._phase <= 5:
            phase_one_hot[self._phase] = 1.0
        error_one_hot = np.zeros(4, dtype=np.float32)
        if self._last_error_code == 0:
            error_one_hot[0] = 1.0
        elif self._last_error_code == 400:
            error_one_hot[1] = 1.0
        elif self._last_error_code == 404:
            error_one_hot[2] = 1.0
        elif self._last_error_code == 503:
            error_one_hot[3] = 1.0
        else:
            error_one_hot[1] = 1.0  # generic
        drift = 1.0 if self._drift_applied else 0.0
        steps_norm = min(1.0, self._steps / MAX_STEPS_PER_EPISODE)
        return np.concatenate([phase_one_hot, error_one_hot, [drift], [steps_norm]], dtype=np.float32)

    def state(self) -> dict:
        """OpenEnv requirement: return current environment state."""
        return {
            "phase": self._phase,
            "trip_id": self._trip_id,
            "driver_id": self._driver_id,
            "fare_total": self._fare_total,
            "last_error_code": self._last_error_code,
            "steps": self._steps,
            "drift_applied": self._drift_applied,
            "repaired": self._repaired,
        }

    def reset(
        self,
        seed: Optional[int] = None,
        options: Optional[dict] = None,
    ) -> Tuple[np.ndarray, dict]:
        super().reset(seed=seed)
        if seed is not None:
            self._rng = np.random.default_rng(seed)
            self._seed = seed
        # Reset API store (also resets drift config on the server)
        self._post("/internal/reset", {})
        clear_drift()  # Also reset in-process config (same process training)
        self._drift_engine = None
        self._phase = PHASE_REQUEST
        self._trip_id = None
        self._driver_id = None
        self._fare_total = None
        self._last_error_code = 0
        self._steps = 0
        self._drift_applied = False
        self._repaired = False
        self._client_match_path = "/match_driver"
        self._client_fare_key = "base_fare"
        # Apply drift at start of episode if configured
        if self.drift_type is not None:
            self._apply_drift()
        return self._obs(), {"state": self.state()}

    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, dict]:
        self._steps += 1
        reward = REWARD_STEP
        terminated = False
        truncated = self._steps >= MAX_STEPS_PER_EPISODE

        # Apply repair actions (client-side: which endpoint and which response field to use)
        if action == ACTION_REMAP_BASE_FARE:
            self._repaired = True
            self._client_fare_key = "initial_price"
        elif action == ACTION_USE_DISPATCH_V2:
            self._repaired = True
            self._client_match_path = "/dispatch/v2"
        elif action == ACTION_NEW_DRIVER:
            self._repaired = True
            self._post("/internal/add_premium_driver", {})
        elif action == ACTION_RETRY_POLICY:
            self._repaired = True

        match_path = self._client_match_path

        if self._phase == PHASE_REQUEST:
            data, status, err = self._post(
                match_path,
                {
                    "pickup_lat": 37.77,
                    "pickup_lon": -122.42,
                    "dropoff_lat": 37.80,
                    "dropoff_lon": -122.45,
                },
            )
            self._last_error_code = status if status != 200 else 0
            if status == 200 and data:
                self._trip_id = data.get("trip_id")
                self._driver_id = data.get("driver_id")
                self._phase = PHASE_MATCHED

        elif self._phase == PHASE_MATCHED and self._trip_id:
            data, status, _ = self._post(
                "/calculate_fare",
                {"trip_id": self._trip_id, "distance_km": 5.2, "duration_min": 12.0},
            )
            self._last_error_code = status if status != 200 else 0
            if status == 200 and data:
                # Strict: only read the key the client currently expects.
                # If schema drifted (response has initial_price) but client
                # still expects base_fare, this returns None and the step fails.
                fare_value = data.get(self._client_fare_key)
                if fare_value is not None:
                    self._fare_total = data.get("total", fare_value)
                    self._phase = PHASE_FARE_DONE
                else:
                    self._last_error_code = 400

        elif self._phase == PHASE_FARE_DONE and self._trip_id and self._driver_id:
            data, status, _ = self._post(
                "/confirm_ride",
                {"trip_id": self._trip_id, "driver_id": self._driver_id},
            )
            self._last_error_code = status if status != 200 else 0
            if status == 200 and data and data.get("confirmed"):
                self._phase = PHASE_CONFIRMED

        elif self._phase == PHASE_CONFIRMED and self._trip_id and self._fare_total is not None:
            data, status, _ = self._post(
                "/process_payment",
                {"trip_id": self._trip_id, "amount": self._fare_total},
            )
            self._last_error_code = status if status != 200 else 0
            if status == 200 and data and data.get("status") == "completed":
                self._phase = PHASE_PAID
                reward = REWARD_SUCCESS
                terminated = True

        if truncated and not terminated:
            reward = REWARD_FAIL

        return self._obs(), reward, terminated, truncated, {"state": self.state()}

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
