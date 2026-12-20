#!/usr/bin/env bash
# Liquid glass on the bar and launcher, dropped in power-saver mode: blur is their GPU cost.
# glass.sh applies the mode for the current power profile; --watch then follows changes, and
# --reload restyles waybar even when the mode is unchanged (after the glass rules are edited).
set -euo pipefail

apply() {
    local profile mode blur
    profile=$(busctl get-property net.hadess.PowerProfiles /net/hadess/PowerProfiles \
        net.hadess.PowerProfiles ActiveProfile 2>/dev/null | cut -d'"' -f2) || profile=
    if [[ $profile == power-saver ]]; then mode=off blur=false; else mode=on blur=true; fi

    local changed=${reload:-}
    for app in waybar wofi; do
        local dir=~/.config/$app
        [[ $(readlink "$dir/glass.css" 2>/dev/null) == "glass-$mode.css" ]] && continue
        # Swapped by rename so a starting waybar never finds glass.css missing, which is a style error
        ln -sfn "glass-$mode.css" "$dir/.glass.css.new"
        mv -T "$dir/.glass.css.new" "$dir/glass.css"
        changed=1
    done

    hyprctl eval "hl.config({ decoration = { blur = { enabled = $blur } } })" >/dev/null 2>&1 || true
    # SIGUSR2 makes waybar reload its stylesheet; wofi reads it fresh on every launch
    [[ -n $changed ]] && pkill -USR2 -x waybar || true
}

[[ ${1:-} == --reload ]] && reload=1
apply
[[ ${1:-} == --watch ]] || exit 0

gdbus monitor --system --dest net.hadess.PowerProfiles --object-path /net/hadess/PowerProfiles |
    while read -r line; do
        [[ $line == *ActiveProfile* ]] && apply
    done
