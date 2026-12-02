#!/usr/bin/env bash
# Re-establish the wallpaper on every connected monitor.
#
# hyprpaper binds a wallpaper to an output, and that binding dies with the
# output. Leaving focus mode brings monitors back with nothing painted on them,
# and wallpaper-slideshow.sh only repaints at the next rotation, so a returning
# monitor can sit black for minutes.
#
# monitor-setup.sh calls this after every layout change. Every monitor gets the
# photo the others are already showing (a random one only if none has any), so
# this is a no-op visually when everything is already fine.

set -uo pipefail

WALLPAPER_DIR="$HOME/Pictures/desktop-photos"

mapfile -d '' images < <(find "$WALLPAPER_DIR" -maxdepth 1 -type f \
    \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.png" -o -iname "*.webp" \) \
    -print0)
[[ ${#images[@]} -eq 0 ]] && exit 0

# Only wait on the IPC socket while hyprpaper is actually starting up (it is
# delayed 2s at login). If it is dead there is nothing to paint with, and 20s of
# polling here holds monitor-setup.sh's layout lock past its bounded wait.
pgrep -x hyprpaper >/dev/null || exit 0
for _ in $(seq 1 20); do
    hyprctl hyprpaper listactive &>/dev/null && break
    sleep 1
done

src=""
while IFS= read -r line; do
    [[ "$line" == *": /"* ]] || continue
    candidate="$WALLPAPER_DIR/$(basename "${line#*: }")"
    if [[ -f "$candidate" ]]; then
        src="$candidate"
        break
    fi
done < <(hyprctl hyprpaper listactive 2>/dev/null)
[[ -z "$src" ]] && src="${images[$((RANDOM % ${#images[@]}))]}"

# Re-showing a photo the monitors already have costs nothing, and covers images
# that were unloaded with their output.
~/.config/hypr/wallpaper-show.sh "$src" >/dev/null
