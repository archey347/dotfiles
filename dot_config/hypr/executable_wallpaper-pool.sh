#!/usr/bin/env bash
# Usage: wallpaper-pool.sh
# Prints the photos the wallpaper and lock screen may show right now, one per
# line. That is every photo, unless a line in ~/.config/hypr/wallpaper-rules
# matches the current conditions: then only photos given one of that line's tags
# in the photo folder's `tags` file. If a rule matches and no photo carries its
# tags, a plain black image is printed so nothing else leaks through.

set -uo pipefail

DIR="$HOME/Pictures/desktop-photos"
RULES="$HOME/.config/hypr/wallpaper-rules"
TAGS="$DIR/tags"

mapfile -t photos < <(find "$DIR" -maxdepth 1 -type f \
    \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.webp' \) | sort)

# --rescan no: this runs every few seconds from the slideshow, and a rescan
# would hop channels each time.
mapfile -t ssids < <(nmcli -t -f ACTIVE,SSID dev wifi list --rescan no 2>/dev/null \
    | sed -n 's/^yes://p')

matched=0
wanted=()
if [[ -f "$RULES" ]]; then
    while read -r cond tags; do
        [[ -z "$cond" || "$cond" == \#* ]] && continue
        case "$cond" in
            wifi=*)
                for s in "${ssids[@]}"; do
                    # Unquoted so the rule can be a glob, e.g. wifi=tsa-*
                    # shellcheck disable=SC2053
                    [[ "$s" == ${cond#wifi=} ]] && matched=1
                done
                ;;
        esac
        if (( matched )); then
            read -ra wanted <<< "$tags"
            break
        fi
    done < "$RULES"
fi

if (( ! matched )); then
    printf '%s\n' "${photos[@]}"
    exit 0
fi

declare -A photo_tags=()
if [[ -f "$TAGS" ]]; then
    while read -r name rest; do
        [[ -z "$name" || "$name" == \#* ]] && continue
        photo_tags["$name"]=" $rest "
    done < "$TAGS"
fi

found=0
for p in "${photos[@]}"; do
    have="${photo_tags[$(basename "$p")]:-}"
    for t in "${wanted[@]}"; do
        if [[ "$have" == *" $t "* ]]; then
            echo "$p"
            found=1
            break
        fi
    done
done

if (( ! found )); then
    black="${XDG_CACHE_HOME:-$HOME/.cache}/wallpapers/black.png"
    if [[ ! -f "$black" ]]; then
        mkdir -p "${black%/*}"
        magick -size 16x16 xc:black "$black" 2>/dev/null || exit 0
    fi
    echo "$black"
fi
