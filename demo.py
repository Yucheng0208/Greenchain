#!/usr/bin/env python3
"""
GreenChain Demo Script
示範完整的碳權 + 電能交易流程
使用方式: python demo.py   （需要 app.py 已在執行）
"""
import time, sys, json
try:
    import requests
except ImportError:
    import subprocess
    subprocess.run([sys.executable,"-m","pip","install","requests","-q","--break-system-packages"])
    import requests

BASE = "http://127.0.0.1:5001"

def c(t,code): return f"\033[{code}m{t}\033[0m"
def ok(t):  print(c(f"  [OK] {t}", "92"))
def info(t): print(c(f"  --> {t}", "96"))
def step(n,t): print(f"\n{c(f'[Step {n}]', '1;93')} {t}")
def hr(): print(c("  " + "─"*45, "90"))

def api(method, path, **kw):
    r = getattr(requests, method)(BASE + path, **kw, timeout=5)
    return r.json()

# ─── 確認節點在線 ───
print()
print(c("  GreenChain Demo — 碳權電能交易流程示範", "1;92"))
hr()
try:
    s = api("get", "/api/stats")
    ok(f"Node {s['node_id']} online | Block #{s['block_count']} | Chain valid: {s['chain_valid']}")
except Exception as e:
    print(c(f"  [ERROR] Cannot reach {BASE} — is app.py running?\n  {e}", "91"))
    print(c("  Run: python launch.py --single", "93"))
    sys.exit(1)

# ─── Step 1: 發放初始代幣 ───
step(1, "從 Treasury 發放初始代幣給 3 間公司")
companies = [
    ("GreenEnergy-Corp",  800, 400),
    ("CarbonOffset-Ltd",  300, 600),
    ("EcoManufacture-Co", 500, 250),
]
for addr, carbon, energy in companies:
    r = api("post", "/api/mint", json={"address": addr, "carbon": carbon, "energy": energy})
    ok(f"{addr}: +{carbon} CARBON  +{energy} ENERGY (pending...)")

# ─── Step 2: 出塊確認 Mint ───
step(2, "出塊（PoA）— 確認 Mint 交易")
r = api("post", "/api/mine", json={"node_id": "Node-Alpha"})
b = r["block"]
ok(f"Block #{b['index']} mined by {b['authority']}  |  {b['tx_count']} TXs confirmed")
ok(f"Block reward: +{b['block_reward_carbon']} CARBON  +{b['block_reward_energy']} ENERGY")

time.sleep(0.5)

# ─── Step 3: 碳權交易 ───
step(3, "碳權交易 — GreenEnergy-Corp 賣碳權給 EcoManufacture-Co")
trades = [
    ("GreenEnergy-Corp", "EcoManufacture-Co", 150, "CARBON", "碳排放配額轉讓"),
    ("CarbonOffset-Ltd", "EcoManufacture-Co",  80, "CARBON", "碳抵消額度購買"),
]
for sender, receiver, amount, token, memo in trades:
    r = api("post", "/api/transaction", json={
        "sender": sender, "receiver": receiver,
        "amount": amount, "token_type": token, "memo": memo
    })
    if r["success"]:
        ok(f"TX {r['tx_id']}: {sender} -> {receiver}  {amount} {token}")
    else:
        print(c(f"  [FAIL] {r['error']}", "91"))

# ─── Step 4: 電能交易 ───
step(4, "電能交易 — 電能轉讓給需要的企業")
energy_trades = [
    ("CarbonOffset-Ltd",  "GreenEnergy-Corp", 200, "ENERGY", "再生電能採購"),
    ("EcoManufacture-Co", "GreenEnergy-Corp",  50, "ENERGY", "剩餘電能出售"),
]
for sender, receiver, amount, token, memo in energy_trades:
    r = api("post", "/api/transaction", json={
        "sender": sender, "receiver": receiver,
        "amount": amount, "token_type": token, "memo": memo
    })
    if r["success"]:
        ok(f"TX {r['tx_id']}: {sender} -> {receiver}  {amount} {token}")
    else:
        print(c(f"  [FAIL] {r['error']}", "91"))

# ─── Step 5: 再次出塊 ───
step(5, "再次出塊 — 確認所有交易")
pending = api("get", "/api/pending")
info(f"{pending['count']} transactions in pending pool")
r = api("post", "/api/mine", json={"node_id": "Node-Alpha"})
b = r["block"]
ok(f"Block #{b['index']} mined  |  {b['tx_count']} TXs confirmed")

# ─── Step 6: 顯示最終餘額 ───
step(6, "最終錢包餘額")
hr()
wallets = api("get", "/api/wallets")["wallets"]
print(f"  {'Address':<22} {'CARBON':>10}  {'ENERGY':>10}")
print(c("  " + "─"*45, "90"))
for w in wallets:
    carbon = c(f"{w['CARBON']:>10.2f}", "92")
    energy = c(f"{w['ENERGY']:>10.2f}", "93")
    print(f"  {w['address']:<22} {carbon}  {energy}")

# ─── Step 7: 驗證鏈 ───
step(7, "驗證區塊鏈完整性")
v = api("get", "/api/validate")
s = api("get", "/api/stats")
ok(f"Chain valid: {v['valid']}  |  Total blocks: {v['length']}")
ok(f"Consensus: {s['consensus']}")

hr()
print(c("  Demo complete!", "1;92"))
print(c(f"  Open dashboard: {BASE}", "96"))
print()
