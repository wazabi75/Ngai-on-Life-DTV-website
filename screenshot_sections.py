#!/usr/bin/env python3
"""Multi-section screenshot using Chrome CDP."""
import subprocess, json, time, os, sys, socket, urllib.request, urllib.error

W, H = 1440, 900
BASE = "http://localhost:3000/?snap=1"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temporary screenshots")
os.makedirs(OUT_DIR, exist_ok=True)

def find_free_port():
    s = socket.socket(); s.bind(('', 0)); p = s.getsockname()[1]; s.close(); return p

def cdp(ws_url, method, params=None):
    """Send a CDP command via WebSocket."""
    import struct, hashlib, base64, random, threading
    # Parse ws URL
    host_port = ws_url.replace("ws://", "").split("/")[0]
    path = "/" + "/".join(ws_url.replace("ws://", "").split("/")[1:])
    host, port = host_port.split(":")

    import http.client
    key = base64.b64encode(bytes(random.getrandbits(8) for _ in range(16))).decode()
    conn = http.client.HTTPConnection(host, int(port))
    conn.request("GET", path, headers={
        "Host": f"{host}:{port}",
        "Upgrade": "websocket",
        "Connection": "Upgrade",
        "Sec-WebSocket-Key": key,
        "Sec-WebSocket-Version": "13"
    })
    resp = conn.getresponse()
    sock = conn.sock

    # Send frame
    msg = json.dumps({"id": 1, "method": method, "params": params or {}}).encode()
    frame = b'\x81'
    l = len(msg)
    if l < 126: frame += bytes([l | 0x80])
    else: frame += bytes([126 | 0x80, (l >> 8) & 0xff, l & 0xff])
    mask = bytes([random.randint(0,255) for _ in range(4)])
    frame += mask + bytes(b ^ mask[i % 4] for i, b in enumerate(msg))
    sock.send(frame)

    # Read response
    data = b""
    while True:
        chunk = sock.recv(4096)
        if not chunk: break
        data += chunk
        if len(data) > 2:
            # Try to parse WebSocket frame
            idx = 0
            b0, b1 = data[0], data[1]
            masked = b1 & 0x80
            plen = b1 & 0x7f
            idx = 2
            if plen == 126: plen = (data[2] << 8) | data[3]; idx = 4
            if len(data) >= idx + plen:
                payload = data[idx:idx+plen]
                return json.loads(payload.decode())
    return {}

# Use simpler approach: inject scroll position via query param handled by JS
def screenshot_at_scroll(scroll_y, label):
    url = f"http://localhost:3000/?snap=1&scrollto={scroll_y}"
    out = os.path.join(OUT_DIR, f"screenshot-{label}.png")
    subprocess.run([
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "--headless=new", f"--screenshot={out}",
        f"--window-size={W},{H}", "--hide-scrollbars", "--disable-gpu",
        "--virtual-time-budget=3000", url
    ], capture_output=True)
    print(f"  → {label}: {out}")
    return out

print("Taking section screenshots...")
screenshot_at_scroll(0, "s1-hero")
screenshot_at_scroll(900, "s2-about-top")
screenshot_at_scroll(1700, "s3-about-bottom")
screenshot_at_scroll(2600, "s4-pillars")
screenshot_at_scroll(3500, "s5-experience")
screenshot_at_scroll(4500, "s6-testimonials")
screenshot_at_scroll(5400, "s7-cta")
screenshot_at_scroll(6200, "s8-footer")
print("Done.")
