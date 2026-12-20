import asyncio
import os
import sys
import time
from typing import Dict, Any, List
from flask import Flask, jsonify, request
from flask_cors import CORS

sys.path.insert(0, os.path.dirname(__file__))

from visitor_engine import (
    batch_visit_profile,
    load_all_visitor_bots
)

app = Flask(__name__)
CORS(app)
DEVELOPER_LINK = "https://t.me/TribhujBhai"

@app.get("/")
@app.get("/index")
def index():
    return jsonify({
        "status": "online",
        "service": "Free Fire Profile Visitor API OB56 (Vercel Ready)",
        "developer": DEVELOPER_LINK,
        "total_accounts": len(load_all_visitor_bots()),
        "endpoints": {
            "visit": "/visit?uid={target_uid}&region={region}&count={views}",
            "stats": "/stats"
        }
    })

@app.get("/visit")
def api_visit():
    target_uid_raw = request.args.get("uid") or request.args.get("target_uid") or ""
    region = (request.args.get("region") or "BD").strip().upper()
    count_raw = request.args.get("count")
    
    if not target_uid_raw:
        return jsonify({
            "status": "error",
            "developer": DEVELOPER_LINK,
            "error": "Missing required parameter 'uid'"
        }), 400
        
    try:
        target_uid = int(str(target_uid_raw).strip())
    except ValueError:
        return jsonify({
            "status": "error",
            "developer": DEVELOPER_LINK,
            "error": "Invalid numeric 'uid'"
        }), 400

    count = None
    if count_raw is not None:
        try:
            count = min(1000, max(1, int(str(count_raw).strip())))
        except ValueError:
            count = None
        
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        res = loop.run_until_complete(batch_visit_profile(target_uid, count=count, region=region))
    finally:
        loop.close()
        
    return jsonify(res), (200 if res.get("status") == "success" else 500)

@app.get("/stats")
def api_stats():
    bots = load_all_visitor_bots()
    return jsonify({
        "status": "success",
        "developer": DEVELOPER_LINK,
        "total_visitor_accounts": len(bots),
        "system_status": "READY"
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
