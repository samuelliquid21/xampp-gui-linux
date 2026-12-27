#!/bin/sh
rm -f "$HOME/.local/bin/xampp-gui"
rm -f "$HOME/.local/share/applications/xampp-gui.desktop"
rm -f "$HOME/.local/share/xampp-gui/icon.png"
rmdir "$HOME/.local/share/xampp-gui" 2>/dev/null || true
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
echo "Removed xampp-gui."
echo "Settings are kept in ${XDG_CONFIG_HOME:-$HOME/.config}/xampp-gui/config.ini"
