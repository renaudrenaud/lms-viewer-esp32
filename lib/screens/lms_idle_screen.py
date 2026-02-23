class LmsIdleScreen:
    def __init__(self, display, host, version, date_format):
        self._display = display
        self._host = host
        self._version = version
        self._date_format = date_format

    def render(self):
        self._display.show_lms_idle(self._host, self._version, self._date_format)

    def update(self):
        self._display.update_clock()
