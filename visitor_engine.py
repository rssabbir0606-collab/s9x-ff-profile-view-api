import asyncio, time, json, os, sys, random, base64, hmac, hashlib, re
import httpx
from typing import Dict, List, Tuple, Any, Optional
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

sys.path.insert(0, '/home/user/workspace')

AES_KEY = b"4>!?DMF*4U+:T$.4"
AES_IV = b"tru1*eN!tIC.b}j~"
BD_IP = "103.109.214.211"

BD_ACCOUNT_FILE = os.path.join(os.path.dirname(__file__), "bd_account.json")
ACCOUNTS_FILE = os.path.join(os.path.dirname(__file__), "accounts.json")

def encode_varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)

def load_all_visitor_bots(region: Optional[str] = None) -> List[Dict[str, Any]]:
    accounts = []
    target_file = BD_ACCOUNT_FILE if os.path.exists(BD_ACCOUNT_FILE) else ACCOUNTS_FILE
    if os.path.exists(target_file):
        try:
            with open(target_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    accounts = [a for a in data if a.get("jwt_token") or a.get("uid")]
        except Exception:
            accounts = []

    if region and str(region).strip():
        req_reg = str(region).strip().upper()
        filtered = [a for a in accounts if a.get("region", "BD").strip().upper() == req_reg]
        if filtered:
            return filtered

    return accounts

async def async_visit_single(client: httpx.AsyncClient, bot: Dict[str, Any], target_uid: int) -> bool:
    jwt_token = bot.get("jwt_token")
    if not jwt_token:
        return False

    account_id = int(bot.get("account_id") or bot.get("uid") or 0)
    server_host = (bot.get("server_url") or "https://clientbp.ppmainecoonghj.com").rstrip("/")
    
    # 1. Encrypt GetLoginData payload for bot's own session
    gld_pb = encode_varint((1 << 3) | 0) + encode_varint(account_id)
    enc_gld = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(gld_pb, AES.block_size))

    # 2. Encrypt target UID lookup payload
    req_pb = encode_varint((1 << 3) | 0) + encode_varint(int(target_uid))
    enc_lookup = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(req_pb, AES.block_size))

    hdrs = {
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt_token}",
        "X-Forwarded-For": BD_IP,
        "X-Real-IP": BD_IP,
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": "OB56",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": "2018.4.12f1"
    }

    try:
        # Step 1: Initialize Session via GetLoginData
        r_gld = await client.post(f"{server_host}/GetLoginData", headers=hdrs, content=enc_gld)
        if r_gld.status_code != 200:
            return False

        # Step 2: Request GetPlayerPersonalShow
        r_show = await client.post(f"{server_host}/GetPlayerPersonalShow", headers=hdrs, content=enc_lookup)
        if r_show.status_code != 200:
            return False

        # Step 3: Request GetPlayerBriefInfo
        r_brief = await client.post(f"{server_host}/GetPlayerBriefInfo", headers=hdrs, content=enc_lookup)

        # Step 4: Request GetPlayerStats
        r_stats = await client.post(f"{server_host}/GetPlayerStats", headers=hdrs, content=enc_lookup)

        return r_show.status_code == 200 and r_brief.status_code == 200 and r_stats.status_code == 200
    except Exception:
        return False

async def batch_visit_profile(target_uid: int, count: Optional[int] = None, region: str = "BD") -> Dict[str, Any]:
    bots = load_all_visitor_bots(region=region)
    if not bots:
        bots = load_all_visitor_bots()

    if not bots:
        return {
            "status": "error",
            "developer": "https://t.me/TribhujBhai",
            "error": "No accounts found in bd_account.json"
        }

    if count and count > 0:
        active_bots = bots[:count]
    else:
        active_bots = bots

    success_count = 0
    fail_count = 0

    async with httpx.AsyncClient(verify=False, timeout=8.0) as client:
        tasks = [async_visit_single(client, bot, target_uid) for bot in active_bots]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for res in results:
            if res is True:
                success_count += 1
            else:
                fail_count += 1

    return {
        "status": "success",
        "developer": "https://t.me/TribhujBhai",
        "target_uid": str(target_uid),
        "region": region,
        "total_accounts": len(bots),
        "requested_views": len(active_bots),
        "successful_visits": success_count,
        "failed_visits": fail_count,
        "message": f"Successfully sent {success_count} profile visits to Free Fire UID {target_uid}"
    }
