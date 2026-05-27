"""
GreenChain Flask Node v3
- 完整帳號系統 + 角色權限
- 電力採購雙幣種邏輯
- 礦工/一般用戶分離
"""
import os, sys, time, threading, functools
import requests
from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit
from blockchain import GreenChain, TOKEN_CARBON, TOKEN_ENERGY, ENERGY_CATALOG
from users import ROLES_DEF, seed_defaults, register, login, get_user, list_users

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

NODE_ID       = os.environ.get("NODE_ID", "Node-Alpha")
NODE_PORT     = int(os.environ.get("NODE_PORT", "5001"))
PEER_NODES    = [p.strip() for p in os.environ.get("PEER_NODES","").split(",") if p.strip()]
AUTHORITIES   = [a.strip() for a in os.environ.get("AUTHORITIES","Node-Alpha,Node-Beta,Node-Gamma").split(",")]
AUTO_MINE     = os.environ.get("AUTO_MINE","false").lower() == "true"
MINE_INTERVAL = int(os.environ.get("MINE_INTERVAL","15"))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY","greenchain-secret-key-2025")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")
blockchain = GreenChain(node_id=NODE_ID, authorities=AUTHORITIES)

# ── 初始化預設帳號 ──────────────────────────
seed_defaults()

# ── 幫助函式 ────────────────────────────────
def current_user():
    username = session.get("username")
    if not username: return None
    return get_user(username)

def login_required(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("username"):
            return jsonify({"success":False,"error":"Not logged in"}), 401
        return f(*args, **kwargs)
    return wrapper

def permission_required(perm):
    """perm: 'validator' | ability string like 'mine' | 'mint'"""
    def decorator(f):
        @functools.wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            u = current_user()
            if not u: return jsonify({"success":False,"error":"Not logged in"}), 401
            role = ROLES_DEF.get(u["role"],{})
            if perm == "validator":
                if role.get("permission") != "validator":
                    return jsonify({"success":False,"error":"Validator permission required"}), 403
            elif perm not in role.get("abilities",[]):
                return jsonify({"success":False,"error":f"Permission denied: {perm}"}), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator

def _ensure_wallet(user):
    """確保使用者錢包已初始化"""
    wallet = user["wallet"]
    role   = ROLES_DEF.get(user["role"],{})
    if blockchain.balance(wallet, TOKEN_CARBON) == 0 and blockchain.balance(wallet, TOKEN_ENERGY) == 0:
        ic = role.get("init_carbon", 100)
        ie = role.get("init_energy", 100)
        blockchain.add_tx("TREASURY", wallet, ic, TOKEN_CARBON, "Account init")
        blockchain.add_tx("TREASURY", wallet, ie, TOKEN_ENERGY, "Account init")
        block = blockchain.mine(NODE_ID, TOKEN_CARBON)
        if block:
            socketio.emit("new_block", block.to_dict())
            socketio.emit("stats_update", blockchain.stats())

# ════════════════════════════════════════════
#  Auth Routes
# ════════════════════════════════════════════

@app.route("/api/auth/login", methods=["POST"])
def api_login():
    d = request.get_json() or {}
    result = login(d.get("username",""), d.get("password",""))
    if result["success"]:
        u = result["user"]
        session["username"] = u["username"]
        _ensure_wallet(u)
        role = ROLES_DEF.get(u["role"],{})
        return jsonify({
            "success": True,
            "user": {
                "username": u["username"], "display": u["display"],
                "role": u["role"], "wallet": u["wallet"],
                "role_def": role,
                "balance_carbon": blockchain.balance(u["wallet"], TOKEN_CARBON),
                "balance_energy":  blockchain.balance(u["wallet"], TOKEN_ENERGY),
            }
        })
    return jsonify(result), 401

@app.route("/api/auth/register", methods=["POST"])
def api_register():
    d = request.get_json() or {}
    result = register(
        d.get("username",""), d.get("password",""),
        d.get("role","carbon_trader"), d.get("display","")
    )
    if result["success"]:
        u = result["user"]
        session["username"] = u["username"]
        _ensure_wallet(u)
    return jsonify(result), 200 if result["success"] else 400

@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"success":True})

@app.route("/api/auth/me")
def api_me():
    u = current_user()
    if not u: return jsonify({"logged_in":False})
    role = ROLES_DEF.get(u["role"],{})
    return jsonify({
        "logged_in": True,
        "username": u["username"], "display": u["display"],
        "role": u["role"], "wallet": u["wallet"],
        "role_def": role,
        "balance_carbon": blockchain.balance(u["wallet"], TOKEN_CARBON),
        "balance_energy":  blockchain.balance(u["wallet"], TOKEN_ENERGY),
    })

@app.route("/api/roles")
def api_roles():
    return jsonify(ROLES_DEF)

# ════════════════════════════════════════════
#  Blockchain Routes
# ════════════════════════════════════════════

@app.route("/")
def index():
    return render_template("index.html", node_id=NODE_ID, node_port=NODE_PORT)

@app.route("/api/stats")
def get_stats():
    return jsonify(blockchain.stats())

@app.route("/api/chain")
def get_chain():
    limit = int(request.args.get("limit",20))
    return jsonify({"chain":[b.to_dict() for b in reversed(blockchain.chain[-limit:])],
                    "length":len(blockchain.chain)})

@app.route("/api/pending")
def get_pending():
    return jsonify({"pending":[tx.to_dict() for tx in blockchain.pending],
                    "count":len(blockchain.pending)})

@app.route("/api/balance/<address>")
def get_balance(address):
    return jsonify({
        "address": address,
        TOKEN_CARBON: blockchain.balance(address, TOKEN_CARBON),
        TOKEN_ENERGY: blockchain.balance(address, TOKEN_ENERGY),
    })

@app.route("/api/wallets")
def get_wallets():
    # 附加使用者資訊
    user_map = {u["wallet"]: u for u in list_users()}
    wallets = []
    for addr, bals in blockchain.balances.items():
        info = user_map.get(addr, {})
        wallets.append({
            "address": addr,
            "display": info.get("display", addr),
            "role":    info.get("role", "—"),
            TOKEN_CARBON: round(bals.get(TOKEN_CARBON,0),2),
            TOKEN_ENERGY: round(bals.get(TOKEN_ENERGY,0),2),
        })
    wallets.sort(key=lambda x: x[TOKEN_CARBON]+x[TOKEN_ENERGY], reverse=True)
    return jsonify({"wallets": wallets})

@app.route("/api/transaction", methods=["POST"])
@login_required
def create_transaction():
    d = request.get_json() or {}
    u = current_user()
    # 安全：sender 必須是自己的錢包（或管理員）
    sender = d.get("sender", u["wallet"])
    role = ROLES_DEF.get(u["role"],{})
    if sender != u["wallet"] and "mint" not in role.get("abilities",[]):
        sender = u["wallet"]

    result = blockchain.add_tx(
        sender=sender,
        receiver=d.get("receiver",""),
        amount=float(d.get("amount",0)),
        token_type=d.get("token_type","CARBON"),
        memo=d.get("memo",""),
        energy_type=d.get("energy_type"),
    )
    if result["success"]:
        socketio.emit("new_transaction", {
            **result,
            "sender":sender, "receiver":d.get("receiver",""),
            "amount":d.get("amount",0), "token_type":d.get("token_type"),
            "memo":d.get("memo",""), "energy_type":d.get("energy_type"),
            "pending_count":len(blockchain.pending), "timestamp":time.time(),
        })
    return jsonify(result), 200 if result["success"] else 400

@app.route("/api/mine", methods=["POST"])
@permission_required("mine")
def manual_mine():
    d = request.get_json() or {}
    u = current_user()
    # validator 只能用自己節點的 authority，除非是 regulator
    miner = u["wallet"]
    # 如果是 regulator 可指定任意授權節點
    role = ROLES_DEF.get(u["role"],{})
    if "mint" in role.get("abilities",[]):
        miner = d.get("node_id", NODE_ID)
    elif u["role"] == "validator":
        # validator 以節點 ID 出塊，獎勵進自己錢包
        # 這裡讓 validator 使用任一授權節點（demo 簡化）
        miner = d.get("node_id", NODE_ID)

    reward_token = d.get("reward_token", TOKEN_CARBON)
    block = blockchain.mine(miner, reward_token)
    if not block:
        return jsonify({"success":False,"error":f"{miner} not authorized"}), 403

    # 如果是 validator，獎勵直接進使用者錢包（而非節點地址）
    if u["role"] in ("validator", "regulator"):
        wallet = u["wallet"]
        # 把節點獎勵轉給個人錢包（demo: 直接加入餘額）
        blockchain._wallet(wallet)
        blockchain.balances[wallet][reward_token] = (
            blockchain.balances[wallet].get(reward_token,0) + block.reward_amount
        )
        # 避免重複給，扣回節點（如果節點!=錢包）
        if miner != wallet:
            blockchain.balances[miner][reward_token] = max(
                0, blockchain.balances[miner].get(reward_token,0) - block.reward_amount
            )

    bd = block.to_dict()
    socketio.emit("new_block", bd)
    socketio.emit("stats_update", blockchain.stats())
    _broadcast_peers(bd)
    return jsonify({
        "success": True, "block": bd,
        "my_carbon": blockchain.balance(u["wallet"], TOKEN_CARBON),
        "my_energy":  blockchain.balance(u["wallet"], TOKEN_ENERGY),
    })

@app.route("/api/mint", methods=["POST"])
@permission_required("mint")
def mint_tokens():
    d = request.get_json() or {}
    addr   = d.get("address","").strip()
    carbon = float(d.get("carbon",0))
    energy = float(d.get("energy",0))
    results = []
    if carbon>0: results.append(blockchain.add_tx("TREASURY",addr,carbon,TOKEN_CARBON,"Admin mint"))
    if energy>0: results.append(blockchain.add_tx("TREASURY",addr,energy,TOKEN_ENERGY,"Admin mint"))
    if results:
        socketio.emit("stats_update", blockchain.stats())
    return jsonify({"success":True,"results":results})

@app.route("/api/energy_catalog")
def energy_catalog():
    return jsonify(ENERGY_CATALOG)

@app.route("/api/validate")
def validate():
    return jsonify({"valid":blockchain.is_valid(),"length":len(blockchain.chain)})

@app.route("/api/receive_block", methods=["POST"])
def receive_block():
    d = request.get_json() or {}
    socketio.emit("peer_block", d)
    return jsonify({"success":True})

@app.route("/api/users")
@login_required
def api_users():
    u = current_user()
    role = ROLES_DEF.get(u["role"],{})
    if "view_all" not in role.get("abilities",[]):
        return jsonify({"success":False,"error":"No permission"}), 403
    return jsonify({"users": list_users()})

def _broadcast_peers(bd):
    for p in PEER_NODES:
        try: requests.post(f"{p}/api/receive_block",json=bd,timeout=2)
        except: pass

def auto_mine_loop():
    while True:
        time.sleep(MINE_INTERVAL)
        b = blockchain.mine(NODE_ID, TOKEN_CARBON)
        if b:
            bd = b.to_dict()
            socketio.emit("new_block", bd)
            socketio.emit("stats_update", blockchain.stats())
            _broadcast_peers(bd)

@socketio.on("connect")
def on_connect():
    emit("stats_update", blockchain.stats())
    emit("chain_snapshot",{"chain":[b.to_dict() for b in reversed(blockchain.chain[-10:])],
                            "node_id":NODE_ID})

@socketio.on("request_stats")
def on_request_stats():
    emit("stats_update", blockchain.stats())

if __name__ == "__main__":
    print("="*50)
    print(f"  GreenChain v3  |  {NODE_ID}  |  :{NODE_PORT}")
    print(f"  Accounts: users.json  |  Fee: 1%")
    print(f"  Default accounts: admin/admin123, alice/alice123,")
    print(f"    bob/bob123, charlie/charlie123, miner1/miner123")
    print("="*50)
    if AUTO_MINE:
        threading.Thread(target=auto_mine_loop,daemon=True).start()
    socketio.run(app,host="0.0.0.0",port=NODE_PORT,debug=False,allow_unsafe_werkzeug=True)
