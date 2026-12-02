#!/usr/bin/env bash
# Usage: wallpaper-show.sh PHOTO
# Shows PHOTO on every monitor, cropped to suit each one, and prints the cached
# files it used so the caller can unload them later.

set -uo pipefail

src="$1"

hyprctl monitors -j 2>/dev/null | jq -r '.[] | select(.width > 0)
    | if .transform % 2 == 1 then "\(.name) \(.height)x\(.width)"
      else "\(.name) \(.width)x\(.height)" end' |
while read -r monitor size; do
    img=$(~/.config/hypr/wallpaper-cached.sh "$src" "$size")
    hyprctl hyprpaper preload "$img" >/dev/null
    hyprctl hyprpaper wallpaper "$monitor,$img" >/dev/null
    echo "$img"
done
