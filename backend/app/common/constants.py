API_PREFIX = "/api/v1"
KNOWN_MODULES = frozenset({"kyc", "kyb", "liveness", "biometrics", "aml", "api"})
# Valeur de repli ; la liste effective vient de DEFAULT_MODULES (.env), voir default_modules().
DEFAULT_MODULES = ["kyc", "kyb", "liveness", "api"]


def default_modules() -> list[str]:
    from app.core.config import get_settings

    return [m for m in get_settings().default_modules if m in KNOWN_MODULES] or list(DEFAULT_MODULES)
CURRENCIES = frozenset({"XAF", "XOF", "EUR", "USD", "CAD", "NGN", "GHS", "CDF"})
ALLOWED_IMAGE_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png"}
IMAGE_SIGNATURES = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")
MAX_IMAGE_PIXELS = 40_000_000
MAX_IMAGE_SIDE_PX = 2400
SHARPNESS_MIN = 25.0
KNOWN_IDENTITY_SCAN_LIMIT = 2000
KNOWN_IDENTITY_MAX_MATCHES = 5
REQUEST_ID_HEADER = "X-Request-ID"
SESSION_HEADER = "X-Session-Token"
PRIORITY_COUNTRIES = frozenset({"CA", "CM", "CI", "SN", "BJ", "TG", "GA", "CD", "NG", "GH", "CG", "BF"})
SUPPORTED_LANGUAGES = ("fr", "en")
