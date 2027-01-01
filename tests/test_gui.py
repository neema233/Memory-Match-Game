import os
import random
import sys

import pytest

tk = pytest.importorskip("tkinter")

from memory_match.gui.app import App
from memory_match.core.card import CardState
from memory_match.core.difficulty import Difficulty
from memory_match.core.game import Game
from memory_match.gui import screens
from memory_match.gui.screens import (
    GameScreen,
    MenuScreen,
    PlaceholderScreen,
    SetupScreen,
)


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
    try:
        root.destroy()
    except tk.TclError:
        pass


def create_game_screen(app):
    game = Game("Ada", Difficulty.EASY, rng=random.Random(0))
    return app.show(GameScreen, game=game)


def mismatch_indexes(game):
    first = 0
    second = next(
        index
        for index in range(1, len(game.board))
        if game.board[index].value != game.board[first].value
    )
    return first, second


def click_mismatch(screen):
    first, second = mismatch_indexes(screen.game)
    screen.card_buttons[first].invoke()
    screen.card_buttons[second].invoke()
    return first, second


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

    assert isinstance(app._screen, GameScreen)
    assert app._screen.game.player == "Ada Lovelace"
    assert app._screen.game.difficulty is Difficulty.EASY


def test_game_screen_builds_difficulty_sized_board_and_stats(app):
    screen = create_game_screen(app)

    expected_cards = Difficulty.EASY.rows * Difficulty.EASY.columns
    assert len(screen.card_buttons) == expected_cards
    assert screen._stats["Remaining pairs"].get() == "Remaining pairs 6"


def test_mismatch_hides_after_configured_delay(monkeypatch, app):
    monkeypatch.setattr(screens, "MISMATCH_HIDE_DELAY_MS", 0)
    screen = create_game_screen(app)
    first, second = click_mismatch(screen)
    buttons = tuple(screen.card_buttons)

    assert screen.game.board[first].state is CardState.REVEALED
    assert screen.game.board[second].state is CardState.REVEALED
    assert screen.card_buttons[first].cget("text") != "?"
    assert screen.card_buttons[second].cget("text") != "?"
    app.update()

    assert screen.game.board[first].state is CardState.HIDDEN
    assert screen.game.board[second].state is CardState.HIDDEN
    assert screen.card_buttons[first].cget("text") == "?"
    assert screen.card_buttons[second].cget("text") == "?"
    assert screen._stats["Attempts"].get() == "Attempts 1"
    assert tuple(screen.card_buttons) == buttons


def test_third_click_during_mismatch_delay_changes_nothing(app):
    screen = create_game_screen(app)
    first, second = click_mismatch(screen)
    third = next(
        index
        for index in range(len(screen.game.board))
        if index not in (first, second)
    )
    before_states = tuple(card.state for card in screen.game.board)
    before_attempts = screen.game.attempts

    screen.card_buttons[third].invoke()

    assert tuple(card.state for card in screen.game.board) == before_states
    assert screen.game.attempts == before_attempts
    assert screen.game.board[third].state is CardState.HIDDEN


def test_restart_during_mismatch_delay_cancels_old_action(monkeypatch, app):
    monkeypatch.setattr(screens, "MISMATCH_HIDE_DELAY_MS", 0)
    old_screen = create_game_screen(app)
    first, second = click_mismatch(old_screen)

    app.show(
        GameScreen,
        game=Game(
            old_screen.game.player,
            old_screen.game.difficulty,
            rng=random.Random(1),
        ),
    )
    new_screen = app._screen
    app.update()

    assert old_screen.game.has_pending_mismatch
    assert old_screen.game.board[first].state is CardState.REVEALED
    assert old_screen.game.board[second].state is CardState.REVEALED
    assert new_screen.game.attempts == 0
    assert all(card.state is CardState.HIDDEN for card in new_screen.game.board)


@pytest.mark.parametrize("destination", ["menu", "close"])
def test_leaving_during_mismatch_delay_cancels_callbacks(app, destination):
    screen = create_game_screen(app)
    click_mismatch(screen)
    assert screen._after_jobs

    if destination == "menu":
        app.show(MenuScreen)
        app.update()
        assert isinstance(app._screen, MenuScreen)
    else:
        app.destroy()

    assert not screen._after_jobs


def test_completion_shows_main_menu_placeholder(monkeypatch, app):
    monkeypatch.setattr(screens, "COMPLETION_DELAY_MS", 0)
    screen = create_game_screen(app)
    pairs = {}
    for index, card in enumerate(screen.game.board):
        pairs.setdefault(card.value, []).append(index)

    for indexes in pairs.values():
        screen.card_buttons[indexes[0]].invoke()
        screen.card_buttons[indexes[1]].invoke()
    app.update()

    assert isinstance(app._screen, PlaceholderScreen)
    assert any(
        isinstance(child, tk.Button) and child.cget("text") == "Main Menu"
        for child in app._screen.winfo_children()
    )
