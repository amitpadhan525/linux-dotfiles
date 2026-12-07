#!/usr/bin/env bash
# Toggle Power Menu: close if already open, otherwise launch it
if pgrep -f "python3.*power_menu\.py" >/dev/null 2>&1; then
    pkill -f "python3.*power_menu\.py"
    exit 0
fi

exec python3 "$HOME/.config/hypr/scripts/power_menu.py"
