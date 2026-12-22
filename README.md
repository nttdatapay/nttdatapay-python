# NTTDATA Payment Services India Payment Integration (Python) - v2

Updated Python integration implementation:
OAuth 2.0 + Order API flow, AES-256-GCM encryption.

---

## What changed from v1 (`ntt-python`)

| | v1 | v2 |
|---|---|---|
| Auth to gateway | None - calls AUTH API directly | OAuth 2.0 client-credentials (`merchId:clientSecret` Basic auth) -> `access_token` |
| Payment call | `AUTH_UPI_URL`, `api: "AUTH"` | `ORDER_URL`, `api: "ORDER_API"`, with `Authorization: Bearer <access_token>` |
| Token returned | `atomTokenId` | `orderId` (used as `atomTokenId` for the checkout SDK) |
| Encryption | AES-256-CBC, key derived via PBKDF2-HMAC-SHA512 with a salt | AES-256-GCM, base64 256-bit key used directly - **no salt** |
| Landing page | Fixed ₹100 "Start Payment" button | Amount input + "Pay Now" button ([nttdata_payment.py](nttdata_payment.py)) |
| Config | Keys hardcoded in `config.py` | Loaded from a local `.env` file (see `env.sample`) |

## Setup

### 1. Install Dependencies

```bash
pip install pycryptodome requests
```

### 2. Configuration

Copy `env.sample` to `.env` in this folder and fill in real UAT/production
values (merchant ID, OAuth client secret, AES-GCM keys from the Merchant
Console, customer test details, endpoint URLs). **Never commit `.env`.**

Security Notice:
Sensitive credentials such as API keys, encryption keys, and client secrets
must never be hardcoded or exposed in source code repositories. Use `.env`
(excluded from version control) or a secrets management system, and restrict
access per your organization's security policy. See:
https://in.nttdatapay.com/docs/integration-guide/Integration-Kits/best-practices

### 3. Run the Application

```bash
python server.py
```

Open in your browser:

```
http://127.0.0.1:8001
```

## Flow

1. `GET /` -> `nttdata_payment.py` calls `payment.request_order_id()` immediately on page load:
   - `oauth_util.get_access_token()` -> OAuth token endpoint (Basic auth) -> `access_token`.
   - Builds the `ORDER_API` payInstrument payload, encrypts it with `atom_aes.AtomAES.encrypt()` (AES-256-GCM, `REQUEST_ENCRYPTION_KEY`).
   - POSTs to the Order API with `Authorization: Bearer <access_token>`.
   - Decrypts the response (`RESPONSE_ENCRYPTION_KEY`), extracts `orderId`.
2. `nttdata_payment.py` renders the page with the `orderId`, merchant id and amount, a **Pay Now** button, and a **Show JSON Request** toggle for the payload that was sent.
3. Click **Pay Now** -> the browser calls `new AtomPaynetz({atomTokenId: orderId, merchId, custEmail, custMobile, returnUrl}, "uat")` directly (no further backend call) to open the hosted checkout.
4. Gateway posts the result to `/response` -> `response.py` decrypts (AES-256-GCM) and renders the outcome.

## Files

- `nttdata_payment.py` - landing page (amount + Pay Now button)
- `payment.py` - OAuth + Order API call (`/pay`)
- `response.py` - decrypts and renders the gateway's callback (`/response`)
- `atom_aes.py` - AES-256-GCM encrypt/decrypt (replaces old `AESCipher.py`)
- `oauth_util.py` - OAuth 2.0 access-token retrieval
- `config.py` - loads settings from `.env`
- `server.py` - routes `/`, `/pay`, `/response`
