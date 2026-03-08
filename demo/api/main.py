"""
Demo API: run one episode with a given drift scenario and return step-by-step trajectory.
"""

import os
import threading
import time
from typing import Any, List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Start mock API in background so env can call it
def _start_backend():
    import uvicorn
    uvicorn.run(
        "backend.api.app:app",
        host="127.0.0.1",
        port=8000,
        log_level="warning",
    )

_thread = None
def ensure_backend():
    global _thread
    if os.environ.get("DISPATCH_API_URL"):
        return  # API runs as separate service (e.g. Docker)
    if _thread is None or not _thread.is_alive():
        _thread = threading.Thread(target=_start_backend, daemon=True)
        _thread.start()
        time.sleep(1.5)


app = FastAPI(title="Dispatch Demo API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_loaded_model = None


def _get_model():
    """Load trained PPO model if it exists; cache for reuse."""
    global _loaded_model
    if _loaded_model is not None:
        return _loaded_model
    model_path = os.path.join(os.path.dirname(__file__), "..", "..", "models", "ppo_dispatch.zip")
    if not os.path.exists(model_path):
        model_path = "models/ppo_dispatch.zip"
    if os.path.exists(model_path):
        try:
            from stable_baselines3 import PPO
            _loaded_model = PPO.load(model_path)
        except Exception:
            pass
    return _loaded_model


class RunEpisodeRequest(BaseModel):
    drift_type: str = "schema"  # schema | api | policy | none
    use_agent: bool = True      # use trained model if available


class PickupDropoff(BaseModel):
    lat: float
    lon: float


class RunEpisodeResponse(BaseModel):
    trajectory: List[dict]
    success: bool
    total_reward: float
    steps: int
    agent_used: bool
    pickup: PickupDropoff
    dropoff: PickupDropoff
    drift_type: str  # schema | api | policy | none
    active_drifts: List[str] = []


@app.get("/")
def root():
    """Root route so GET / does not 404; API docs at /docs."""
    return {"message": "Dispatch Demo API", "docs": "/docs", "health": "/health"}


# Pickup/dropoff coords match env hardcoded values (SF bay)
PICKUP = {"lat": 37.77, "lon": -122.42}
DROPOFF = {"lat": 37.80, "lon": -122.45}


def _active_drifts_for_type(drift_type: str) -> List[str]:
    from backend.drift.engine import (
        DriftType,
        SCHEMA_DRIFT_BASE_FARE_TO_INITIAL_PRICE,
        API_DRIFT_MATCH_TO_DISPATCH_V2,
        POLICY_DRIFT_MIN_RATING_4_7,
    )
    if drift_type == "none":
        return []
    try:
        dt = DriftType(drift_type)
    except ValueError:
        return []
    if dt == DriftType.SCHEMA:
        return [SCHEMA_DRIFT_BASE_FARE_TO_INITIAL_PRICE]
    if dt == DriftType.API:
        return [API_DRIFT_MATCH_TO_DISPATCH_V2]
    if dt == DriftType.POLICY:
        return [POLICY_DRIFT_MIN_RATING_4_7]
    return []


@app.post("/run_episode", response_model=RunEpisodeResponse)
def run_episode(req: RunEpisodeRequest) -> RunEpisodeResponse:
    ensure_backend()
    from backend.env.dispatch_env import DispatchEnv
    from backend.drift.engine import DriftType

    drift_type = None
    drift_type_str = req.drift_type
    if req.drift_type != "none":
        try:
            drift_type = DriftType(req.drift_type)
        except ValueError:
            drift_type = DriftType.SCHEMA
            drift_type_str = "schema"

    model = _get_model() if req.use_agent else None
    agent_used = model is not None

    base_url = os.environ.get("DISPATCH_API_URL", "http://127.0.0.1:8000")
    env = DispatchEnv(base_url=base_url, drift_type=drift_type)
    obs, info = env.reset()
    trajectory = [{"step": 0, "observation": obs.tolist(), "state": env.state(), "reward": 0.0}]
    total_reward = 0.0
    success = False
    for step_i in range(1, 51):
        if model is not None:
            action, _ = model.predict(obs, deterministic=True)
            action = int(action)
        else:
            action = 0
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        trajectory.append({
            "step": step_i,
            "action": action,
            "observation": obs.tolist(),
            "state": env.state(),
            "reward": reward,
            "terminated": terminated,
            "truncated": truncated,
        })
        if terminated:
            success = env.state().get("phase") == 4
            break
        if truncated:
            break
    env.close()
    return RunEpisodeResponse(
        trajectory=trajectory,
        success=success,
        total_reward=total_reward,
        steps=len(trajectory),
        agent_used=agent_used,
        pickup=PickupDropoff(**PICKUP),
        dropoff=PickupDropoff(**DROPOFF),
        drift_type=drift_type_str,
        active_drifts=_active_drifts_for_type(drift_type_str),
    )


@app.get("/health")
def health():
    return {"status": "ok"}
