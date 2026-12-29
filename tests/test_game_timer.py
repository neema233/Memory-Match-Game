import random

from memory_match.core.card import CardState
from memory_match.core.difficulty import Difficulty
from memory_match.core.game import Game, SelectOutcome


class FakeClock:
    def __init__(self, value=0.0):
        self.value = value

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


def indexes_for_value(game, value):
    return [
        index
        for index in range(len(game.board))
        if game.board[index].value == value
    ]


def test_elapsed_is_zero_before_first_click_even_when_clock_moves():
    clock = FakeClock()
    game = Game("Player", Difficulty.EASY, clock=clock)

    clock.advance(25)

    assert game.elapsed == 0.0


def test_timer_starts_on_first_valid_selection():
    clock = FakeClock(10.0)
    game = Game("Player", Difficulty.EASY, clock=clock)

    clock.advance(8)
    game.select(0)
    clock.advance(3)

    assert game.elapsed == 3.0


def test_timer_continues_during_pending_mismatch():
    clock = FakeClock()
    game = Game("Player", Difficulty.EASY, clock=clock)
    first = 0
    second = next(
        index
        for index in range(len(game.board))
        if game.board[index].value != game.board[first].value
    )
    game.select(first)
    clock.advance(2)
    game.select(second)

    clock.advance(5)

    assert game.has_pending_mismatch
    assert game.elapsed == 7.0


def test_elapsed_is_frozen_after_completion():
    clock = FakeClock()
    game = Game("Player", Difficulty.EASY, rng=random.Random(3), clock=clock)
    for value in range(game.difficulty.pairs - 1):
        first, second = indexes_for_value(game, value)
        game.select(first)
        game.select(second)
        clock.advance(1)

    first, second = indexes_for_value(game, game.difficulty.pairs - 1)
    game.select(first)
    clock.advance(4)
    assert game.select(second) is SelectOutcome.COMPLETED
    elapsed_at_completion = game.elapsed

    clock.advance(100)

    assert game.elapsed == elapsed_at_completion


def test_new_game_starts_timer_and_board_state_fresh():
    clock = FakeClock(5.0)
    game = Game("Player", Difficulty.EASY, clock=clock)
    game.select(0)
    clock.advance(10)

    restarted = Game("Player", Difficulty.EASY, clock=clock)

    assert restarted.player == game.player
    assert restarted.difficulty is game.difficulty
    assert restarted.elapsed == 0.0
    assert restarted.attempts == 0
    assert restarted.matched_pairs == 0
    assert all(card.state is CardState.HIDDEN for card in restarted.board)
