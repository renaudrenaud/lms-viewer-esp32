class ScreenManager:
    def __init__(self, screens):
        self._screens = list(screens)
        self._idx = 0

    def render(self):
        if self._screens:
            self._screens[self._idx].render()

    def next(self):
        if self._screens:
            self._idx = (self._idx + 1) % len(self._screens)
            self._screens[self._idx].render()

    def prev(self):
        if self._screens:
            self._idx = (self._idx - 1) % len(self._screens)
            self._screens[self._idx].render()

    def update(self):
        if self._screens:
            self._screens[self._idx].update()

    def set_screens(self, screens, idx=0):
        self._screens = list(screens)
        self._idx = min(idx, len(self._screens) - 1) if self._screens else 0

    @property
    def current(self):
        return self._screens[self._idx] if self._screens else None
