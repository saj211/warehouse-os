import base64
import hashlib
import hmac
import json
import requests


def main() -> None:



    organization_id = "YOUR_ORGANIZATION_UUID"
    connection_id = "YOUR_CONNECTION_UUID"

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
            secret.encode(),
            raw_body,
            hashlib.sha256
        ).digest()
    ).decode()

    url = (
        "http://127.0.0.1:8000/api/v1/webhooks/"
        f"woocommerce/{organization_id}/{connection_id}"
    )

    headers = {
        "Content-Type": "application/json",
        "X-WC-Webhook-Signature": signature,
        "X-WC-Webhook-Delivery-ID": "TEST-DELIVERY-1001",
        "X-WC-Webhook-Topic": "order.created"
    }

    response = requests.post(
        url,
        data=raw_body,
        headers=headers
    )

    print("Status:", response.status_code)
    print("Response:", response.text)


if __name__ == "__main__":
    main()
