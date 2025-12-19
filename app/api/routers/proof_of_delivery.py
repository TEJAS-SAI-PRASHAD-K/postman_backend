"""
Proof of Delivery endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.pod_service import ProofOfDeliveryService
from app.schemas.proof_of_delivery import (
    ProofOfDeliveryRequest, ProofOfDeliveryResponse,
    GenerateOTPResponse, OTPVerifyRequest
)
from app.api.deps import get_current_postman
from app.models.postman import Postman

router = APIRouter(tags=["Proof of Delivery"])


@router.post("/parcel/{parcel_id}/generate-otp", response_model=GenerateOTPResponse)
async def generate_otp(
    parcel_id: str,
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """
    Generate OTP for delivery verification.
    
    OTP is sent to customer's registered mobile number.
    Parcel must be in OUT_FOR_DELIVERY status.
    """
    pod_service = ProofOfDeliveryService(db)
    return pod_service.generate_otp(parcel_id, current_postman.id)


@router.post("/parcel/{parcel_id}/verify-otp")
async def verify_otp(
    parcel_id: str,
    request: OTPVerifyRequest,
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """Verify OTP before completing delivery."""
    pod_service = ProofOfDeliveryService(db)
    is_valid = pod_service.verify_otp(parcel_id, current_postman.id, request.otp_code)
    return {"verified": is_valid}


@router.post("/parcel/{parcel_id}/proof", response_model=ProofOfDeliveryResponse)
async def submit_proof_of_delivery(
    parcel_id: str,
    proof: ProofOfDeliveryRequest,
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """
    Submit complete proof of delivery.
    
    Includes:
    - OTP verification (optional if already verified)
    - Photo proof metadata
    - Signature reference (optional)
    - Receiver information
    
    Automatically marks parcel as DELIVERED.
    """
    pod_service = ProofOfDeliveryService(db)
    return pod_service.submit_proof(parcel_id, current_postman.id, proof)
