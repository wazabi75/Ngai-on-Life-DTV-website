#!/usr/bin/env python3
"""Full-page screenshot using Chrome CDP."""
import subprocess, sys, time, os, json, urllib.request, base64, socket
import websocket

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000/"
label = sys.argv[2] if len(sys.argv) > 2 else "full"

out_dir = os.path.join(os.path.dirname(__file__), "temporary screenshots")
os.makedirs(out_dir, exist_ok=True)
n = 1
while os.path.exists(os.path.join(out_dir, f"screenshot-{n}-{label}.png")):
    n += 1
out = os.path.join(out_dir, f"screenshot-{n}-{label}.png")

def free_port():
    with socket.socket() as s:
        s.bind(('', 0))
        return s.getsockname()[1]

port = free_port()

proc = subprocess.Popen([
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    f"--remote-debugging-port={port}",
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--disable-web-security",
    "--remote-allow-origins=*",
    "about:blank"
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

tabs = None
for _ in range(40):
    try:
        resp = urllib.request.urlopen(f"http://localhost:{port}/json/list", timeout=1)
        tabs = json.loads(resp.read())
        if tabs:
            break
    except:
        pass
    time.sleep(0.3)

if not tabs:
    print("Chrome didn't start")
    proc.terminate()
    sys.exit(1)

try:
    ws_url = tabs[0]["webSocketDebuggerUrl"]
    # Use long timeout for screenshot which can be slow
    ws = websocket.create_connection(ws_url, timeout=60)

    msg_id = [0]
    def send(method, params=None):
        msg_id[0] += 1
        _id = msg_id[0]
        ws.send(json.dumps({"id": _id, "method": method, "params": params or {}}))
        while True:
            raw = json.loads(ws.recv())
            if raw.get("id") == _id:
                return raw

    # Set 1440px wide viewport
    send("Emulation.setDeviceMetricsOverride", {
        "width": 1440, "height": 900,
        "deviceScaleFactor": 1, "mobile": False
    })

    # Navigate
    send("Page.navigate", {"url": url})
    time.sleep(5)  # wait for fonts, images, etc.

    # Force all fade-up elements visible
    send("Runtime.evaluate", {"expression":
        "document.querySelectorAll('.fade-up').forEach(el => el.classList.add('visible'));"
    })
    time.sleep(0.5)

    # Scroll to bottom to ensure all lazy content loads, then back
    send("Runtime.evaluate", {"expression": "window.scrollTo(0, document.body.scrollHeight);"})
    time.sleep(0.5)
    send("Runtime.evaluate", {"expression": "window.scrollTo(0, 0);"})
    time.sleep(0.3)

    # Get true page dimensions
    r = send("Runtime.evaluate", {
        "expression": "({w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight})",
        "returnByValue": True
    })
    dims = r["result"]["result"]["value"]
    w = min(int(dims["w"]), 1440)
    h = int(dims["h"])
    print(f"Page size: {w}x{h}")

    # Expand viewport to full page height
    send("Emulation.setDeviceMetricsOverride", {
        "width": w, "height": h,
        "deviceScaleFactor": 1, "mobile": False
    })
    time.sleep(0.2)

    # Take screenshot
    r = send("Page.captureScreenshot", {
        "format": "png",
        "captureBeyondViewport": True,
        "clip": {"x": 0, "y": 0, "width": float(w), "height": float(h), "scale": 1.0}
    })

    if "result" not in r:
        print(f"Error: {r}")
        sys.exit(1)

    img_data = base64.b64decode(r["result"]["data"])
    with open(out, "wb") as f:
        f.write(img_data)

    print(f"Saved: {out}")
    ws.close()

finally:
    proc.terminate()
