"""
Evaluate repaired workflow compliance (policy and logical constraints).
Designed for Patronus AI integration: pass trajectory and get pass/fail or score.
Without Patronus SDK, runs local checks: fare in bounds, driver rating, workflow completion.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class EvalResult:
    passed: bool
    score: float
    details: Dict[str, Any]


def evaluate_trajectory(
    trajectory: List[Dict[str, Any]],
    min_driver_rating: float = 4.5,
    max_fare_multiplier: float = 2.0,
) -> EvalResult:
    """
    Evaluate a single episode trajectory for policy and logical compliance.
    trajectory: list of step dicts with keys like phase, trip_id, driver_id, fare_total, last_error_code.
    """
    details = {"violations": [], "checks": []}
    score = 1.0
    if not trajectory:
        return EvalResult(passed=False, score=0.0, details={"violations": ["empty_trajectory"]})

    last = trajectory[-1]
    state = last.get("state") or last
    phase = state.get("phase", -1)
    # PHASE_PAID = 4
    completed = phase == 4
    if not completed:
        details["violations"].append("workflow_not_completed")
        score -= 0.5

    # Optional: check driver rating and fare from trajectory steps
    for step in trajectory:
        s = step.get("state") or step
        if "driver_rating" in s and s.get("driver_rating", 5) < min_driver_rating:
            details["violations"].append("driver_below_min_rating")
            score -= 0.3
            break
        if "fare_total" in s and s.get("fare_total"):
            ft = s["fare_total"]
            if ft <= 0 or ft > 1000:
                details["violations"].append("fare_out_of_bounds")
                score -= 0.2
                break

    details["checks"].append("workflow_completion")
    details["checks"].append("driver_rating")
    details["checks"].append("fare_bounds")
    passed = score >= 0.5 and completed
    return EvalResult(passed=passed, score=max(0.0, score), details=details)


def evaluate_with_patronus(trajectory: List[Dict[str, Any]], patronus_api_key: Optional[str] = None) -> EvalResult:
    """
    Placeholder for Patronus AI API integration.
    When patronus-ai SDK is installed and PATRONUS_API_KEY is set, call their evaluator
    with the trajectory and return pass/fail. Otherwise falls back to evaluate_trajectory.
    """
    try:
        # import patronus_ai  # optional
        # result = patronus_ai.evaluate(...)
        # return EvalResult(passed=result.passed, score=result.score, details=result.details)
        pass
    except ImportError:
        pass
    return evaluate_trajectory(trajectory)


if __name__ == "__main__":
    # Example: evaluate a successful trajectory
    traj = [
        {"state": {"phase": 0}},
        {"state": {"phase": 1, "driver_rating": 4.8}},
        {"state": {"phase": 2, "fare_total": 15.5}},
        {"state": {"phase": 3}},
        {"state": {"phase": 4}},
    ]
    r = evaluate_trajectory(traj)
    print("Passed:", r.passed, "Score:", r.score, "Details:", r.details)
