# FUTURE//NOW

FUTURE//NOW is a Pygame focus and study dashboard with an editable countdown, timed focus sessions, daily study totals, streaks, and motivational quotes. The main application lives in `future_vision_motion/`. An independent HTML prototype is also included.

## Project introduction

The desktop app combines a countdown to a user-selected target, daily/weekly progress cards, and a focus timer in a resizable animated window. It is a personal organizer, not a site blocker or study-verification system.

## What it does

- Shows a target countdown, date/time, motivational quote, and daily goal progress.
- Runs focus sessions with selectable durations of 15, 25, or 50 minutes.
- Pauses/resumes a session and records elapsed minutes when a session ends.
- Tracks daily minutes, a streak, recent activity, total focus time, and best day.
- Lets the user edit the target label, target date, start date, and daily hours goal.
- Persists settings and focus history in a local JSON file.

## Why it was developed

The project is intended to keep a study goal visible and make a short, timed work session easy to start and record.

## Objectives

- Keep a target milestone and countdown on screen.
- Encourage focused work through timed sessions and motivational prompts.
- Make daily and recent focus progress easy to review.
- Save focus totals and settings locally between launches.

## Key features

- Resizable animated Pygame dashboard; **F11** toggles fullscreen.
- Session lengths of 15, 25, or 50 minutes; 25 minutes is the default.
- Focus overlay with pause/resume, early end, completion chime when audio is available, and completion animation.
- Daily progress bar, last-seven-days chart, 14-day streak view, total focus, and best-day summary.
- Editable label, target date, start date, and daily goal (0.5–16 hours).
- Quotes can be changed manually and rotate automatically while not in a focus session.
- Kali/XDG desktop-menu and login-autostart installer, with a matching uninstaller.

## How it works

`future_vision_motion/future_now.py` draws the interface with Pygame and `pygame.freetype`. A timer advances during a focus session; completion records the selected duration, while ending early records whole elapsed minutes when at least one minute has passed. The app stores the current settings and daily minute log in `~/.local/share/future-now/settings.json`.

`future_vision_motion/f.html` is a separate browser mockup. It uses browser `localStorage`, has its own fixed 25-minute timer and state, and is not connected to the Pygame app or its JSON data.

## Real-world applications

Use the desktop dashboard as a personal study timer, checklist-free focus prompt, or countdown for another milestone. The user must start, pause, and end sessions; the app does not verify attention or prevent other applications from being used.

## Who can use it

Linux desktop users with Python 3, Pygame-CE, and a graphical session. The included menu/autostart scripts target the user's Kali/XDG desktop directories. The HTML prototype can be opened in a modern browser.

## Technology stack

- Python 3
- Pygame-CE (`pygame` and `pygame.freetype` Python modules)
- Python standard library: `array`, `datetime`, `json`, `math`, `random`, and `pathlib`
- Shell scripts and XDG `.desktop` entries for Kali/Linux menu and autostart integration
- HTML, CSS, JavaScript, and browser `localStorage` for the separate prototype

## System requirements

- Python 3 and a graphical Linux desktop session.
- Pygame-CE installed in the Python environment used to launch the app.
- Optional working audio output for the completion chime.
- A writable `~/.local/share/future-now/` directory for settings and focus history.
- XDG application/autostart directories for the optional installer.

## Installation

On Kali/Debian, prepare the Python environment used by the installer:

```bash
sudo apt update
sudo apt install -y python3 python3-venv git
python3 -m venv ~/venv
~/venv/bin/python -m pip install --upgrade pip pygame-ce
git clone https://github.com/thewisex/future-now-motion.git ~/future-now-motion
cd ~/future-now-motion/future_vision_motion
```

### Launch directly

```bash
~/venv/bin/python future_now.py
```

### Install the menu entry and login autostart

```bash
bash install_kali.sh
```

The installer creates `~/.local/share/applications/future-now.desktop` and `~/.config/autostart/future-now.desktop`. It uses `~/venv/bin/python` when present; otherwise it selects `python3` from `PATH`. Log out and back in to exercise the autostart entry.

To remove those two entries later:

```bash
bash uninstall_kali.sh
```

The uninstaller removes those named desktop/autostart entries only; it does not remove the source directory or saved settings.

## Getting started

Launch the program, select a session duration, and start a focus session with **BEGIN FOCUS**, Space, or Enter. Use **Settings** to set a meaningful date and daily goal.

## Step-by-step usage

1. Start `future_now.py`.
2. Select **Settings** or press **S** to edit the label, target date, start date, and daily hours goal.
3. Enter target/start dates in `YYYY-MM-DD` form; the start date must be before the target.
4. Choose 15, 25, or 50 minutes using the duration selector or keys **1**, **2**, and **3**.
5. Select **BEGIN FOCUS**, or press Space/Enter to start.
6. During the overlay, press Space or **P** to pause/resume.
7. Press **Esc** or choose **END** to stop early; whole elapsed minutes are added to today's total if at least one minute passed.
8. Allow the timer to finish to record the full selected duration and show the completion feedback.
9. Press Enter or choose **CLOSE** after completion to return to the dashboard.
10. Press **N** or select **NEW QUOTE** to change the quote. The quote also rotates automatically outside a focus session.
11. Press **F11** to toggle fullscreen from the dashboard. Press **Esc** when not in a focus session to exit.

The optional `--settings` argument opens the settings panel at startup:

```bash
~/venv/bin/python future_now.py --settings
```

## Practical examples

- Select **1** for a 15-minute session, then pause with Space if interrupted.
- Complete a 25-minute session and check the new daily total and streak on the dashboard.
- Set a custom label and target date for a personal milestone; verify exam dates independently before using them.
- Open `f.html` in a browser to view the independent HTML mockup and its separate 25-minute timer.

## Project structure

```text
future-now-motion/
├── README.md
└── future_vision_motion/
    ├── future_now.py       # Main Pygame dashboard and focus timer
    ├── install_kali.sh     # XDG application entry and login autostart
    ├── uninstall_kali.sh   # Removes those two named entries
    ├── README.txt          # Existing quick-start/keyboard reference
    └── f.html              # Independent browser mockup
```

## Configuration

- Use the Settings panel to change the label, target date, start date, and daily goal.
- Defaults in `future_now.py` are label `GATE 2027`, target `2027-02-06`, today's start date, an 8-hour daily goal, and a 25-minute focus session.
- Stored state is at `~/.local/share/future-now/settings.json`; it includes the date/goal settings, selected duration, quote selection, daily minute log, and legacy totals.
- `f.html` uses a separate `futureNow` key in that browser's local storage. Its target is changed with the **TARGET DATE** button.

The source default date is not a live schedule lookup; verify the current official date and edit it in Settings if needed.

## Troubleshooting

- **`No module named pygame`:** Install `pygame-ce` in the same interpreter used to launch the program. The `~/venv` path above is preferred by the installer.
- **Window fails to open:** Start it from a graphical session with a working display.
- **No completion sound:** The app continues if Pygame audio initialization is unavailable; check audio output if a chime is desired.
- **Settings or totals do not persist:** Check write access to `~/.local/share/future-now/`. Save exceptions are suppressed by the current source, so errors may not be shown.
- **Autostart does not run:** Check `~/.config/autostart/future-now.desktop` and confirm its interpreter path exists. The installer uses a fixed `~/venv/bin/python` when present.
- **Uninstall leaves settings:** This is expected; the uninstaller removes menu/autostart entries, not `~/.local/share/future-now/settings.json`.

## Security considerations

The Pygame app stores study dates, session minutes, selected target, and progress locally as unencrypted JSON. The HTML mockup stores separate progress in browser local storage and loads the Inter font from Google Fonts, which requires an external font request when online. Do not put sensitive notes in these stores; protect the operating-system account and backups. No credentials or private keys were found in the repository's Git history during this documentation update.

## Current limitations

- Focus tracking is based on the app's timer and user actions; it does not measure attention or enforce blocking.
- Ending early records whole elapsed minutes; interrupted sessions may therefore be rounded down.
- The target date is a local default, not synchronized with an official exam schedule.
- State is stored locally, without accounts, synchronization, or encrypted storage.
- The HTML prototype and Pygame program do not share data or configuration.
- No automatic daily reset or cloud backup is included.

## Future roadmap

No roadmap is published. Suggestions can be filed as issues; they are not commitments.

## Contributing

Use synthetic target dates and focus totals in screenshots and bug reports. Include Python/Pygame versions, desktop environment, reproduction steps, and sanitized errors. Do not attach the local `settings.json`.

## License

No `LICENSE` file is present. Do not assume permission to redistribute or modify this code; obtain permission from the applicable copyright holder.

## Author and maintainer

Maintainer: [thewisex](https://github.com/thewisex). See repository history for recorded changes.
