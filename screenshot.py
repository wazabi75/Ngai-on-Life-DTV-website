#!/usr/bin/env python3
"""Screenshot tool using Chrome CDP via a simple approach."""
import subprocess, sys, time, os, json, urllib.request

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000/"
label = sys.argv[2] if len(sys.argv) > 2 else ""

# Find next screenshot number
out_dir = os.path.join(os.path.dirname(__file__), "temporary screenshots")
os.makedirs(out_dir, exist_ok=True)
n = 1
while os.path.exists(os.path.join(out_dir, f"screenshot-{n}{'-'+label if label else ''}.png")):
    n += 1
out = os.path.join(out_dir, f"screenshot-{n}{'-'+label if label else ''}.png")

subprocess.run([
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "--headless=new",
    f"--screenshot={out}",
    "--window-size=1440,900",
    "--hide-scrollbars",
    "--disable-gpu",
    "--run-all-compositor-stages-before-draw",
    "--disable-web-security",
    url
], capture_output=True)
print(f"Saved: {out}")
