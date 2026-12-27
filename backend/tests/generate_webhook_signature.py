import base64
import hashlib
import hmac
import json


secret = "your-test-webhook-secret"

payload = {
    "id": 1001,
    "status": "processing",
    "line_items": [
        {
            "product_id": 581,
            "quantity": 5
        }
    ]
}

raw_body = json.dumps(
    payload,
    separators=(",", ":")
).encode("utf-8")

signature = base64.b64encode(
    hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256
    ).digest()
).decode("utf-8")

print("Payload:", raw_body.decode())
print("Signature:", signature)