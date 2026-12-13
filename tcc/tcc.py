"""Control Honeywell Total Connect Comfort thermostats.

Credentials come from the macOS Keychain (service "tcc-honeywell",
accounts "email" and "password").

usage: tcc.py status
       tcc.py mode {cool,heat,off,auto} [DEVICE_ID]
       tcc.py cool TEMP [DEVICE_ID]   # sets Cool mode and the cooling setpoint
DEVICE_ID defaults to the only thermostat on the account.
"""
import asyncio
import sys
from datetime import datetime

import aiohttp
import aiosomecomfort
import keyring

RETRIES = 4
RETRY_WAIT = 120  # seconds; TCC throttles rapid logins


def log(msg):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def show(dev):
    log(
        f"[{dev.deviceid}] {dev.name}: mode={dev.system_mode} "
        f"temp={dev.current_temperature}{dev.temperature_unit} "
        f"cool_setpoint={dev.setpoint_cool} heat_setpoint={dev.setpoint_heat} "
        f"fan={dev.fan_mode} running={dev.equipment_output_status}"
    )


async def run(cmd, args):
    email = keyring.get_password("tcc-honeywell", "email")
    pw = keyring.get_password("tcc-honeywell", "password")
    if not email or not pw:
        sys.exit("TCC credentials missing from Keychain")
    async with aiohttp.ClientSession() as session:
        client = aiosomecomfort.AIOSomeComfort(email, pw, session=session)
        await client.login()
        await client.discover()
        devices = {d.deviceid: d for loc in client.locations_by_id.values()
                   for d in loc.devices_by_id.values()}
        if cmd == "status":
            for d in devices.values():
                show(d)
            return
        dev_id = int(args[1]) if len(args) > 1 else None
        if dev_id is None:
            if len(devices) != 1:
                sys.exit(f"pick a device: {list(devices)}")
            dev = next(iter(devices.values()))
        else:
            dev = devices[dev_id]
        if cmd == "mode":
            await dev.set_system_mode(args[0])
        elif cmd == "cool":
            if dev.system_mode != "cool":
                await dev.set_system_mode("cool")
            await dev.set_setpoint_cool(float(args[0]))
        else:
            sys.exit(f"unknown command {cmd}")
        await asyncio.sleep(3)
        await dev.refresh()
        show(dev)


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    for attempt in range(1, RETRIES + 1):
        try:
            asyncio.run(run(cmd, args))
            return
        except (aiosomecomfort.AuthError, aiosomecomfort.ConnectionError,
                aiosomecomfort.APIRateLimited, aiohttp.ClientError,
                asyncio.TimeoutError, TimeoutError) as e:
            log(f"attempt {attempt}/{RETRIES} failed: {type(e).__name__}: {e}")
            if attempt == RETRIES:
                sys.exit(1)
            asyncio.run(asyncio.sleep(RETRY_WAIT))


if __name__ == "__main__":
    main()
