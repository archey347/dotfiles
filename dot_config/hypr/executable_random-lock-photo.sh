#!/usr/bin/env bash
# random-lock-photo.sh: print the path of a random photo from the wallpaper
# pool (wallpaper-pool.sh, so the same wallpaper-rules apply). Called once by
# ~/bin/lock at the start of each lock session to pick that session's photo.
set -euo pipefail

mapfile -t photos < <("$HOME/.config/hypr/wallpaper-pool.sh")

(( ${#photos[@]} == 0 )) && exit 0

printf '%s\n' "${photos[RANDOM % ${#photos[@]}]}"
