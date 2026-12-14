# communication/sms/sms_errors.py

"""
Shared exception hierarchy for the SMS communication subsystem.
"""

class SMSClientError(Exception):
    """Base exception for SMS communication-layer failures."""
    pass


class InvalidPhoneNumberError(SMSClientError, ValueError):
    """Phone number is not in E.164 format."""
    pass


class InvalidMessageError(SMSClientError, ValueError):
    """SMS message is empty, None, or not a string."""
    pass


class MessageTooLongError(SMSClientError, ValueError):
    """SMS exceeds the 1600-character V1.1 application limit."""
    pass


class SMSConfigurationError(SMSClientError, RuntimeError):
    """Required Twilio configuration is missing or invalid."""
    pass


class SMSProviderError(SMSClientError, RuntimeError):
    """Twilio rejected the request or a network/provider failure occurred."""
    pass