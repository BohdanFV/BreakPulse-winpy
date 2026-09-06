"""
PC Balance Break Timer

A small Windows-only productivity/health automation tool that tracks active PC usage,
shows a lightweight always-on-top status overlay, and displays a click-through break
warning when it is time to rest.

The app uses only the Python standard library:
- tkinter for overlays
- ctypes for Windows idle/click-through behavior
- winsound/wave for alert playback
"""

from __future__ import annotations

import atexit
import ctypes
import json
import math
import os
import struct
import time
import wave
from ctypes import wintypes
from pathlib import Path
import tkinter as tk

if os.name != "nt":
    raise SystemExit("PC Balance Break Timer works on Windows only.")

import winsound  # noqa: E402  # Windows-only module

APP_NAME = "PC Balance Break Timer"
APP_VERSION = "1.1.0"


# =============================================================================
# TIMER SETTINGS
# =============================================================================

# After this many seconds without mouse/keyboard input, the app treats the time as rest.
# Default: 30 seconds.
IDLE_AFTER_SECONDS = 30

# Accumulated active load before the soft warning appears. Default: 30 minutes.
WORK_LIMIT_SECONDS = 30 * 60

# Maximum continuous active time before the hard warning appears. Default: 60 minutes.
HARD_CONTINUOUS_LIMIT_SECONDS = 60 * 60

# Rest decreases accumulated load faster than real time.
# Example: 50 minutes of work / 2 ≈ 25 minutes of rest to reset the load.
REST_COEFFICIENT = 2

# Do not replay the alert sound more often than this.
ALERT_REPEAT_SECONDS = 60

# Hide the warning and stop sound immediately when the user becomes idle/resting.
SHOW_WARNING_ONLY_WHILE_ACTIVE = True
STOP_SOUND_WHEN_WARNING_HIDDEN = True

# Main loop update interval. 1000 ms is enough for a timer and keeps CPU usage low.
UPDATE_INTERVAL_MS = 1000

# Write JSON state periodically only when this value is greater than zero.
# Set to 0 to completely disable periodic state saving.
STATE_SAVE_INTERVAL_SECONDS = 600


# =============================================================================
# LANGUAGE / TEXT SETTINGS
# =============================================================================

# Available: "en", "uk", "ru".
UI_LANGUAGE = "en"

MESSAGES = {
    "en": {
        "work": "Work",
        "rest": "Rest",
        "load": "Load",
        "continuous": "Continuous",
        "reset_hint": "To reset: about {time} of rest",
        "break_warning": "⚠ Time for a break",
        "hard_warning": "⛔ Too long without a proper break",
        "break_warning_simple": "TIME FOR A BREAK",
        "hard_warning_simple": "TOO LONG WITHOUT A PROPER BREAK",
    },
    "uk": {
        "work": "Робота",
        "rest": "Відпочинок",
        "load": "Навантаження",
        "continuous": "Безперервно",
        "reset_hint": "Щоб обнулити: приблизно {time} відпочинку",
        "break_warning": "⚠ Час зробити перерву",
        "hard_warning": "⛔ Занадто довго без нормальної перерви",
        "break_warning_simple": "ЧАС ЗРОБИТИ ПЕРЕРВУ",
        "hard_warning_simple": "ЗАНАДТО ДОВГО БЕЗ НОРМАЛЬНОЇ ПЕРЕРВИ",
    },
    "ru": {
        "work": "Работа",
        "rest": "Отдых",
        "load": "Нагрузка",
        "continuous": "Непрерывно",
        "reset_hint": "Чтобы обнулить: примерно {time} отдыха",
        "break_warning": "⚠ Пора сделать перерыв",
        "hard_warning": "⛔ Слишком долго без нормальной перерыва",
        "break_warning_simple": "ПОРА СДЕЛАТЬ ПЕРЕРЫВ",
        "hard_warning_simple": "СЛИШКОМ ДОЛГО БЕЗ НОРМАЛЬНОЙ ПЕРЕРЫВА",
    },
}


def t(key: str, **kwargs) -> str:
    language = UI_LANGUAGE if UI_LANGUAGE in MESSAGES else "en"
    value = MESSAGES[language][key]
    return value.format(**kwargs) if kwargs else value


# =============================================================================
# INFO WINDOW SETTINGS
# =============================================================================

INFO_WINDOW_WIDTH = 370
INFO_WINDOW_HEIGHT = 120
INFO_WINDOW_X_OFFSET = 25
INFO_WINDOW_Y = 70

# 1.0 = opaque, 0.5 = very transparent.
INFO_WINDOW_ALPHA = 0.78

INFO_WINDOW_BG_COLOR = "black"
INFO_WINDOW_TEXT_COLOR = "white"

INFO_FONT_FAMILY = "Segoe UI"
INFO_FONT_SIZE = 11
INFO_FONT_WEIGHT = "normal"  # "normal" / "bold"

# True = the overlay is visible but does not capture mouse clicks, selection or scroll.
INFO_WINDOW_CLICK_THROUGH = True


# =============================================================================
# CENTER WARNING SETTINGS
# =============================================================================

# This technical color becomes fully transparent. Do not use the same color for text/shadow.
CENTER_TRANSPARENT_COLOR = "#00ff01"

# Set True if warning symbols ⚠ / ⛔ do not display correctly on your Windows setup.
CENTER_WARNING_USE_SIMPLE_TEXT = False

CENTER_WARNING_FONT_FAMILY = "Arial"
CENTER_WARNING_FONT_SIZE = 46
CENTER_WARNING_FONT_WEIGHT = "bold"  # "normal" / "bold"
CENTER_WARNING_TEXT_COLOR = "#ff0000"
CENTER_WARNING_TEXT_ALPHA = 0.70
CENTER_WARNING_PADDING = 12

CENTER_WARNING_SHADOW_ENABLED = True
CENTER_WARNING_SHADOW_COLOR = "#330000"
CENTER_WARNING_SHADOW_ALPHA = 0.45
CENTER_WARNING_SHADOW_OFFSET_X = 4
CENTER_WARNING_SHADOW_OFFSET_Y = 4

# True = the warning is visible but does not capture mouse clicks, selection or scroll.
CENTER_WARNING_CLICK_THROUGH = True

# Warning windows are shown only when needed and hidden with withdraw().
# To keep CPU usage low, click-through is applied only when the warning is shown
# or when its text changes, not every second.
# A single delayed reapply is enough for Windows/Tkinter to finish mapping the window.
# No repeated Python mouse-message hooks are used.
WARNING_CLICK_THROUGH_REAPPLY_DELAY_MS = 80

# Resource-saving click-through mode.
# False = use only native extended window styles. This is much lighter.
# True = additionally hook Windows hit-test messages with a Python callback.
# Keep False unless click-through does not work on your specific Windows setup,
# because the callback can increase CPU usage while the mouse moves over overlays.
USE_HITTEST_SUBCLASS_FALLBACK = False

# Apply mouse-transparent style not only to the top-level Tk window,
# but also to child HWNDs if Tk creates them. This is cheap and helps avoid
# the overlay blocking text selection underneath it.
APPLY_CLICK_THROUGH_TO_CHILD_WINDOWS = True

# Tkinter may change/recreate native HWND handles after showing a window.
# Reapplying the Windows styles keeps click-through stable.
CLICK_THROUGH_REAPPLY_EVERY_UPDATE = False
CLICK_THROUGH_REFRESH_SECONDS = 30


# =============================================================================
# SOUND SETTINGS
# =============================================================================

# Optional custom WAV file.
# Examples:
# CUSTOM_ALERT_WAV = "assets/my_alert.wav"
# CUSTOM_ALERT_WAV = r"C:\Sounds\alert.wav"
# Leave empty to use the generated built-in alert.
CUSTOM_ALERT_WAV = "assets/wefgf-warning-423632.wav"

# Some audio devices sleep and may miss the first milliseconds of a sound.
# The silent warm-up helps with that, but it is synchronous. Disable it if you
# want the absolute minimum CPU/disk work during alerts.
AUDIO_WARMUP_ENABLED = True
AUDIO_WARMUP_INTERVAL_SECONDS = 180


# =============================================================================
# FILE PATHS
# =============================================================================

SCRIPT_PATH = Path(__file__).resolve()

# Works both inside a GitHub project (src/pc_balance_break_timer.py)
# and as a single standalone .py file.
PROJECT_DIR = (
    SCRIPT_PATH.parents[1]
    if SCRIPT_PATH.parent.name.lower() == "src"
    else SCRIPT_PATH.parent
)

DATA_DIR = PROJECT_DIR / "data"
ASSETS_DIR = PROJECT_DIR / "assets"

DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)

SAVE_FILE = DATA_DIR / "pc_balance_timer_state.json"
DEFAULT_ALERT_WAV = DATA_DIR / "pc_balance_timer_alert.wav"
SILENCE_WAV = DATA_DIR / "pc_balance_timer_silence.wav"


# =============================================================================
# WINDOWS API CONSTANTS / HELPERS
# =============================================================================

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

try:
    # Helps with correct positioning on high-DPI screens.
    user32.SetProcessDPIAware()
except Exception:
    pass

GWL_EXSTYLE = -20
GWL_WNDPROC = -4
GA_ROOT = 2

WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOOLWINDOW = 0x00000080

LWA_COLORKEY = 0x00000001
LWA_ALPHA = 0x00000002

SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040
HWND_TOPMOST = wintypes.HWND(-1)

WM_NCHITTEST = 0x0084
HTTRANSPARENT = -1

# Windows session/power messages.
WM_QUERYENDSESSION = 0x0011
WM_ENDSESSION = 0x0016
WM_POWERBROADCAST = 0x0218

# Power broadcast event values.
PBT_APMSUSPEND = 0x0004
PBT_APMRESUMEAUTOMATIC = 0x0012
PBT_APMRESUMESUSPEND = 0x0007

LONG_PTR = (
    ctypes.c_longlong
    if ctypes.sizeof(ctypes.c_void_p) == 8
    else ctypes.c_long
)

WNDPROC = ctypes.WINFUNCTYPE(
    ctypes.c_long,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
)

GetWindowLongPtr = (
    user32.GetWindowLongPtrW
    if ctypes.sizeof(ctypes.c_void_p) == 8
    else user32.GetWindowLongW
)

SetWindowLongPtr = (
    user32.SetWindowLongPtrW
    if ctypes.sizeof(ctypes.c_void_p) == 8
    else user32.SetWindowLongW
)

GetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int]
GetWindowLongPtr.restype = LONG_PTR

SetWindowLongPtr.argtypes = [
    wintypes.HWND,
    ctypes.c_int,
    LONG_PTR,
]
SetWindowLongPtr.restype = LONG_PTR


_original_wndprocs: dict[int, int] = {}
_passthrough_wndprocs: dict[int, WNDPROC] = {}

_system_original_wndprocs: dict[int, int] = {}
_system_wndprocs: dict[int, WNDPROC] = {}


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwTime", wintypes.DWORD),
    ]


def get_idle_seconds() -> float:
    """Return seconds since the last keyboard/mouse input."""
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)

    if not user32.GetLastInputInfo(ctypes.byref(lii)):
        return 0.0

    tick_count = kernel32.GetTickCount()
    idle_ms = (tick_count - lii.dwTime) & 0xFFFFFFFF
    return idle_ms / 1000.0


def _hex_to_colorref(hex_color: str) -> int:
    """Convert '#rrggbb' to Windows COLORREF: 0x00bbggrr."""
    value = hex_color.strip()

    if value.startswith("#"):
        value = value[1:]

    if len(value) != 6:
        return 0

    r = int(value[0:2], 16)
    g = int(value[2:4], 16)
    b = int(value[4:6], 16)

    return r | (g << 8) | (b << 16)


def _alpha_to_byte(alpha: float) -> int:
    return max(0, min(255, int(alpha * 255)))


def _get_root_hwnd(widget: tk.Misc) -> wintypes.HWND | None:
    """Get the native top-level HWND for a Tkinter window."""
    try:
        # Do not call update_idletasks here. This function can be called from
        # the main loop; forcing Tk to flush layout work can cost CPU.
        hwnd = wintypes.HWND(int(widget.winfo_id()))
        root_hwnd = user32.GetAncestor(hwnd, GA_ROOT)

        return wintypes.HWND(root_hwnd) if root_hwnd else hwnd

    except Exception:
        return None


def _hwnd_int(hwnd: wintypes.HWND | int) -> int:
    return int(hwnd.value if hasattr(hwnd, "value") else hwnd)


def _enum_child_hwnds(parent_hwnd: wintypes.HWND) -> list[wintypes.HWND]:
    """Return child HWNDs for a native window. Used rarely, only when applying styles."""
    result: list[wintypes.HWND] = []

    try:
        enum_proc_type = ctypes.WINFUNCTYPE(
            wintypes.BOOL,
            wintypes.HWND,
            wintypes.LPARAM,
        )

        @enum_proc_type
        def enum_proc(child_hwnd, _lparam):
            if child_hwnd:
                result.append(wintypes.HWND(child_hwnd))

            return True

        user32.EnumChildWindows(parent_hwnd, enum_proc, 0)

    except Exception:
        pass

    return result


def _subclass_hittest_transparent(hwnd: wintypes.HWND) -> None:
    """Make a native window answer HTTRANSPARENT during hit testing."""
    hwnd_int = _hwnd_int(hwnd)

    if not hwnd_int or hwnd_int in _passthrough_wndprocs:
        return

    try:
        old_proc = GetWindowLongPtr(hwnd, GWL_WNDPROC)

        if not old_proc:
            return

        def proc(h, msg, w_param, l_param, _hwnd_int=hwnd_int):
            if msg == WM_NCHITTEST:
                return HTTRANSPARENT

            old = _original_wndprocs.get(_hwnd_int)

            if old:
                return user32.CallWindowProcW(
                    old,
                    h,
                    msg,
                    w_param,
                    l_param,
                )

            return 0

        new_proc = WNDPROC(proc)

        _original_wndprocs[hwnd_int] = old_proc
        _passthrough_wndprocs[hwnd_int] = new_proc

        SetWindowLongPtr(
            hwnd,
            GWL_WNDPROC,
            LONG_PTR(ctypes.cast(new_proc, ctypes.c_void_p).value),
        )

    except Exception:
        pass


def _apply_passthrough_styles_to_hwnd(
    hwnd: wintypes.HWND,
    *,
    enabled: bool,
    is_top_level: bool,
    transparent_color: str | None = None,
    alpha: float = 1.0,
) -> None:
    """Apply lightweight native styles to one HWND without forcing a Tk redraw."""
    try:
        style = GetWindowLongPtr(hwnd, GWL_EXSTYLE)

        if is_top_level:
            style |= WS_EX_LAYERED | WS_EX_TOOLWINDOW

        if enabled:
            style |= WS_EX_TRANSPARENT | WS_EX_NOACTIVATE
        else:
            style &= ~WS_EX_TRANSPARENT
            style &= ~WS_EX_NOACTIVATE

        SetWindowLongPtr(
            hwnd,
            GWL_EXSTYLE,
            LONG_PTR(style),
        )

        if is_top_level:
            flags = LWA_ALPHA
            color_key = 0

            if transparent_color:
                flags |= LWA_COLORKEY
                color_key = _hex_to_colorref(transparent_color)

            user32.SetLayeredWindowAttributes(
                hwnd,
                wintypes.COLORREF(color_key),
                wintypes.BYTE(_alpha_to_byte(alpha)),
                wintypes.DWORD(flags),
            )

            user32.SetWindowPos(
                hwnd,
                HWND_TOPMOST,
                0,
                0,
                0,
                0,
                SWP_NOMOVE
                | SWP_NOSIZE
                | SWP_NOACTIVATE
                | SWP_FRAMECHANGED
                | SWP_SHOWWINDOW,
            )

    except Exception:
        pass


def make_window_click_through(
    widget: tk.Misc,
    *,
    enabled: bool,
    transparent_color: str | None = None,
    alpha: float = 1.0,
) -> None:
    """Make a Tkinter window visible but transparent for mouse input.

    CPU note:
    The default path uses only Windows extended styles. The older fallback that
    subclasses WM_NCHITTEST is disabled by default because it can consume CPU
    while the mouse moves over the overlay, especially when a warning is shown.
    """
    root_hwnd = _get_root_hwnd(widget)

    if not root_hwnd:
        return

    _apply_passthrough_styles_to_hwnd(
        root_hwnd,
        enabled=enabled,
        is_top_level=True,
        transparent_color=transparent_color,
        alpha=alpha,
    )

    child_hwnds: list[wintypes.HWND] = []

    if APPLY_CLICK_THROUGH_TO_CHILD_WINDOWS:
        child_hwnds = _enum_child_hwnds(root_hwnd)

        for child_hwnd in child_hwnds:
            _apply_passthrough_styles_to_hwnd(
                child_hwnd,
                enabled=enabled,
                is_top_level=False,
            )

    if enabled and USE_HITTEST_SUBCLASS_FALLBACK:
        # Optional compatibility fallback. Disabled by default for CPU efficiency.
        _subclass_hittest_transparent(root_hwnd)

        for child_hwnd in child_hwnds:
            _subclass_hittest_transparent(child_hwnd)


def make_warning_window_click_through(
    widget: tk.Misc,
    *,
    enabled: bool,
) -> None:
    """Make the warning top-level window click-through with minimal CPU cost.

    Important details:
    - This function changes ONLY the top-level HWND of the warning window.
    - It does NOT touch child HWNDs/labels, because applying transparent styles to
      Tk child windows can make the warning text disappear on some Windows setups.
    - It does NOT call SetLayeredWindowAttributes(), because Tkinter already manages
      '-transparentcolor' and '-alpha'. Replacing that through ctypes can show the
      technical green background instead of the transparent text.
    - It does NOT use WM_NCHITTEST subclassing by default, because that Python callback
      can increase CPU usage while the mouse moves over the overlay.
    """
    root_hwnd = _get_root_hwnd(widget)

    if not root_hwnd:
        return

    try:
        style = GetWindowLongPtr(root_hwnd, GWL_EXSTYLE)
        style |= WS_EX_TOOLWINDOW

        if enabled:
            style |= WS_EX_TRANSPARENT | WS_EX_NOACTIVATE
        else:
            style &= ~WS_EX_TRANSPARENT
            style &= ~WS_EX_NOACTIVATE

        SetWindowLongPtr(
            root_hwnd,
            GWL_EXSTYLE,
            LONG_PTR(style),
        )

        # Keep the overlay topmost without forcing a show operation.
        # SWP_SHOWWINDOW is intentionally not used here: if a delayed reapply happens
        # after hide_center_warning(), SWP_SHOWWINDOW could make an empty window visible.
        user32.SetWindowPos(
            root_hwnd,
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE
            | SWP_NOSIZE
            | SWP_NOACTIVATE
            | SWP_FRAMECHANGED,
        )

    except Exception:
        pass

    if enabled and USE_HITTEST_SUBCLASS_FALLBACK:
        # Optional compatibility fallback. Keep it False for low CPU usage.
        _subclass_hittest_transparent(root_hwnd)


# =============================================================================
# SOUND
# =============================================================================


def resolve_path(path_or_name: str) -> Path | None:
    if not path_or_name:
        return None

    path = Path(path_or_name)

    if path.is_absolute():
        return path

    return PROJECT_DIR / path


def get_alert_wav_path() -> Path:
    custom_path = resolve_path(CUSTOM_ALERT_WAV)

    if custom_path and custom_path.exists():
        return custom_path

    return DEFAULT_ALERT_WAV


def create_wav_file(
    path: Path,
    sequence: list[tuple[int | None, float, float]],
) -> None:
    """Create a simple mono WAV file from frequency/duration/volume tuples."""
    sample_rate = 44100
    frames: list[bytes] = []

    for frequency, duration, volume in sequence:
        total = int(sample_rate * duration)

        for i in range(total):
            if frequency is None:
                value = 0
            else:
                value = int(
                    32767
                    * volume
                    * math.sin(
                        2
                        * math.pi
                        * frequency
                        * i
                        / sample_rate
                    )
                )

            frames.append(struct.pack("<h", value))

    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(b"".join(frames))


def ensure_sound_files() -> None:
    if not DEFAULT_ALERT_WAV.exists():
        create_wav_file(
            DEFAULT_ALERT_WAV,
            [
                (880, 0.25, 0.75),
                (None, 0.08, 0),
                (660, 0.25, 0.75),
                (None, 0.08, 0),
                (880, 0.35, 0.85),
            ],
        )

    if not SILENCE_WAV.exists():
        create_wav_file(
            SILENCE_WAV,
            [(None, 0.15, 0)],
        )


def play_silence_sync() -> None:
    try:
        winsound.PlaySound(
            str(SILENCE_WAV),
            winsound.SND_FILENAME
            | winsound.SND_SYNC
            | winsound.SND_NODEFAULT,
        )

    except Exception:
        pass


def play_alert() -> None:
    try:
        if AUDIO_WARMUP_ENABLED:
            play_silence_sync()

        winsound.PlaySound(
            str(get_alert_wav_path()),
            winsound.SND_FILENAME
            | winsound.SND_ASYNC
            | winsound.SND_NODEFAULT,
        )

    except Exception:
        try:
            winsound.MessageBeep(
                winsound.MB_ICONEXCLAMATION,
            )
        except Exception:
            pass


def stop_alert_sound() -> None:
    try:
        winsound.PlaySound(
            None,
            getattr(winsound, "SND_PURGE", 0),
        )
        return

    except Exception:
        pass

    try:
        winsound.PlaySound(None, 0)
    except Exception:
        pass


# =============================================================================
# STATE
# =============================================================================


def default_state() -> dict[str, float | str]:
    now = time.time()

    return {
        "load_seconds": 0.0,
        "continuous_seconds": 0.0,
        "last_ts": now,
        "last_alert": 0.0,
        "last_audio_warm": 0.0,

        # running = normal application operation
        # sleeping = Windows put the computer into sleep/hibernate
        # shutdown = Windows was shutting down/restarting
        "session_status": "running",

        # Used to mark the start of a sleep period.
        "sleep_start_ts": 0.0,
    }


def load_state() -> dict[str, float | str]:
    if not SAVE_FILE.exists():
        return default_state()

    try:
        with SAVE_FILE.open(
            "r",
            encoding="utf-8",
        ) as file:
            loaded = json.load(file)

        if not isinstance(loaded, dict):
            return default_state()

        state = default_state()

        # Keep only known values and validate basic types.
        for key in (
            "load_seconds",
            "continuous_seconds",
            "last_ts",
            "last_alert",
            "last_audio_warm",
            "sleep_start_ts",
        ):
            value = loaded.get(key)

            if isinstance(value, (int, float)):
                state[key] = float(value)

        session_status = loaded.get("session_status")

        if session_status in (
            "running",
            "sleeping",
            "shutdown",
        ):
            state["session_status"] = session_status

        return state

    except Exception:
        return default_state()


def save_state(state: dict[str, float | str]) -> None:
    """Atomically save current timer state to persistent storage."""
    temp_file = SAVE_FILE.with_suffix(".tmp")

    try:
        with temp_file.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                state,
                file,
                ensure_ascii=False,
                indent=2,
            )

            # Flush Python's buffered data before replacing the old state file.
            file.flush()

        temp_file.replace(SAVE_FILE)

    except Exception:
        try:
            if temp_file.exists():
                temp_file.unlink()
        except Exception:
            pass


def fmt_time(seconds: float) -> str:
    seconds_int = max(
        0,
        int(seconds),
    )

    minutes, seconds_int = divmod(
        seconds_int,
        60,
    )

    hours, minutes = divmod(
        minutes,
        60,
    )

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{seconds_int:02d}"

    return f"{minutes:02d}:{seconds_int:02d}"


def apply_rest_seconds(
    state: dict[str, float | str],
    rest_seconds: float,
) -> None:
    """Subtract rest from accumulated load without allowing negative load."""
    if rest_seconds <= 0:
        return

    load = float(state["load_seconds"])

    load -= rest_seconds * REST_COEFFICIENT

    state["load_seconds"] = max(
        0.0,
        load,
    )

    # Any real break long enough to reach this path ends continuous work.
    state["continuous_seconds"] = 0.0


def process_saved_system_rest(
    state: dict[str, float | str],
) -> None:
    """Account for time spent in sleep or shutdown since the last persistent save."""
    status = state.get("session_status")

    if status not in (
        "sleeping",
        "shutdown",
    ):
        # A normal running state means the application was not closed by
        # the Windows power/session manager, so do not invent rest time.
        state["last_ts"] = time.time()
        return

    now = time.time()
    last_ts = float(state.get("last_ts", now))

    elapsed = now - last_ts

    # Clock changes backwards should never create negative rest.
    if elapsed < 0:
        elapsed = 0.0

    apply_rest_seconds(
        state,
        elapsed,
    )

    state["continuous_seconds"] = 0.0
    state["last_ts"] = now
    state["session_status"] = "running"
    state["sleep_start_ts"] = 0.0

    # This is an event-based save, not a periodic save.
    # It preserves the corrected load immediately after wake/start.
    save_state(state)


def advance_state_before_transition(
    state: dict[str, float | str],
) -> None:
    """Account for the small active/rest interval since the last main-loop update."""
    now = time.time()
    previous_ts = float(state.get("last_ts", now))

    delta = now - previous_ts

    if delta < 0:
        delta = 0.0

    # System transitions normally occur shortly after the last loop iteration.
    # Keep the safety limit for this normal in-memory interval only.
    if delta > 300:
        delta = 300

    idle_seconds = get_idle_seconds()
    is_active = idle_seconds < IDLE_AFTER_SECONDS

    if is_active:
        state["load_seconds"] = float(state["load_seconds"]) + delta
        state["continuous_seconds"] = (
            float(state["continuous_seconds"]) + delta
        )
    else:
        apply_rest_seconds(
            state,
            delta,
        )

    state["last_ts"] = now


# =============================================================================
# GUI
# =============================================================================

ensure_sound_files()

state = load_state()

# If Windows previously saved the application as sleeping/shutdown,
# the time between that save and this launch/resume is treated as rest.
process_saved_system_rest(state)

atexit.register(lambda: save_state(state))

root = tk.Tk()
root.title(APP_NAME)
root.overrideredirect(True)
root.attributes("-topmost", True)
root.configure(bg=INFO_WINDOW_BG_COLOR)

try:
    root.attributes(
        "-alpha",
        INFO_WINDOW_ALPHA,
    )
except tk.TclError:
    pass


screen_width = root.winfo_screenwidth()

info_x = (
    screen_width
    - INFO_WINDOW_WIDTH
    - INFO_WINDOW_X_OFFSET
)

info_y = INFO_WINDOW_Y

root.geometry(
    f"{INFO_WINDOW_WIDTH}x{INFO_WINDOW_HEIGHT}+{info_x}+{info_y}"
)


info_label = tk.Label(
    root,
    text="",
    bg=INFO_WINDOW_BG_COLOR,
    fg=INFO_WINDOW_TEXT_COLOR,
    font=(
        INFO_FONT_FAMILY,
        INFO_FONT_SIZE,
        INFO_FONT_WEIGHT,
    ),
    justify="left",
    padx=14,
    pady=10,
)

info_label.pack(
    fill="both",
    expand=True,
)


warning_shadow_root = tk.Toplevel(root)
warning_shadow_root.overrideredirect(True)
warning_shadow_root.attributes("-topmost", True)
warning_shadow_root.configure(
    bg=CENTER_TRANSPARENT_COLOR,
)


warning_text_root = tk.Toplevel(root)
warning_text_root.overrideredirect(True)
warning_text_root.attributes("-topmost", True)
warning_text_root.configure(
    bg=CENTER_TRANSPARENT_COLOR,
)


for warning_window in (
    warning_shadow_root,
    warning_text_root,
):
    try:
        warning_window.attributes(
            "-transparentcolor",
            CENTER_TRANSPARENT_COLOR,
        )
    except tk.TclError:
        pass


try:
    warning_shadow_root.attributes(
        "-alpha",
        CENTER_WARNING_SHADOW_ALPHA,
    )

    warning_text_root.attributes(
        "-alpha",
        CENTER_WARNING_TEXT_ALPHA,
    )

except tk.TclError:
    pass


warning_shadow_label = tk.Label(
    warning_shadow_root,
    text="",
    bg=CENTER_TRANSPARENT_COLOR,
    fg=CENTER_WARNING_SHADOW_COLOR,
    font=(
        CENTER_WARNING_FONT_FAMILY,
        CENTER_WARNING_FONT_SIZE,
        CENTER_WARNING_FONT_WEIGHT,
    ),
    justify="center",
    padx=0,
    pady=0,
)


warning_text_label = tk.Label(
    warning_text_root,
    text="",
    bg=CENTER_TRANSPARENT_COLOR,
    fg=CENTER_WARNING_TEXT_COLOR,
    font=(
        CENTER_WARNING_FONT_FAMILY,
        CENTER_WARNING_FONT_SIZE,
        CENTER_WARNING_FONT_WEIGHT,
    ),
    justify="center",
    padx=0,
    pady=0,
)


warning_shadow_label.place(
    x=CENTER_WARNING_PADDING,
    y=CENTER_WARNING_PADDING,
)

warning_text_label.place(
    x=CENTER_WARNING_PADDING,
    y=CENTER_WARNING_PADDING,
)


# Start hidden. The windows will be shown with deiconify() only when a warning is needed.
# This keeps the screen clean and avoids unnecessary redraw work while there is no warning.
warning_shadow_root.withdraw()
warning_text_root.withdraw()

center_warning_is_visible = False
last_center_warning_text: str | None = None
last_center_warning_type: str | None = None
last_info_text: str | None = None
last_state_save_ts = 0.0
last_click_through_apply_ts = 0.0

warning_style_after_id: str | None = None

# Set when Windows requests shutdown/restart.
# Keeping it true prevents a later atexit save from changing the state back to "running".
shutdown_requested = False


# =============================================================================
# WINDOWS POWER / SESSION EVENTS
# =============================================================================


def handle_power_suspend() -> None:
    """Save state immediately before Windows enters sleep/hibernate."""
    global shutdown_requested

    advance_state_before_transition(state)

    state["session_status"] = "sleeping"
    state["sleep_start_ts"] = time.time()
    state["last_ts"] = state["sleep_start_ts"]

    shutdown_requested = False

    save_state(state)

    hide_center_warning()


def handle_power_resume() -> None:
    """Convert the entire sleep interval into rest and resume normal timing."""
    status = state.get("session_status")

    if status == "sleeping":
        now = time.time()
        last_ts = float(state.get("last_ts", now))

        rest_seconds = now - last_ts

        if rest_seconds < 0:
            rest_seconds = 0.0

        apply_rest_seconds(
            state,
            rest_seconds,
        )

        state["continuous_seconds"] = 0.0
        state["last_ts"] = now
        state["session_status"] = "running"
        state["sleep_start_ts"] = 0.0
        state["last_alert"] = 0.0

        save_state(state)

    else:
        # A resume message without a matching saved suspend state can occur
        # after application startup or unusual Windows power transitions.
        state["last_ts"] = time.time()


def handle_windows_shutdown() -> None:
    """Save state immediately before Windows shuts down or restarts."""
    global shutdown_requested

    if shutdown_requested:
        return

    advance_state_before_transition(state)

    now = time.time()

    state["session_status"] = "shutdown"
    state["last_ts"] = now
    state["sleep_start_ts"] = 0.0

    shutdown_requested = True

    save_state(state)

    hide_center_warning()


def install_windows_power_message_handler(
    widget: tk.Misc,
) -> None:
    """Install one lightweight native WndProc for Windows power/session events.

    The callback runs only when Windows sends one of the handled system messages.
    It does not install a global mouse hook and therefore does not add continuous
    CPU work to the normal timer loop.
    """
    hwnd = _get_root_hwnd(widget)

    if not hwnd:
        return

    hwnd_int = _hwnd_int(hwnd)

    if hwnd_int in _system_wndprocs:
        return

    try:
        old_proc = GetWindowLongPtr(
            hwnd,
            GWL_WNDPROC,
        )

        if not old_proc:
            return

        _system_original_wndprocs[hwnd_int] = old_proc

        def proc(
            h,
            msg,
            w_param,
            l_param,
            _hwnd_int=hwnd_int,
        ):
            if msg == WM_POWERBROADCAST:
                if w_param == PBT_APMSUSPEND:
                    handle_power_suspend()
                    return 1

                if w_param in (
                    PBT_APMRESUMEAUTOMATIC,
                    PBT_APMRESUMESUSPEND,
                ):
                    handle_power_resume()
                    return 1

            elif msg == WM_QUERYENDSESSION:
                # Windows asks whether the application allows the session to end.
                # Save first, then allow the normal shutdown/restart to continue.
                handle_windows_shutdown()
                return 1

            elif msg == WM_ENDSESSION:
                if w_param:
                    # WM_QUERYENDSESSION is normally received first. This second
                    # save is a safety net if Windows completes the session close.
                    handle_windows_shutdown()

                return 0

            old = _system_original_wndprocs.get(_hwnd_int)

            if old:
                return user32.CallWindowProcW(
                    old,
                    h,
                    msg,
                    w_param,
                    l_param,
                )

            return 0

        new_proc = WNDPROC(proc)

        _system_wndprocs[hwnd_int] = new_proc

        SetWindowLongPtr(
            hwnd,
            GWL_WNDPROC,
            LONG_PTR(
                ctypes.cast(
                    new_proc,
                    ctypes.c_void_p,
                ).value
            ),
        )

    except Exception:
        pass


# =============================================================================
# OVERLAY HELPERS
# =============================================================================


def apply_info_window_click_through() -> None:
    if INFO_WINDOW_CLICK_THROUGH:
        make_window_click_through(
            root,
            enabled=True,
            alpha=INFO_WINDOW_ALPHA,
        )


def apply_center_warning_click_through() -> None:
    if not CENTER_WARNING_CLICK_THROUGH:
        return

    # Use the warning-specific lightweight path. It preserves Tkinter's
    # transparent color and text alpha instead of replacing them through ctypes.
    make_warning_window_click_through(
        warning_text_root,
        enabled=True,
    )

    make_warning_window_click_through(
        warning_shadow_root,
        enabled=True,
    )


def schedule_center_warning_click_through_reapply() -> None:
    """Apply warning click-through now and once shortly after mapping.

    The immediate call usually works. The delayed call helps when Tkinter creates or
    remaps the native window a moment later. The callback first checks visibility,
    so it cannot accidentally re-show or modify a hidden warning.
    """
    global warning_style_after_id

    if not CENTER_WARNING_CLICK_THROUGH:
        return

    apply_center_warning_click_through()

    if warning_style_after_id is not None:
        try:
            root.after_cancel(
                warning_style_after_id,
            )
        except Exception:
            pass

        warning_style_after_id = None

    def reapply_if_still_visible() -> None:
        global warning_style_after_id

        warning_style_after_id = None

        if center_warning_is_visible:
            apply_center_warning_click_through()

    warning_style_after_id = root.after(
        WARNING_CLICK_THROUGH_REAPPLY_DELAY_MS,
        reapply_if_still_visible,
    )


def apply_click_through_to_overlays() -> None:
    apply_info_window_click_through()
    apply_center_warning_click_through()


def normalize_warning(
    message: str,
    warning_type: str,
) -> str:
    if not CENTER_WARNING_USE_SIMPLE_TEXT:
        return message

    if warning_type == "hard":
        return t("hard_warning_simple")

    return t("break_warning_simple")


def show_center_warning(
    message: str,
    warning_type: str,
) -> None:
    global center_warning_is_visible
    global last_center_warning_text
    global last_center_warning_type

    display_text = normalize_warning(
        message,
        warning_type,
    )

    # Do not redraw/recenter/reapply click-through every second if the warning did not change.
    # This was the main source of high CPU usage on some Windows systems.
    if (
        center_warning_is_visible
        and display_text == last_center_warning_text
        and warning_type == last_center_warning_type
    ):
        return

    font_config = (
        CENTER_WARNING_FONT_FAMILY,
        CENTER_WARNING_FONT_SIZE,
        CENTER_WARNING_FONT_WEIGHT,
    )

    warning_text_label.config(
        text=display_text,
        fg=CENTER_WARNING_TEXT_COLOR,
        font=font_config,
    )

    warning_shadow_label.config(
        text=display_text,
        fg=CENTER_WARNING_SHADOW_COLOR,
        font=font_config,
    )

    try:
        warning_text_root.attributes(
            "-transparentcolor",
            CENTER_TRANSPARENT_COLOR,
        )

        warning_shadow_root.attributes(
            "-transparentcolor",
            CENTER_TRANSPARENT_COLOR,
        )

        warning_text_root.attributes(
            "-alpha",
            CENTER_WARNING_TEXT_ALPHA,
        )

        warning_shadow_root.attributes(
            "-alpha",
            CENTER_WARNING_SHADOW_ALPHA,
        )

    except tk.TclError:
        pass

    warning_text_root.update_idletasks()

    text_width = warning_text_label.winfo_reqwidth()
    text_height = warning_text_label.winfo_reqheight()

    window_width = (
        text_width
        + CENTER_WARNING_PADDING * 2
    )

    window_height = (
        text_height
        + CENTER_WARNING_PADDING * 2
    )

    screen_width = warning_text_root.winfo_screenwidth()
    screen_height = warning_text_root.winfo_screenheight()

    x = (
        screen_width
        - window_width
    ) // 2

    y = (
        screen_height
        - window_height
    ) // 2

    warning_text_root.geometry(
        f"{window_width}x{window_height}+{x}+{y}"
    )

    if CENTER_WARNING_SHADOW_ENABLED:
        shadow_x = (
            x
            + CENTER_WARNING_SHADOW_OFFSET_X
        )

        shadow_y = (
            y
            + CENTER_WARNING_SHADOW_OFFSET_Y
        )

        warning_shadow_root.geometry(
            f"{window_width}x{window_height}+{shadow_x}+{shadow_y}"
        )

        warning_shadow_root.deiconify()
        warning_shadow_root.lift()
        warning_shadow_root.attributes(
            "-topmost",
            True,
        )

    else:
        warning_shadow_root.withdraw()

    warning_text_root.deiconify()
    warning_text_root.lift()

    warning_text_root.attributes(
        "-topmost",
        True,
    )

    # Apply only after the warning is mapped. This is the key difference from the
    # previous version: no permanent off-screen window and no per-second refresh.
    schedule_center_warning_click_through_reapply()

    center_warning_is_visible = True
    last_center_warning_text = display_text
    last_center_warning_type = warning_type


def hide_center_warning() -> None:
    global center_warning_is_visible
    global last_center_warning_text
    global last_center_warning_type
    global warning_style_after_id

    if warning_style_after_id is not None:
        try:
            root.after_cancel(
                warning_style_after_id,
            )
        except Exception:
            pass

        warning_style_after_id = None

    if not center_warning_is_visible:
        return

    warning_text_root.withdraw()
    warning_shadow_root.withdraw()

    warning_text_label.config(text="")
    warning_shadow_label.config(text="")

    center_warning_is_visible = False
    last_center_warning_text = None
    last_center_warning_type = None

    if STOP_SOUND_WHEN_WARNING_HIDDEN:
        stop_alert_sound()


# =============================================================================
# MAIN LOOP
# =============================================================================


def update() -> None:
    global last_info_text
    global last_state_save_ts
    global last_click_through_apply_ts

    now = time.time()

    delta = now - float(
        state["last_ts"]
    )

    if delta < 0:
        delta = 0.0

    # This limit protects the normal in-memory loop against unusual delays.
    # It is intentionally NOT used for sleep/shutdown intervals, because those
    # intervals are measured separately as real rest time.
    if delta > 300:
        delta = 300

    idle_seconds = get_idle_seconds()
    is_active = idle_seconds < IDLE_AFTER_SECONDS

    if is_active:
        state["load_seconds"] = (
            float(state["load_seconds"])
            + delta
        )

        state["continuous_seconds"] = (
            float(state["continuous_seconds"])
            + delta
        )

        mode = t("work")

    else:
        apply_rest_seconds(
            state,
            delta,
        )

        mode = t("rest")

    state["last_ts"] = now

    load = float(
        state["load_seconds"]
    )

    continuous = float(
        state["continuous_seconds"]
    )

    needed_rest = (
        load
        / REST_COEFFICIENT
    )

    percent = min(
        999,
        int(
            (
                load
                / WORK_LIMIT_SECONDS
            )
            * 100
        ),
    )

    warning = ""
    warning_type = "soft"

    if load >= WORK_LIMIT_SECONDS:
        warning = t("break_warning")
        warning_type = "soft"

    if continuous >= HARD_CONTINUOUS_LIMIT_SECONDS:
        warning = t("hard_warning")
        warning_type = "hard"

    display_warning = warning

    if (
        SHOW_WARNING_ONLY_WHILE_ACTIVE
        and not is_active
    ):
        display_warning = ""

    if display_warning:
        show_center_warning(
            display_warning,
            warning_type,
        )
    else:
        hide_center_warning()
        state["last_alert"] = 0.0

    # Optional periodic silent playback can wake some audio devices that sleep when idle.
    # It is disabled from the hot path when AUDIO_WARMUP_ENABLED is False.
    if (
        AUDIO_WARMUP_ENABLED
        and now - float(
            state.get(
                "last_audio_warm",
                0.0,
            )
        )
        >= AUDIO_WARMUP_INTERVAL_SECONDS
    ):
        play_silence_sync()

        state["last_audio_warm"] = now

    if (
        display_warning
        and now - float(
            state.get(
                "last_alert",
                0.0,
            )
        )
        >= ALERT_REPEAT_SECONDS
    ):
        play_alert()

        state["last_alert"] = now

    info_text = (
        f"{mode}\n"
        f"{t('load')}: "
        f"{fmt_time(load)} / "
        f"{fmt_time(WORK_LIMIT_SECONDS)}  "
        f"({percent}%)\n"
        f"{t('continuous')}: "
        f"{fmt_time(continuous)} / "
        f"{fmt_time(HARD_CONTINUOUS_LIMIT_SECONDS)}\n"
        f"{t('reset_hint', time=fmt_time(needed_rest))}\n"
        f"{display_warning}"
    )

    if info_text != last_info_text:
        info_label.config(
            text=info_text,
        )

        last_info_text = info_text

    if (
        CLICK_THROUGH_REAPPLY_EVERY_UPDATE
        and now - last_click_through_apply_ts
        >= CLICK_THROUGH_REFRESH_SECONDS
    ):
        apply_click_through_to_overlays()

        last_click_through_apply_ts = now

    # Set STATE_SAVE_INTERVAL_SECONDS = 0 to completely disable periodic writes.
    if (
        STATE_SAVE_INTERVAL_SECONDS > 0
        and now - last_state_save_ts
        >= STATE_SAVE_INTERVAL_SECONDS
    ):
        save_state(state)

        last_state_save_ts = now

    root.after(
        UPDATE_INTERVAL_MS,
        update,
    )


# =============================================================================
# STARTUP
# =============================================================================

# Apply click-through after Tk has created native handles.
# The center warning styles are applied when the warning is actually shown.
root.after(
    200,
    apply_info_window_click_through,
)

# Install the Windows power/session handler after Tk has created the HWND.
root.after(
    250,
    lambda: install_windows_power_message_handler(root),
)

update()
root.mainloop()