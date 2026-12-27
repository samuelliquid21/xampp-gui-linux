# xampp-gui

A small control panel for XAMPP on Linux, written with Python and Tkinter.
Unofficial project, not affiliated with Apache Friends.
This project made by me cuz decided to make linuxers felt better with GUI

![screenshot](screenshot.png)

## What it does

- Shows status, PID, and ports for Apache, MySQL, and ProFTPD
- Start, stop, and restart modules (or all at once)
- Open phpMyAdmin, dashboard, config files, and an optional data folder
- Shows command output in a log panel

## Requirements

- XAMPP installed at `/opt/lampp` (or set `XAMPP_DIR` / change it in Settings)
- Python 3 with Tkinter (`python3-tk` on Debian/Ubuntu, `python3-tkinter` on Fedora)
- `pkexec` (polkit) or `sudo`
- `pgrep` and `xdg-open`

## Run

```sh
python3 xampp_gui.py
```

Or install it to `~/.local/bin` with a desktop menu entry:

```sh
./install.sh
xampp-gui
```

To remove the installed files:

```sh
./uninstall.sh
```

## Settings

Settings are saved in `~/.config/xampp-gui/config.ini`.
The XAMPP directory can also be set with the `XAMPP_DIR` environment variable.

## Notes

- XAMPP actions need root. The panel uses `pkexec` when available, so you may be
  asked for your password each time you click an action button.
- Starting MySQL stops the system `mariadb` service first if it is holding port 3306.
- Tested on Fedora with XAMPP for Linux 8.x.

## License

MIT
