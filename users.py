"""
GreenChain User Store
輕量帳號管理，儲存於 users.json（Demo 用途）
"""
import json, hashlib, os, time, uuid
from typing import Optional

USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")

# 角色定義
ROLES_DEF = {
    "power_company": {
        "name_zh":"電力公司","name_en":"Power Company","icon":"bolt","svg_icon":"<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" xmlns=\"http://www.w3.org/2000/svg\"><polygon points=\"13 2 3 14 12 14 11 22 21 10 12 10 13 2\"/></svg>",
        "permission":"trader",   # trader | validator
        "init_carbon":500,"init_energy":3000,"color":"#f5c842",
        "desc_zh":"採購再生電能，管理碳排放配額",
        "desc_en":"Procure renewable energy & manage carbon quotas",
        "abilities":["buy_energy","sell_energy","trade_carbon"],
    },
    "carbon_trader": {
        "name_zh":"碳權交易商","name_en":"Carbon Trader","icon":"leaf","svg_icon":"<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" xmlns=\"http://www.w3.org/2000/svg\"><path d=\"M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10z\"/><path d=\"M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12\"/></svg>",
        "permission":"trader",
        "init_carbon":3000,"init_energy":300,"color":"#00e5a0",
        "desc_zh":"專業碳信用額度買賣，賺取價差",
        "desc_en":"Trade carbon credits for profit",
        "abilities":["trade_carbon","sell_carbon"],
    },
    "factory": {
        "name_zh":"製造工廠","name_en":"Factory","icon":"factory","svg_icon":"<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" xmlns=\"http://www.w3.org/2000/svg\"><path d=\"M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z\"/><path d=\"M17 18h1\"/><path d=\"M12 18h1\"/><path d=\"M7 18h1\"/></svg>",
        "permission":"trader",
        "init_carbon":1000,"init_energy":800,"color":"#0af0ff",
        "desc_zh":"購買碳權與電能以抵消製造業排放",
        "desc_en":"Buy carbon & energy to offset industrial emissions",
        "abilities":["buy_energy","buy_carbon","trade_carbon"],
    },
    "renewable_plant": {
        "name_zh":"再生能源廠","name_en":"Renewable Plant","icon":"sprout","svg_icon":"<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" xmlns=\"http://www.w3.org/2000/svg\"><path d=\"M7 20h10\"/><path d=\"M10 20c5.5-2.5.8-6.4 3-10\"/><path d=\"M9.5 9.4c1.1.8 1.8 2.2 2.3 3.7-2 .4-3.5.4-4.8-.3-1.2-.6-2.3-1.9-3-4.2 2.8-.5 4.4 0 5.5.8z\"/><path d=\"M14.1 6a7 7 0 0 1 1.5 4.1c.7 0 4.4-.2 4.9-3.7-1.3-1.6-2.9-2.4-5.6-1.2-.8.4-1.1.8-.8.8z\"/></svg>",
        "permission":"trader",
        "init_carbon":200,"init_energy":5000,"color":"#34d399",
        "desc_zh":"生產再生電能並出售，獲取碳信用",
        "desc_en":"Produce & sell renewable energy, earn carbon credits",
        "abilities":["sell_energy","trade_carbon"],
    },
    "validator": {
        "name_zh":"驗證節點","name_en":"Validator Node","icon":"pickaxe","svg_icon":"<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" xmlns=\"http://www.w3.org/2000/svg\"><path d=\"m14.531 12.469-5.601 5.601a5 5 0 1 1-7.07-7.07l5.6-5.602L14.531 12.47Z\"/><path d=\"m15.686 4.314-1.172 1.172 3.414 3.414 1.172-1.172c.78-.78.78-2.047 0-2.829l-.585-.585a2 2 0 0 0-2.829 0Z\"/><path d=\"m11.5 7.5 2 2\"/></svg>",
        "permission":"validator",  # 可挖礦
        "init_carbon":200,"init_energy":200,"color":"#c084fc",
        "desc_zh":"驗證區塊交易，賺取挖礦獎勵與手續費",
        "desc_en":"Validate blocks & earn mining rewards + fees",
        "abilities":["mine","trade_carbon","buy_energy"],
    },
    "regulator": {
        "name_zh":"監管機構","name_en":"Regulator","icon":"columns","svg_icon":"<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" xmlns=\"http://www.w3.org/2000/svg\"><rect width=\"18\" height=\"2\" x=\"3\" y=\"4\" rx=\"1\"/><rect width=\"18\" height=\"2\" x=\"3\" y=\"18\" rx=\"1\"/><line x1=\"6\" y1=\"6\" x2=\"6\" y2=\"18\"/><line x1=\"10\" y1=\"6\" x2=\"10\" y2=\"18\"/><line x1=\"14\" y1=\"6\" x2=\"14\" y2=\"18\"/><line x1=\"18\" y1=\"6\" x2=\"18\" y2=\"18\"/></svg>",
        "permission":"validator",  # 也可以出塊（特殊授權）
        "init_carbon":10000,"init_energy":5000,"color":"#f87171",
        "desc_zh":"市場監管，可查看所有帳戶與發放配額",
        "desc_en":"Market oversight, quota issuance & full visibility",
        "abilities":["mine","mint","view_all","trade_carbon"],
    },
}

def _hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

def _load() -> dict:
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _save(data: dict):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def seed_defaults():
    """建立預設示範帳號（首次啟動）"""
    users = _load()
    defaults = [
        ("admin",    "admin123",   "regulator",        "Admin"),
        ("alice",    "alice123",   "power_company",    "Alice Chen"),
        ("bob",      "bob123",     "carbon_trader",    "Bob Lin"),
        ("charlie",  "charlie123", "factory",          "Charlie Wu"),
        ("diana",    "diana123",   "renewable_plant",  "Diana Su"),
        ("miner1",   "miner123",   "validator",        "Miner One"),
    ]
    changed = False
    for username, pw, role, display in defaults:
        if username not in users:
            wallet = f"{display.replace(' ','-')}-{username[:4].upper()}"
            users[username] = {
                "uid":      str(uuid.uuid4())[:8],
                "username": username,
                "display":  display,
                "pw_hash":  _hash_pw(pw),
                "role":     role,
                "wallet":   wallet,
                "created":  time.time(),
            }
            changed = True
    if changed:
        _save(users)
    return users

def register(username: str, password: str, role: str, display: str) -> dict:
    if role not in ROLES_DEF:
        return {"success":False,"error":"Invalid role"}
    if len(username) < 3:
        return {"success":False,"error":"Username too short (min 3)"}
    if len(password) < 4:
        return {"success":False,"error":"Password too short (min 4)"}
    users = _load()
    if username in users:
        return {"success":False,"error":"Username already taken"}
    wallet = f"{display.replace(' ','-')}-{username[:4].upper()}" if display else f"{username}-wallet"
    users[username] = {
        "uid":      str(uuid.uuid4())[:8],
        "username": username,
        "display":  display or username,
        "pw_hash":  _hash_pw(password),
        "role":     role,
        "wallet":   wallet,
        "created":  time.time(),
    }
    _save(users)
    return {"success":True,"user": users[username]}

def login(username: str, password: str) -> dict:
    users = _load()
    u = users.get(username)
    if not u or u["pw_hash"] != _hash_pw(password):
        return {"success":False,"error":"Wrong username or password"}
    return {"success":True,"user": u}

def get_user(username: str) -> Optional[dict]:
    return _load().get(username)

def list_users() -> list:
    return list(_load().values())
