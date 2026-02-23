# CLAUDE.md

## What This Project Is

An ESP32-based MicroPython application with display, intended as a viewer for Logitech Media Server (LMS). Shares display and WiFi infrastructure with the `gshock-api-esp32` project.

## MicroPython Constraints

- Use `uasyncio` (not `asyncio`), `ujson` (not `json`), `utime` (not `time`)
- No `threading`, no `subprocess`, no standard library features unavailable in MicroPython
- Memory is constrained; `gc.collect()` calls are intentional

## Deploying to Device

```bash
pip install mpremote

# Backup config, then sync all project files to ESP32
mpremote cp :config.json config.json
python sync.py

# Copy config to device
mpremote connect /dev/ttyACM0 fs cp config.json :config.json

# Run a script directly without flashing
mpremote run main.py
```

## Linting

```bash
ruff check .
```

Files excluded from ruff (third-party display drivers): `lib/display/st7789_base.py`, `lib/display/st7789_ext.py`, `lib/display/st7789_ext_small.py`, and `di.py`.

## Configuration

The device reads `config.json` from its filesystem. Use `config.json_template` as a starting point.

| Key | Required | Description |
|-----|----------|-------------|
| `ssid` | Yes | Primary WiFi network name |
| `password` | Yes | Primary WiFi password |
| `ssid_alternate` | No | Fallback WiFi network name |
| `password_alternate` | No | Fallback WiFi password |
| `timezone` | Yes | Timezone in `Continent/City` format |

## Architecture

### `main.py`
Entry point. Loads config, connects WiFi, syncs NTP time, starts display dimmer, then runs the main application loop.

### `di.py` — Dependency Injection
Single place where hardware-specific modules (`display`, `touch`, `led`) are imported. Other files import from `di` rather than directly from display modules.

### `lib/display/`
- `display.py` — ST7789 LCD controller and UI renderer
- `led.py` — RGB LED controller
- `dim_display.py` — dims display after 5 min, off after 30 min; touch wakes it
- `touch.py` — touch input for waking the display

### `lib/config/`
- `config_manager.py` — reads/writes `config.json`
- `network_time_setter.py` — connects WiFi, syncs NTP, sets RTC, disconnects

### `lib/utils/`
- `persistent_store.py` — lightweight key-value store persisted to flash
- `periodic_task_runner.py` — runs a coroutine periodically in the background
- `run_once.py` — executes a function at most once per key per boot
- `utils.py` — time formatting helpers
