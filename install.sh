#!/bin/sh
set -e

SRC_DIR=$(cd "$(dirname "$0")" && pwd)
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
DATA_DIR="$HOME/.local/share/xampp-gui"

mkdir -p "$BIN_DIR" "$APP_DIR" "$DATA_DIR"
install -m 755 "$SRC_DIR/xampp_gui.py" "$BIN_DIR/xampp-gui"
install -m 644 "$SRC_DIR/assets/icon.png" "$DATA_DIR/icon.png"

cat > "$APP_DIR/xampp-gui.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=XAMPP Control Panel
Comment=Simple control panel for XAMPP on Linux
Exec=$BIN_DIR/xampp-gui
Icon=$DATA_DIR/icon.png
Terminal=false
Categories=Development;Database;
EOF
chmod 644 "$APP_DIR/xampp-gui.desktop"
update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true

echo "Installed to $BIN_DIR/xampp-gui"
echo "Run with: xampp-gui (make sure $BIN_DIR is in PATH)"
