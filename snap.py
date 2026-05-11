#!/usr/bin/env python3
"""Take screenshots at specific scroll positions using an iframe wrapper."""
import subprocess, sys, os, time, json, urllib.request, base64, socket
import websocket

sections = [
    ("hero",       0),
    ("about",      900),
    ("pillars",    1850),
    ("quote",      3000),
    ("newsletter", 3600),
    ("footer",     4300),
]

out_dir = os.path.join(os.path.dirname(__file__), "temporary screenshots")
os.makedirs(out_dir, exist_ok=True)

def free_port():
    with socket.socket() as s:
        s.bind(('', 0))
        return s.getsockname()[1]

def take_snap(port, ws_url, y, label):
    ws = websocket.create_connection(ws_url, timeout=120)
    mid = [0]
    def send(method, params=None):
        mid[0] += 1
        _id = mid[0]
        ws.send(json.dumps({"id": _id, "method": method, "params": params or {}}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") == _id:
                return r

    send("Emulation.setDeviceMetricsOverride", {
        "width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False
    })
    send("Page.navigate", {"url": "http://localhost:3000/"})
    time.sleep(4)
    # Force animations visible and scroll
    send("Runtime.evaluate", {"expression": f"""
        document.querySelectorAll('.fade-up').forEach(el => el.classList.add('visible'));
        window.scrollTo(0, {y});
    """})
    time.sleep(0.5)
    r = send("Page.captureScreenshot", {"format": "png"})
    ws.close()

    if "result" not in r:
        print(f"  Error: {r}")
        return

    n = 1
    while os.path.exists(os.path.join(out_dir, f"snap-{label}-{n}.png")):
        n += 1
    out = os.path.join(out_dir, f"snap-{label}-{n}.png")
    with open(out, "wb") as f:
        f.write(base64.b64decode(r["result"]["data"]))
    print(f"  → {out}")
    return out

port = free_port()
proc = subprocess.Popen([
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    f"--remote-debugging-port={port}",
    "--headless=new", "--disable-gpu", "--no-sandbox",
    "--disable-web-security", "--remote-allow-origins=*",
    "about:blank"
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

tabs = None
for _ in range(40):
    try:
        resp = urllib.request.urlopen(f"http://localhost:{port}/json/list", timeout=1)
        tabs = json.loads(resp.read())
        if tabs: break
    except: pass
    time.sleep(0.3)

if not tabs:
    print("Chrome didn't start"); proc.terminate(); sys.exit(1)

ws_url = tabs[0]["webSocketDebuggerUrl"]

try:
    for label, y in sections:
        print(f"Snapping {label} (y={y})...")
        take_snap(port, ws_url, y, label)
finally:
    proc.terminate()
