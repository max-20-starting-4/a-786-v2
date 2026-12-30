#!/usr/bin/env bash
# a-786 installer for Arch Linux + i3. Safe to run again to update.
#   ./install.sh [--no-wallpapers] [--nvidia] [--skip-packages]
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/a-786"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/a-786"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
APP="$DATA/app"
BACKUP="$STATE/backup/$(date +%Y%m%d-%H%M%S)-$$"
all=1 nvidia=0 packages=1
for arg in "$@"; do
    case $arg in
        --all-wallpapers) all=1 ;;
        --no-wallpapers) all=0 ;;
        --nvidia) nvidia=1 ;;
        --skip-packages) packages=0 ;;
        *) echo "Unknown option: $arg" >&2; exit 1 ;;
    esac
done
say() { printf '\n==> %s\n' "$*"; }
[[ $EUID -ne 0 ]] || { echo "Run as your normal user, not root." >&2; exit 1; }

PKGS=(
    xorg-server xorg-xinit xorg-xrandr xorg-xset xorg-xrdb xf86-input-libinput mesa mesa-utils
    i3-wm i3lock xss-lock polybar rofi picom dunst libnotify feh alacritty btop imagemagick libwebp
    python python-gobject gtk3 python-cairo python-pillow qrencode git curl jq unzip pciutils
    networkmanager network-manager-applet bluez bluez-utils blueman polkit polkit-gnome
    pipewire wireplumber pamixer pavucontrol alsa-utils sof-firmware brightnessctl playerctl power-profiles-daemon
    thunar gvfs tumbler firefox maim slop xclip xdotool clipmenu redshift arandr
    ttf-jetbrains-mono-nerd noto-fonts noto-fonts-emoji papirus-icon-theme adw-gtk-theme
    xsettingsd gsettings-desktop-schemas xdg-user-dirs xdg-utils
)

if ((packages)); then
    command -v pacman >/dev/null || { echo "This installer needs Arch Linux (pacman)." >&2; exit 1; }
    # Do not fight an existing PulseAudio setup.
    pacman -Qq pulseaudio &>/dev/null || PKGS+=(pipewire-pulse pipewire-alsa)
    if ((nvidia)); then
        PKGS+=(nvidia-open-dkms nvidia-utils)
        for k in $(pacman -Qq linux linux-lts linux-zen linux-hardened 2>/dev/null || true); do PKGS+=("$k-headers"); done
    elif lspci 2>/dev/null | grep -E 'VGA|3D' | grep -qi nvidia; then
        echo "NVIDIA card found. The free driver will be used."
        echo "For the NVIDIA driver (GTX 16xx / RTX or newer) run: ./install.sh --nvidia"
    fi
    say "Installing official packages"
    sudo pacman -Syu --needed "${PKGS[@]}"
fi

say "Copying a-786 to $APP"
mkdir -p "$DATA" "$STATE" "$BACKUP" "$HOME/.local/bin" "$CONF"
: > "$BACKUP/manifest"
if [[ $SRC != "$APP" ]]; then
    rm -rf "$APP.new"; mkdir -p "$APP.new"
    cp -r "$SRC"/{bin,config,templates,themes,tests,install.sh,uninstall.sh,LICENSE,NOTICE,README.md} "$APP.new/"
    rm -rf "$APP"; mv "$APP.new" "$APP"
fi
chmod +x "$APP"/bin/* "$APP"/config/*/launch.sh

# keep <path>: move whatever is there into the backup and note it for uninstall.
keep() {
    local path=$1 n
    printf '%s\n' "$path" >> "$STATE/installed"
    [[ -e $path || -L $path ]] || return 0
    n=$(wc -l < "$BACKUP/manifest")
    mv "$path" "$BACKUP/$n"
    printf '%s\t%s\n' "$n" "$path" >> "$BACKUP/manifest"
    echo "  backed up $path"
}
# put <source> <destination>: does nothing if the file is already identical.
put() {
    [[ -f $2 && ! -L $2 ]] && cmp -s "$1" "$2" && return 0
    mkdir -p "$(dirname "$2")"
    keep "$2"
    cp "$1" "$2"
}

say "Installing settings (old ones are backed up to $BACKUP)"
# A whole folder that is a link would be written through, so move the link aside.
for d in i3 polybar picom rofi alacritty btop dunst; do
    if [[ -L $CONF/$d ]]; then keep "$CONF/$d"; mkdir -p "$CONF/$d"; fi
done
(cd "$APP/config" && find . -type f) | while read -r f; do
    f=${f#./}
    if [[ $f == i3/user.conf && -e $CONF/$f ]]; then continue; fi
    put "$APP/config/$f" "$CONF/$f"
done
chmod +x "$CONF"/{polybar,picom}/launch.sh
for s in "$APP"/bin/*; do
    [[ $s == *.py ]] && continue
    link="$HOME/.local/bin/$(basename "$s")"
    [[ $(readlink "$link" 2>/dev/null) == "$s" ]] && continue
    keep "$link"; ln -s "$s" "$link"
done
# Theme links that the engine creates, backed up once if you had your own.
for f in gtk-3.0/gtk.css gtk-3.0/settings.ini gtk-4.0/gtk.css gtk-4.0/settings.ini xsettingsd/xsettingsd.conf; do
    [[ $(readlink "$CONF/$f" 2>/dev/null) == "$STATE"/* ]] || keep "$CONF/$f"
done
[[ -s $BACKUP/manifest ]] || rm -r "$BACKUP"
if [[ ! -e $HOME/.xinitrc ]]; then
    printf '#!/bin/sh\n[ -f ~/.Xresources ] && xrdb -merge ~/.Xresources\nexec i3\n' > "$HOME/.xinitrc"
    echo "$HOME/.xinitrc" >> "$STATE/installed"
fi

if ((packages)); then
    say "Hardware and services"
    xdg-user-dirs-update
    if systemctl is-active --quiet systemd-networkd || systemctl is-active --quiet iwd; then
        echo "Another network service is running, so NetworkManager was left off."
    else
        sudo systemctl enable --now NetworkManager.service
    fi
    sudo systemctl enable --now bluetooth.service || true
    sudo systemctl enable --now power-profiles-daemon.service || true
    systemctl --user enable pipewire.socket pipewire-pulse.socket wireplumber.service 2>/dev/null || true

    # Keyboard layout from the installed system, and tap-to-click on touchpads.
    if [[ ! -e /etc/X11/xorg.conf.d/40-a-786-touchpad.conf ]]; then
        sudo mkdir -p /etc/X11/xorg.conf.d
        sudo tee /etc/X11/xorg.conf.d/40-a-786-touchpad.conf >/dev/null <<'CONF'
Section "InputClass"
    Identifier "a-786 touchpad"
    MatchIsTouchpad "on"
    Driver "libinput"
    Option "Tapping" "on"
    Option "NaturalScrolling" "true"
EndSection
CONF
    fi

    if [[ ! -e /etc/systemd/system/display-manager.service ]]; then
        sudo pacman -S --needed ly
        if systemctl cat ly@.service &>/dev/null; then
            sudo systemctl enable ly@tty1.service
            sudo systemctl disable getty@tty1.service
        else
            sudo systemctl enable ly.service
        fi
    else
        echo "A login screen is already set up, so it was kept. Choose i3 there."
    fi
fi

say "Applying the theme"
theme=$("$APP/bin/a-786-theme" current)
"$APP/bin/a-786-theme" set "${theme:-tokyo-night}"
if ((all)); then "$APP/bin/a-786-theme" fetch-wallpapers || echo "Some wallpapers were not downloaded. Try again from Style > Get all wallpapers."; fi

say "Done. Restart the computer, then press Super + K to see the shortcuts."
