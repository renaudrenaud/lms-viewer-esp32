class PlayerScreen:
    def __init__(self, display, lms, player):
        self._display = display
        self._lms = lms
        self._player = player

    def render(self):
        status = self._lms.get_player_status(self._player["id"])
        self._display.show_player_detail(self._player["name"], self._player["ip"], status)

    def update(self):
        try:
            status = self._lms.get_player_status(self._player["id"])
            self._display.update_player_detail(status)
        except Exception as e:
            print("PlayerScreen.update error:", e)
