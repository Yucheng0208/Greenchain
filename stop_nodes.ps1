# GreenChain - 停止所有節點
# 使用方式: .\stop_nodes.ps1

Write-Host ""
Write-Host "  Stopping GreenChain nodes..." -ForegroundColor Yellow

$ports = @(5001, 5002, 5003)
foreach ($port in $ports) {
    $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conn) {
        $pid = $conn.OwningProcess
        try {
            Stop-Process -Id $pid -Force
            Write-Host "  [OK] Stopped port $port (PID: $pid)" -ForegroundColor Green
        } catch {
            Write-Host "  [WARN] Could not stop PID $pid on port $port" -ForegroundColor Yellow
        }
    } else {
        Write-Host "  [--] Port $port not in use" -ForegroundColor DarkGray
    }
}

Write-Host ""
Write-Host "  All GreenChain nodes stopped." -ForegroundColor Green
Write-Host ""
Read-Host "Press Enter to close"
