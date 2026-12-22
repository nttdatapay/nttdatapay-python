import html
import json
import urllib.parse

from atom_aes import AtomAES
from config import RESPONSE_ENCRYPTION_KEY

atomenc = AtomAES()


def _get(d, *keys, default="N/A"):
    current = d
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current if current not in (None, "") else default


def handle_response(self):
    try:
        content_length = int(self.headers["Content-Length"])
        post_data = self.rfile.read(content_length)
        data = urllib.parse.parse_qs(post_data.decode())

        encData = data.get("encData", [""])[0]

        # AES-256-GCM decryption (no salt / PBKDF2 anymore)
        decrypted = atomenc.decrypt(encData, RESPONSE_ENCRYPTION_KEY)
        decoded = json.loads(decrypted)

        instrument = decoded.get("payInstrument", {})

        merchTxnId = _get(instrument, "merchDetails", "merchTxnId")
        atomTxnId = _get(instrument, "payDetails", "atomTxnId")
        statusCode = _get(instrument, "responseDetails", "statusCode")
        description = _get(instrument, "responseDetails", "description")

        if statusCode == "OTS0000":
            title, badge_class = "Successful", "badge-success"
        elif statusCode == "OTS0551":
            title, badge_class = "Pending", "badge-pending"
        else:
            title, badge_class = "Failed", "badge-failed"

        full_json = html.escape(json.dumps(decoded, indent=2))

        page = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Payment Result</title>
            <style>
                :root {{
                    --primary: #0b5fff;
                    --text: #1f2430;
                    --muted: #6b7280;
                    --bg: #f3f5f9;
                    --card-bg: #ffffff;
                    --border: #e2e5eb;
                    --success: #1a7f37;
                    --success-bg: #e6f6ea;
                    --pending: #9a6700;
                    --pending-bg: #fff4d6;
                    --failed: #d93025;
                    --failed-bg: #fdecea;
                }}

                * {{ box-sizing: border-box; }}

                body {{
                    margin: 0;
                    min-height: 100vh;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    background: var(--bg);
                    font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
                    color: var(--text);
                    padding: 24px;
                }}

                .card {{
                    width: 100%;
                    max-width: 520px;
                    background: var(--card-bg);
                    border-radius: 16px;
                    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
                    padding: 32px;
                }}

                h1 {{
                    font-size: 20px;
                    margin: 0 0 16px;
                    text-align: center;
                }}

                .badge {{
                    display: inline-block;
                    padding: 4px 14px;
                    border-radius: 999px;
                    font-size: 13px;
                    font-weight: 600;
                }}

                .badge-success {{ color: var(--success); background: var(--success-bg); }}
                .badge-pending {{ color: var(--pending); background: var(--pending-bg); }}
                .badge-failed  {{ color: var(--failed);  background: var(--failed-bg); }}

                .badge-row {{
                    text-align: center;
                    margin-bottom: 24px;
                }}

                .details {{
                    border: 1px solid var(--border);
                    border-radius: 10px;
                    overflow: hidden;
                }}

                .row {{
                    display: flex;
                    justify-content: space-between;
                    gap: 16px;
                    padding: 12px 16px;
                    border-bottom: 1px solid var(--border);
                    font-size: 14px;
                }}

                .row:last-child {{ border-bottom: none; }}

                .row .label {{
                    color: var(--muted);
                    font-weight: 600;
                }}

                .row .value {{
                    text-align: right;
                    word-break: break-all;
                }}

                .toggle-btn {{
                    display: block;
                    width: 100%;
                    margin-top: 20px;
                    padding: 12px;
                    font-size: 14px;
                    font-weight: 600;
                    color: var(--primary);
                    background: #eef3ff;
                    border: none;
                    border-radius: 10px;
                    cursor: pointer;
                }}

                .toggle-btn:hover {{ background: #e1ebff; }}

                #fullJson {{
                    display: none;
                    margin-top: 16px;
                    max-height: 320px;
                    overflow: auto;
                    background: #1f2430;
                    color: #d6deeb;
                    padding: 16px;
                    border-radius: 10px;
                    font-size: 12px;
                    line-height: 1.5;
                    white-space: pre-wrap;
                    word-break: break-all;
                }}

                .back-link {{
                    display: block;
                    text-align: center;
                    margin-top: 20px;
                    color: var(--primary);
                    text-decoration: none;
                    font-size: 14px;
                }}

                .back-link:hover {{ text-decoration: underline; }}
            </style>
        </head>
        <body>
            <div class="card">
                <h1>Payment Result</h1>
                <div class="badge-row">
                    <span class="badge {badge_class}">{title}</span>
                </div>

                <div class="details">
                    <div class="row">
                        <span class="label">Merchant Txn ID</span>
                        <span class="value">{html.escape(str(merchTxnId))}</span>
                    </div>
                    <div class="row">
                        <span class="label">Atom Txn ID</span>
                        <span class="value">{html.escape(str(atomTxnId))}</span>
                    </div>
                    <div class="row">
                        <span class="label">Status Code</span>
                        <span class="value">{html.escape(str(statusCode))}</span>
                    </div>
                    <div class="row">
                        <span class="label">Description</span>
                        <span class="value">{html.escape(str(description))}</span>
                    </div>
                </div>

                <button class="toggle-btn" id="toggleBtn" onclick="toggleJson()">Show Full Response</button>
                <pre id="fullJson">{full_json}</pre>

                <a class="back-link" href="/">New Payment</a>
            </div>

            <script>
                function toggleJson() {{
                    const el = document.getElementById("fullJson");
                    const btn = document.getElementById("toggleBtn");
                    const isHidden = el.style.display === "none" || el.style.display === "";
                    el.style.display = isHidden ? "block" : "none";
                    btn.textContent = isHidden ? "Hide Full Response" : "Show Full Response";
                }}
            </script>
        </body>
        </html>
        """

        self.respond(page)

    except Exception as e:
        self.respond(f"<h2>Error in Response:</h2><pre>{str(e)}</pre>")
