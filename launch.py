#!/usr/bin/env python3
"""
GreenChain Cross-Platform Launcher
Windows / Linux / macOS — python launch.py 即可啟動
"""

import sys, os, subprocess, time, threading, signal, webbrowser, argparse

# Windows UTF-8 修正
if sys.platform == "win32":
    os.system("chcp 65001 > nul 2>&1")
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ── 確認在正確目錄 ──
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)

AUTHORITIES = "Node-Alpha,Node-Beta,Node-Gamma"
NODES = [
    {"id": "Node-Alpha", "port": 5001, "peers": "http://127.0.0.1:5002,http://127.0.0.1:5003", "interval": 15},
    {"id": "Node-Beta",  "port": 5002, "peers": "http://127.0.0.1:5001,http://127.0.0.1:5003", "interval": 15},
    {"id": "Node-Gamma", "port": 5003, "peers": "http://127.0.0.1:5001,http://127.0.0.1:5002", "interval": 15},
]

# ─────────────────────────────────────────
def c(text, code): return f"\033[{code}m{text}\033[0m"
def green(t):  return c(t, "92")
def cyan(t):   return c(t, "96")
def yellow(t): return c(t, "93")
def red(t):    return c(t, "91")
def gray(t):   return c(t, "90")
def bold(t):   return c(t, "1")

def banner():
    print(green(bold("""
  ╔═══════════════════════════════════════════╗
  ║   GreenChain — Carbon & Energy Exchange   ║
  ║   PoA Round-Robin  |  Zero Energy Mining  ║
  ╚═══════════════════════════════════════════╝""")))
    print(gray(f"  Platform: {sys.platform}  |  Python {sys.version.split()[0]}"))
    print()

# ─────────────────────────────────────────
def check_deps():
    print(cyan("[1/3] Checking dependencies..."))
    packages = ["flask", "flask-socketio", "requests"]
    # 先嘗試一般安裝；若環境被管理（Debian/Ubuntu）則加 --break-system-packages
    for extra in [[], ["--break-system-packages"]]:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q"] + packages + extra,
            capture_output=True, text=True
        )
        if result.returncode == 0:
            break
    if result.returncode != 0:
        print(red("  [ERROR] pip failed:\n") + result.stderr)
        sys.exit(1)
    print(green("  [OK] flask, flask-socketio, requests ready"))

# ─────────────────────────────────────────
def make_env(node):
    env = os.environ.copy()
    env.update({
        "NODE_ID":        node["id"],
        "NODE_PORT":      str(node["port"]),
        "AUTHORITIES":    AUTHORITIES,
        "PEER_NODES":     node["peers"],
        "AUTO_MINE":      "true",
        "MINE_INTERVAL":  str(node["interval"]),
        "PYTHONIOENCODING": "utf-8",
    })
    return env

def start_node(node):
    env = make_env(node)
    os.makedirs("logs", exist_ok=True)
    log_path = os.path.join("logs", f"{node['id']}.log")

    if sys.platform == "win32":
        # Windows：新 CMD 視窗
        cmd = f'title GreenChain {node["id"]} && python app.py'
        proc = subprocess.Popen(
            ["cmd", "/k", cmd],
            env=env, cwd=SCRIPT_DIR,
            creationflags=subprocess.CREATE_NEW_CONSOLE,
        )
    else:
        # Linux/macOS：背景執行，輸出到 log
        log = open(log_path, "w", encoding="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "app.py"],
            env=env, cwd=SCRIPT_DIR,
            stdout=log, stderr=log,
        )
    return proc

def health_check(port, timeout=20):
    import urllib.request, urllib.error
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{port}/api/stats", timeout=2
            ) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(1)
    return False

# ─────────────────────────────────────────
def launch_all(nodes_to_start, open_browser_flag):
    banner()
    check_deps()

    print(cyan(f"\n[2/3] Starting {len(nodes_to_start)} node(s)..."))
    procs = []
    for node in nodes_to_start:
        proc = start_node(node)
        procs.append((node, proc))
        print(f"  {green('started')} {bold(node['id']):20} PID={proc.pid}")
        time.sleep(1.5)

    print(cyan("\n[3/3] Waiting for nodes to be ready..."))
    all_up = True
    for node, _ in procs:
        up = health_check(node["port"])
        status = green("LIVE") if up else yellow("SLOW")
        print(f"  [{status}] http://127.0.0.1:{node['port']}  ({node['id']})")
        if not up:
            all_up = False

    print()
    print(bold("=" * 47))
    print(bold("  GreenChain is running!"))
    print(bold("=" * 47))
    for node, _ in procs:
        url = f"http://127.0.0.1:{node['port']}"
        print(f"  {cyan(url)}  —  {node['id']}")
    if not sys.platform == "win32":
        print(gray(f"\n  Logs: ./logs/"))
    print()

    if open_browser_flag:
        time.sleep(1)
        for node, _ in procs:
            webbrowser.open(f"http://127.0.0.1:{node['port']}")
            time.sleep(0.4)
        print(green("  Browser tabs opened."))
        print()

    if sys.platform != "win32":
        print(gray("  Press Ctrl+C to stop all nodes."))
        def _handler(sig, frame):
            print(yellow("\n\n  Stopping all nodes..."))
            for _, p in procs:
                p.terminate()
            sys.exit(0)
        signal.signal(signal.SIGINT, _handler)
        # 監控節點存活
        while True:
            time.sleep(5)
            for node, proc in procs:
                if proc.poll() is not None:
                    print(yellow(f"  [WARN] {node['id']} exited. Check logs/{node['id']}.log"))
    else:
        print(gray("  Close the node windows to stop them."))
        input("  Press Enter to exit this launcher...\n")

# ─────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="GreenChain Launcher")
    parser.add_argument("--single",     action="store_true", help="單節點模式 (port 5001)")
    parser.add_argument("--node",       type=int, choices=[1,2,3], help="只啟動指定節點")
    parser.add_argument("--no-browser", action="store_true", help="不自動開啟瀏覽器")
    args = parser.parse_args()

    if args.single:
        n = {**NODES[0], "peers": ""}
        nodes = [n]
    elif args.node:
        nodes = [NODES[args.node - 1]]
    else:
        nodes = NODES

    launch_all(nodes, open_browser_flag=not args.no_browser)

if __name__ == "__main__":
    main()
