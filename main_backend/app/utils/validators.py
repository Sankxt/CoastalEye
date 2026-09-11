import re

EMAIL_REGEX = r"^[\w\.-]+@[\w\.-]+\.\w+$"

def validate_coordinates(latitude: float, longitude: float) -> bool:
    """Ensure latitude is between -90 and 90, longitude between -180 and 180."""
    return -90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0

def validate_email_format(email: str) -> bool:
    """Validate email address syntax."""
    return bool(re.match(EMAIL_REGEX, email))

def validate_password_strength(password: str) -> bool:
    """Ensure password has at least 8 characters."""
    return len(password) >= 8
