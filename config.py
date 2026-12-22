import os


def _load_env(path):
    if not os.path.exists(path):
        return

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


_ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
_load_env(_ENV_PATH)


def _required(key):
    """Fetch a setting that must come from .env - no hardcoded fallback."""
    value = os.environ.get(key, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required value '{key}' in .env ({_ENV_PATH}). "
            "Copy env.sample to .env and fill it in."
        )
    return value


def _optional(key, default):
    """Fetch a setting from .env, falling back to a default when absent."""
    return os.environ.get(key, "").strip() or default


# AES-256-GCM keys (base64, no salt) from the Merchant Console - .env only
REQUEST_ENCRYPTION_KEY = _required("REQUEST_ENCRYPTION_KEY")
RESPONSE_ENCRYPTION_KEY = _required("RESPONSE_ENCRYPTION_KEY")

# Merchant / OAuth client credentials - .env only
MERCH_ID = _required("MERCH_ID")
CLIENT_SECRET = _required("CLIENT_SECRET")

# Payment / customer details - .env only
PRODUCT = _required("PRODUCT")
CUSTOMER_ACCOUNT_NO = _required("CUSTOMER_ACCOUNT_NO")
CUSTOMER_EMAIL = _required("CUSTOMER_EMAIL")
CUSTOMER_MOBILE = _required("CUSTOMER_MOBILE")

# API endpoints - .env only
OAUTH_URL = _required("OAUTH_URL")
ORDER_URL = _required("ORDER_URL")
RETURN_URL = _required("RETURN_URL")

# Checkout SDK CDN link - .env only
NDPSI_JS_CDN_LINK = _required("NDPSI_JS_CDN_LINK")

# Default amount shown on page load - optional, defaults to 100.00
DEFAULT_AMOUNT = _optional("AMOUNT", "100.00")
