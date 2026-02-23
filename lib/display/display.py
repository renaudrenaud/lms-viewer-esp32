from machine import Pin, SPI, PWM
import display.st7789_ext_small as st7789
import gc
import utime

# Basic 8x8 font class for text rendering
class Font8x8:
    WIDTH = 8
    HEIGHT = 8

font_small = Font8x8  # Use 8x8 as small font
font_big = Font8x8    # Use upscaled_text for 'big' font effect

# Scaled font for larger text (1.5x)
class ScaledFont:
    WIDTH = int(Font8x8.WIDTH * 1.5)
    HEIGHT = int(Font8x8.HEIGHT * 1.5)

font_small_scaled = ScaledFont

# Display configuration for supported boards
DISPLAY_CONFIGS = {
    "ESP32-C6-LCD-1.47": {
        "width": 320,
        "height": 320,
        "sck": 7,
        "mosi": 6,
        "cs": 14,
        "dc": 15,
        "reset": 21,
        "backlight": 22,
        "spi_polarity": 1,
        "spi_phase": 1,
        "landscape": True,
        "mirror_x": True,
        "mirror_y": True,
        "inversion": False,
        "led_green": 12,
        "led_red": 13,
    },
    "ESP32-C6-Touch-LCD-1.47": {
        "width": 320,
        "height": 240,
        "sck": 1,
        "mosi": 2,
        "miso": 3,
        "cs": 14,
        "dc": 15,
        "reset": 22,
        "backlight": 23,
        "spi_polarity": 1,
        "spi_phase": 1,
        "landscape": True,
        "mirror_x": True,
        "mirror_y": True,
        "inversion": False,
        "led_green": 12,
        "led_red": 13,
    }
}

class Display:
    """
    Display driver and UI renderer for ESP32-C6 LCD boards.
    Supports text, battery, temperature, and status screens.
    """
    def __init__(self, board_type="ESP32-C6-Touch-LCD-1.47"):
        # Load configuration for selected board type
        cfg = DISPLAY_CONFIGS[board_type]

        # Initialize ST7789 TFT display with SPI and pin config
        self.tft = st7789.ST7789(
            SPI(1, baudrate=40000000, polarity=cfg["spi_polarity"], phase=cfg["spi_phase"],
                sck=Pin(cfg["sck"]), mosi=Pin(cfg["mosi"]), miso=Pin(cfg.get("miso")) if cfg.get("miso") else None),
            cfg["width"], cfg["height"],
            reset=Pin(cfg["reset"], Pin.OUT),
            dc=Pin(cfg["dc"], Pin.OUT),
            cs=Pin(cfg["cs"], Pin.OUT),
        )

        # Double initialization workaround for display after reboot
        self.tft.init(landscape=cfg["landscape"], mirror_x=cfg["mirror_x"], mirror_y=cfg["mirror_y"], inversion=cfg["inversion"])
        self.tft.init(landscape=cfg["landscape"], mirror_x=cfg["mirror_x"], mirror_y=cfg["mirror_y"], inversion=cfg["inversion"])

        # Backlight control via PWM
        backlight = Pin(cfg["backlight"], Pin.OUT)
        backlight.on()
        self.bl_pwm = PWM(backlight, freq=5000)

        # Foreground and background colors
        self.fg = self.to_tft_color(210, 230, 249)
        self.bg = self.to_tft_color(0, 0, 0)

        self.width = self.tft.width
        self.height = self.tft.height

        self._clock_x = None      # x position of the time on the current screen
        self._clock_y = None      # y position of the time on the current screen
        self._clock_active = False  # True when a live clock line is displayed
        self._clock_upscale = 1   # upscaling factor used when drawing the clock

        # Fill display with background color
        self.tft.fill(self.bg)

    def set_colors(self, fg, bg):
        """
        Set foreground and background colors.
        Colors are RGB tuples (0-255).
        """
        self.fg = self.to_tft_color(*fg)
        self.bg = self.to_tft_color(*bg)
    
    def decimal_to_rgb(self, decimal_color):
        r = (decimal_color >> 16) & 0xFF
        g = (decimal_color >> 8) & 0xFF
        b = decimal_color & 0xFF
        return (r, g, b)
    

    def to_tft_color(self, r, g, b):
        """
        Convert RGB to TFT color format.
        """
        return self.tft.color(b, g, r)

    def set_brightness(self, percent):
        """
        Set backlight brightness (0-100%).
        """
        percent = max(0, min(100, percent))
        duty = int(percent * 1023 / 100)
        self.bl_pwm.duty(duty)

    def get_brightness(self):
        """
        Get current brightness as percent.
        """
        return int(self.bl_pwm.duty() * 100 / 1023)

    def display_data(self, data):
        """
        Display key/value pairs on the screen.
        Title row is centered and upscaled.
        """
        self.tft.fill(self.bg)
        gc.collect()
        line_gap = 6
        top_margin = 58
        left_margin = 20
        right_margin = 20
        current_y = top_margin

        try:
            for key, value in data:
                if key == "":
                    # Title row: centered, large font with upscaling
                    value_width = len(value) * font_big.WIDTH * 2  # expected upscaling
                    x = (self.width - value_width) // 2
                    self.tft.upscaled_text(x, current_y, value, self.fg, bgcolor=None, upscaling=2)
                    current_y += font_big.HEIGHT * 2 + line_gap
                else:
                    # Regular key/value row
                    val_width = len(value) * font_small.WIDTH
                    self.tft.text(left_margin, current_y, key, self.fg, self.bg)
                    val_x = self.width - right_margin - val_width
                    self.tft.text(val_x, current_y, value, self.fg, self.bg)
                    current_y += font_small.HEIGHT + line_gap

        finally:
            gc.collect()

    def fill_rect_manual(self, x, y, width, height, color):
        """
        Draw a filled rectangle manually using horizontal lines.
        """
        for i in range(height):
            self.tft.hline(x, x + width - 1, y + i, color)

    def draw_battery_icon(self, percent, width=20, height=10, bottom_margin=50, right_margin=20):
        """
        Draw battery icon at bottom right, filled according to percent.
        """
        try:
            x = self.width - width - 3 - right_margin  
            y = self.height - height - bottom_margin
            # Battery outline
            self.tft.rect(x, y, width, height, self.fg, fill=False)
            # Battery terminal
            terminal_width = 3
            terminal_height = height // 2
            self.fill_rect_manual(
                x + width,
                y + (height - terminal_height) // 2,
                terminal_width,
                terminal_height,
                self.fg
            )
            # Battery fill
            fill_width = int((width - 2) * max(0, min(percent, 100)) / 100)
            if fill_width > 0:
                self.fill_rect_manual(x + 1, y + 1, fill_width, height - 2, self.fg)
            if fill_width < (width - 2):
                self.fill_rect_manual(x + 1 + fill_width, y + 1, (width - 2) - fill_width, height - 2, self.bg)
        finally:
            gc.collect()

    def draw_temperature(self, temperature, temperature_unit, height=10, bottom_margin=50, left_margin=20):
        """
        Draw temperature value at bottom left.
        """
        try:
            if temperature_unit == "F":
                temp_str = "{}F".format(round(temperature + 32 * 9 / 5))
            else:   
                temp_str = "{}C".format(temperature)
            x = left_margin
            y = self.height - height - bottom_margin
            self.tft.text(x, y, temp_str, self.fg, self.bg)
        finally:
            gc.collect()

    def show_welcome_screen(self, message, watches=None, timezone=None, version=None, project_name=None):
        """
        Display welcome/status screen.
        - No watches yet: message split across two 2x lines, timezone on a third line, all centered.
          Version shown 1x right-aligned on the first line.
        - Watches present: compact 1x list with message header and version right-aligned.
        """
        try:
            self.tft.fill(self.bg)
            line_h = font_small.HEIGHT + 4  # 12px per row

            if not watches:
                # Split message at last space before midpoint
                mid = len(message) // 2
                split = message.rfind(" ", 0, mid + 1)
                if split == -1:
                    split = message.find(" ", mid)
                line1 = message[:split] if split != -1 else message
                line2 = message[split + 1:] if split != -1 else ""

                t = utime.localtime()
                time_str = "{:02}:{:02}".format(t[3], t[4])

                small_h = font_small.HEIGHT + 6
                row_h = font_small.HEIGHT * 2 + 6
                block_h = small_h + row_h * 2 + (small_h if timezone else 0) + (small_h if version else 0)
                y = (self.height - block_h) // 2

                # Current time — store position for live updates
                self._clock_x = (self.width - len(time_str) * font_small.WIDTH) // 2
                self._clock_y = y
                self._clock_active = True
                self._clock_upscale = 1
                self.tft.text(self._clock_x, y, time_str, self.fg, self.bg)
                y += small_h

                for line in (line1, line2):
                    x = (self.width - len(line) * font_small.WIDTH * 2) // 2
                    self.tft.upscaled_text(x, y, line, self.fg, bgcolor=None, upscaling=2)
                    y += row_h

                if timezone:
                    x = (self.width - len(timezone) * font_small.WIDTH) // 2
                    self.tft.text(x, y, timezone, self.fg, self.bg)
                    y += small_h

                if version:
                    ver_str = "v{}".format(version)
                    x = (self.width - len(ver_str) * font_small.WIDTH) // 2
                    self.tft.text(x, y, ver_str, self.fg, self.bg)
            else:
                y = 40
                # Line 1: project name (left) | time (centre-right) | version (right)
                t = utime.localtime()
                time_str = "{:02}:{:02}".format(t[3], t[4])
                ver_str = "v{}".format(version) if version else ""
                ver_x = self.width - 10 - len(ver_str) * font_small.WIDTH
                time_x = ver_x - (len(time_str) + 1) * font_small.WIDTH
                self._clock_x = time_x
                self._clock_y = y
                self._clock_active = True
                self._clock_upscale = 1
                if project_name:
                    self.tft.text(10, y, project_name, self.fg, self.bg)
                self.tft.text(time_x, y, time_str, self.fg, self.bg)
                if ver_str:
                    self.tft.text(ver_x, y, ver_str, self.fg, self.bg)
                y += line_h

                # Message on second line, centered
                msg_w = len(message) * font_small.WIDTH
                x = (self.width - msg_w) // 2
                self.tft.text(x, y, message, self.fg, self.bg)
                y += line_h + 2

                # Separator line
                self.fill_rect_manual(10, y, self.width - 20, 1, self.fg)
                y += 6

                # Watch list — sorted by most recent sync, trimmed to fit
                max_rows = (self.height - 20 - y) // line_h
                watch_items = sorted(
                    watches.items(),
                    key=lambda item: item[1].get("ts", 0) if isinstance(item[1], dict) else 0,
                    reverse=True
                )
                if len(watch_items) > max_rows:
                    watch_items = watch_items[:max_rows]

                for name, val in watch_items:
                    sync_time = val["t"] if isinstance(val, dict) else val
                    self.tft.text(10, y, name, self.fg, self.bg)
                    time_w = len(sync_time) * font_small.WIDTH
                    self.tft.text(self.width - 10 - time_w, y, sync_time, self.fg, self.bg)
                    y += line_h
        finally:
            gc.collect()

    def show_lms_idle(self, host, version, date_format="YYYY-MM-DD"):
        """
        Display LMS idle screen with clock, host, LMS version and date.
        Layout (320x240, centered vertically):
            HH:MM        — 2x upscaled
            192.168.1.x  — 1x
            LMS 8.5.0    — 1x
            2026-02-22   — 1x (formatted per date_format)
        """
        try:
            self.tft.fill(self.bg)
            gc.collect()

            t = utime.localtime()
            time_str = "{:02}:{:02}".format(t[3], t[4])

            year, month, day = t[0], t[1], t[2]
            if date_format == "DD/MM/YYYY":
                date_str = "{:02}/{:02}/{:04}".format(day, month, year)
            elif date_format == "DD.MM.YYYY":
                date_str = "{:02}.{:02}.{:04}".format(day, month, year)
            else:
                date_str = "{:04}-{:02}-{:02}".format(year, month, day)

            lms_str = "LMS {}".format(version)

            clock_h = font_small.HEIGHT * 2
            row_h = font_small.HEIGHT + 6
            block_h = clock_h + 6 + row_h * 3

            y = (self.height - block_h) // 2

            # HH:MM — 2x upscaled, centred; store position for update_clock()
            clock_w = len(time_str) * font_small.WIDTH * 2
            self._clock_x = (self.width - clock_w) // 2
            self._clock_y = y
            self._clock_active = True
            self._clock_upscale = 2
            self.tft.upscaled_text(self._clock_x, y, time_str, self.fg, bgcolor=None, upscaling=2)
            y += clock_h + 6

            for line in (host, lms_str, date_str):
                x = (self.width - len(line) * font_small.WIDTH) // 2
                self.tft.text(x, y, line, self.fg, self.bg)
                y += row_h
        finally:
            gc.collect()

    def update_clock(self):
        """Redraw only the time at its stored position. No-op on any other screen."""
        if not self._clock_active or self._clock_y is None or self._clock_x is None:
            return
        t = utime.localtime()
        time_str = "{:02}:{:02}".format(t[3], t[4])
        if self._clock_upscale > 1:
            self.tft.upscaled_text(self._clock_x, self._clock_y, time_str,
                                   self.fg, bgcolor=self.bg, upscaling=self._clock_upscale)
        else:
            self.tft.text(self._clock_x, self._clock_y, time_str, self.fg, self.bg)

    def show_message(self, message, max_line_len=20, bottom_margin=20):
        """
        Display a multi-line centered message, word-wrapped.
        """
        words = message.split()
        lines = []
        current_line = ""

        try:
            for word in words:
                # Check if adding word exceeds max length
                if len(current_line) + len(word) + (1 if current_line else 0) > max_line_len:
                    # Push current line and start new one
                    lines.append(current_line)
                    current_line = word
                else:
                    # Add word to current line
                    current_line = f"{current_line} {word}".strip()

            if current_line:
                lines.append(current_line)

            # Calculate total height for text block
            line_height = font_big.HEIGHT * 2  # upscaled 2x
            total_height = len(lines) * line_height + (len(lines) - 1) * 4  # 4 px line spacing

            # Center vertically with bottom margin respected
            y_start = (self.height - total_height - bottom_margin + 20) // 2

            self.tft.fill(self.bg)  # Clear display with background color

            # Draw each line centered horizontally and vertically spaced
            for i, line in enumerate(lines):
                line_width = len(line) * font_big.WIDTH * 2
                x = (self.width - line_width) // 2
                y = y_start + i * (line_height + 4)
                self.tft.upscaled_text(x, y, line, self.fg, bgcolor=None, upscaling=2)

        finally:
            gc.collect()

    def show_players_list(self, players):
        """
        Display list of connected LMS players.
        Layout (320x240, safe y_start=60):
            Players list     — 2x upscaled, centered    y=60
            N player(s)      — 1x, centered              y=82
            ━━━━━━━━━━━━     — separator                 y=96
            play/on  /off    Name — 2x per player        y=104+
        """
        try:
            self.tft.fill(self.bg)
            gc.collect()
            self._clock_active = False

            # Title — 2x, y=60 (safe top margin)
            title = "Players list"
            title_w = len(title) * font_small.WIDTH * 2
            self.tft.upscaled_text((self.width - title_w) // 2, 60, title,
                                   self.fg, bgcolor=None, upscaling=2)

            # Count — 1x, y=82
            count_str = "{} player{}".format(len(players), "s" if len(players) != 1 else "")
            count_y = 60 + font_small.HEIGHT * 2 + 6  # 82
            x = (self.width - len(count_str) * font_small.WIDTH) // 2
            self.tft.text(x, count_y, count_str, self.fg, self.bg)

            # Separator — y=96
            sep_y = count_y + font_small.HEIGHT + 6   # 96
            self.fill_rect_manual(10, sep_y, self.width - 20, 1, self.fg)

            y = sep_y + 8                              # 104
            line_h = font_small.HEIGHT * 2 + 6        # 22

            if not players:
                msg = "No players found"
                x = (self.width - len(msg) * font_small.WIDTH) // 2
                self.tft.text(x, y, msg, self.fg, self.bg)
                return

            # 2x items: "play Name" / "on   Name" / "off  Name"
            # At 2x: 16px per char; status=5 chars (80px), remaining for name
            max_name = (self.width - 10 - 5 * font_small.WIDTH * 2 - 10) // (font_small.WIDTH * 2)
            for p in players:
                if p.get("isplaying", 0):
                    status = "play "
                elif p.get("power", 0):
                    status = "on   "
                else:
                    status = "off  "
                name = p.get("name", "?")[:max_name]
                self.tft.upscaled_text(10, y, status + name, self.fg, bgcolor=None, upscaling=2)
                y += line_h
                if y + font_small.HEIGHT * 2 > self.height:
                    break
        finally:
            gc.collect()

    def show_player_detail(self, player_name, player_ip, status):
        """
        Full render of player detail screen.
        Layout (320x240, safe y_start=60):
            Player Name + IP (combo)  — 2x upscaled, centered    y=60
            ━━━━━━━━━━━━              — separator                y=82
            Artist                    — 2x upscaled              y=90
            Album                     — 2x upscaled              y=112
            Title                     — 2x upscaled              y=134
            Track number              — 2x upscaled              y=156
        """
        try:
            self.tft.fill(self.bg)
            gc.collect()
            self._clock_active = False

            # Player name + IP on same line — 2x upscaled, centered
            max_2x = (self.width - 20) // (font_small.WIDTH * 2)
            name = player_name[:max_2x]
            name_w = len(name) * font_small.WIDTH * 2
            # IP in parentheses after name, smaller
            ip_text = " ({})".format(player_ip)
            ip_w = len(ip_text) * font_small.WIDTH
            total_w = name_w + ip_w
            start_x = (self.width - total_w) // 2
            self.tft.upscaled_text(start_x, 60, name, self.fg,
                                   bgcolor=None, upscaling=2)
            self.tft.text(start_x + name_w, 60, ip_text, self.fg, self.bg)

            # Separator — y=82
            sep_y = 60 + font_small.HEIGHT * 2 + 6     # 82
            self.fill_rect_manual(10, sep_y, self.width - 20, 1, self.fg)

            # Store positions for partial updates (content starts at y=90)
            self._player_content_y = sep_y + 8                          # 90
            self._player_line_h = font_small.HEIGHT * 2 + 6             # 22 (2x)
            self._player_max_chars = (self.width - 20) // (font_small.WIDTH * 2)  # 18

            self._draw_player_content(status)
        finally:
            gc.collect()

    def _draw_player_content(self, status):
        """Draw (or overwrite) the dynamic content area using 2x upscaled text."""
        try:
            y = self._player_content_y
            line_h = self._player_line_h  # 22
            mc = self._player_max_chars   # 18

            def _put(text, y_pos):
                # Only draw if text is not empty after stripping
                if text and text.strip():
                    self.tft.upscaled_text(10, y_pos, text[:mc],
                                           self.fg, bgcolor=self.bg, upscaling=2)

            if status is None:
                _put("No data", y)
                return

            artist = str(status.get("artist") or "").strip()
            album = str(status.get("album") or "").strip()
            title = str(status.get("title") or "").strip()
            elapsed = int(status.get("time") or 0)
            duration = int(status.get("duration") or 0)
            track_num = status.get("track_num")
            track_total = status.get("track_total")

            # Draw artist, album, title only if non-empty
            for line in (artist, album, title):
                if line:
                    _put(line, y)
                    y += line_h

            # Track number at end (without play symbol and time prefix)
            # Format: "3/11 4:20 1:30" (track_num/track_total duration elapsed)
            track_line = ""
            if track_num is not None and track_num != "":
                def _fmt(secs):
                    return "{:d}:{:02d}".format(secs // 60, secs % 60)
                if track_total and track_total != "":
                    if duration:
                        track_line = "{}/{} {} {}".format(track_num, track_total, _fmt(duration), _fmt(elapsed))
                    elif elapsed:
                        track_line = "{}/{} {}".format(track_num, track_total, _fmt(elapsed))
                    else:
                        track_line = "{}/{}".format(track_num, track_total)
                else:
                    if duration:
                        track_line = "{} {} {}".format(track_num, _fmt(duration), _fmt(elapsed))
                    elif elapsed:
                        track_line = "{} {}".format(track_num, _fmt(elapsed))
                    else:
                        track_line = str(track_num)
            elif duration:
                def _fmt(secs):
                    return "{:d}:{:02d}".format(secs // 60, secs % 60)
                track_line = "{}/{}".format(_fmt(elapsed), _fmt(duration))
            elif elapsed:
                def _fmt(secs):
                    return "{:d}:{:02d}".format(secs // 60, secs % 60)
                track_line = _fmt(elapsed)

            _put(track_line, y)
        except Exception as e:
            print("_draw_player_content error:", e)

    def update_player_detail(self, status):
        """Partial update: redraw only the content area, no screen clear."""
        if not hasattr(self, "_player_content_y"):
            return
        self._draw_player_content(status)


# Example usage
data = [
    ("", "GW-5600"),
    ("Next Alarm:", "6:45"),
    ("Rem:", "Meet for breakfast"),
    ("TimeZone:", "America/Toronto"),
    ("Last Update", "18:30"),
]

display = Display()
# display.display_data(data)