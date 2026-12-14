import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.config.settings import settings
from backend.models.farmer import Farmer

OTP_TTL_SECONDS = 300
_MAX_OTP_ATTEMPTS = 5
_otp_challenges: dict[str, dict[str, Any]] = {}


def normalize_phone(phone_number: str) -> str:
    phone = phone_number.strip().replace(" ", "").replace("-", "")
    if not phone.isdigit() and not (phone.startswith("+") and phone[1:].isdigit()):
        raise ValueError("Phone number must contain digits and may start with +")
    digits = phone[1:] if phone.startswith("+") else phone
    if not 10 <= len(digits) <= 15:
        raise ValueError("Phone number must contain between 10 and 15 digits")
    return phone


def find_farmer_by_phone(db: Session, phone_number: str) -> Farmer | None:
    try:
        phone = normalize_phone(phone_number)
    except ValueError:
        return None
    digits = phone.lstrip("+")
    candidates = {phone, f"+{digits}", digits}
    if digits.startswith("91") and len(digits) == 12:
        local_10 = digits[2:]
        candidates.update({local_10, f"+91{local_10}", f"91{local_10}"})
    elif len(digits) == 10:
        candidates.update({f"+91{digits}", f"91{digits}"})

    return (
        db.query(Farmer)
        .filter(Farmer.phone_number.in_(candidates), Farmer.is_active.is_(True))
        .first()
    )


def farmer_to_dict(farmer: Farmer) -> dict[str, Any]:
    return {
        "id": farmer.id,
        "phone_number": farmer.phone_number,
        "name": farmer.name,
        "preferred_language": farmer.preferred_language,
        "is_active": farmer.is_active,
    }

def register_farmer(
    db: Session, phone_number: str, name: str, preferred_language: str
) -> Farmer:
    if find_farmer_by_phone(db, phone_number) is not None:
        raise ValueError("A farmer with this phone number already exists")
    phone = normalize_phone(phone_number)
    allowed_langs = {"en", "hi", "mr", "ml", "ta", "te", "kn"}
    if preferred_language not in allowed_langs:
        raise ValueError(f"preferred_language must be one of: {', '.join(sorted(allowed_langs))}")
    farmer = Farmer(
        phone_number=phone,
        name=name.strip(),
        preferred_language=preferred_language,
        is_active=True,
    )
    db.add(farmer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ValueError("A farmer with this phone number already exists")
    db.refresh(farmer)
    return farmer


def create_otp_challenge(db: Session, phone_number: str) -> tuple[str, str]:
    farmer = find_farmer_by_phone(db, phone_number)
    if not farmer:
        raise LookupError("No active farmer account exists for this phone number")
    phone = normalize_phone(phone_number)
    code = settings.DEV_OTP_CODE if settings.APP_ENV == "development" else f"{secrets.randbelow(1_000_000):06d}"
    challenge_data = {
        "code_digest": hashlib.sha256(code.encode()).hexdigest(),
        "expires_at": datetime.now(timezone.utc) + timedelta(seconds=OTP_TTL_SECONDS),
        "attempts": 0,
    }
    _otp_challenges[phone] = challenge_data
    _otp_challenges[farmer.phone_number] = challenge_data
    return phone, code


def verify_otp(db: Session, phone_number: str, otp: str) -> Farmer:
    farmer = find_farmer_by_phone(db, phone_number)
    if not farmer:
        raise LookupError("No active farmer account exists for this phone number")
    phone = normalize_phone(phone_number)
    challenge = _otp_challenges.get(phone) or _otp_challenges.get(farmer.phone_number)
    now = datetime.now(timezone.utc)
    if not challenge or challenge["expires_at"] <= now:
        _otp_challenges.pop(phone, None)
        _otp_challenges.pop(farmer.phone_number, None)
        raise ValueError("OTP is invalid or expired")
    challenge["attempts"] += 1
    supplied_digest = hashlib.sha256(otp.strip().encode()).hexdigest()
    if challenge["attempts"] > _MAX_OTP_ATTEMPTS or not hmac.compare_digest(
        supplied_digest, challenge["code_digest"]
    ):
        if challenge["attempts"] >= _MAX_OTP_ATTEMPTS:
            _otp_challenges.pop(phone, None)
            _otp_challenges.pop(farmer.phone_number, None)
        raise ValueError("OTP is invalid or expired")
    _otp_challenges.pop(phone, None)
    _otp_challenges.pop(farmer.phone_number, None)
    return farmer



def create_access_token(subject: UUID, role: str = "farmer") -> tuple[str, int]:
    expires_in = settings.TOKEN_EXPIRATION_HOURS * 3600
    now = int(datetime.now(timezone.utc).timestamp())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(subject),
        "role": role,
        "iat": now,
        "exp": now + expires_in,
        "typ": "access",
    }

    def encode(value: dict[str, Any]) -> str:
        raw = json.dumps(value, separators=(",", ":"), sort_keys=True).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    encoded_header = encode(header)
    encoded_payload = encode(payload)
    signing_input = f"{encoded_header}.{encoded_payload}".encode()
    signature = hmac.new(settings.SECRET_KEY.encode(), signing_input, hashlib.sha256).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
    return f"{encoded_header}.{encoded_payload}.{encoded_signature}", expires_in
