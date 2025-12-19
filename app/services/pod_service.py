"""
Proof of Delivery service.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from datetime import datetime
import random
import string

from app.models.parcel import Parcel, DeliveryStatus
from app.models.proof_of_delivery import ProofOfDelivery
from app.models.delivery_status_history import DeliveryStatusHistory
from app.schemas.proof_of_delivery import (
    ProofOfDeliveryRequest, ProofOfDeliveryResponse, GenerateOTPResponse
)


class ProofOfDeliveryService:
    """Handle proof of delivery operations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def generate_otp(self, parcel_id: str, postman_id: str) -> GenerateOTPResponse:
        """Generate OTP for delivery verification."""
        parcel = self._get_parcel_with_auth(parcel_id, postman_id)
        
        if parcel.status != DeliveryStatus.OUT_FOR_DELIVERY:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Parcel must be out for delivery to generate OTP"
            )
        
        # Generate 6-digit OTP
        otp_code = ''.join(random.choices(string.digits, k=6))
        
        # Create or update PoD record
        pod = self.db.query(ProofOfDelivery).filter(
            ProofOfDelivery.parcel_id == parcel_id
        ).first()
        
        if not pod:
            pod = ProofOfDelivery(parcel_id=parcel_id)
            self.db.add(pod)
        
        pod.otp_code = otp_code
        pod.otp_verified = False
        self.db.commit()
        
        # In production, send OTP via SMS to recipient_phone
        # Here we just return success (OTP would be sent to customer)
        return GenerateOTPResponse(
            parcel_id=parcel_id,
            otp_sent=True,
            message=f"OTP sent to customer's registered mobile number"
        )
    
    def verify_otp(self, parcel_id: str, postman_id: str, otp_code: str) -> bool:
        """Verify OTP for delivery."""
        self._get_parcel_with_auth(parcel_id, postman_id)
        
        pod = self.db.query(ProofOfDelivery).filter(
            ProofOfDelivery.parcel_id == parcel_id
        ).first()
        
        if not pod or not pod.otp_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No OTP generated for this parcel"
            )
        
        if pod.otp_code != otp_code:
            return False
        
        pod.otp_verified = True
        pod.otp_verified_at = datetime.utcnow()
        self.db.commit()
        return True
    
    def submit_proof(
        self,
        parcel_id: str,
        postman_id: str,
        proof: ProofOfDeliveryRequest
    ) -> ProofOfDeliveryResponse:
        """Submit complete proof of delivery."""
        parcel = self._get_parcel_with_auth(parcel_id, postman_id)
        
        if parcel.status != DeliveryStatus.OUT_FOR_DELIVERY:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Parcel must be out for delivery to submit proof"
            )
        
        # Get or create PoD record
        pod = self.db.query(ProofOfDelivery).filter(
            ProofOfDelivery.parcel_id == parcel_id
        ).first()
        
        if not pod:
            pod = ProofOfDelivery(parcel_id=parcel_id)
            self.db.add(pod)
        
        # Verify OTP if provided
        if proof.otp_code:
            if not pod.otp_code:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No OTP was generated for this parcel"
                )
            if pod.otp_code != proof.otp_code:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid OTP"
                )
            pod.otp_verified = True
            pod.otp_verified_at = datetime.utcnow()
        
        # Update proof details
        pod.has_photo = proof.has_photo
        pod.photo_path = proof.photo_path
        pod.photo_captured_at = proof.photo_captured_at
        
        pod.has_signature = proof.has_signature
        pod.signature_path = proof.signature_path
        
        pod.received_by_name = proof.received_by_name
        pod.received_by_relation = proof.received_by_relation.value
        pod.delivery_notes = proof.delivery_notes
        
        pod.updated_at = datetime.utcnow()
        
        # Update parcel status to DELIVERED
        previous_status = parcel.status
        parcel.status = DeliveryStatus.DELIVERED
        parcel.delivered_at = datetime.utcnow()
        
        # Create status history
        history = DeliveryStatusHistory(
            parcel_id=parcel_id,
            previous_status=previous_status,
            new_status=DeliveryStatus.DELIVERED,
            changed_by_postman_id=postman_id,
            notes=f"Delivered to {proof.received_by_name} ({proof.received_by_relation.value})"
        )
        self.db.add(history)
        
        self.db.commit()
        self.db.refresh(pod)
        
        return ProofOfDeliveryResponse(
            parcel_id=parcel_id,
            tracking_number=parcel.tracking_number,
            otp_verified=pod.otp_verified,
            has_photo=pod.has_photo,
            has_signature=pod.has_signature,
            received_by_name=pod.received_by_name,
            received_by_relation=pod.received_by_relation,
            submitted_at=pod.updated_at
        )
    
    def _get_parcel_with_auth(self, parcel_id: str, postman_id: str) -> Parcel:
        """Get parcel with authorization check."""
        parcel = self.db.query(Parcel).filter(Parcel.id == parcel_id).first()
        if not parcel:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parcel not found"
            )
        
        if parcel.postman_id != postman_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this parcel"
            )
        
        return parcel
