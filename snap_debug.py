#!/usr/bin/env python3
"""Debug CDP - check page load and capture."""
import subprocess, time, os, json, urllib.request, base64, socket
import websocket

def free_port():
    with socket.socket() as s:
        s.bind(('', 0))
        return s.getsockname()[1]

port = free_port()
proc = subprocess.Popen([
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    f"--remote-debugging-port={port}",
    "--headless=new", "--disable-gpu", "--no-sandbox",
    "--disable-web-security", "--remote-allow-origins=*",
    "about:blank"
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

for _ in range(40):
    try:
        tabs = json.loads(urllib.request.urlopen(f"http://localhost:{port}/json/list", timeout=1).read())
        if tabs: break
    except: pass
    time.sleep(0.3)

ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=30)
mid = [0]
def send(method, params=None):
    mid[0] += 1
    _id = mid[0]
    ws.send(json.dumps({"id": _id, "method": method, "params": params or {}}))
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            ws.settimeout(2)
            r = json.loads(ws.recv())
            if r.get("id") == _id:
                return r
        except websocket.WebSocketTimeoutException:
            pass
    return None

# Enable events
send("Page.enable")
send("Network.enable")

# Set viewport
send("Emulation.setDeviceMetricsOverride", {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False})

# Navigate
print("Navigating...")
r = send("Page.navigate", {"url": "http://localhost:3000/"})
print(f"Navigate result: {r}")

time.sleep(3)

# Check what loaded
r = send("Runtime.evaluate", {"expression": "document.title + ' | sections: ' + document.querySelectorAll('section').length", "returnByValue": True})
print(f"Page check: {r}")

# Try screenshot with JPEG (faster)
print("Trying screenshot...")
mid[0] += 1
_id = mid[0]
ws.send(json.dumps({"id": _id, "method": "Page.captureScreenshot", "params": {"format": "jpeg", "quality": 70}}))

deadline = time.time() + 20
while time.time() < deadline:
    try:
        ws.settimeout(2)
        r = json.loads(ws.recv())
        print(f"  recv id={r.get('id')} method={r.get('method','')}")
        if r.get("id") == _id:
            if "result" in r:
                data = r["result"].get("data","")
                print(f"Got screenshot! size={len(data)}")
                img = base64.b64decode(data)
                with open("/Users/henry/Ngai on Life Website/temporary screenshots/debug-snap.jpg", "wb") as f:
                    f.write(img)
                print("Saved debug-snap.jpg")
            else:
                print(f"Error: {r}")
            break
    except websocket.WebSocketTimeoutException:
        print(".", end="", flush=True)

ws.close()
proc.terminate()
