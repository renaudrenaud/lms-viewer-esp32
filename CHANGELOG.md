# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] — 2026-02-23

### Added

- Initial release
- WiFi connection with primary and alternate SSID fallback
- NTP time sync with DST-aware timezone offset (via worldtimeapi.org / avmedia.org)
- LMS server discovery via JSON-RPC (`/jsonrpc.js`) with primary and alternate host fallback
- Idle screen: live clock (2× upscaled), server IP, LMS version, date
- Configurable date format: `YYYY-MM-DD`, `DD/MM/YYYY`, `DD.MM.YYYY`
- Clock auto-update every 60 seconds
- Display dimmer: dims after 5 min, off after 30 min, touch to wake
- ST7789 LCD support for ESP32-C6-Touch-LCD-1.47 (320×240) and ESP32-C6-LCD-1.47 (320×320)
- `sync.py` host-side deployment script (diff + copy via mpremote)
- `persistent_store.py` lightweight key-value store on flash
- `periodic_task_runner.py` background periodic coroutine helper
- `run_once.py` execute-once-per-boot helper

## [Unreleased]
