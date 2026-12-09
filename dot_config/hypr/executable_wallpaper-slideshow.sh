#!/bin/bash
# Wallpaper slideshow for hyprpaper, drawing from wallpaper-pool.sh so the
# wallpaper-rules conditions (e.g. which wifi we're on) decide what may show.

WALLPAPER_DIR="$HOME/Pictures/desktop-photos"
INTERVAL=300       # seconds between wallpaper rotations
# Joining a restricted wifi must replace a photo it disallows quickly, not at
# the next rotation.
CHECK=15

# Wait for hyprpaper IPC socket to be available
for i in $(seq 1 20); do
    if hyprctl hyprpaper listactive &>/dev/null; then
        break
    fi
    sleep 1
done

mapfile -d '' images < <(find "$WALLPAPER_DIR" -maxdepth 1 -type f \
    \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.png" -o -iname "*.webp" \) \
    -print0)

if [ ${#images[@]} -eq 0 ]; then
    echo "No images found in $WALLPAPER_DIR" >&2
    exit 1
fi

# Picks from the current pool, avoiding $1 when there is anything else.
pick() {
    local pool
    mapfile -t pool < <(~/.config/hypr/wallpaper-pool.sh)
    (( ${#pool[@]} == 0 )) && return
    if (( ${#pool[@]} > 1 )); then
        local i
        for i in "${!pool[@]}"; do
            [ "${pool[$i]}" = "$1" ] && unset 'pool[i]'
        done
        pool=("${pool[@]}")
    fi
    echo "${pool[$((RANDOM % ${#pool[@]}))]}"
}

prev_src=$(pick "")
mapfile -t prev_imgs < <(~/.config/hypr/wallpaper-show.sh "$prev_src")

# Crop the rest now, so no rotation waits on a resize
sizes=$(hyprctl monitors -j | jq -r '.[] | select(.width > 0)
    | if .transform % 2 == 1 then "\(.height)x\(.width)" else "\(.width)x\(.height)" end' | sort -u)
for img in "${images[@]}"; do
    for size in $sizes; do
        ~/.config/hypr/wallpaper-cached.sh "$img" "$size" >/dev/null
    done
done &

elapsed=0
while true; do
    sleep "$CHECK"
    elapsed=$(( elapsed + CHECK ))

    if (( elapsed < INTERVAL )) && ~/.config/hypr/wallpaper-pool.sh | grep -qxF -- "$prev_src"; then
        continue
    fi
    elapsed=0

    src=$(pick "$prev_src")
    [ -z "$src" ] || [ "$src" = "$prev_src" ] && continue

    mapfile -t imgs < <(~/.config/hypr/wallpaper-show.sh "$src")
    for img in "${prev_imgs[@]}"; do
        hyprctl hyprpaper unload "$img" >/dev/null
    done
    prev_src="$src"
    prev_imgs=("${imgs[@]}")
done
