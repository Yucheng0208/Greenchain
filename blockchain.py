"""
GreenChain Blockchain Core v3
- PoA Round-Robin 共識
- 1% 手續費機制
- 電力採購同時影響 CARBON + ENERGY
- 礦工出塊獎勵可選幣種
"""

import hashlib, json, time, uuid
from datetime import datetime
from typing import List, Dict, Optional
import threading

TOKEN_CARBON   = "CARBON"
TOKEN_ENERGY   = "ENERGY"
GENESIS_AUTHORITY = "GENESIS"
FEE_RATE       = 0.01
FEE_WALLET     = "FEE_POOL"

# 能源種類：name, emoji, carbon_factor(kg CO₂/kWh), carbon_credit_rate(CARBON/kWh)
ENERGY_CATALOG = {
    "solar":      {"zh":"太陽能","en":"Solar",      "emoji":"☀️",  "co2":0.020, "credit":0.008},
    "wind":       {"zh":"風電",  "en":"Wind",       "emoji":"💨",  "co2":0.010, "credit":0.004},
    "hydro":      {"zh":"水力",  "en":"Hydro",      "emoji":"💧",  "co2":0.040, "credit":0.016},
    "biomass":    {"zh":"生質能","en":"Biomass",    "emoji":"🌾",  "co2":0.080, "credit":0.032},
    "geothermal": {"zh":"地熱",  "en":"Geothermal","emoji":"🌋",  "co2":0.030, "credit":0.012},
    "nuclear":    {"zh":"核電",  "en":"Nuclear",    "emoji":"⚛️",  "co2":0.012, "credit":0.005},
}


class Transaction:
    def __init__(self, sender, receiver, amount, token_type,
                 memo="", fee=0.0, energy_type=None, carbon_offset=0.0):
        self.tx_id        = str(uuid.uuid4())[:8]
        self.sender       = sender
        self.receiver     = receiver
        self.amount       = round(float(amount), 4)
        self.fee          = round(float(fee), 4)
        self.token_type   = token_type
        self.memo         = memo
        self.energy_type  = energy_type
        self.carbon_offset = round(float(carbon_offset), 4)  # 電力採購產生的碳排
        self.timestamp    = time.time()

    def to_dict(self):
        return {
            "tx_id": self.tx_id, "sender": self.sender, "receiver": self.receiver,
            "amount": self.amount, "fee": self.fee, "token_type": self.token_type,
            "memo": self.memo, "energy_type": self.energy_type,
            "carbon_offset": self.carbon_offset, "timestamp": self.timestamp,
            "datetime": datetime.fromtimestamp(self.timestamp).strftime("%Y-%m-%d %H:%M:%S"),
        }


class Block:
    def __init__(self, index, transactions, previous_hash, authority,
                 reward_token=TOKEN_CARBON, reward_amount=10.0):
        self.index         = index
        self.timestamp     = time.time()
        self.transactions  = transactions
        self.previous_hash = previous_hash
        self.authority     = authority
        self.reward_token  = reward_token
        self.reward_amount = round(reward_amount, 4)
        self.nonce         = str(uuid.uuid4())[:8]
        self.hash          = self._compute_hash()

    def _compute_hash(self):
        data = {
            "index": self.index, "timestamp": self.timestamp,
            "txs": [tx.tx_id for tx in self.transactions],
            "prev": self.previous_hash, "auth": self.authority, "nonce": self.nonce,
        }
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

    def to_dict(self):
        return {
            "index": self.index, "timestamp": self.timestamp,
            "datetime": datetime.fromtimestamp(self.timestamp).strftime("%Y-%m-%d %H:%M:%S"),
            "transactions": [tx.to_dict() for tx in self.transactions],
            "previous_hash": self.previous_hash, "hash": self.hash,
            "authority": self.authority, "reward_token": self.reward_token,
            "reward_amount": self.reward_amount, "tx_count": len(self.transactions),
        }


class PoAConsensus:
    def __init__(self, authorities):
        self.authorities = list(authorities)
        self._idx = 0
        self._lock = threading.Lock()

    def next(self):
        with self._lock:
            a = self.authorities[self._idx % len(self.authorities)]
            self._idx += 1
            return a

    def valid(self, auth): return auth in self.authorities
    def add(self, n):
        if n not in self.authorities: self.authorities.append(n)


class GreenChain:
    MAX_TX   = 10
    BASE_REWARD = 10.0

    def __init__(self, node_id, authorities):
        self.node_id  = node_id
        self.consensus = PoAConsensus(authorities)
        self.chain: List[Block] = []
        self.pending: List[Transaction] = []
        self.balances: Dict[str, Dict[str, float]] = {}
        self._lock = threading.Lock()
        self._init_genesis()

    def _wallet(self, addr):
        if addr not in self.balances:
            self.balances[addr] = {TOKEN_CARBON: 0.0, TOKEN_ENERGY: 0.0}

    def _init_genesis(self):
        for w in ("TREASURY", FEE_WALLET):
            self._wallet(w)
        self.balances["TREASURY"][TOKEN_CARBON] = 50000.0
        self.balances["TREASURY"][TOKEN_ENERGY] = 20000.0
        g1 = Transaction(GENESIS_AUTHORITY,"TREASURY",50000,TOKEN_CARBON,"Genesis Carbon")
        g2 = Transaction(GENESIS_AUTHORITY,"TREASURY",20000,TOKEN_ENERGY,"Genesis Energy")
        self.chain.append(Block(0,[g1,g2],"0"*64,GENESIS_AUTHORITY,TOKEN_CARBON,0))

    @property
    def last(self): return self.chain[-1]

    def balance(self, addr, token):
        self._wallet(addr)
        return self.balances[addr].get(token, 0.0)

    def add_tx(self, sender, receiver, amount, token_type,
               memo="", energy_type=None) -> dict:
        """一般交易 + 電力採購（energy_type 非空時雙幣處理）"""
        if token_type not in (TOKEN_CARBON, TOKEN_ENERGY):
            return {"success":False,"error":"Unknown token"}
        amount = round(float(amount), 4)
        if amount <= 0:
            return {"success":False,"error":"Amount must be positive"}

        self._wallet(sender); self._wallet(receiver)

        is_system = sender in (GENESIS_AUTHORITY, "TREASURY")
        fee = round(amount * FEE_RATE, 4) if not is_system else 0.0
        total = amount + fee

        if not is_system and self.balances[sender].get(token_type,0) < total:
            bal = self.balances[sender].get(token_type,0)
            return {"success":False,
                    "error":f"Insufficient {token_type}: {bal:.4f} (need {total:.4f} incl {fee:.4f} fee)"}

        # 電力採購：ENERGY 轉帳同時計算碳排影響
        carbon_offset = 0.0
        extra_carbon_tx = None
        if energy_type and energy_type in ENERGY_CATALOG and token_type == TOKEN_ENERGY:
            cat = ENERGY_CATALOG[energy_type]
            carbon_offset = round(amount * cat["co2"], 4)        # 碳排量 (kg CO₂)
            carbon_credit  = round(amount * cat["credit"], 4)    # 對應 CARBON token 消耗

            # 買方需要同時消耗對應碳排放配額
            if not is_system:
                c_bal = self.balances[sender].get(TOKEN_CARBON, 0.0)
                if c_bal < carbon_credit:
                    return {"success":False,
                            "error":f"Insufficient CARBON quota: {c_bal:.4f} (need {carbon_credit:.4f} for {energy_type} carbon offset)"}
                # 碳配額從買方扣除，進入 FEE_WALLET（模擬碳市場抵消）
                extra_carbon_tx = Transaction(
                    sender, FEE_WALLET, carbon_credit, TOKEN_CARBON,
                    f"Carbon offset for {energy_type} {amount} kWh", fee=0.0
                )

        tx = Transaction(sender, receiver, amount, token_type, memo, fee,
                         energy_type, carbon_offset)
        with self._lock:
            self.pending.append(tx)
            if extra_carbon_tx:
                self.pending.append(extra_carbon_tx)

        return {"success":True,"tx_id":tx.tx_id,"fee":fee,
                "carbon_offset":carbon_offset,
                "message":"Added to pending pool"}

    def mine(self, miner, reward_token=TOKEN_CARBON) -> Optional[Block]:
        if not self.consensus.valid(miner): return None
        if reward_token not in (TOKEN_CARBON, TOKEN_ENERGY):
            reward_token = TOKEN_CARBON
        self.consensus.next()

        with self._lock:
            batch = self.pending[:self.MAX_TX]
            self.pending = self.pending[self.MAX_TX:]

        fees_c = fees_e = 0.0
        valid = []
        for tx in batch:
            is_sys = tx.sender in (GENESIS_AUTHORITY,"TREASURY")
            need   = tx.amount + tx.fee
            if not is_sys:
                if self.balances.get(tx.sender,{}).get(tx.token_type,0) < need:
                    continue
            self._wallet(tx.sender); self._wallet(tx.receiver); self._wallet(FEE_WALLET)
            if not is_sys:
                self.balances[tx.sender][tx.token_type] -= need
                if tx.token_type == TOKEN_CARBON: fees_c += tx.fee
                else:                             fees_e += tx.fee
            self.balances[tx.receiver][tx.token_type] += tx.amount
            valid.append(tx)

        # 礦工收手續費
        self._wallet(miner)
        self.balances[miner][TOKEN_CARBON] += fees_c
        self.balances[miner][TOKEN_ENERGY] += fees_e
        # 礦工基礎獎勵
        self.balances[miner][reward_token] += self.BASE_REWARD

        block = Block(len(self.chain), valid, self.last.hash, miner,
                      reward_token, self.BASE_REWARD)
        self.chain.append(block)
        return block

    def is_valid(self):
        for i in range(1, len(self.chain)):
            c,p = self.chain[i], self.chain[i-1]
            if c.hash != c._compute_hash(): return False
            if c.previous_hash != p.hash:   return False
        return True

    def stats(self):
        tc = sum(v.get(TOKEN_CARBON,0) for v in self.balances.values())
        te = sum(v.get(TOKEN_ENERGY,0) for v in self.balances.values())
        return {
            "node_id":self.node_id, "block_count":len(self.chain),
            "pending_tx":len(self.pending), "total_wallets":len(self.balances),
            "total_carbon":round(tc,2), "total_energy":round(te,2),
            "authorities":self.consensus.authorities, "chain_valid":self.is_valid(),
            "fee_rate":FEE_RATE, "consensus":"PoA Round-Robin",
        }
