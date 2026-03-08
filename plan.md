---
name: Ride-Sharing Dispatch RL Environment
overview: "Design and implement a greenfield ride-sharing dispatch reliability environment: Gymnasium-based RL env with drift injection, FastAPI mock APIs, SB3 training, Patronus/Unsloth integration, and a Next.js + FastAPI demo, all containerized with Docker."
todos: []
isProject: false
---

# Ride-Sharing Dispatch RL Environment – Implementation Plan

## Current State

The workspace contains only a `.env` file (W&B, Kaggle, Northflank keys). No application code, dependencies, or project structure exist yet. This plan is greenfield.

---

## Core Workflow Loop (Failure → Repair → Success)

The intended episode flow:

1. **Workflow runs** – Env advances through request → match → fare → confirm → payment.
2. **Drift occurs** – Schema / API / policy change is applied (e.g., at a fixed step or episode start).
3. **Step fails** – The next API call fails (e.g., fare calculation error because response now uses `initial_price` instead of `base_fare`).
4. **Agent observes failure state** – Observation includes workflow phase, last error, and drift signal.
5. **Agent takes repair action** – e.g. remap `base_fare` → `initial_price`, switch endpoint, or adjust policy.
6. **Workflow resumes successfully** – Agent retries; workflow completes (match → fare → confirm → payment).

**Reward**: Given **only** when the workflow completes successfully after repair. No reward for partial progress or for success without having encountered (and repaired) drift. Optionally small negative reward per step or on unrecoverable failure to encourage fast, correct repairs.

**Example (Uber-style):**

| Stage | What happens |
|-------|----------------|
| Drift event | `base_fare` → `initial_price` (schema change) |
| Workflow fails | Fare calculation step errors (client expects `base_fare`) |
| Agent action | Remap `base_fare` → `initial_price` in client or request |
| Workflow repaired | Dispatch continues; match → fare → confirm → payment complete |
| Reward | Positive reward granted (workflow completed successfully after repair) |

---

## Architecture Overview

```mermaid
flowchart TB
  subgraph training [Training Pipeline]
    SB3[SB3 PPO/DQN]
    Env[Gymnasium Env]
    Drift[Drift Engine]
    Env --> Drift
    SB3 --> Env
  end
  subgraph sim [Simulation Layer]
    API[FastAPI Mock APIs]
    Schema[Pydantic Schemas]
    API --> Schema
    Env --> API
  end
  subgraph eval [Evaluation]
    Patronus[Patronus AI]
    LLM[Unsloth/LLM]
    Patronus --> policy_check
    LLM --> schema_reasoning
  end
  subgraph demo [Demo]
    Next[Next.js Frontend]
    FastAPI_Demo[FastAPI Backend]
    Next --> FastAPI_Demo
  end
  training --> eval
  Demo --> sim
```

---

## 1. Project Structure

Proposed layout:

- **`backend/`** – RL environment, drift engine, and training entrypoints
  - `env/` – Gymnasium environment (state, action, reward, step/reset)
  - `drift/` – Drift generator (schema, API, policy) and injection logic
  - `api/` – FastAPI mock ride-dispatch service (match, fare, confirm, payment)
  - `schemas/` – Pydantic models and JSON Schema; used by API and drift
  - `agent/` – Optional LLM-based reasoning (Unsloth) for interpreting drift
  - `train.py` – SB3 training script; W&B/TensorBoard logging
  - `evaluate.py` – Patronus AI workflow compliance checks
- **`demo/`** – Next.js app + FastAPI backend for visualizing episodes and drift
- **`docker/`** – Dockerfile(s) and docker-compose for env, API, and demo
- **Root**: `requirements.txt` (or `pyproject.toml`), `README.md`, `.env.example`

---

## 2. Simulation Layer – FastAPI Mock APIs

- **Purpose**: Simulate the ride-dispatch backend that the agent interacts with. Drift will be applied by changing schemas/endpoints/policies used here.
- **Endpoints** (pre-drift naming; post-drift variants introduced by drift engine):
  - `POST /match_driver` (or `/dispatch/v2` after API drift) – request body: pickup/dropoff, time; response: driver_id, eta, vehicle_info.
  - `POST /calculate_fare` – input: trip_id, distance_km, duration_min; response: `base_fare` (or `initial_price` after schema drift), total, breakdown.
  - `POST /confirm_ride` – trip_id, driver_id; returns confirmation or error.
  - `POST /process_payment` – trip_id, amount; returns payment_id, status.
- **Implementation**: FastAPI app in `backend/api/`. All request/response bodies defined with **Pydantic** models in `backend/schemas/`. Use a small in-memory store (e.g., dict or SQLite) for trips and drivers so multiple step calls in an episode can share state.
- **Policies**: Encode rules in the API layer (e.g., minimum driver rating 4.5; after policy drift, 4.7). Reject match/confirm if rule violated; environment observes failure and uses it for reward.

---

## 3. Drift Engine

- **Location**: `backend/drift/`.
- **Drift types**:
  1. **Schema drift**: Rename/remove/add fields (e.g., `base_fare` → `initial_price`). Implement as a mapping layer: "current" schema used by the agent vs "legacy" names used internally, or swap response model in FastAPI to a drifted schema.
  2. **API contract drift**: Change paths (e.g., `/match_driver` → `/dispatch/v2`) and/or method. The env (or a thin client) calls the API; after drift, the client must use the new path or receive 404/4xx.
  3. **Policy drift**: Change thresholds (e.g., min rating 4.5 → 4.7). Implement as config or rule functions inside the FastAPI service; drift engine updates these between episodes (or at a random step).
- **Injection**: At episode start or at fixed/random step indices, apply one or more drift events. Store "active drift" state (current schema map, current endpoints, current policy params) so the env and API behave consistently for the rest of the episode.
- **Data**: Use NumPy/Pandas only where useful (e.g., generating trip distances, times, or driver pools). No need for a heavy data pipeline; focus on clear drift triggers and state.

---

## 4. Gymnasium Environment (OpenEnv-Compatible)

- **Interface**: Standard Gymnasium `Env`: `reset(seed, options)`, `step(action)`, `observation_space`, `action_space`. Optionally implement `state()` if you adopt OpenEnv later for remote/HTTP execution.
- **Episode flow**: One episode = one ride request through the full workflow (request → match → fare → confirm → payment). Optionally allow multiple rides per episode for longer horizons.
- **State (observation)**:
  - Structured state: e.g., workflow phase (requested, matched, fare_calculated, confirmed, paid), last API response (or error code), current drift description (e.g., "base_fare renamed to initial_price"). Flatten or use Dict space; keep small for PPO/DQN.
  - Optionally include raw fields from last response (numeric/categorical) for the agent to react to schema changes.
- **Actions**: Discrete or MultiDiscrete corrective actions, e.g.:
  - No-op
  - Remap field X to Y (for schema drift)
  - Update endpoint for "match" or "fare" (for API drift)
  - Recalculate fare (e.g., after fixing schema)
  - Retry dispatch with updated policy (e.g., after policy drift)
  - Reset / request new driver (reroute)
- **Rewards**: **Sparse success reward**: positive reward only when the workflow completes successfully (ride dispatched and payment processed) after the agent has repaired any drift-induced failure. Negative or zero for episodes that never complete, that complete without having repaired a failure, or that violate policy; optional small negative per step to encourage fast recovery.
- **Termination**: Episode ends when ride is paid or max steps reached (or hard failure). Truncation when max steps; termination when done (success or unrecoverable failure).
- **API client**: Env uses `httpx` or `requests` to call the FastAPI mock APIs (running in the same process or as a subprocess/Docker). Drift state is applied so that the "current" API reflects the drifted schema/contract/policy.

---

## 5. RL Training (Stable-Baselines3)

- **Algorithm**: PPO or DQN (SB3 supports both with Gymnasium). Start with PPO for stability; DQN if action space is small and discrete.
- **Entrypoint**: `backend/train.py` – create env, wrap with SB3 (e.g., `Monitor` for logging), instantiate `PPO`/`DQN`, call `model.learn()`.
- **Logging**: Weights & Biases (W&B) and/or TensorBoard via SB3's `callback` (e.g., `WandbCallback`, `TensorboardCallback`). Log reward, episode length, success rate, and optionally drift type per episode.
- **Reproducibility**: Set `seed` in env and SB3; document in README.

---

## 6. Evaluation and Guardrails – Patronus AI

- **Purpose**: After the agent applies corrective actions, evaluate that the repaired workflow still obeys policies and logical constraints (e.g., fare within bounds, driver meets min rating, no invalid dispatch).
- **Integration**: Use Patronus API (Python SDK) from `evaluate.py`: run after an episode or a batch of episodes. Input: trajectory (actions, API responses, final outcome). Evaluator: custom or safety/alignment evaluator that checks "dispatch decision is valid and policy-compliant." Output: pass/fail or score; can be used as an additional reward signal or only for reporting.
- **Placement**: Call Patronus from `evaluate.py` or from a callback in training that runs periodically on saved trajectories.

---

## 7. Unsloth AI – LLM Reasoning for Schema Changes

- **Purpose**: Let the agent use an LLM to reason about drift (e.g., "base_fare is now initial_price") and suggest or choose corrective actions.
- **Options**:
  - **Option A (heuristic agent)**: Pure SB3 policy; no LLM. Fastest to implement.
  - **Option B (hybrid)**: SB3 chooses high-level action; LLM (Unsloth inference) takes observation + drift description and outputs suggested remaps or endpoint names; SB3 or a rule layer uses this to parameterize the action (e.g., which field to remap).
  - **Option C (LLM as policy)**: Replace SB3 with an LLM that gets obs + drift and outputs actions; train with RL (e.g., TRL + OpenEnv-style reward). More complex; Unsloth fits here for fine-tuning or inference.
- **Recommendation**: Start with **Option A**; add **Option B** in `backend/agent/` (e.g., a function that calls Unsloth API or local model with prompt: current schema drift description + last error → suggested fix). This keeps the core env and drift logic independent of the LLM.

---

## 8. Workflow Graph (NetworkX)

- **Use**: Represent the ride-dispatch workflow as a directed graph (nodes = stages: request, match, fare, confirm, payment; edges = allowed transitions). Use NetworkX to validate that the agent's path through the workflow is valid and to detect stuck/failed states. Optional: use graph to define legal actions per state (e.g., from "matched" only "calculate_fare" or "remap_and_retry").
- **Location**: `backend/env/workflow.py` or `backend/drift/workflow_graph.py`.

---

## 9. Demo and Visualization (Next.js + FastAPI)

- **Backend**: Small FastAPI app in `demo/api/` (or reuse `backend/api/` with a separate router) that: (1) runs one episode with a given drift scenario, (2) returns step-by-step trajectory (state, action, reward, API responses). Optional: WebSocket for live streaming steps.
- **Frontend**: Next.js app in `demo/frontend/` that:
  - Lets user select drift type (schema / API / policy) and trigger an episode.
  - Displays workflow progress (request → match → fare → confirm → payment), last action, reward, and success/failure.
  - Uses simple charts (e.g., Plotly or Recharts) for reward over steps or over episodes (from training logs).
- **Data flow**: Frontend calls FastAPI → FastAPI runs Gymnasium env (or loads saved trajectory) → returns JSON; frontend renders.

---

## 10. Deployment – Northflank GPU

- **Target**: Run the training script on a **Northflank GPU instance** so training is reproducible and scalable. Use `NORTHFLANK_API_KEY` from `.env` for API access.
- **Setup**: Define a Northflank job or service that (1) uses a GPU-enabled image (e.g., PyTorch/CUDA base), (2) installs dependencies from `requirements.txt`, (3) runs `python train.py` (or `backend/train.py`).
- **Logging**: Stream **reward curves** (and optionally episode length, success rate, drift type) to **Weights & Biases** using `WANDB_API_KEY` from `.env` and SB3's `WandbCallback`. This gives a single place to monitor training runs from Northflank.
- **Artifacts**: Optionally log checkpoints (e.g., `model.save()`) to W&B or to Northflank volumes for later evaluation and demo.

---

## 11. Docker and Reproducibility

- **Images**: (1) Backend: Python image with dependencies, run FastAPI + training entrypoint or only API. (2) Frontend: Node image, build Next.js and serve (or static export).
- **Compose**: `docker-compose.yml` – services: `api` (FastAPI mock), `train` (one-off or long-running), `demo-frontend`, `demo-backend`. Mount code or build from Dockerfile. Env vars from `.env` (W&B, Patronus, Unsloth API keys as needed).
- **Documentation**: `.env.example` with all required keys; README with "Quick start: docker-compose up" and "Run training: docker-compose run train python train.py".

---

## 12. Dependencies Summary

- **Python**: `gymnasium`, `stable-baselines3`, `torch`, `fastapi`, `uvicorn`, `pydantic`, `httpx`, `networkx`, `numpy`, `pandas`, `wandb` (or `tensorboard`), `patronus-ai` (or SDK name per their docs), `unsloth` (or REST client to Unsloth inference endpoint).
- **Demo**: Next.js (React), `recharts` or `plotly`, `fetch` to FastAPI.
- **Dev**: `pytest`, `pytest-asyncio` for env and API tests.

---

## 13. Implementation Order (Suggested)

1. **Schemas and FastAPI mock APIs** – Pydantic models and four endpoints; in-memory state.
2. **Drift engine** – Implement schema, API, and policy drift; inject into API and optionally a client config.
3. **Gymnasium env** – Observation/action spaces, step/reset, reward, termination; env calls FastAPI.
4. **SB3 training** – `train.py`, logging (W&B/TensorBoard), basic hyperparameters.
5. **Patronus evaluation** – `evaluate.py` and integration with workflow outcome.
6. **Unsloth (optional)** – LLM helper in `agent/` for schema reasoning.
7. **NetworkX workflow** – Graph and legal-action logic.
8. **Demo** – FastAPI episode runner + Next.js UI.
9. **Docker** – Dockerfile(s) and docker-compose.

---

## 14. OpenEnv Note

You can keep the env as a standard Gymnasium env and later wrap it with OpenEnv for HTTP/remote execution if needed. The plan does not depend on OpenEnv initially; adding `state()` and an OpenEnv adapter can be a follow-up step once the core env and training pipeline are stable.
