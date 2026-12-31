import tkinter as tk
from pathlib import Path

from memory_match.gui import theme
from memory_match.gui.screens import MenuScreen


class App(tk.Tk):
    """Create the application window and manage its screens."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Memory Match")
        self.configure(background=theme.BACKGROUND)
        self.minsize(theme.MIN_WIDTH, theme.MIN_HEIGHT)
        self.resizable(True, True)
        self._screen: tk.Frame | None = None
        project_root = Path(__file__).resolve().parents[2]
        self.leaderboard_path = project_root / "data" / "leaderboard.json"
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.show(MenuScreen)

    def show(self, screen_class: type[tk.Frame], **kwargs: object) -> tk.Frame:
        """Replace the current screen with a new screen."""
        if self._screen is not None:
            self._screen.destroy()
        self._screen = screen_class(self, **kwargs)
        self._screen.pack(fill="both", expand=True)
        return self._screen

    def run(self) -> None:
        """Start the Tkinter event loop."""
        self.mainloop()
