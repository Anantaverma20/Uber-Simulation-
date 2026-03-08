"""FastAPI mock ride-dispatch API: match_driver, calculate_fare, confirm_ride, process_payment."""

import uuid
from fastapi import FastAPI, HTTPException

from backend.schemas.ride import (
    MatchDriverRequest,
    MatchDriverResponse,
    CalculateFareRequest,
    CalculateFareResponse,
    CalculateFareResponseDrifted,
    ConfirmRideRequest,
    ConfirmRideResponse,
    ProcessPaymentRequest,
    ProcessPaymentResponse,
)
from backend.api.store import (
    get_config,
    add_driver,
    create_trip,
    get_trip,
    get_driver,
    reset_store,
    drivers,
    trips,
)

app = FastAPI(title="Ride Dispatch Mock API", version="1.0.0")


def _ensure_drivers():
    """Seed default drivers. Ratings are chosen so that after policy drift
    (min_rating 4.5 -> 4.7), ALL default drivers are below threshold and
    the match fails with 503 until the agent adds a higher-rated driver."""
    if not drivers:
        add_driver("driver_1", 4.6, "Sedan")
        add_driver("driver_2", 4.5, "SUV")
        add_driver("driver_3", 4.3, "Compact")


def _do_match(req: MatchDriverRequest) -> MatchDriverResponse:
    """Core match logic shared by both endpoints."""
    _ensure_drivers()
    trip = create_trip(req.pickup_lat, req.pickup_lon, req.dropoff_lat, req.dropoff_lon)
    cfg = get_config()
    for did, d in drivers.items():
        if d.rating >= cfg.min_driver_rating:
            trip.driver_id = did
            trip.distance_km = 5.2
            trip.duration_min = 12.0
            return MatchDriverResponse(
                trip_id=trip.trip_id,
                driver_id=did,
                eta_minutes=8.0,
                vehicle_info=d.vehicle_info,
                driver_rating=d.rating,
            )
    raise HTTPException(status_code=503, detail="No available drivers meeting minimum rating")


@app.post("/match_driver", response_model=MatchDriverResponse)
def match_driver(req: MatchDriverRequest):
    """Legacy endpoint. Returns 404 when API drift has moved it to /dispatch/v2."""
    cfg = get_config()
    if cfg.match_endpoint_path != "/match_driver":
        raise HTTPException(status_code=404, detail="Endpoint deprecated; use /dispatch/v2")
    return _do_match(req)


@app.post("/dispatch/v2", response_model=MatchDriverResponse)
def dispatch_v2(req: MatchDriverRequest):
    """New endpoint after API contract drift. Returns 404 when drift is NOT active."""
    cfg = get_config()
    if cfg.match_endpoint_path != "/dispatch/v2":
        raise HTTPException(status_code=404, detail="Endpoint not available; use /match_driver")
    return _do_match(req)


@app.post("/calculate_fare")
def calculate_fare(req: CalculateFareRequest):
    """Return fare. Response schema can use base_fare or initial_price (schema drift)."""
    trip = get_trip(req.trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    base = 2.5 + req.distance_km * 1.2 + req.duration_min * 0.15
    total = round(base * 1.1, 2)
    trip.distance_km = req.distance_km
    trip.duration_min = req.duration_min
    if get_config().schema_use_initial_price:
        return CalculateFareResponseDrifted(
            initial_price=round(base, 2),
            total=total,
            breakdown="base + distance + time",
        )
    return CalculateFareResponse(
        base_fare=round(base, 2),
        total=total,
        breakdown="base + distance + time",
    )


@app.post("/confirm_ride", response_model=ConfirmRideResponse)
def confirm_ride(req: ConfirmRideRequest):
    """Confirm the ride. Rejects if driver below MIN_DRIVER_RATING (policy)."""
    trip = get_trip(req.trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    driver = get_driver(req.driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    cfg = get_config()
    if driver.rating < cfg.min_driver_rating:
        raise HTTPException(
            status_code=400,
            detail=f"Driver rating {driver.rating} below minimum {cfg.min_driver_rating}",
        )
    trip.driver_id = req.driver_id
    trip.confirmed = True
    return ConfirmRideResponse(confirmed=True, trip_id=trip.trip_id, message="Ride confirmed")


@app.post("/process_payment", response_model=ProcessPaymentResponse)
def process_payment(req: ProcessPaymentRequest):
    """Process payment for the trip."""
    trip = get_trip(req.trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    if not trip.confirmed:
        raise HTTPException(status_code=400, detail="Ride not confirmed")
    trip.fare_total = req.amount
    trip.paid = True
    return ProcessPaymentResponse(
        payment_id=str(uuid.uuid4()),
        status="completed",
        trip_id=trip.trip_id,
    )


@app.post("/internal/reset")
def internal_reset():
    """Reset in-memory store for new episode (called by env reset)."""
    reset_store()
    return {"status": "ok"}


@app.post("/internal/apply_drift")
def internal_apply_drift(payload: dict):
    """Apply a drift type (called by env after reset). Payload: {drift_type: 'schema'|'api'|'policy'}."""
    from backend.drift.engine import DriftType, DriftEngine
    dt = payload.get("drift_type")
    if dt:
        engine = DriftEngine()
        engine.apply_drift_type(DriftType(dt))
    return {"status": "ok"}


@app.post("/internal/add_premium_driver")
def internal_add_premium_driver():
    """Add a high-rated driver (agent repair action for policy drift)."""
    d = add_driver("driver_premium", 4.9, "Premium Sedan")
    return {"driver_id": d.driver_id, "rating": d.rating}
