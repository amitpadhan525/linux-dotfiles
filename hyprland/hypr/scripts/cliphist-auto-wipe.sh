#!/usr/bin/env bash

# Automatically wipe all cliphist clipboard history every 24 hours (86400s),
# persisting the last-wipe timestamp across reboots.

LOCK_FILE="/tmp/cliphist-auto-wipe.lock"
exec 9>"$LOCK_FILE"
flock -n 9 || exit 0

CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/cliphist"
STAMP_FILE="$CACHE_DIR/.last_wipe"
MAX_AGE_SECS=86400  # 24 hours
CHECK_INTERVAL=1800 # Check every 30 minutes

mkdir -p "$CACHE_DIR"

# Initialize stamp file if missing or invalid (starts 24h countdown from now)
if [ ! -f "$STAMP_FILE" ] || ! [[ "$(cat "$STAMP_FILE" 2>/dev/null)" =~ ^[0-9]+$ ]]; then
    date +%s > "$STAMP_FILE"
fi

while true; do
    now=$(date +%s)
    last_wipe=$(cat "$STAMP_FILE" 2>/dev/null || echo "$now")
    if ! [[ "$last_wipe" =~ ^[0-9]+$ ]]; then
        last_wipe="$now"
    fi

    if (( now - last_wipe >= MAX_AGE_SECS )); then
        if command -v cliphist >/dev/null 2>&1; then
            cliphist wipe >/dev/null 2>&1 || true
        fi
        rm -rf "$CACHE_DIR/thumbs"
        date +%s > "$STAMP_FILE"
    fi

    sleep "$CHECK_INTERVAL"
done
