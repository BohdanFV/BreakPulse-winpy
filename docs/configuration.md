# Configuration guide

All settings are edited directly in:

```text
src/pc_balance_break_timer.py
```

## Daily-use defaults

```python
IDLE_AFTER_SECONDS = 60
WORK_LIMIT_SECONDS = 50 * 60
HARD_CONTINUOUS_LIMIT_SECONDS = 90 * 60
ALERT_REPEAT_SECONDS = 90
```

## Quick testing

```python
IDLE_AFTER_SECONDS = 10
WORK_LIMIT_SECONDS = 0.5 * 60
HARD_CONTINUOUS_LIMIT_SECONDS = 1 * 60
ALERT_REPEAT_SECONDS = 5
```

## Language

```python
UI_LANGUAGE = "en"  # "en", "uk", "ru"
```

## Maximum performance profile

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

## Compatibility profile

If click-through does not work on your Windows setup:

```python
USE_HITTEST_SUBCLASS_FALLBACK = True
```

This may increase CPU usage while the mouse moves over overlays.
