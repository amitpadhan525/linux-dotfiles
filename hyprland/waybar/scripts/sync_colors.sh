#!/usr/bin/env bash
# Sync dynamic theme colors from ~/.config/hypr/colors.sh to Waybar, Rofi, and Mako

COLORS_SH="$HOME/.config/hypr/colors.sh"
if [ -f "$COLORS_SH" ]; then
    # shellcheck source=/dev/null
    source "$COLORS_SH"
fi

ACCENT="${accent:-#34d399}"
ACCENT_TWO="${accent_two:-#6ee7b7}"
BG_COLOR="${bg_color:-#020e0a}"
TEXT_COLOR="${text_color:-#ffffff}"
SECONDARY_TEXT="${secondary_text:-#a7f3d0}"
CHECK_COLOR="${check_color:-#10b981}"
FAIL_COLOR="${fail_color:-#f87171}"

# 1. Waybar colors.css
cat > "$HOME/.config/waybar/colors.css" <<EOF
/* Auto-generated from ~/.config/hypr/colors.sh */
@define-color accent ${ACCENT};
@define-color accent_two ${ACCENT_TWO};
@define-color bg_color ${BG_COLOR};
@define-color text_color ${TEXT_COLOR};
@define-color secondary_text ${SECONDARY_TEXT};
@define-color check_color ${CHECK_COLOR};
@define-color fail_color ${FAIL_COLOR};
EOF

# 2. Rofi colors.rasi (100% solid opaque monochrome, no transparency)
mkdir -p "$HOME/.config/rofi"
cat > "$HOME/.config/rofi/colors.rasi" <<EOF
/* Auto-generated from ~/.config/hypr/colors.sh */
* {
    bg-base:             #0a0a0aff;
    bg-base-solid:       #0a0a0aff;
    bg-alt:              #161616ff;
    fg-main:             ${TEXT_COLOR}ff;
    fg-dim:              ${SECONDARY_TEXT}ff;
    accent:              ${ACCENT}ff;
    accent-two:          ${ACCENT_TWO}ff;
    accent-dim:          #141414ff;
    accent-mid:          #404040ff;
    accent-soft:         #333333ff;
    accent-hover:        #262626ff;
    border-subtle:       #262626ff;
    urgent:              ${FAIL_COLOR}ff;
    selected-fg:         ${TEXT_COLOR}ff;
}
EOF

# 3. Mako config color sync (100% solid opaque monochrome)
MAKO_CONF="$HOME/.config/mako/config"
if [ -f "$MAKO_CONF" ]; then
    python3 - "$MAKO_CONF" "$ACCENT" "$SECONDARY_TEXT" "$BG_COLOR" "$TEXT_COLOR" "$FAIL_COLOR" <<'PY'
import re, sys

path, accent, sec, bg, fg, fail = sys.argv[1:7]
with open(path, "r") as f:
    text = f.read()

# Sync global and app-specific solid opaque tokens cleanly
text = re.sub(r"^background-color=#[0-9a-fA-F]{6}(?:a6|cc|bf|d9|ff)?$", f"background-color={bg}ff", text, flags=re.M)
text = re.sub(r"^text-color=#[0-9a-fA-F]{6}$", f"text-color={fg}", text, flags=re.M)
text = re.sub(r"^border-color=#[0-9a-fA-F]{6}(?:66|33|88|44|cc|ff)?$", "border-color=#404040ff", text, flags=re.M)
text = re.sub(r"^progress-color=source #[0-9a-fA-F]{6}$", f"progress-color=source {accent}", text, flags=re.M)

# Sync Pango foreground colors inside format= lines cleanly
def sync_format_line(m):
    line = m.group(0)
    if "󰂛" in line:
        line = re.sub(r"foreground='#[0-9a-fA-F]{6}'(?=>󰂛)", f"foreground='{fail}'", line)
        line = re.sub(r"foreground='#(?!ffffff)[0-9a-fA-F]{6}'(?=>%b)", f"foreground='{sec}'", line)
    elif "#89b4fa" in line or "#e5e5e5" in line:
        return line  # preserve urgency=low muted styling
    else:
        line = re.sub(r"foreground=(['\"])#[0-9a-fA-F]{6}\1(?=>\s*(?:󰂚|󰂯))", rf"foreground=\g<1>{accent}\g<1>", line)
        line = re.sub(r'foreground="#[0-9a-fA-F]{6}"(?=>%s)', f'foreground="{accent}"', line)
        line = re.sub(r"foreground='#(?!ffffff|bac2de)[0-9a-fA-F]{6}'(?=>%b)", f"foreground='{sec}'", line)
    return line

text = re.sub(r"^format=.*$", sync_format_line, text, flags=re.M)

with open(path, "w") as f:
    f.write(text)
PY
    if pgrep -x mako >/dev/null 2>&1; then
        makoctl reload >/dev/null 2>&1 || true
    fi
fi
