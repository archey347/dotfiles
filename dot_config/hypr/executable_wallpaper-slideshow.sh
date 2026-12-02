#!/bin/bash
# Wallpaper slideshow for hyprpaper
# Change INTERVAL to control how often the wallpaper rotates (in seconds)

WALLPAPER_DIR="$HOME/Pictures/desktop-photos"
INTERVAL=300       # seconds between wallpaper rotations

# Wait for hyprpaper IPC socket to be available
for i in $(seq 1 20); do
    if hyprctl hyprpaper listactive &>/dev/null; then
        break
    fi
    sleep 1
done

# Collect all images
mapfile -d '' images < <(find "$WALLPAPER_DIR" -maxdepth 1 -type f \
    \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.png" -o -iname "*.webp" \) \
    -print0)

if [ ${#images[@]} -eq 0 ]; then
    echo "No images found in $WALLPAPER_DIR" >&2
    exit 1
fi

pick() {
    echo "${images[$((RANDOM % ${#images[@]}))]}"
}

prev_src=$(pick)
mapfile -t prev_imgs < <(~/.config/hypr/wallpaper-show.sh "$prev_src")

# Crop the rest now, so no rotation waits on a resize
sizes=$(hyprctl monitors -j | jq -r '.[] | select(.width > 0)
    | if .transform % 2 == 1 then "\(.height)x\(.width)" else "\(.width)x\(.height)" end' | sort -u)
for img in "${images[@]}"; do
    for size in $sizes; do
        ~/.config/hypr/wallpaper-cached.sh "$img" "$size" >/dev/null
    done
done &

while true; do
    sleep "$INTERVAL"

    src=$(pick)
    [ "$src" = "$prev_src" ] && continue

    mapfile -t imgs < <(~/.config/hypr/wallpaper-show.sh "$src")
    for img in "${prev_imgs[@]}"; do
        hyprctl hyprpaper unload "$img" >/dev/null
    done
    prev_src="$src"
    prev_imgs=("${imgs[@]}")
done
