"""Pydantic schemas for ride-dispatch API (match, fare, confirm, payment)."""

from typing import Optional
from pydantic import BaseModel, Field


# ----- Match driver -----
class MatchDriverRequest(BaseModel):
    pickup_lat: float
    pickup_lon: float
    dropoff_lat: float
    dropoff_lon: float
    requested_at: Optional[str] = None


class MatchDriverResponse(BaseModel):
    trip_id: str
    driver_id: str
    eta_minutes: float
    vehicle_info: str
    driver_rating: float = Field(ge=0, le=5)


# ----- Calculate fare -----
# Support both field names for schema drift: base_fare (legacy) vs initial_price (drifted)
class CalculateFareRequest(BaseModel):
    trip_id: str
    distance_km: float
    duration_min: float


class CalculateFareResponse(BaseModel):
    """Legacy schema: uses base_fare."""
    base_fare: float
    total: float
    breakdown: str


class CalculateFareResponseDrifted(BaseModel):
    """Drifted schema: uses initial_price instead of base_fare."""
    initial_price: float
    total: float
    breakdown: str


# ----- Confirm ride -----
class ConfirmRideRequest(BaseModel):
    trip_id: str
    driver_id: str


class ConfirmRideResponse(BaseModel):
    confirmed: bool
    trip_id: str
    message: Optional[str] = None


# ----- Process payment -----
class ProcessPaymentRequest(BaseModel):
    trip_id: str
    amount: float


class ProcessPaymentResponse(BaseModel):
    payment_id: str
    status: str  # "completed" | "failed"
    trip_id: str
