FUTURE//NOW — Kali Linux focus dashboard
========================================

Install it in Kali's Applications menu and start it automatically after login:

  source ~/venv/bin/activate
  python3 -m pip install pygame-ce   # only if pygame-ce is not installed yet
  ./install_kali.sh

The installer creates a normal Kali/XDG application launcher in
~/.local/share/applications and a login autostart entry in ~/.config/autostart.
The launcher uses ~/venv/bin/python when available, so pygame-ce installed in
that virtual environment is used. It falls back to python3 otherwise.

After installation, find “FUTURE//NOW” in Kali's Applications menu. The
application starts when your desktop session logs in. Log out and back in to
start it automatically the first time. No separate app menu is needed.

To remove the menu entry and autostart setting:

  ./uninstall_kali.sh

To launch directly:

  source ~/venv/bin/activate
  python3 future_now.py

Dashboard keyboard controls
---------------------------
SPACE / ENTER  Start focus session
1 / 2 / 3      Select 15 / 25 / 50 minute focus duration
N              Next quote
S              Settings
F11            Toggle fullscreen
ESC            Exit (or exit fullscreen/focus overlay as applicable)

Settings and focus history are stored in ~/.local/share/future-now/settings.json.
The dashboard is drawn with pygame and does not require the separate f.html page.
