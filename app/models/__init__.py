# Database models
# Import all models here to ensure they are registered with SQLAlchemy
from app.models.postman import Postman
from app.models.parcel import Parcel, DeliveryStatus
from app.models.delivery_status_history import DeliveryStatusHistory
from app.models.location_update import LocationUpdate
from app.models.proof_of_delivery import ProofOfDelivery

__all__ = [
    "Postman",
    "Parcel",
    "DeliveryStatus",
    "DeliveryStatusHistory",
    "LocationUpdate",
    "ProofOfDelivery",
]
