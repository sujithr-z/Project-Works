from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_farmer, get_db
from backend.config.settings import settings
from backend.models.farmer import Farmer
from backend.schemas.auth import (
    AuthResponse,
    FarmerRegisterRequest,
    FarmerResponse,
    OTPRequest,
    OTPResponse,
    OTPVerifyRequest,
)
from backend.services.auth_service import (
    OTP_TTL_SECONDS,
    create_access_token,
    create_otp_challenge,
    farmer_to_dict,
    register_farmer,
    verify_otp,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=FarmerResponse, status_code=status.HTTP_201_CREATED)
def register(payload: FarmerRegisterRequest, db: Session = Depends(get_db)) -> FarmerResponse:
    try:
        return FarmerResponse.model_validate(farmer_to_dict(register_farmer(
            db, payload.phone_number, payload.name, payload.preferred_language
        )))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/send-otp", response_model=OTPResponse)
def send_otp(payload: OTPRequest, db: Session = Depends(get_db)) -> OTPResponse:
    try:
        phone, code = create_otp_challenge(db, payload.phone_number)
    except (ValueError, LookupError) as exc:
        # Do not reveal whether a phone number is registered in production.
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    # SMS delivery can be attached to the existing communication adapter later.
    # Development returns the code explicitly so the flow is testable without Twilio.
    return OTPResponse(
        message="OTP generated. Check your SMS inbox." if settings.APP_ENV != "development" else "Development OTP generated.",
        phone_number=phone,
        expires_in_seconds=OTP_TTL_SECONDS,
        development_otp=code if settings.APP_ENV == "development" else None,
    )


@router.post("/verify-otp", response_model=AuthResponse)
def verify(payload: OTPVerifyRequest, db: Session = Depends(get_db)) -> AuthResponse:
    try:
        farmer = verify_otp(db, payload.phone_number, payload.otp)
    except (ValueError, LookupError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    token, expires_in = create_access_token(farmer.id)
    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=FarmerResponse.model_validate(farmer_to_dict(farmer)),
    )


@router.get("/me", response_model=FarmerResponse)
def me(
    db: Session = Depends(get_db),
    farmer_id = Depends(get_current_farmer),
) -> FarmerResponse:
    farmer = db.get(Farmer, farmer_id)
    if not farmer or not farmer.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer account not found")
    return FarmerResponse.model_validate(farmer_to_dict(farmer))
