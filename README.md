# a-786 v2: themed desktop for Arch Linux + i3

One menu, one theme applied to everything, wallpapers, smooth window animations.
Official Arch packages only.

**Status: beta. Not yet tested on real Arch hardware.**

## Install
Start from Arch with a normal user that can use `sudo`, and a working internet connection.

    sudo pacman -S --needed git
    git clone https://github.com/max-20-starting-4/a-786-v2.git
    cd a-786-v2
    ./install.sh

Then restart. Your old settings are moved to `~/.local/state/a-786/backup/`.

Options: `--no-wallpapers` skips downloading the built-in wallpapers (about 160 MB); `--nvidia` installs the NVIDIA driver (GTX 16xx / RTX or newer).

To remove it and get your old settings back: `~/.local/share/a-786/app/uninstall.sh`

## Shortcuts
`Super` is the Windows key. `Super + K` shows the full list.

| Keys | Action |
| --- | --- |
| Super + Space | Main menu |
| Super + Alt + Space | Apps |
| Super + Return | Terminal |
| Super + Shift + Return | Browser |
| Super + Shift + F | Files |
| Super + W | Close window |
| Super + Ctrl + T | Themes |
| Super + Ctrl + Space | Wallpapers |
| Super + Ctrl + N | Next wallpaper |
| Super + Ctrl + A / B / D | Audio, Bluetooth, display panels |
| Super + Escape | Lock, suspend, restart, shut down |

Your own settings go in `~/.config/i3/user.conf`. Updates never overwrite it.
Your own wallpapers go in `~/.config/a-786/backgrounds/<theme>/`.

## Community themes
Main menu > Style > Community themes. Only colours and pictures are installed, never code.
From a terminal:

    a-786-theme install <name or https address>
    a-786-theme remove <name>
    a-786-theme test-community --limit 20     # leave out --limit to test them all

## Limits
- Video wallpapers are not played.
- Theme extras made for other desktops (bar layouts, window frames, their fonts) are ignored.
- Web pages and the browser toolbar follow light or dark, not the exact colours.

## Tests
    python3 tests/test_themes.py

## Known problems
- New in v2: picture carousel for themes and wallpapers, and panels on the top bar. Not yet tested on Arch.
- Window effects use Picom's xrender mode. The faster glx mode hid the theme carousel in testing.
- It can lag or stop working in VirtualBox.

## Help make it better
Can you fix a problem or add something cool? Please do!

1. Fork this repository.
2. Make your changes and run `python3 tests/test_themes.py`.
3. Open a pull request.

Ideas wanted: more panels and polish, smoother performance, and testing on real laptops and PCs. Found a bug? Open an issue.

## Credits
Theme colours and wallpapers come from the Omarchy project. a-786 is independent and not affiliated with it.
