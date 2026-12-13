"""Turn a Vizio SmartCast TV on or off over your home network.

usage: vizio.py [--host HOST] [--token-file FILE] {pair,on,off,status}

HOST defaults to $VIZIO_HOST. The auth token is kept in
~/.config/vizio/token (created by `pair`, readable only by you).
Standard library only.
"""
import argparse
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request

PORT = 7345
DEVICE_ID = "home-control"
POWER_CODES = {"off": 0, "on": 1}
CTX = ssl._create_unverified_context()  # the TV uses a self-signed certificate


def request(host, method, path, body=None, token=None, timeout=5):
    req = urllib.request.Request(
        f"https://{host}:{PORT}{path}",
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **({"AUTH": token} if token else {})},
    )
    with urllib.request.urlopen(req, context=CTX, timeout=timeout) as resp:
        return json.load(resp)


def power_state(host, token):
    data = request(host, "GET", "/state/device/power_mode", token=token)
    return data["ITEMS"][0]["VALUE"]  # 1 = on, 0 = off


def wait_until_reachable(host, token, seconds=30):
    """A TV that is off puts its network to sleep; keep asking until it answers."""
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            return power_state(host, token)
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(2)
    sys.exit(f"TV at {host} did not respond within {seconds}s")


def pair(host, token_file):
    start = request(host, "PUT", "/pairing/start",
                    {"DEVICE_ID": DEVICE_ID, "DEVICE_NAME": "home-control"})
    pin = input("Enter the PIN shown on the TV: ").strip()
    done = request(host, "PUT", "/pairing/pair", {
        "DEVICE_ID": DEVICE_ID,
        "CHALLENGE_TYPE": start["ITEM"]["CHALLENGE_TYPE"],
        "RESPONSE_VALUE": pin,
        "PAIRING_REQ_TOKEN": start["ITEM"]["PAIRING_REQ_TOKEN"],
    })
    os.makedirs(os.path.dirname(token_file), exist_ok=True)
    fd = os.open(token_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(done["ITEM"]["AUTH_TOKEN"])
    print(f"Paired. Token saved to {token_file}")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--host", default=os.environ.get("VIZIO_HOST"))
    p.add_argument("--token-file", default=os.path.expanduser("~/.config/vizio/token"))
    p.add_argument("command", choices=["pair", "on", "off", "status"])
    a = p.parse_args()
    if not a.host:
        p.error("set --host or VIZIO_HOST to the TV's IP address")

    if a.command == "pair":
        return pair(a.host, a.token_file)

    token = open(a.token_file).read().strip()
    state = wait_until_reachable(a.host, token)
    if a.command == "status":
        print("on" if state == 1 else "off")
        return
    request(a.host, "PUT", "/key_command/", {"KEYLIST": [
        {"CODESET": 11, "CODE": POWER_CODES[a.command], "ACTION": "KEYPRESS"}]}, token=token)
    time.sleep(3)
    print("on" if power_state(a.host, token) == 1 else "off")


if __name__ == "__main__":
    main()
