#!/usr/bin/env bash
# Removes a-786 settings and puts your earlier files back. Packages stay installed.
set -euo pipefail
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/a-786"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/a-786"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
read -rp "Remove a-786 and restore your old settings? [y/N] " a
[[ $a == [yY] ]] || exit 0

if [[ -f $STATE/installed ]]; then
    sort -u "$STATE/installed" | while read -r path; do
        [[ $path == */i3/user.conf || ( -d $path && ! -L $path ) ]] || rm -f "$path"
    done
fi
for f in dunst/dunstrc.d/50-a-786.conf btop/themes/a-786.theme gtk-3.0/gtk.css gtk-3.0/settings.ini \
         gtk-4.0/gtk.css gtk-4.0/settings.ini xsettingsd/xsettingsd.conf; do
    [[ $(readlink "$CONF/$f" 2>/dev/null) == "$STATE"/* ]] && rm "$CONF/$f"
done
# Newest first, so the oldest (your original) file is restored last and wins.
for b in $(ls -1d "$STATE"/backup/* 2>/dev/null | sort -r); do
    while IFS=$'\t' read -r n path; do
        [[ -e $b/$n || -L $b/$n ]] || continue
        mkdir -p "$(dirname "$path")"
        [[ -L $path || -f $path ]] && rm -f "$path"
        [[ -d $path ]] && rmdir "$path" 2>/dev/null || true
        [[ -e $path ]] || mv "$b/$n" "$path"
    done < "$b/manifest"
done
rm -f "$STATE/installed"
rm -rf "$DATA/app"
echo "Done. Backups and downloaded themes remain in $STATE and $DATA."
