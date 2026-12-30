#!/usr/bin/env bash
# Liquid glass on the bar, launcher, notifications and password prompts, dropped in power-saver mode: blur is their GPU cost.
# glass.sh applies the mode for the current power profile; --watch then follows changes, and
# --reload restyles waybar and swaync even when the mode is unchanged (after the glass rules are edited).
set -euo pipefail

apply() {
    local profile mode blur
    profile=$(busctl get-property net.hadess.PowerProfiles /net/hadess/PowerProfiles \
        net.hadess.PowerProfiles ActiveProfile 2>/dev/null | cut -d'"' -f2) || profile=
    if [[ $profile == power-saver ]]; then mode=off blur=false; else mode=on blur=true; fi

    local changed=${reload:-} swaync_changed=${reload:-} toolkit_changed=${reload:-}
    for link in waybar/glass.css wofi/glass.css bar-panels/glass.css swaync/glass.css hypr/hyprtoolkit-glass.conf ../.local/share/themes/Prompter/gtk-3.0/glass.css; do
        local path=~/.config/$link target
        target=${link##*/}; target=${target/glass/glass-$mode}
        [[ $(readlink "$path" 2>/dev/null) == "$target" ]] && continue
        # Swapped by rename so a starting waybar or swaync never finds it missing, which is an error
        ln -sfn "$target" "$path.new"
        mv -T "$path.new" "$path"
        case $link in
            swaync/*) swaync_changed=1 ;;
            hypr/*) toolkit_changed=1 ;;
            *) changed=1 ;;
        esac
    done

    hyprctl eval "hl.config({ decoration = { blur = { enabled = $blur } } })" >/dev/null 2>&1 || true
    # Not SIGUSR2: waybar's in-process reload leaves a stale mpris handler that segfaults later (see waybar-ctl.sh)
    [[ -n $changed ]] && pgrep -x waybar >/dev/null && ~/.config/waybar/waybar-ctl.sh restart </dev/null || true
    # swaync-client waits for the daemon, which can't start while another holds the notification name
    [[ -n $swaync_changed ]] && pgrep -x swaync >/dev/null && swaync-client --reload-css >/dev/null 2>&1 || true
    # Restart so the polkit prompt picks up the swapped palette
    [[ -n $toolkit_changed ]] && systemctl --user try-restart hyprpolkitagent.service || true
}

[[ ${1:-} == --reload ]] && reload=1
apply
[[ ${1:-} == --watch ]] || exit 0

gdbus monitor --system --dest net.hadess.PowerProfiles --object-path /net/hadess/PowerProfiles |
    while read -r line; do
        [[ $line == *ActiveProfile* ]] && apply
    done
