# ================================================
# GreenChain - Windows PowerShell 多節點啟動腳本
# 比 CMD 版更完整：有顏色輸出、錯誤處理、健康檢查
# 使用方式:
#   右鍵 -> Run with PowerShell
#   或在 PowerShell 中: .\start_nodes.ps1
# 若執行原則被阻擋:
#   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
# ================================================

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Host.UI.RawUI.WindowTitle = "GreenChain Launcher"

function Write-Color {
    param([string]$Text, [string]$Color = "White")
    Write-Host $Text -ForegroundColor $Color
}

function Write-Section {
    param([string]$Text)
    Write-Host ""
    Write-Color "  $Text" "Cyan"
    Write-Color ("  " + "=" * ($Text.Length)) "DarkCyan"
}

# ── Banner ──
Clear-Host
Write-Host ""
Write-Color "  ██████╗ ██████╗ ███████╗███████╗███╗   ██╗" "Green"
Write-Color "  ██╔════╝ ██╔══██╗██╔════╝██╔════╝████╗  ██║" "Green"
Write-Color "  ██║  ███╗██████╔╝█████╗  █████╗  ██╔██╗ ██║" "Green"
Write-Color "  ██║   ██║██╔══██╗██╔══╝  ██╔══╝  ██║╚██╗██║" "Green"
Write-Color "  ╚██████╔╝██║  ██║███████╗███████╗██║ ╚████║" "Green"
Write-Color "   ╚═════╝ ╚═╝  ╚═╝╚══════╝╚══════╝╚═╝  ╚═══╝" "Green"
Write-Host ""
Write-Color "  Carbon + Energy Exchange Chain  |  PoA Consensus" "DarkGray"
Write-Host ""

# ── 環境檢查 ──
Write-Section "Environment Check"

# Python
try {
    $pyVersion = python --version 2>&1
    Write-Color "  [OK] $pyVersion" "Green"
} catch {
    Write-Color "  [ERROR] Python not found!" "Red"
    Write-Color "          Install from: https://python.org" "Yellow"
    Write-Color "          Check 'Add Python to PATH' during setup." "Yellow"
    Read-Host "Press Enter to exit"
    exit 1
}

# pip
try {
    $pipVersion = python -m pip --version 2>&1
    Write-Color "  [OK] pip available" "Green"
} catch {
    Write-Color "  [ERROR] pip not found!" "Red"
    Read-Host "Press Enter to exit"
    exit 1
}

# ── 安裝依賴 ──
Write-Section "Installing Dependencies"
Write-Color "  Running: pip install -r requirements.txt" "Gray"
$pipResult = python -m pip install -q -r requirements.txt 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Color "  [ERROR] Failed to install dependencies:" "Red"
    Write-Color $pipResult "Red"
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Color "  [OK] All dependencies installed" "Green"

# ── 準備目錄 ──
if (-not (Test-Path "logs")) { New-Item -ItemType Directory -Path "logs" | Out-Null }

# ── 節點設定 ──
$authorities = "Node-Alpha,Node-Beta,Node-Gamma"

$nodes = @(
    @{
        Id        = "Node-Alpha"
        Port      = 5001
        Peers     = "http://127.0.0.1:5002,http://127.0.0.1:5003"
        Interval  = 15
        Color     = "Green"
    },
    @{
        Id        = "Node-Beta"
        Port      = 5002
        Peers     = "http://127.0.0.1:5001,http://127.0.0.1:5003"
        Interval  = 15
        Color     = "Cyan"
    },
    @{
        Id        = "Node-Gamma"
        Port      = 5003
        Peers     = "http://127.0.0.1:5001,http://127.0.0.1:5002"
        Interval  = 15
        Color     = "Yellow"
    }
)

# ── 啟動節點 ──
Write-Section "Starting Nodes"

$processes = @()

foreach ($node in $nodes) {
    $env_block = @"
`$env:NODE_ID='$($node.Id)';
`$env:NODE_PORT='$($node.Port)';
`$env:AUTHORITIES='$authorities';
`$env:PEER_NODES='$($node.Peers)';
`$env:AUTO_MINE='true';
`$env:MINE_INTERVAL='$($node.Interval)';
python app.py
"@
    $logFile = "logs\$($node.Id.ToLower().Replace(' ', '-')).log"

    $proc = Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-Command",
        $env_block
    ) -WindowStyle Normal -PassThru

    $processes += $proc
    Write-Color "  [OK] $($node.Id)  ->  http://127.0.0.1:$($node.Port)  (PID: $($proc.Id))" $node.Color
    Start-Sleep -Seconds 2
}

# ── 健康檢查 ──
Write-Section "Health Check"
Write-Color "  Waiting for nodes to start..." "Gray"
Start-Sleep -Seconds 4

foreach ($node in $nodes) {
    try {
        $response = Invoke-RestMethod -Uri "http://127.0.0.1:$($node.Port)/api/stats" `
                                      -Method GET -TimeoutSec 3
        Write-Color "  [LIVE] $($node.Id) - Blocks: $($response.block_count)  Chain: $($response.chain_valid)" "Green"
    } catch {
        Write-Color "  [WAIT] $($node.Id) - Still starting up..." "Yellow"
    }
}

# ── 完成提示 ──
Write-Host ""
Write-Color "  =========================================" "DarkCyan"
Write-Color "   All nodes running!" "Green"
Write-Color "  =========================================" "DarkCyan"
Write-Host ""
Write-Color "   Node-Alpha  ->  http://127.0.0.1:5001" "Green"
Write-Color "   Node-Beta   ->  http://127.0.0.1:5002" "Cyan"
Write-Color "   Node-Gamma  ->  http://127.0.0.1:5003" "Yellow"
Write-Host ""
Write-Color "  [TIP] Open all 3 URLs side-by-side to see live sync!" "DarkGray"
Write-Host ""

# 詢問是否開啟瀏覽器
$openBrowser = Read-Host "  Open browser tabs now? [Y/n]"
if ($openBrowser -ne "n" -and $openBrowser -ne "N") {
    Start-Sleep -Seconds 1
    Start-Process "http://127.0.0.1:5001"
    Start-Sleep -Milliseconds 500
    Start-Process "http://127.0.0.1:5002"
    Start-Sleep -Milliseconds 500
    Start-Process "http://127.0.0.1:5003"
    Write-Color "  [OK] Browser tabs opened." "Green"
}

Write-Host ""
Write-Color "  To stop all nodes: close the 3 PowerShell windows" "DarkGray"
Write-Color "  Or run: stop_nodes.ps1" "DarkGray"
Write-Host ""
Read-Host "Press Enter to close this launcher"
