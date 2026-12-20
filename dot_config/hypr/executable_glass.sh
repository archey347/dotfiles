#!/usr/bin/env bash
# Liquid glass on the bar, launcher and notifications, dropped in power-saver mode: blur is their GPU cost.
# glass.sh applies the mode for the current power profile; --watch then follows changes, and
# --reload restyles waybar and mako even when the mode is unchanged (after the glass rules are edited).
set -euo pipefail

apply() {
    local profile mode blur
    profile=$(busctl get-property net.hadess.PowerProfiles /net/hadess/PowerProfiles \
        net.hadess.PowerProfiles ActiveProfile 2>/dev/null | cut -d'"' -f2) || profile=
    if [[ $profile == power-saver ]]; then mode=off blur=false; else mode=on blur=true; fi

    local changed=${reload:-} mako_changed=${reload:-}
    for link in waybar/glass.css wofi/glass.css mako/glass; do
        local path=~/.config/$link target
        target=${link##*/}; target=${target/glass/glass-$mode}
        [[ $(readlink "$path" 2>/dev/null) == "$target" ]] && continue
        # Swapped by rename so a starting waybar or mako never finds it missing, which is an error
        ln -sfn "$target" "$path.new"
        mv -T "$path.new" "$path"
        if [[ $link == mako/* ]]; then mako_changed=1; else changed=1; fi
    done

    hyprctl eval "hl.config({ decoration = { blur = { enabled = $blur } } })" >/dev/null 2>&1 || true
    # SIGUSR2 makes waybar reload its stylesheet; wofi reads it fresh on every launch
    [[ -n $changed ]] && pkill -USR2 -x waybar || true
    [[ -n $mako_changed ]] && makoctl reload 2>/dev/null || true
}

[[ ${1:-} == --reload ]] && reload=1
apply
[[ ${1:-} == --watch ]] || exit 0

gdbus monitor --system --dest net.hadess.PowerProfiles --object-path /net/hadess/PowerProfiles |
    while read -r line; do
        [[ $line == *ActiveProfile* ]] && apply
    done
