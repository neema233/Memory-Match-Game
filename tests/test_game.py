import random

import pytest

from memory_match.core.card import CardState
from memory_match.core.difficulty import Difficulty
from memory_match.core.game import Game, SelectOutcome


def make_game(seed=0):
    return Game("Player", Difficulty.EASY, rng=random.Random(seed))


def matching_indexes(game, value):
    return [
        index
        for index in range(len(game.board))
        if game.board[index].value == value
    ]


def complete_game(game):
    for value in range(game.difficulty.pairs):
        first, second = matching_indexes(game, value)
        game.select(first)
        game.select(second)


def test_gr02_at_most_two_unmatched_cards_can_be_revealed():
    game = make_game()
    first = 0
    second = next(
        index
        for index in range(len(game.board))
        if game.board[index].value != game.board[first].value
    )

    assert game.select(first) is SelectOutcome.REVEALED
    assert game.select(second) is SelectOutcome.MISMATCH
    assert sum(card.state is CardState.REVEALED for card in game.board) == 2
    assert game.select(next(
        index
        for index in range(len(game.board))
        if game.board[index].state is CardState.HIDDEN
    )) is SelectOutcome.IGNORED


def test_gr03_same_card_cannot_be_selected_twice():
    game = make_game()

    assert game.select(0) is SelectOutcome.REVEALED
    assert game.select(0) is SelectOutcome.IGNORED
    assert game.attempts == 0
    assert game.board[0].state is CardState.REVEALED


def test_gr04_matched_card_cannot_be_selected():
    game = make_game()
    first, second = matching_indexes(game, game.board[0].value)
    game.select(first)
    assert game.select(second) is SelectOutcome.MATCH

    assert game.select(first) is SelectOutcome.IGNORED
    assert game.board[first].state is CardState.MATCHED


def test_gr05_matched_cards_stay_visible_after_another_selection():
    game = make_game()
    first, second = matching_indexes(game, game.board[0].value)
    game.select(first)
    game.select(second)
    next_hidden = next(
        index
        for index in range(len(game.board))
        if game.board[index].state is CardState.HIDDEN
    )

    game.select(next_hidden)

    assert game.board[first].state is CardState.MATCHED
    assert game.board[second].state is CardState.MATCHED


def test_gr06_mismatch_cards_hide_when_hide_mismatch_is_called():
    game = make_game()
    first = 0
    second = next(
        index
        for index in range(len(game.board))
        if game.board[index].value != game.board[first].value
    )
    game.select(first)
    assert game.select(second) is SelectOutcome.MISMATCH
    assert game.board[first].state is CardState.REVEALED
    assert game.board[second].state is CardState.REVEALED

    game.hide_mismatch()

    assert game.board[first].state is CardState.HIDDEN
    assert game.board[second].state is CardState.HIDDEN
    assert not game.has_pending_mismatch


def test_gr07_selection_is_blocked_while_mismatch_is_pending():
    game = make_game()
    first = 0
    second = next(
        index
        for index in range(len(game.board))
        if game.board[index].value != game.board[first].value
    )
    third = next(
        index
        for index in range(len(game.board))
        if index not in (first, second)
        and game.board[index].state is CardState.HIDDEN
    )
    game.select(first)
    game.select(second)
    before_states = [card.state for card in game.board]
    before_attempts = game.attempts

    assert game.select(third) is SelectOutcome.IGNORED
    assert [card.state for card in game.board] == before_states
    assert game.attempts == before_attempts
    assert game.has_pending_mismatch


def test_gr08_attempt_counts_only_after_two_valid_cards():
    game = make_game()
    first = 0
    second = next(
        index for index in range(len(game.board)) if index != first
    )

    assert game.select(first) is SelectOutcome.REVEALED
    assert game.attempts == 0
    assert game.select(first) is SelectOutcome.IGNORED
    assert game.attempts == 0
    game.select(second)
    assert game.attempts == 1


def test_gr09_game_completes_when_every_pair_is_matched():
    game = make_game()

    complete_game(game)

    assert game.is_complete
    assert game.matched_pairs == game.difficulty.pairs
    assert game.remaining_pairs == 0
    assert game.attempts == game.difficulty.pairs


def test_gr12_completed_game_ignores_all_gameplay_actions():
    game = make_game()
    complete_game(game)
    before_states = [card.state for card in game.board]
    before_attempts = game.attempts
    before_pairs = game.matched_pairs

    assert game.select(0) is SelectOutcome.IGNORED
    game.hide_mismatch()

    assert [card.state for card in game.board] == before_states
    assert game.attempts == before_attempts
    assert game.matched_pairs == before_pairs


def test_ignored_selection_does_not_change_states_or_attempts():
    game = make_game()
    game.select(0)
    before_states = [card.state for card in game.board]
    before_attempts = game.attempts

    assert game.select(0) is SelectOutcome.IGNORED

    assert [card.state for card in game.board] == before_states
    assert game.attempts == before_attempts


def test_hide_mismatch_without_pending_mismatch_does_nothing():
    game = make_game()
    game.select(0)
    before_states = [card.state for card in game.board]
    before_attempts = game.attempts

    game.hide_mismatch()

    assert [card.state for card in game.board] == before_states
    assert game.attempts == before_attempts
    assert not game.has_pending_mismatch


@pytest.mark.parametrize("index", [-1, 12])
def test_out_of_range_indexes_raise_index_error(index):
    game = make_game()
    invalid_index = len(game.board) if index == 12 else index

    with pytest.raises(IndexError):
        game.select(invalid_index)


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_random_clicks_finish_game_for_fifty_seeds(difficulty):
    for seed in range(50):
        game = Game(
            "Player", difficulty, rng=random.Random(seed)
        )
        click_rng = random.Random(seed)

        while not game.is_complete:
            hidden = [
                index
                for index in range(len(game.board))
                if game.board[index].state is CardState.HIDDEN
            ]
            game.select(click_rng.choice(hidden))
            if game.has_pending_mismatch:
                game.hide_mismatch()
            assert sum(
                card.state is CardState.REVEALED for card in game.board
            ) <= 2

        assert game.matched_pairs == difficulty.pairs
