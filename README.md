# 🌿 GreenChain — 碳權 + 電能交易鏈

> 基於 **PoA (Proof of Authority)** 的零耗電多人區塊鏈示範系統  
> Side Project · Flask · WebSocket · 多節點內網部署

---

## ⚡ 共識機制設計

### 為什麼用 PoA？

| 共識機制 | 耗電量 | 適合場景 | 缺點 |
|---------|--------|---------|------|
| **PoW** (Bitcoin) | 🔴 極高 | 公鏈 | 耗電、慢 |
| **PoS** (Ethereum) | 🟡 低 | 公鏈 | 質押機制複雜 |
| **PoA** ← 本系統 | 🟢 零 | 聯盟鏈/Demo | 需要信任授權節點 |
| DPoS | 🟢 極低 | 公鏈變體 | 投票治理複雜 |

**PoA Round-Robin 運作流程：**
```
授權節點: [Node-Alpha, Node-Beta, Node-Gamma]

第 1 塊 → Node-Alpha 出塊
第 2 塊 → Node-Beta  出塊
第 3 塊 → Node-Gamma 出塊
第 4 塊 → Node-Alpha 出塊（循環）
...
```
- 不需算力競賽，完全無 CPU 浪費
- 出塊時間固定（預設 15 秒）
- 適合碳權/能源這類需要「環保」的主題

---

## 🪙 雙幣種設計

### CARBON — 碳權代幣
- 代表 1 單位碳排放權（如 1 噸 CO₂）
- 初始發行：10,000 CARBON（存於 TREASURY）
- 每塊獎勵：+10 CARBON 給出塊節點

### ENERGY — 電能代幣
- 代表 1 kWh 電能
- 初始發行：5,000 ENERGY（存於 TREASURY）
- 每塊獎勵：+5 ENERGY 給出塊節點

---

## 🏗 系統架構

```
┌─────────────────────────────────────────────┐
│              GreenChain Network              │
│                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │Node-Alpha│  │Node-Beta │  │Node-Gamma│  │
│  │ :5001    │  │ :5002    │  │ :5003    │  │
│  │          │  │          │  │          │  │
│  │ Flask    │  │ Flask    │  │ Flask    │  │
│  │ SocketIO │◄►│ SocketIO │◄►│ SocketIO │  │
│  │ PoA Auto │  │ PoA Auto │  │ PoA Auto │  │
│  └──────────┘  └──────────┘  └──────────┘  │
│       │              │              │        │
│  ┌────▼──────────────▼──────────────▼────┐  │
│  │        GreenChain Core (blockchain.py) │  │
│  │  - PoA Round-Robin Consensus           │  │
│  │  - CARBON + ENERGY Token Ledger        │  │
│  │  - Block / Transaction / Wallet        │  │
│  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────┘

Browser ──WebSocket──► 任意節點 Dashboard
```

---

## 🚀 部署方式

### 前置需求
- **Python 3.9+** — [python.org](https://python.org)（Windows 安裝時勾選 "Add to PATH"）
- **pip**（Python 自帶）

---

### 方法一：Python 跨平台啟動器（推薦，Windows/Linux/macOS 通用）

```bash
# 啟動全部 3 個節點
python launch.py

# 只啟動單一節點（測試用）
python launch.py --single

# 指定節點
python launch.py --node 1   # Node-Alpha :5001
python launch.py --node 2   # Node-Beta  :5002
python launch.py --node 3   # Node-Gamma :5003
```

- **Windows**：每個節點開在獨立 CMD 視窗
- **Linux/macOS**：背景執行，log 寫入 `./logs/`

---

### 方法二：Windows 專用腳本

**CMD（雙擊執行）：**
```
start_nodes.bat
```

**PowerShell（有彩色輸出 + 健康檢查）：**
```powershell
# 若提示執行原則被封鎖，先執行：
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

# 啟動
.\start_nodes.ps1

# 停止
.\stop_nodes.ps1
```

---

### 方法三：Linux / macOS Shell

```bash
pip install -r requirements.txt
chmod +x start_nodes.sh
./start_nodes.sh
```

---

### 方法四：Docker Compose（三節點一鍵部署）

```bash
docker-compose up --build
```

---

### 方法五：真實內網多台機器

| 機器 | IP | NODE_ID |
|------|-----|---------|
| 機器 A | 192.168.1.10 | Node-Alpha |
| 機器 B | 192.168.1.11 | Node-Beta  |
| 機器 C | 192.168.1.12 | Node-Gamma |

**Windows 機器 A：**
```cmd
set NODE_ID=Node-Alpha
set NODE_PORT=5001
set AUTHORITIES=Node-Alpha,Node-Beta,Node-Gamma
set PEER_NODES=http://192.168.1.11:5001,http://192.168.1.12:5001
set AUTO_MINE=true
python app.py
```

**Linux 機器 B：**
```bash
NODE_ID=Node-Beta \
NODE_PORT=5001 \
AUTHORITIES=Node-Alpha,Node-Beta,Node-Gamma \
PEER_NODES=http://192.168.1.10:5001,http://192.168.1.12:5001 \
AUTO_MINE=true \
python app.py
```

> Windows 和 Linux 節點可以混搭在同一個內網中互相通信。

---

## 📡 REST API

| Method | Endpoint | 說明 |
|--------|----------|------|
| GET | `/api/stats` | 節點統計資訊 |
| GET | `/api/chain?limit=20` | 最近 N 個區塊 |
| GET | `/api/pending` | 待確認交易池 |
| GET | `/api/balance/<address>` | 錢包餘額 |
| GET | `/api/wallets` | 所有錢包排行 |
| POST | `/api/transaction` | 發送交易 |
| POST | `/api/mine` | 手動出塊（PoA） |
| POST | `/api/mint` | 從 Treasury 發放代幣 |
| GET | `/api/validate` | 驗證鏈完整性 |
| GET | `/api/peers` | 查看對等節點 |

### 發送交易範例
```bash
curl -X POST http://localhost:5001/api/transaction \
  -H "Content-Type: application/json" \
  -d '{
    "sender": "Company-A",
    "receiver": "Company-B",
    "amount": 50.5,
    "token_type": "CARBON",
    "memo": "碳排放權交易"
  }'
```

### 發放初始代幣
```bash
curl -X POST http://localhost:5001/api/mint \
  -H "Content-Type: application/json" \
  -d '{"address": "Company-A", "carbon": 500, "energy": 200}'
```

---

## ⚙️ 環境變數

| 變數 | 預設值 | 說明 |
|------|--------|------|
| `NODE_ID` | `Node-Alpha` | 節點識別名稱 |
| `NODE_PORT` | `5000` | 監聽 Port |
| `AUTHORITIES` | `Node-Alpha,Node-Beta,Node-Gamma` | 授權節點 ID（逗號分隔） |
| `PEER_NODES` | `""` | 對等節點 URL（逗號分隔） |
| `AUTO_MINE` | `true` | 自動出塊開關 |
| `MINE_INTERVAL` | `15` | 出塊間隔（秒） |

---

## 🗂 專案結構

```
greenchain/
├── app.py              # Flask 節點伺服器（跨平台）
├── blockchain.py       # 區塊鏈核心 + PoA 共識引擎
├── launch.py           # 跨平台啟動器 (Windows/Linux/macOS 通用)
├── templates/
│   └── index.html      # 即時 Dashboard
├── requirements.txt    # 無平台限制的依賴
│
├── [Windows 專用]
│   ├── start_nodes.bat    # CMD 雙擊啟動
│   ├── start_nodes.ps1    # PowerShell 啟動（彩色+健康檢查）
│   └── stop_nodes.ps1     # PowerShell 停止節點
│
├── [Linux/macOS 專用]
│   └── start_nodes.sh     # Shell 啟動腳本
│
├── docker-compose.yml  # 三節點 Docker 部署
├── Dockerfile
└── README.md
```

---

## 🎯 Demo 情境

1. **開啟三個 Dashboard** — 分別對應三個節點
2. **從 Treasury 發放代幣** — 給幾個虛擬公司地址（Company-A, Company-B...）
3. **手動或等待自動出塊** — 看見代幣入帳
4. **在不同節點發送交易** — 碳權轉讓、電能買賣
5. **觀察即時廣播** — 三個瀏覽器視窗同步更新

---

*GreenChain — 零耗電區塊鏈示範系統 · PoA Round-Robin Consensus*
