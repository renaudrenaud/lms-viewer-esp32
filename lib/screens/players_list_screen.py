class PlayersListScreen:
    def __init__(self, display, lms):
        self._display = display
        self._lms = lms
        self._players = []

    def render(self):
        self._display.show_message("Loading players...")
        self._players = self._lms.get_players()
        self._display.show_players_list(self._players)

    def update(self):
        self.render()

    @property
    def players(self):
        return self._players
