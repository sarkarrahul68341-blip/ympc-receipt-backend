import os
import time
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

ADMIN_KEY = os.environ.get("ADMIN_KEY", "subrata-admin-123")
RECEIPTS = []


@app.get("/")
def health():
    return jsonify({"ok": True, "service": "ympc-receipt-approval"})


@app.post("/api/receipts")
def submit_receipt():
    data = request.get_json(silent=True) or {}
    device_id = str(data.get("device_id") or "").strip()
    if not device_id:
        return jsonify({"ok": False, "error": "device_id required"}), 400

    plan = "gold" if str(data.get("plan")).lower() == "gold" else "silver"
    rec = {
        "id": f"rcpt_{int(time.time() * 1000)}",
        "device_id": device_id,
        "cIdx": int(data.get("cIdx") or 0),
        "creatorName": str(data.get("creatorName") or "Creator"),
        "plan": plan,
        "amount": 99 if plan == "gold" else 45,
        "utr": str(data.get("utr") or "Screenshot Only").strip(),
        "receiptImg": str(data.get("receiptImg") or ""),
        "status": "pending",
        "createdAt": time.strftime("%d-%m-%Y %I:%M %p")
    }
    RECEIPTS.insert(0, rec)
    if len(RECEIPTS) > 200:
        del RECEIPTS[200:]
    return jsonify({"ok": True, "receipt": rec})


@app.get("/api/receipts/status")
def check_user_status():
    device_id = str(request.args.get("device_id") or "").strip()
    if not device_id:
        return jsonify({"ok": False, "approved": []}), 400

    approved = [
        {"id": r["id"], "cIdx": r["cIdx"], "plan": r["plan"]}
        for r in RECEIPTS
        if r["device_id"] == device_id and r["status"] == "approved"
    ]
    return jsonify({"ok": True, "approved": approved})


@app.get("/api/admin/receipts")
def admin_list_receipts():
    key = (request.headers.get("X-Admin-Key") or request.args.get("admin_key") or "").strip()
    if key != ADMIN_KEY:
        return jsonify({"ok": False, "error": "Unauthorized"}), 401
    return jsonify({"ok": True, "receipts": RECEIPTS})


@app.post("/api/admin/receipts/<rec_id>/decision")
def admin_decide_receipt(rec_id):
    data = request.get_json(silent=True) or {}
    key = (request.headers.get("X-Admin-Key") or data.get("admin_key") or "").strip()
    if key != ADMIN_KEY:
        return jsonify({"ok": False, "error": "Unauthorized"}), 401

    action = str(data.get("action") or "").strip().lower()
    if action not in ("accept", "reject"):
        return jsonify({"ok": False, "error": "Invalid action"}), 400

    for r in RECEIPTS:
        if r["id"] == rec_id:
            r["status"] = "approved" if action == "accept" else "rejected"
            return jsonify({"ok": True, "receipt": r})

    return jsonify({"ok": False, "error": "Receipt not found"}), 404


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
  
