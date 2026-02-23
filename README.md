# LMS Viewer

An ESP32 MicroPython application that connects to a [Logitech Media Server](https://lyrion.org/) (LMS) and displays playback status on a small LCD screen.

## Hardware

- **ESP32-C6-Touch-LCD-1.47** (320×240 ST7789 display) — primary target
- **ESP32-C6-LCD-1.47** (320×320) — also supported

## Features

- Connects to WiFi and syncs time via NTP (DST-aware via worldtimeapi.org)
- Discovers LMS server (primary + fallback host)
- Idle screen: clock, server IP, LMS version, date
- Display dimmer: dims after 5 min, off after 30 min; touch to wake
- Configurable date format

## Requirements

```
pip install mpremote
```

MicroPython firmware on the ESP32 with `urequests`, `ntptime`, `network`, and `machine` available.

## Configuration

Copy `config.json_template` to `config.json` and fill in your values:

```json
{
  "ssid": "YourWiFiSSID",
  "password": "YourWiFiPassword",
  "ssid_alternate": "",
  "password_alternate": "",
  "timezone": "America/Toronto",
  "lms_host": "192.168.1.x",
  "lms_host_alternate": "",
  "lms_port": 9000,
  "date_format": "YYYY-MM-DD"
}
```

| Key | Required | Description |
|-----|----------|-------------|
| `ssid` | Yes | Primary WiFi SSID |
| `password` | Yes | Primary WiFi password |
| `ssid_alternate` | No | Fallback WiFi SSID |
| `password_alternate` | No | Fallback WiFi password |
| `timezone` | Yes | Timezone in `Continent/City` format |
| `lms_host` | Yes | LMS server IP or hostname |
| `lms_host_alternate` | No | Fallback LMS server |
| `lms_port` | No | LMS JSON-RPC port (default: `9000`) |
| `date_format` | No | `YYYY-MM-DD` (default), `DD/MM/YYYY`, or `DD.MM.YYYY` |

## Deploying

```bash
# Back up config from device first
mpremote cp :config.json config.json

# Sync all project files to ESP32
python sync.py

# Copy config to device
mpremote connect /dev/ttyACM0 fs cp config.json :config.json

# Run without flashing (for testing)
mpremote run main.py
```


```bash
# Prepare read write on the ESP
sudo chmod a+rw /dev/ttyACM0
# Write the code
python sync.py
```

## Project structure

```
main.py                   Entry point
boot.py                   MicroPython boot hook
di.py                     Dependency injection (display, touch, LED)
sync.py                   Host-side sync script
config.json_template      Configuration template
version.py                Version string

lib/
  config/
    config_manager.py     Read/write config.json
    network_time_setter.py  WiFi connect + NTP sync
  display/
    display.py            ST7789 UI renderer
    dim_display.py        Auto-dim / wake on touch
    touch.py              Touch input driver
    led.py                RGB LED controller
  lms/
    lms_client.py         LMS JSON-RPC client
  utils/
    persistent_store.py   Key-value store on flash
    periodic_task_runner.py  Background periodic coroutine
    run_once.py           Execute once per boot per key
    utils.py              Time formatting helpers
```

## Linting

```bash
ruff check .
```

## License

MIT
