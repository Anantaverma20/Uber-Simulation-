"""In-memory store for trips and drivers (shared across API and env)."""

from dataclasses import dataclass
from typing import Dict, Optional


class StoreConfig:
    """Mutable config updated by drift engine."""

    def __init__(self):
        self.min_driver_rating: float = 4.5
        self.schema_use_initial_price: bool = False
        self.match_endpoint_path: str = "/match_driver"

    def reset(self):
        self.min_driver_rating = 4.5
        self.schema_use_initial_price = False
        self.match_endpoint_path = "/match_driver"


_store_config = StoreConfig()
drivers: Dict[str, "Driver"] = {}
trips: Dict[str, "Trip"] = {}
_trip_counter = 0


def get_config() -> StoreConfig:
    return _store_config


@dataclass
class Driver:
    driver_id: str
    rating: float
    vehicle_info: str


@dataclass
class Trip:
    trip_id: str
    pickup_lat: float
    pickup_lon: float
    dropoff_lat: float
    dropoff_lon: float
    driver_id: Optional[str] = None
    distance_km: float = 0.0
    duration_min: float = 0.0
    fare_total: Optional[float] = None
    confirmed: bool = False
    paid: bool = False


def reset_store():
    """Reset store for a new episode (call from env reset). Also resets config."""
    global drivers, trips, _trip_counter
    drivers.clear()
    trips.clear()
    _trip_counter = 0
    _store_config.reset()


def add_driver(driver_id: str, rating: float, vehicle_info: str = "Sedan") -> Driver:
    d = Driver(driver_id=driver_id, rating=rating, vehicle_info=vehicle_info)
    drivers[driver_id] = d
    return d


def create_trip(pickup_lat: float, pickup_lon: float, dropoff_lat: float, dropoff_lon: float) -> Trip:
    global _trip_counter
    _trip_counter += 1
    trip_id = f"trip_{_trip_counter}"
    t = Trip(trip_id=trip_id, pickup_lat=pickup_lat, pickup_lon=pickup_lon, dropoff_lat=dropoff_lat, dropoff_lon=dropoff_lon)
    trips[trip_id] = t
    return t


def get_trip(trip_id: str) -> Optional[Trip]:
    return trips.get(trip_id)


def get_driver(driver_id: str) -> Optional[Driver]:
    return drivers.get(driver_id)


