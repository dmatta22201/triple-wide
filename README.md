# triple-wide

Play games across three (or more) monitors as one wide display on Linux with GNOME on X11, including Steam games that run through Proton.

Older Ubuntu setups could do this with `xorg.conf` or `monitors.xml`. On Ubuntu 24.04, GNOME's window manager (Mutter) limits each fullscreen window to one monitor. Proton games also see only single-monitor resolutions, so they stretch a 1920x1080 image across all three screens instead of rendering a wider view.

This repo has two small scripts that solve both problems:

| Script | What it does |
|---|---|
| `span-fullscreen.py` | Makes a window fullscreen across all monitors, using the standard X11 `_NET_WM_FULLSCREEN_MONITORS` request. |
| `enable-triple-wide` | Turns a Wine virtual desktop the size of all your monitors on or off for a Steam/Proton game. The game then sees one wide display (for example 5760x1080) and offers that resolution. |

I tested this with Elite Dangerous (Steam AppID 359320) on Ubuntu 24.04.5 with GNOME on X11, an NVIDIA RTX 5080 and three 1920x1080 monitors.

## Use at your own risk

This software is provided as is, without warranty of any kind. It changes the Wine registry (`user.reg`) inside a game's Proton prefix. `enable-triple-wide` makes a timestamped backup before every change. Even so, you use these scripts at your own risk. The author isn't responsible for broken game installs, lost settings, account problems or any other damage. Some games, especially ones with anti-cheat, may not run inside a Wine virtual desktop.

## Requirements

- An **X11** session. Wayland isn't supported. Check with `echo $XDG_SESSION_TYPE`; it should print `x11`. To switch, choose "Ubuntu on Xorg" from the gear icon on the login screen.
- Monitors arranged side by side in Settings → Displays, as one joined desktop.
- `python3`, `libX11` and `libXinerama`. These are present on a standard Ubuntu desktop.
- `xrandr`, which `enable-triple-wide` uses to detect the full screen size.
- Steam with Proton, for Windows games.

## Install

```bash
git clone https://github.com/dmatta22201/triple-wide.git
cd triple-wide
mkdir -p ~/bin
cp span-fullscreen.py enable-triple-wide ~/bin/
chmod +x ~/bin/span-fullscreen.py ~/bin/enable-triple-wide
```

On Ubuntu, `~/.profile` adds `~/bin` to `PATH` the next time you log in. Until then, use the full path, for example `~/bin/enable-triple-wide`.

## Usage: Steam/Proton games

1. **Find the game's AppID.** It's the number in the game's Steam store URL, for example `store.steampowered.com/app/359320/` for Elite Dangerous.

2. **Quit the game completely**, including any launcher, and wait a few seconds. Wine rewrites `user.reg` when it exits, which would undo the change.

3. **Turn on the wide virtual desktop:**
   ```bash
   enable-triple-wide 359320            # uses your full screen size, e.g. 5760x1080
   enable-triple-wide 359320 5760x1080  # or set the size yourself
   ```

4. **Set the game's Steam launch option.** In Steam, right-click the game → Properties → Launch Options:
   ```
   ~/bin/span-fullscreen.py --wait "Wine Desktop" & %command%
   ```

5. **Launch the game.** The Wine desktop window should open and cover all monitors without a title bar. Any launcher appears inside it.

6. **In the game's display settings**, choose the full resolution (for example 5760x1080) in borderless or fullscreen mode.

Other commands:

```bash
enable-triple-wide --status 359320    # show the current setting (safe while the game runs)
enable-triple-wide --disable 359320   # turn it off; then remove the launch option
```

To undo by hand, copy a `user.reg.bak-triple-wide-*` backup over `user.reg` in `~/.local/share/Steam/steamapps/compatdata/<AppID>/pfx/` while the game is closed.

## Usage: native Linux games and other windows

`span-fullscreen.py` works with any X11 window. Pass part of its title; upper or lower case doesn't matter.

```bash
wmctrl -l                                # list window titles (sudo apt install wmctrl)
span-fullscreen.py "Some Game"           # span a window that's already open
span-fullscreen.py --wait "Some Game"    # wait for the window to appear, then span it
```

As a Steam launch option:
```
~/bin/span-fullscreen.py --wait "Some Game" & %command%
```

Whether you get a wider view or a stretched image depends on whether the game supports the wide resolution.

## How it works

- **Spanning:** GNOME ignores attempts to resize a fullscreen window beyond one monitor. The [EWMH](https://specifications.freedesktop.org/wm-spec/latest/) standard defines `_NET_WM_FULLSCREEN_MONITORS`, which lets a client choose the top, bottom, left and right monitor edges for a fullscreen window, and Mutter supports it. The script reads the monitor layout from Xinerama, picks the outermost monitors, sends that request, and then turns fullscreen on. It talks to libX11 directly through `ctypes`, so nothing needs installing.
- **Resolution:** Under Proton, Wine reports each monitor as a separate 1920x1080 display, so games never offer a wider mode. A Wine virtual desktop (`HKCU\Software\Wine\Explorer` `"Desktop"="Default"` plus `...\Explorer\Desktops` `"Default"="WIDTHxHEIGHT"`) puts the whole Wine session inside one window that the game sees as a single display of that size. `span-fullscreen.py` then stretches that window across your monitors.

## Troubleshooting

- **The Wine desktop opens small with a title bar.** The span script didn't find the window. Run `wmctrl -l` while it's open, check the title, then run `span-fullscreen.py "<title>"` by hand.
- **The game resets to a smaller resolution.** Make sure the virtual desktop is on (`enable-triple-wide --status <AppID>`) and that you turned it on while the game was fully closed.
- **The HUD or menus stretch across the side monitors.** Adjust FOV or UI scale in the game. This depends on the game.
- **Stopping the script:** to stop a waiting `span-fullscreen.py`, use its process ID (`pgrep -af span-fullscreen`, then `kill <pid>`). Don't use `pkill -f span-fullscreen`. Steam's launch wrapper has the launch option text in its command line, so that pattern also kills the game.

## Trademarks

Steam and Proton are trademarks of Valve Corporation. Elite Dangerous is a trademark of Frontier Developments plc. NVIDIA and GeForce are trademarks of NVIDIA Corporation. Ubuntu is a trademark of Canonical Ltd. GNOME is a trademark of the GNOME Foundation. All other trademarks belong to their owners. This project isn't affiliated with or endorsed by any of them.

## License

[MIT](LICENSE) © 2026 Dave Matta
