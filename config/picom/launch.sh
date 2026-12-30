#!/usr/bin/env bash
# xrender by default: it works on real hardware and virtual machines alike.
# To try the graphics card backend: echo glx > ~/.config/picom/backend
pkill -u "$UID" -x picom; while pgrep -u "$UID" -x picom >/dev/null; do sleep 0.1; done
backend=xrender
[[ -r $HOME/.config/picom/backend ]] && backend=$(<"$HOME/.config/picom/backend")
exec picom --config "$HOME/.config/picom/picom.conf" --backend "$backend" -b
