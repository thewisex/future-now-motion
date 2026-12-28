#!/bin/sh
# Install FUTURE//NOW in the Kali applications menu and enable login autostart.
set -eu

APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP_SCRIPT="$APP_DIR/future_now.py"
VENV_PYTHON="$HOME/venv/bin/python"
if [ -x "$VENV_PYTHON" ]; then
    PYTHON="$VENV_PYTHON"
else
    PYTHON=$(command -v python3)
fi

APP_MENU_DIR="$HOME/.local/share/applications"
AUTOSTART_DIR="$HOME/.config/autostart"
mkdir -p "$APP_MENU_DIR" "$AUTOSTART_DIR"

# Paths in this project are emitted as quoted Exec arguments for desktop files.
cat > "$APP_MENU_DIR/future-now.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Version=1.0
Name=FUTURE//NOW
GenericName=Focus Dashboard
Comment=Animated countdown and focus dashboard
Exec="$PYTHON" "$APP_SCRIPT"
Path=$APP_DIR
Terminal=false
StartupNotify=true
Categories=Education;Utility;
DESKTOP

cat > "$AUTOSTART_DIR/future-now.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Version=1.0
Name=FUTURE//NOW
Comment=Start the FUTURE//NOW dashboard when you log in
Exec="$PYTHON" "$APP_SCRIPT"
Path=$APP_DIR
Terminal=false
X-GNOME-Autostart-enabled=true
DESKTOP

chmod 644 "$APP_MENU_DIR/future-now.desktop" "$AUTOSTART_DIR/future-now.desktop"
printf 'Installed Kali application menu entry:\n  %s\n' "$APP_MENU_DIR/future-now.desktop"
printf 'Enabled login autostart:\n  %s\n' "$AUTOSTART_DIR/future-now.desktop"
printf 'Using Python: %s\n' "$PYTHON"
printf 'FUTURE//NOW should appear in the Kali applications menu. Log out and back in to check autostart.\n'
