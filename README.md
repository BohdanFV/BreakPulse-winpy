# PC Balance Break Timer

**A lightweight Windows break reminder with a click-through overlay for healthier PC work.**

PC Balance Break Timer is a small Python automation tool for Windows that tracks active keyboard/mouse time, shows a compact always-on-top status window, and displays a large click-through warning when it is time to rest.

It is designed for people who spend long hours at a computer: developers, designers, students, freelancers, office workers, editors, gamers, and anyone who wants a simple reminder to pause before fatigue builds up.

![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-standard%20library-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

## What it does

- Tracks active PC usage using Windows idle detection.
- Treats keyboard/mouse inactivity as rest.
- Accumulates work load while you are active.
- Reduces accumulated load during rest.
- Shows a compact information overlay with current mode, accumulated load, continuous active time, and estimated rest needed.
- Shows a large center-screen warning when limits are exceeded.
- Keeps overlays click-through so you can interact with windows underneath.
- Plays an alert sound when a warning appears.
- Saves timer state between launches.
- Uses only the Python standard library.

## Languages

The user interface supports English, Ukrainian, and Russian.

- [Українська документація](README.uk.md)
- [Русская документация](README.ru.md)

## Requirements

- Windows 10 or Windows 11
- Python 3.10 or newer
- No external Python packages

## Quick start

1. Install Python and enable **Add python.exe to PATH**.
2. Download or clone this repository.
3. Run:

```bat
run_timer.bat
```

For debugging, run:

```bat
run_timer_console.bat
```

## Install to Windows startup

To start the timer automatically when Windows starts:

```bat
install_autostart.bat
```

To remove it from startup:

```bat
uninstall_autostart.bat
```

More details: [Windows autostart guide](docs/windows-autostart.md)

## Configuration

All important settings are at the top of:

```text
src/pc_balance_break_timer.py
```

Main timer settings:

```python
IDLE_AFTER_SECONDS = 60
WORK_LIMIT_SECONDS = 50 * 60
HARD_CONTINUOUS_LIMIT_SECONDS = 90 * 60
REST_COEFFICIENT = 3.5
ALERT_REPEAT_SECONDS = 90
```

User interface language:

```python
UI_LANGUAGE = "en"  # "en", "uk", "ru"
```

Information window style:

```python
INFO_WINDOW_BG_COLOR = "black"
INFO_WINDOW_TEXT_COLOR = "white"
INFO_WINDOW_ALPHA = 0.78
INFO_FONT_FAMILY = "Segoe UI"
INFO_FONT_SIZE = 11
INFO_FONT_WEIGHT = "normal"
```

Center warning style:

```python
CENTER_WARNING_FONT_FAMILY = "Arial"
CENTER_WARNING_FONT_SIZE = 46
CENTER_WARNING_TEXT_COLOR = "#ff0000"
CENTER_WARNING_TEXT_ALPHA = 0.70
CENTER_WARNING_SHADOW_ENABLED = True
```

Custom WAV sound:

```python
CUSTOM_ALERT_WAV = "assets/my_alert.wav"
```

For best compatibility, use `.wav` files.

## Maximum performance settings

For the lowest CPU usage, use these settings:

```python
UPDATE_INTERVAL_MS = 1500
CENTER_WARNING_SHADOW_ENABLED = False
CENTER_WARNING_TEXT_ALPHA = 1.0
CENTER_WARNING_USE_SIMPLE_TEXT = True
USE_HITTEST_SUBCLASS_FALLBACK = False
CLICK_THROUGH_REAPPLY_EVERY_UPDATE = False
AUDIO_WARMUP_ENABLED = False
STATE_SAVE_INTERVAL_SECONDS = 60
```

## Quick testing settings

If you want to test warnings quickly, temporarily use:

```python
IDLE_AFTER_SECONDS = 10
WORK_LIMIT_SECONDS = 0.5 * 60
HARD_CONTINUOUS_LIMIT_SECONDS = 1 * 60
ALERT_REPEAT_SECONDS = 5
```

## Project structure

```text
pc-balance-break-timer/
├─ src/pc_balance_break_timer.py
├─ assets/.gitkeep
├─ data/.gitkeep
├─ docs/windows-autostart.md
├─ docs/configuration.md
├─ docs/portfolio-description.md
├─ run_timer.bat
├─ run_timer_console.bat
├─ install_autostart.bat
├─ uninstall_autostart.bat
├─ requirements.txt
├─ README.md
├─ README.uk.md
├─ README.ru.md
├─ LICENSE
└─ .gitignore
```

## Notes about CPU usage

The app is intentionally conservative: the main timer updates once per second by default, JSON state is not written every second, warning overlays are not redrawn if the warning text has not changed, and expensive Python-level hit-test hooks are disabled by default.

Transparent always-on-top overlays are more complex than normal windows. If you enable shadows, alpha transparency, frequent refreshes, or hit-test fallback, CPU usage may increase on some Windows systems.

## GitHub topics

```text
windows, python, tkinter, ctypes, productivity, automation, break-reminder, overlay, click-through, health, ergonomics, time-tracker, focus, work-life-balance
```

## License

MIT License. See [LICENSE](LICENSE).
