import os

from pathlib import Path
from dotenv import load_dotenv
from cryptography.fernet import Fernet


# Locate the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Load environment variables from project root.
load_dotenv(PROJECT_ROOT / ".env")


ENCRYPTION_KEY = os.getenv(
    "WOOCOMMERCE_ENCRYPTION_KEY"
)

if not ENCRYPTION_KEY:
    raise RuntimeError(
        "WooCommerce encryption key is missing."
    )


fernet = Fernet(
    ENCRYPTION_KEY.encode()
)


def encrypt_secret(value: str) -> str:

    return fernet.encrypt(
        value.encode()
    ).decode()


def decrypt_secret(value: str) -> str:

    return fernet.decrypt(
        value.encode()
    ).decode()