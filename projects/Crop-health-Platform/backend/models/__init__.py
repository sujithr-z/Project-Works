"""Import all ORM models so SQLAlchemy mapper configuration is complete."""

from backend.models.farmer import Farmer
from backend.models.field import Field
from backend.models.observation import Observation
from backend.models.weather_observation import WeatherObservation
from backend.models.priority_event import PriorityEvent
from backend.models.expert_validation import ExpertValidation
from backend.models.notification import Notification

__all__ = [
    "Farmer",
    "Field",
    "Observation",
    "WeatherObservation",
    "PriorityEvent",
    "ExpertValidation",
    "Notification",
]
