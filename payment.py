import json
import uuid
from time import gmtime, strftime
from urllib.parse import quote

import requests

import oauth_util
from atom_aes import AtomAES
from config import (
    CLIENT_SECRET,
    CUSTOMER_ACCOUNT_NO,
    CUSTOMER_EMAIL,
    CUSTOMER_MOBILE,
    MERCH_ID,
    OAUTH_URL,
    ORDER_URL,
    PRODUCT,
    REQUEST_ENCRYPTION_KEY,
    RESPONSE_ENCRYPTION_KEY,
)

atomenc = AtomAES()


def build_order_payload(amount):
    """Build the ORDER_API payInstrument payload for the given amount."""
    merch_txn_id = uuid.uuid4().hex[:12]
    txn_date = strftime("%Y-%m-%d %H:%M:%S", gmtime())

    return {
        "payInstrument": {
            "headDetails": {"version": "OTSv1.1", "api": "ORDER_API", "platform": "FLASH"},
            "merchDetails": {
                "merchId": MERCH_ID,
                "merchTxnId": merch_txn_id,
                "merchTxnDate": txn_date,
            },
            "payDetails": {
                "amount": amount,
                "product": PRODUCT,
                "custAccNo": CUSTOMER_ACCOUNT_NO,
                "txnCurrency": "INR",
                "prodDetails": [
                    {"prodName": PRODUCT, "prodAmount": amount}
                ],
            },
            "custDetails": {"custEmail": CUSTOMER_EMAIL, "custMobile": CUSTOMER_MOBILE},
            "extras": {"udf1": "", "udf2": "", "udf3": "", "udf4": "", "udf5": ""},
        }
    }


def request_order_id(amount):
    """
    Run the OAuth + Order API flow for the given amount.

    Returns (order_id, request_payload) where request_payload is the plain
    (unencrypted) payInstrument dict that was sent, for display purposes.
    Raises RuntimeError on any failure.
    """
    # Step 1: OAuth - exchange merchId/clientSecret for an access token
    oauth_result = oauth_util.get_access_token(OAUTH_URL, MERCH_ID, CLIENT_SECRET)
    if not oauth_result.get("success"):
        raise RuntimeError(f"Failed to obtain access token: {oauth_result.get('error')}")

    access_token = oauth_result["access_token"]

    # Step 2: build + encrypt the Order API payload
    payment_data = build_order_payload(amount)
    encData = atomenc.encrypt(json.dumps(payment_data), REQUEST_ENCRYPTION_KEY)

    post_data = f"encData={quote(encData, safe='')}&merchId={MERCH_ID}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/x-www-form-urlencoded",
    }

    res = requests.post(ORDER_URL, data=post_data.encode("utf-8"), headers=headers, timeout=30)

    if res.status_code != 200:
        raise RuntimeError(f"Order API HTTP Error: {res.status_code}\n{res.text}")

    response_text = res.text

    if "merchId=" in response_text and "encData=" in response_text:
        # URL-encoded response: encData=...&merchId=...
        parsed = dict(
            part.split("=", 1) for part in response_text.split("&") if "=" in part
        )
        enc_resp = parsed.get("encData", "")
        decrypted = atomenc.decrypt(enc_resp, RESPONSE_ENCRYPTION_KEY)
        response_data = json.loads(decrypted)
    else:
        # Plain JSON response
        response_data = json.loads(response_text)

    order_id = response_data.get("orderId")
    if not order_id and response_data.get("responseDetails", {}).get("txnStatusCode") == "OTS0000":
        order_id = response_data.get("atomTokenId", "")

    if not order_id:
        error_msg = response_data.get("responseDetails", {}).get("message", "Transaction failed")
        raise RuntimeError(error_msg)

    return order_id, payment_data
