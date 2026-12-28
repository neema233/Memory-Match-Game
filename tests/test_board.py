import random
from collections import Counter

import pytest

from memory_match.core.board import Board
from memory_match.core.card import CardState
from memory_match.core.difficulty import Difficulty


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_board_has_two_hidden_cards_for_each_value(difficulty):
    board = Board(difficulty, rng=random.Random(1))

    assert len(board) == difficulty.rows * difficulty.columns
    assert Counter(card.value for card in board) == {
        value: 2 for value in range(difficulty.pairs)
    }
    assert all(card.state is CardState.HIDDEN for card in board)
    assert board[0] is next(iter(board))


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_same_seed_produces_same_order(difficulty):
    first = Board(difficulty, rng=random.Random(42))
    second = Board(difficulty, rng=random.Random(42))

    assert [card.value for card in first] == [card.value for card in second]


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_twenty_seeds_produce_multiple_orders(difficulty):
    orders = {
        tuple(card.value for card in Board(difficulty, rng=random.Random(seed)))
        for seed in range(20)
    }

    assert len(orders) > 1
