@echo off
chcp 65001 >nul
:: ================================================
:: GreenChain - Windows 多節點啟動腳本 (CMD)
:: 啟動 3 個 PoA 節點在本機不同 port
:: 使用方式: 雙擊執行 或 在 CMD 中執行
:: ================================================

title GreenChain Launcher

echo.
echo  GreenChain - Carbon and Energy Exchange
echo  =========================================
echo  Starting 3 PoA nodes (local mode)...
echo.

:: 檢查 Python 是否安裝
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.9+ from https://python.org
    echo         Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

:: 安裝依賴
echo [*] Installing dependencies...
python -m pip install -q -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)
echo [OK] Dependencies ready.
echo.

:: 建立 log 目錄
if not exist logs mkdir logs

:: 授權節點
set AUTHORITIES=Node-Alpha,Node-Beta,Node-Gamma

:: 啟動 Node-Alpha (port 5001) - 新視窗
echo [*] Starting Node-Alpha on port 5001...
start "GreenChain - Node-Alpha (5001)" cmd /k ^
    "set NODE_ID=Node-Alpha& ^
     set NODE_PORT=5001& ^
     set AUTHORITIES=Node-Alpha,Node-Beta,Node-Gamma& ^
     set PEER_NODES=http://127.0.0.1:5002,http://127.0.0.1:5003& ^
     set AUTO_MINE=true& ^
     set MINE_INTERVAL=15& ^
     python app.py"

timeout /t 2 /nobreak >nul

:: 啟動 Node-Beta (port 5002) - 新視窗
echo [*] Starting Node-Beta on port 5002...
start "GreenChain - Node-Beta (5002)" cmd /k ^
    "set NODE_ID=Node-Beta& ^
     set NODE_PORT=5002& ^
     set AUTHORITIES=Node-Alpha,Node-Beta,Node-Gamma& ^
     set PEER_NODES=http://127.0.0.1:5001,http://127.0.0.1:5003& ^
     set AUTO_MINE=true& ^
     set MINE_INTERVAL=15& ^
     python app.py"

timeout /t 2 /nobreak >nul

:: 啟動 Node-Gamma (port 5003) - 新視窗
echo [*] Starting Node-Gamma on port 5003...
start "GreenChain - Node-Gamma (5003)" cmd /k ^
    "set NODE_ID=Node-Gamma& ^
     set NODE_PORT=5003& ^
     set AUTHORITIES=Node-Alpha,Node-Beta,Node-Gamma& ^
     set PEER_NODES=http://127.0.0.1:5001,http://127.0.0.1:5002& ^
     set AUTO_MINE=true& ^
     set MINE_INTERVAL=15& ^
     python app.py"

timeout /t 3 /nobreak >nul

echo.
echo  =========================================
echo   All nodes started in separate windows!
echo  =========================================
echo.
echo   Node-Alpha  -^>  http://127.0.0.1:5001
echo   Node-Beta   -^>  http://127.0.0.1:5002
echo   Node-Gamma  -^>  http://127.0.0.1:5003
echo.
echo   [TIP] Open all 3 URLs in your browser to see
echo         live multi-node synchronization!
echo.
echo   To stop: Close the 3 node windows
echo.

:: 嘗試自動開啟瀏覽器
set /p OPEN_BROWSER=Open browser now? [Y/n]: 
if /i not "%OPEN_BROWSER%"=="n" (
    timeout /t 2 /nobreak >nul
    start http://127.0.0.1:5001
    timeout /t 1 /nobreak >nul
    start http://127.0.0.1:5002
    timeout /t 1 /nobreak >nul
    start http://127.0.0.1:5003
)

echo.
echo  Done. You can close this launcher window.
pause
