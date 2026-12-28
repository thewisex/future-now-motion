#!/bin/sh
# Remove FUTURE//NOW's Kali menu entry and login autostart entry.
set -eu
rm -f "$HOME/.local/share/applications/future-now.desktop" \
      "$HOME/.config/autostart/future-now.desktop"
printf 'Removed FUTURE//NOW application menu and autostart entries.\n'
