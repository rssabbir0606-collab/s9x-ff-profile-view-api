import os
import json
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(BASE_DIR, "accounts.json")


def load_accounts():
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_accounts(data):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "ok", "message": "FF Visitor API running"})


# সব একাউন্ট লিস্ট
@app.route("/api/accounts", methods=["GET"])
def get_accounts():
    return jsonify(load_accounts())


# নির্দিষ্ট uid দিয়ে একাউন্ট
@app.route("/api/account", methods=["GET"])
def get_account():
    uid = request.args.get("uid")
    if not uid:
        return jsonify({"error": "uid required"}), 400
    for acc in load_accounts():
        if str(acc.get("uid")) == str(uid):
            return jsonify(acc)
    return jsonify({"error": "not found"}), 404


# Visit endpoint
@app.route("/api/visit", methods=["POST", "GET"])
def visit():
    uid = request.args.get("uid") or (request.json.get("uid") if request.is_json else None)
    if not uid:
        return jsonify({"error": "uid required"}), 400

    accounts = load_accounts()
    target = None
    for acc in accounts:
        if str(acc.get("uid")) == str(uid):
            target = acc
            break

    if not target:
        return jsonify({"error": "account not found"}), 404

    jwt_token = target.get("jwt_token")
    if not jwt_token:
        return jsonify({"error": "no jwt_token"}), 400

    # Free Fire visit API call
    try:
        url = "https://clientbp.ggblueshark.com/VisitFriends"
        headers = {
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/json",
            "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 9; G011A Build/PQ3A.190705.082118)",
            "Accept-Encoding": "gzip",
            "Connection": "keep-alive",
        }
        body = {"uid": str(uid)}

        r = requests.post(url, headers=headers, json=body, timeout=15)

        if r.status_code == 200:
            return jsonify({"success": True, "uid": uid, "response": r.text[:500]})
        else:
            return jsonify({
                "success": False,
                "uid": uid,
                "status_code": r.status_code,
                "response": r.text[:500]
            }), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))