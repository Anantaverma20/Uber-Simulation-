---
sdk: docker
app_port: 7860
---

# Ride-Sharing Dispatch RL Environment (OpenEnv)

Uber-style ride-dispatch reliability environment: workflow (request → match → fare → confirm → payment) with **drift** (schema, API, policy). The RL agent learns to repair failures and restore the workflow. Built with **OpenEnv** (mandatory), Gymnasium, Stable-Baselines3, and FastAPI.

## Quick start

### Local (API + training)

1. **Install**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run mock API** (terminal 1)
   ```bash
  python -m uvicorn backend.api.app:app --host 0.0.0.0 --port 8000
   ```

3. **Train** (terminal 2; API must be running, or use built-in thread)
   ```bash
  python -m backend.train --steps 50000 --drift schema
   ```
   Training starts the API in a background thread by default, so you can run `train` alone. Logs to W&B if `WANDB_API_KEY` is set.

### Demo (episode runner + Next.js)

1. **Run demo API** (from project root)
   ```bash
  python run_demo_api.py
   ```
   Listens on port 8001 and starts the mock API on 8000 in a thread if not using Docker.

2. **Run frontend**
   ```bash
  cd demo/frontend && npm install --legacy-peer-deps && npm run dev
   ```
   (Use `npm run dev:win` if you see NODE_OPTIONS errors on Windows.) Open http://localhost:3000, pick a drift type, and click "Run episode".

   **If you see** `--r= is not allowed in NODE_OPTIONS`:
   - **Dynatrace OneAgent** injects this. Use Docker (below) to run the frontend in an isolated container.
   - **Other:** Windows: `npm run dev:win`; Mac/Linux: `unset NODE_OPTIONS && npm run dev`.

### Docker

- **API only**
  ```bash
  docker compose up api
  ```

- **API + demo backend**
  ```bash
  docker compose up api demo-backend
  ```
  Demo API: http://localhost:8001

- **Training** (API runs in-process in train container)
  ```bash
  docker compose --profile train run train
  ```

- **Full demo** (API + demo-backend + frontend)
  ```bash
  docker compose --profile demo up
  ```
  Frontend: http://localhost:3000

## Project layout

- **backend/** – OpenEnv-compatible env, drift engine, FastAPI mock API, SB3 training, evaluation
  - **env/** – `DispatchEnv` (reset, step, state), OpenEnv adapter
  - **drift/** – Schema / API / policy drift and injection
  - **api/** – Mock ride-dispatch endpoints (match, fare, confirm, payment)
  - **schemas/** – Pydantic models
  - **agent/** – Optional LLM (Unsloth) schema reasoning
  - **train.py** – PPO training; **evaluate.py** – compliance checks (Patronus-ready)
- **demo/** – FastAPI episode runner + Next.js UI
- **plan.md** – Full implementation plan

## Reward

Reward is given **only** when the workflow completes successfully (ride paid) after the agent has repaired any drift-induced failure. Small negative per step; failure to complete yields a penalty.

## Deployment (Northflank GPU)

Use a GPU job that runs `python -m backend.train` with `WANDB_API_KEY` set. Log reward curves and checkpoints to W&B.
