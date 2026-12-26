#!/usr/bin/env bash
# The line under the password field; lock-key-unlock marks when it is waiting for a touch.
if [[ -e ${XDG_RUNTIME_DIR:-/tmp}/lock-key-armed ]]; then
    echo "Touch your security key or enter password"
elif [[ -e ${XDG_CONFIG_HOME:-$HOME/.config}/Yubico/u2f_keys ]]; then
    echo "Plug in your security key or enter password"
fi
