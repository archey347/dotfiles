#!/usr/bin/env bash
# Usage: wallpaper-cached.sh PHOTO WIDTHxHEIGHT
# Prints a copy of PHOTO cropped and shrunk to exactly fill a screen of that
# size, creating it on first use.
#
# The originals are 20-24MP, and hyprpaper decoding and uploading one of those
# on the iGPU makes Hyprland drop frames at every slideshow rotation.
#
# hyprpaper can only crop around the centre, so a photo named like
# "DSC_1175@30.jpg" is cropped around the point 30% of the way down instead.

set -uo pipefail

src="$1"
size="$2"
tw="${size%x*}"
th="${size#*x}"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/wallpapers/$size"
dst="$cache/$(basename "$src")"

focus=50
if [[ "$(basename "$src")" =~ @([0-9]{1,3})\.[^.]+$ ]]; then
    focus=$(( 10#${BASH_REMATCH[1]} > 100 ? 100 : 10#${BASH_REMATCH[1]} ))
fi

if [[ ! -f "$dst" || "$src" -nt "$dst" ]]; then
    if ! command -v magick >/dev/null; then
        echo "$src"
        exit 0
    fi
    mkdir -p "$cache"
    tmp="$dst.tmp.$$"
    read -r w h < <(magick "$src" -auto-orient -format '%w %h\n' info: 2>/dev/null)
    if [[ -z "${w:-}" ]]; then
        echo "$src"
        exit 0
    fi

    if (( w * th > h * tw )); then
        cw=$(( h * tw / th )); ch=$h
    else
        cw=$w; ch=$(( w * th / tw ))
    fi
    x=$(( (w - cw) / 2 ))
    y=$(( h * focus / 100 - ch / 2 ))
    (( y < 0 )) && y=0
    (( y > h - ch )) && y=$(( h - ch ))

    if nice -n 19 ionice -c 3 magick "$src" -auto-orient \
        -crop "${cw}x${ch}+${x}+${y}" +repage -resize "${tw}x${th}!" \
        -strip -quality 90 "JPEG:$tmp" 2>/dev/null; then
        mv -f "$tmp" "$dst"
    else
        rm -f "$tmp"
        echo "$src"
        exit 0
    fi
fi

echo "$dst"
