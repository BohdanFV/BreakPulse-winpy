# Windows autostart guide

## Easy method

Run:

```bat
install_autostart.bat
```

This creates a shortcut in the current user's Startup folder.

To remove it:

```bat
uninstall_autostart.bat
```

## Manual method

1. Press `Win + R`.
2. Type `shell:startup` and press Enter.
3. Create a shortcut to `run_timer.bat`.
4. Restart Windows or sign out and sign in again.

## Check errors

If nothing appears, run:

```bat
run_timer_console.bat
```
