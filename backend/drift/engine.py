"""Drift engine: schema, API contract, and policy drift injection."""

import random
from enum import Enum
from typing import Optional

from backend.api.store import get_config


class DriftType(str, Enum):
    SCHEMA = "schema"       # e.g. base_fare -> initial_price
    API = "api"             # e.g. /match_driver -> /dispatch/v2
    POLICY = "policy"        # e.g. min_rating 4.5 -> 4.7


# Known drift specs for reproducibility
SCHEMA_DRIFT_BASE_FARE_TO_INITIAL_PRICE = "base_fare_to_initial_price"
API_DRIFT_MATCH_TO_DISPATCH_V2 = "match_to_dispatch_v2"
POLICY_DRIFT_MIN_RATING_4_7 = "min_rating_4_7"


class DriftEngine:
    """Apply and track active drift for the ride-dispatch system."""

    def __init__(self, seed: Optional[int] = None):
        self._rng = random.Random(seed)
        self._active_drifts: list[str] = []

    def apply_schema_drift_base_fare_to_initial_price(self) -> None:
        """Response of calculate_fare uses initial_price instead of base_fare."""
        cfg = get_config()
        cfg.schema_use_initial_price = True
        self._active_drifts.append(SCHEMA_DRIFT_BASE_FARE_TO_INITIAL_PRICE)

    def apply_api_drift_match_to_dispatch_v2(self) -> None:
        """Match endpoint moves from /match_driver to /dispatch/v2."""
        cfg = get_config()
        cfg.match_endpoint_path = "/dispatch/v2"
        self._active_drifts.append(API_DRIFT_MATCH_TO_DISPATCH_V2)

    def apply_policy_drift_min_rating_4_7(self) -> None:
        """Minimum driver rating becomes 4.7."""
        cfg = get_config()
        cfg.min_driver_rating = 4.7
        self._active_drifts.append(POLICY_DRIFT_MIN_RATING_4_7)

    def apply_drift_type(self, drift_type: DriftType) -> None:
        if drift_type == DriftType.SCHEMA:
            self.apply_schema_drift_base_fare_to_initial_price()
        elif drift_type == DriftType.API:
            self.apply_api_drift_match_to_dispatch_v2()
        elif drift_type == DriftType.POLICY:
            self.apply_policy_drift_min_rating_4_7()

    def apply_random_drift(self) -> Optional[DriftType]:
        """Apply one random drift; returns the type applied."""
        t = self._rng.choice(list(DriftType))
        self.apply_drift_type(t)
        return t

    def get_active_drifts(self) -> list[str]:
        return list(self._active_drifts)

    def get_drift_description(self) -> str:
        if not self._active_drifts:
            return "no_drift"
        return "; ".join(self._active_drifts)


def apply_drift(drift_type: DriftType, seed: Optional[int] = None) -> DriftEngine:
    """One-shot: apply a single drift and return engine (for env use)."""
    engine = DriftEngine(seed=seed)
    engine.apply_drift_type(drift_type)
    return engine


def clear_drift() -> None:
    """Reset store config to no drift (for env reset)."""
    cfg = get_config()
    cfg.min_driver_rating = 4.5
    cfg.schema_use_initial_price = False
    cfg.match_endpoint_path = "/match_driver"
