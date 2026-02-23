import gc
import uasyncio as asyncio
import utime

from lib.config.config_manager import config_manager
from lib.config.network_time_setter import network_time_setter
from lib.display.dim_display import DimDisplay
from lib.display.screen_manager import ScreenManager
from lib.lms.lms_client import LMSClient
from lib.screens.lms_idle_screen import LmsIdleScreen
from lib.screens.players_list_screen import PlayersListScreen
from lib.screens.player_screen import PlayerScreen
from di import display, touch

_DATA_INTERVAL_MS = 5000     # network fetch interval for players list screen
_PLAYER_INTERVAL_MS = 2000  # now-playing refresh interval for player detail screen


async def start_dimmer():
    dim_display = DimDisplay(display, touch)
    dim_display.start()
    gc.collect()


def init():
    config_manager.load()

    ssid = config_manager.get("ssid")
    password = config_manager.get("password")
    timezone = config_manager.get("timezone", "UTC")
    utc_offset_hours = config_manager.get("utc_offset_hours")

    display.show_message("Connecting to WiFi...")

    try:
        ok = network_time_setter.set_time(ssid, password, timezone, utc_offset_hours)
        if not ok:
            ssid_alt = config_manager.get("ssid_alternate")
            password_alt = config_manager.get("password_alternate")
            if ssid_alt and password_alt:
                ok = network_time_setter.set_time(ssid_alt, password_alt, timezone, utc_offset_hours)
        if not ok:
            display.show_message("Failed to connect to WiFi. Check config.")
            network_time_setter.cleanup()
            return False
    except Exception as e:
        display.show_message(f"WiFi error: {e}")
        network_time_setter.cleanup()
        return False

    # WiFi stays connected for LMS queries
    return True


def _rebuild_screens(screen_manager, idle_screen, players_list_screen, lms):
    """Rebuild screen list after players have been (re)fetched, staying on PlayersList."""
    players = players_list_screen.players
    new_screens = [idle_screen, players_list_screen]
    for p in players:
        new_screens.append(PlayerScreen(display, lms, p))
    screen_manager.set_screens(new_screens, idx=1)
    gc.collect()


async def main():
    if not init():
        return

    asyncio.create_task(start_dimmer())

    lms_host = config_manager.get("lms_host")
    lms_host_alt = config_manager.get("lms_host_alternate")
    lms_port = config_manager.get("lms_port", 9000)
    date_format = config_manager.get("date_format", "YYYY-MM-DD")

    lms = None
    active_host = None
    lms_version = None

    for host in (lms_host, lms_host_alt):
        if not host:
            continue
        print(f"Trying LMS at {host}:{lms_port}...")
        display.show_message(f"LMS: {host}")
        client = LMSClient(host, lms_port)
        version = client.get_version()
        if version:
            lms = client
            active_host = host
            lms_version = version
            print(f"LMS found: {host}, version {version}")
            break

    if lms is None:
        print("LMS not found on any configured host")
        display.show_message("LMS not found")
        return

    idle_screen = LmsIdleScreen(display, active_host, lms_version, date_format)
    players_list_screen = PlayersListScreen(display, lms)

    screen_manager = ScreenManager([idle_screen, players_list_screen])
    screen_manager.render()

    last_1s = utime.ticks_ms()
    last_player_update = utime.ticks_ms()
    last_data_update = utime.ticks_ms()

    def _navigate():
        """Handle a touch event: advance screen, rebuild if landing on players list."""
        going_to_players = isinstance(
            screen_manager._screens[(screen_manager._idx + 1) % len(screen_manager._screens)],
            PlayersListScreen,
        )
        screen_manager.next()
        if going_to_players:
            _rebuild_screens(screen_manager, idle_screen, players_list_screen, lms)

    while True:
        await asyncio.sleep(0.05)
        now = utime.ticks_ms()

        touched = touch.read()

        if not touched and utime.ticks_diff(now, last_1s) >= 1000:
            current = screen_manager.current
            if isinstance(current, LmsIdleScreen):
                # Fast clock redraw — no network, no flicker risk.
                screen_manager.update()
            elif isinstance(current, PlayerScreen):
                if utime.ticks_diff(now, last_player_update) >= _PLAYER_INTERVAL_MS:
                    # Partial now-playing update (HTTP); check touch right after.
                    screen_manager.update()
                    touched = touch.read()
                    last_player_update = now
            elif isinstance(current, PlayersListScreen):
                if utime.ticks_diff(now, last_data_update) >= _DATA_INTERVAL_MS:
                    # Full players refresh (HTTP); check touch right after.
                    screen_manager.update()
                    touched = touch.read()
                    _rebuild_screens(screen_manager, idle_screen, players_list_screen, lms)
                    last_data_update = now
            last_1s = now

        if touched:
            _navigate()
            last_1s = now
            last_player_update = now
            last_data_update = now


asyncio.run(main())
