from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class FarmerRegisterRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    phone_number: str = Field(
        min_length=10,
        max_length=20,
        validation_alias=AliasChoices("phone_number", "phoneNumber"),
    )
    name: str = Field(min_length=1, max_length=120)
    preferred_language: str = Field(
        default="en",
        max_length=5,
        validation_alias=AliasChoices("preferred_language", "preferredLanguage"),
    )


class OTPRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    phone_number: str = Field(
        min_length=10,
        max_length=20,
        validation_alias=AliasChoices("phone_number", "phoneNumber"),
    )


class OTPVerifyRequest(OTPRequest):
    otp: str = Field(min_length=4, max_length=8)


class FarmerResponse(BaseModel):
    id: UUID
    phone_number: str
    name: str
    preferred_language: str
    is_active: bool


class OTPResponse(BaseModel):
    message: str
    phone_number: str
    expires_in_seconds: int
    # Present only in development when no SMS provider is configured.
    development_otp: str | None = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: FarmerResponse
