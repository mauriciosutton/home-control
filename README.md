# home-control

Small scripts to control a Vizio TV and a Honeywell thermostat from a Mac, plus a
macOS schedule that sets the AC every weekday morning.

| Device | How it's controlled | Needs internet? |
| --- | --- | --- |
| Vizio SmartCast TV | The TV's local web API on port 7345 | No |
| Honeywell thermostat (Total Connect Comfort) | Honeywell's TCC cloud, through [aiosomecomfort](https://github.com/mkmer/AIOSomecomfort) | Yes |

## Vizio TV

Standard library only. Find the TV's IP address in your router or in the TV's network settings.

```sh
export VIZIO_HOST=192.168.x.x
python3 vizio/vizio.py pair     # the TV shows a PIN; type it in (one time)
python3 vizio/vizio.py off
python3 vizio/vizio.py on
python3 vizio/vizio.py status
```

Pairing saves an auth token to `~/.config/vizio/token`, readable only by you.
When the TV is off it puts its network to sleep, so `on` waits up to 30 seconds
for it to answer before sending the command.

## Honeywell thermostat (TCC)

```sh
cd tcc
python3 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/python store_credentials.py   # saves your TCC login to the macOS Keychain
venv/bin/python -I tcc.py status
venv/bin/python -I tcc.py cool 74      # Cool mode, 74F
venv/bin/python -I tcc.py mode off
```

Your login is read from the Keychain (service `tcc-honeywell`), never from a file.
TCC limits how often you can sign in, so `tcc.py` retries up to 4 times, 2 minutes apart.

Notes:
- This uses Honeywell's consumer website API, which is unofficial and could change.
- A setpoint set this way is a temporary hold. If the thermostat has its own
  schedule, the next period in that schedule will replace it.

## Weekday morning schedule

`launchd/install.sh` installs a LaunchAgent that runs `tcc.py cool 74` Monday-Friday at 5:30 AM.
Change the time or temperature in `launchd/tcc-ac-morning.plist.template`, then run it again.

```sh
sh launchd/install.sh
```

The Mac must be awake at that time (System Settings > Energy, or `pmset`).
If it was asleep, launchd runs the job when it wakes.
