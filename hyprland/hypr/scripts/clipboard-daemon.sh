#!/usr/bin/env bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Ensure the 24-hour auto-wipe daemon is running (single-instance locked internally)
"$SCRIPT_DIR/cliphist-auto-wipe.sh" &

# Watch standard clipboard (Ctrl+C / Copy) for text and images
if ! pgrep -f "wl-paste --type text --watch cliphist store" >/dev/null 2>&1; then
    wl-paste --type text --watch cliphist store &
fi

if ! pgrep -f "wl-paste --type image --watch cliphist store" >/dev/null 2>&1; then
    wl-paste --type image --watch cliphist store &
fi

# Primary selection (mouse selection) watching disabled to prevent clipboard history pollution
# wl-paste --primary --type text --watch cliphist store &
