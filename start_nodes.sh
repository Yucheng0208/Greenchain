#!/bin/bash
# ╔══════════════════════════════════════════════════╗
# ║  GreenChain 本地多節點啟動腳本（無 Docker）       ║
# ║  啟動 3 個 PoA 節點在本機不同 port               ║
# ╚══════════════════════════════════════════════════╝

echo ""
echo "🌿 GreenChain — 碳權電能交易鏈"
echo "────────────────────────────────"
echo "啟動 3 個 PoA 節點（本機模式）..."
echo ""

# 安裝依賴
pip install -q -r requirements.txt

# 授權節點列表（所有節點共用）
AUTHORITIES="Node-Alpha,Node-Beta,Node-Gamma"

# 建立 log 目錄
mkdir -p logs

# 啟動 Node-Alpha (port 5001)
NODE_ID="Node-Alpha" \
NODE_PORT="5001" \
AUTHORITIES="$AUTHORITIES" \
PEER_NODES="http://127.0.0.1:5002,http://127.0.0.1:5003" \
AUTO_MINE="true" \
MINE_INTERVAL="15" \
python app.py > logs/node-alpha.log 2>&1 &
PID_ALPHA=$!
echo "✅ Node-Alpha  → http://127.0.0.1:5001  (PID: $PID_ALPHA)"

sleep 1

# 啟動 Node-Beta (port 5002)
NODE_ID="Node-Beta" \
NODE_PORT="5002" \
AUTHORITIES="$AUTHORITIES" \
PEER_NODES="http://127.0.0.1:5001,http://127.0.0.1:5003" \
AUTO_MINE="true" \
MINE_INTERVAL="20" \
python app.py > logs/node-beta.log 2>&1 &
PID_BETA=$!
echo "✅ Node-Beta   → http://127.0.0.1:5002  (PID: $PID_BETA)"

sleep 1

# 啟動 Node-Gamma (port 5003)
NODE_ID="Node-Gamma" \
NODE_PORT="5003" \
AUTHORITIES="$AUTHORITIES" \
PEER_NODES="http://127.0.0.1:5001,http://127.0.0.1:5002" \
AUTO_MINE="true" \
MINE_INTERVAL="25" \
python app.py > logs/node-gamma.log 2>&1 &
PID_GAMMA=$!
echo "✅ Node-Gamma  → http://127.0.0.1:5003  (PID: $PID_GAMMA)"

echo ""
echo "────────────────────────────────"
echo "📊 Dashboard URLs:"
echo "   Alpha  → http://127.0.0.1:5001"
echo "   Beta   → http://127.0.0.1:5002"
echo "   Gamma  → http://127.0.0.1:5003"
echo ""
echo "按 Ctrl+C 停止所有節點"
echo "Log 檔案: ./logs/"
echo ""

# 等待並清理
trap "echo ''; echo '停止所有節點...'; kill $PID_ALPHA $PID_BETA $PID_GAMMA 2>/dev/null; exit 0" INT
wait
