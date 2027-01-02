import os
import random
import sys

import pytest

tk = pytest.importorskip("tkinter")

from memory_match.gui.app import App
from memory_match.core.card import CardState
from memory_match.core.difficulty import Difficulty
from memory_match.core.game import Game
from memory_match.core.result import GameResult
from memory_match.gui import screens
from memory_match.storage.leaderboard import Leaderboard
from memory_match.gui.screens import (
    GameScreen,
    LeaderboardScreen,
    MenuScreen,
    ResultScreen,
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


def finish_game(screen):
    pairs = {}
    for index, card in enumerate(screen.game.board):
        pairs.setdefault(card.value, []).append(index)
    for indexes in pairs.values():
        screen.card_buttons[indexes[0]].invoke()
        screen.card_buttons[indexes[1]].invoke()


def find_button(parent, label):
    for child in parent.winfo_children():
        if isinstance(child, tk.Button) and child.cget("text") == label:
            return child
        if hasattr(child, "winfo_children"):
            found = find_button(child, label)
            if found is not None:
                return found
    return None


def test_menu_screen_opens(app):
    app.show(MenuScreen)
    assert isinstance(app._screen, MenuScreen)


def test_menu_actions_open_setup_and_leaderboard(app, tmp_path):
    app.leaderboard_path = tmp_path / "leaderboard.json"
    screen = app.show(MenuScreen)

    assert find_button(screen, "Exit") is not None
    find_button(screen, "New Game").invoke()
    assert isinstance(app._screen, SetupScreen)

    screen = app.show(MenuScreen)
    find_button(screen, "Leaderboard").invoke()
    assert isinstance(app._screen, LeaderboardScreen)


def test_menu_exit_calls_window_destroy(monkeypatch, app):
    destroyed = []
    monkeypatch.setattr(app, "destroy", lambda: destroyed.append(True))
    screen = app.show(MenuScreen)

    find_button(screen, "Exit").invoke()

    assert destroyed == [True]
    monkeypatch.undo()


def test_setup_screen_opens(app):
    app.show(SetupScreen)
    assert isinstance(app._screen, SetupScreen)
    assert app._screen.difficulty.get() == "EASY"


def test_empty_leaderboard_opens_for_selected_difficulty(app, tmp_path):
    app.leaderboard_path = tmp_path / "leaderboard.json"
    screen = app.show(
        LeaderboardScreen,
        selected_difficulty=Difficulty.HARD,
    )

    assert isinstance(screen, LeaderboardScreen)
    assert screen._difficulty.get() == "Hard"
    assert screen._table.get_children() == ()
    assert screen._status.get() == "No results for Hard yet."


def test_leaderboard_selector_loads_selected_difficulty(app, tmp_path):
    app.leaderboard_path = tmp_path / "leaderboard.json"
    Leaderboard(app.leaderboard_path).add(
        GameResult("Ada", Difficulty.MEDIUM, 8, 20.0, 1350)
    )
    screen = app.show(LeaderboardScreen)

    screen._selector.set("Medium")
    screen._selector.event_generate("<<ComboboxSelected>>")
    app.update()

    assert screen._status.get() == ""
    assert screen._table.item(screen._table.get_children()[0], "values") == (
        "1",
        "Ada",
        "8",
        "00:20",
        "1350",
    )


def test_result_leaderboard_opens_for_result_difficulty(app, tmp_path):
    app.leaderboard_path = tmp_path / "leaderboard.json"
    result = GameResult("Ada", Difficulty.HARD, 12, 30.0, 1800)
    screen = app.show(ResultScreen, result=result)
    leaderboard_button = next(
        nested
        for child in screen.winfo_children()
        for nested in child.winfo_children()
        if isinstance(nested, tk.Button)
        and nested.cget("text") == "Leaderboard"
    )

    leaderboard_button.invoke()

    assert isinstance(app._screen, LeaderboardScreen)
    assert app._screen._difficulty.get() == "Hard"


def test_result_new_game_and_main_menu_actions(app):
    result = GameResult("Ada", Difficulty.MEDIUM, 8, 20.0, 1350)
    screen = app.show(ResultScreen, result=result)

    find_button(screen, "New Game").invoke()
    assert isinstance(app._screen, SetupScreen)

    screen = app.show(ResultScreen, result=result)
    find_button(screen, "Main Menu").invoke()
    assert isinstance(app._screen, MenuScreen)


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


def test_valid_name_moves_to_game_screen(app):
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


def test_game_screen_refreshes_all_stats_from_game_state(app):
    now = [10.0]
    game = Game(
        "Ada",
        Difficulty.EASY,
        rng=random.Random(0),
        clock=lambda: now[0],
    )
    screen = app.show(GameScreen, game=game)
    first = 0
    second = next(
        index
        for index in range(1, len(game.board))
        if game.board[index].value == game.board[first].value
    )

    screen.card_buttons[first].invoke()
    screen.card_buttons[second].invoke()
    now[0] += 65
    screen._refresh_timer()

    assert screen._stats["Time"].get() == "Time 01:05"
    assert screen._stats["Attempts"].get() == "Attempts 1"
    assert screen._stats["Matched pairs"].get() == "Matched pairs 1"
    assert screen._stats["Remaining pairs"].get() == "Remaining pairs 5"
    assert screen._stats["Score"].get() == f"Score {game.score}"


def test_game_controls_restart_and_return_to_menu(app):
    screen = create_game_screen(app)
    screen.card_buttons[0].invoke()

    find_button(screen, "Restart").invoke()
    restarted = app._screen
    assert isinstance(restarted, GameScreen)
    assert restarted.game.attempts == 0
    assert restarted.game.elapsed == 0
    assert all(card.state is CardState.HIDDEN for card in restarted.game.board)

    find_button(restarted, "Main Menu").invoke()
    assert isinstance(app._screen, MenuScreen)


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


def test_finishing_saves_one_result_and_shows_result_screen(
    monkeypatch, app, tmp_path
):
    monkeypatch.setattr(screens, "COMPLETION_DELAY_MS", 0)
    app.leaderboard_path = tmp_path / "leaderboard.json"
    screen = create_game_screen(app)
    finish_game(screen)

    saved_results = Leaderboard(app.leaderboard_path).top(Difficulty.EASY)
    assert len(saved_results) == 1
    app.update()

    assert isinstance(app._screen, ResultScreen)
    assert app._screen.result.player == "Ada"
    assert app._screen.result.difficulty is Difficulty.EASY
    minutes, seconds = divmod(int(screen.game.elapsed), 60)
    displayed_details = {
        child.cget("text")
        for child in app._screen.winfo_children()
        if isinstance(child, tk.Label)
    }
    assert {
        "Player: Ada",
        "Difficulty: Easy",
        f"Attempts: {screen.game.attempts}",
        f"Time: {minutes:02}:{seconds:02}",
        f"Final score: {screen.game.score}",
    }.issubset(displayed_details)
    result_buttons = [
        nested
        for child in app._screen.winfo_children()
        for nested in child.winfo_children()
        if isinstance(nested, tk.Button)
    ]
    assert {button.cget("text") for button in result_buttons} == {
        "Play Again",
        "New Game",
        "Leaderboard",
        "Main Menu",
    }
    play_again = next(
        button
        for button in result_buttons
        if button.cget("text") == "Play Again"
    )
    play_again.invoke()
    assert isinstance(app._screen, GameScreen)
    assert app._screen.game.player == "Ada"
    assert app._screen.game.difficulty is Difficulty.EASY


def test_leaving_during_result_delay_still_saves_once(
    monkeypatch, app, tmp_path
):
    monkeypatch.setattr(screens, "COMPLETION_DELAY_MS", 10000)
    app.leaderboard_path = tmp_path / "leaderboard.json"
    screen = create_game_screen(app)
    finish_game(screen)

    assert len(Leaderboard(app.leaderboard_path).top(Difficulty.EASY)) == 1
    app.show(MenuScreen)
    app.update()

    assert isinstance(app._screen, MenuScreen)
    assert len(Leaderboard(app.leaderboard_path).top(Difficulty.EASY)) == 1


def test_unfinished_game_does_not_save_result(app, tmp_path):
    app.leaderboard_path = tmp_path / "leaderboard.json"
    screen = create_game_screen(app)
    screen.card_buttons[0].invoke()
    app.show(MenuScreen)

    assert not app.leaderboard_path.exists()


def test_save_error_still_shows_result(monkeypatch, app, tmp_path):
    monkeypatch.setattr(screens, "COMPLETION_DELAY_MS", 0)
    app.leaderboard_path = tmp_path / "leaderboard.json"

    def fail_save(_leaderboard, _result):
        raise OSError("disk full")

    monkeypatch.setattr(Leaderboard, "add", fail_save)
    finish_game(create_game_screen(app))
    app.update()

    assert isinstance(app._screen, ResultScreen)
    error_labels = [
        child.cget("text")
        for child in app._screen.winfo_children()
        if isinstance(child, tk.Label)
        and child.cget("text").startswith("Could not save result:")
    ]
    assert error_labels == ["Could not save result: disk full"]


def test_leaderboard_read_error_shows_message_and_keeps_navigation(
    monkeypatch, app
):
    def fail_read(_leaderboard, _difficulty, limit=10):
        raise OSError("access denied")

    monkeypatch.setattr(Leaderboard, "top", fail_read)
    screen = app.show(LeaderboardScreen)

    assert screen._status.get() == "Could not read leaderboard: access denied"
    main_menu_button = next(
        child
        for child in screen.winfo_children()
        if isinstance(child, tk.Button)
    )
    main_menu_button.invoke()
    assert isinstance(app._screen, MenuScreen)
