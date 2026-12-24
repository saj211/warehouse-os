import base64
import hashlib
import hmac


def verify_webhook_signature(
    payload: bytes,
    signature: str,
    secret: str
) -> bool:

    expected_signature = base64.b64encode(
        hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256
        ).digest()
    ).decode("utf-8")

    return hmac.compare_digest(
        expected_signature,
        signature
    )