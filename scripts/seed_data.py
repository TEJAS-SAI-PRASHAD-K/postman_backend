"""
Seed script to populate database with sample data for testing.
Run with: python -m scripts.seed_data
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, date
from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash
# Import all models to register them with SQLAlchemy
from app.models import Postman, Parcel, DeliveryStatus, LocationUpdate, ProofOfDelivery, DeliveryStatusHistory
import uuid


def seed_database():
    """Create sample data for development and testing."""
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # Check if data already exists
        existing_postman = db.query(Postman).first()
        if existing_postman:
            print("Database already seeded. Skipping...")
            return
        
        print("Seeding database...")
        
        # Create sample postmen
        postman1 = Postman(
            id=str(uuid.uuid4()),
            employee_id="IP001234",
            password_hash=get_password_hash("password123"),
            name="Rajesh Kumar",
            phone="9876543210",
            post_office_code="110001",
            beat_area="Connaught Place",
            is_active=True
        )
        
        postman2 = Postman(
            id=str(uuid.uuid4()),
            employee_id="IP005678",
            password_hash=get_password_hash("password123"),
            name="Amit Singh",
            phone="9876543211",
            post_office_code="110002",
            beat_area="Karol Bagh",
            is_active=True
        )
        
        db.add_all([postman1, postman2])
        db.flush()
        
        print(f"Created postmen: {postman1.name}, {postman2.name}")
        
        # Create sample parcels for postman1
        parcels = [
            Parcel(
                id=str(uuid.uuid4()),
                tracking_number="EE123456789IN",
                barcode="1234567890123",
                postman_id=postman1.id,
                assigned_date=datetime.combine(date.today(), datetime.min.time()),
                delivery_sequence=1,
                recipient_name="Priya Sharma",
                recipient_phone="9876500001",
                recipient_address="A-101, ABC Apartments, Janpath Road",
                recipient_pincode="110001",
                address_lat=28.6315,
                address_lng=77.2167,
                customer_pin_lat=28.6320,
                customer_pin_lng=77.2170,
                has_customer_pin=True,
                status=DeliveryStatus.PENDING,
                parcel_type="Speed Post",
                weight_grams=500,
                is_cod=False
            ),
            Parcel(
                id=str(uuid.uuid4()),
                tracking_number="EE123456790IN",
                barcode="1234567890124",
                postman_id=postman1.id,
                assigned_date=datetime.combine(date.today(), datetime.min.time()),
                delivery_sequence=2,
                recipient_name="Vikram Patel",
                recipient_phone="9876500002",
                recipient_address="B-205, XYZ Tower, Parliament Street",
                recipient_pincode="110001",
                address_lat=28.6200,
                address_lng=77.2100,
                has_customer_pin=False,
                status=DeliveryStatus.PENDING,
                parcel_type="Registered Post",
                weight_grams=250,
                is_cod=True,
                cod_amount=299.00
            ),
            Parcel(
                id=str(uuid.uuid4()),
                tracking_number="EE123456791IN",
                barcode="1234567890125",
                postman_id=postman1.id,
                assigned_date=datetime.combine(date.today(), datetime.min.time()),
                delivery_sequence=3,
                recipient_name="Sunita Devi",
                recipient_phone="9876500003",
                recipient_address="C-301, PQR Complex, Barakhamba Road",
                recipient_pincode="110001",
                address_lat=28.6350,
                address_lng=77.2250,
                customer_pin_lat=28.6355,
                customer_pin_lng=77.2252,
                has_customer_pin=True,
                status=DeliveryStatus.PENDING,
                parcel_type="Express Parcel",
                weight_grams=1000,
                is_cod=False
            ),
            Parcel(
                id=str(uuid.uuid4()),
                tracking_number="EE123456792IN",
                barcode="1234567890126",
                postman_id=postman1.id,
                assigned_date=datetime.combine(date.today(), datetime.min.time()),
                delivery_sequence=4,
                recipient_name="Mohammed Khan",
                recipient_phone="9876500004",
                recipient_address="D-401, LMN Building, Tolstoy Marg",
                recipient_pincode="110001",
                address_lat=28.6280,
                address_lng=77.2180,
                has_customer_pin=False,
                status=DeliveryStatus.PENDING,
                parcel_type="Speed Post",
                weight_grams=750,
                is_cod=True,
                cod_amount=499.00
            ),
            Parcel(
                id=str(uuid.uuid4()),
                tracking_number="EE123456793IN",
                barcode="1234567890127",
                postman_id=postman1.id,
                assigned_date=datetime.combine(date.today(), datetime.min.time()),
                delivery_sequence=5,
                recipient_name="Anita Gupta",
                recipient_phone="9876500005",
                recipient_address="E-501, RST Plaza, Kasturba Gandhi Marg",
                recipient_pincode="110001",
                address_lat=28.6400,
                address_lng=77.2200,
                customer_pin_lat=28.6402,
                customer_pin_lng=77.2198,
                has_customer_pin=True,
                status=DeliveryStatus.PENDING,
                parcel_type="Ordinary Post",
                weight_grams=100,
                is_cod=False
            ),
        ]
        
        db.add_all(parcels)
        db.commit()
        
        print(f"Created {len(parcels)} parcels for {postman1.name}")
        print("\nSeed data created successfully!")
        print("\n--- Test Credentials ---")
        print(f"Employee ID: IP001234")
        print(f"Password: password123")
        print("------------------------")
        
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
