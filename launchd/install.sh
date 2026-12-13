#!/bin/sh
# Install the weekday-morning AC schedule as a macOS LaunchAgent.
# Run from the repo root after setting up tcc/venv and storing credentials.
set -eu

REPO="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="local.home-control.tcc-ac-morning"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG_DIR="$HOME/Library/Logs/home-control"

mkdir -p "$LOG_DIR" "$HOME/Library/LaunchAgents"
sed -e "s#__PYTHON__#$REPO/tcc/venv/bin/python#" \
    -e "s#__SCRIPT__#$REPO/tcc/tcc.py#" \
    -e "s#__LOG__#$LOG_DIR/tcc-ac-morning.log#" \
    "$REPO/launchd/tcc-ac-morning.plist.template" > "$PLIST"
plutil -lint "$PLIST"

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Installed. Log: $LOG_DIR/tcc-ac-morning.log"
echo "Remove with: launchctl bootout gui/\$(id -u)/$LABEL && rm $PLIST"
