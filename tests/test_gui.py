import os
import sys

import pytest

tk = pytest.importorskip("tkinter")

from memory_match.gui.app import App
from memory_match.gui.screens import MenuScreen, PlaceholderScreen, SetupScreen


@pytest.fixture
def app():
    if sys.platform.startswith("linux") and not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    ):
        pytest.skip("A graphical display is required for Tkinter tests.")
    try:
        root = App()
    except tk.TclError as error:
        pytest.skip(f"Tkinter display is unavailable: {error}")
    yield root
    root.destroy()


def test_menu_screen_opens(app):
    app.show(MenuScreen)
    assert isinstance(app._screen, MenuScreen)


def test_setup_screen_opens(app):
    app.show(SetupScreen)
    assert isinstance(app._screen, SetupScreen)
    assert app._screen.difficulty.get() == "EASY"


def test_leaderboard_placeholder_opens(app):
    app.show(
        PlaceholderScreen,
        title="Leaderboard",
        back_screen=MenuScreen,
    )
    assert isinstance(app._screen, PlaceholderScreen)


def test_start_placeholder_opens(app):
    app.show(
        PlaceholderScreen,
        title="Game",
        back_screen=SetupScreen,
        player="Ada",
    )
    assert isinstance(app._screen, PlaceholderScreen)


def test_how_to_play_opens_message(monkeypatch, app):
    app.show(MenuScreen)
    shown = []
    monkeypatch.setattr(
        "memory_match.gui.screens.messagebox.showinfo",
        lambda title, message: shown.append((title, message)),
    )

    app._screen._how_to_play()

    assert shown


def test_invalid_name_stays_on_setup(app):
    app.show(SetupScreen)
    app._screen.name_entry.delete(0, "end")
    app._screen.name_entry.insert(0, "!!!")
    app._screen._start()

    assert isinstance(app._screen, SetupScreen)
    assert app._screen.name_entry.get() == "!!!"
    assert app._screen.error_label.cget("text")


def test_valid_name_moves_to_placeholder(app):
    app.show(SetupScreen)
    app._screen.name_entry.delete(0, "end")
    app._screen.name_entry.insert(0, "Ada Lovelace")
    app._screen._start()

    assert isinstance(app._screen, PlaceholderScreen)
