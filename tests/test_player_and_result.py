import math
import random

import pytest

from memory_match.core.difficulty import Difficulty
from memory_match.core.game import Game
from memory_match.core.player import clean_player_name
from memory_match.core.result import GameResult


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("  Ada Lovelace  ", "Ada Lovelace"),
        ("Ada   Lovelace", "Ada Lovelace"),
        ("  محمد علي  ", "محمد علي"),
        ("A" * 20, "A" * 20),
    ],
)
def test_clean_player_name_accepts_and_normalizes(text, expected):
    assert clean_player_name(text) == expected


@pytest.mark.parametrize(
    "text",
    ["", "   ", "!!!", "A" * 21, "Ada\nLovelace"],
)
def test_clean_player_name_rejects_invalid_names(text):
    with pytest.raises(ValueError):
        clean_player_name(text)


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


def test_game_result_requires_completion_and_has_expected_fields():
    player = clean_player_name("  Ada   Lovelace ")
    game = Game(player, Difficulty.EASY, rng=random.Random(12))
    with pytest.raises(ValueError):
        game.result()

    complete_game(game)
    result = game.result()

    assert result.player == "Ada Lovelace"
    assert result.difficulty is Difficulty.EASY
    assert result.attempts == Difficulty.EASY.pairs
    assert result.elapsed >= 0
    assert 0 <= result.score <= Difficulty.EASY.max_score


def test_game_result_dictionary_round_trip():
    result = GameResult("محمد علي", Difficulty.HARD, 15, 23.456, 1234)

    assert GameResult.from_dict(result.to_dict()) == GameResult(
        "محمد علي", Difficulty.HARD, 15, 23.46, 1234
    )


@pytest.mark.parametrize(
    "change",
    [
        lambda data: data.pop("score"),
        lambda data: data.update(player=4),
        lambda data: data.update(attempts=True),
        lambda data: data.update(elapsed=-1),
        lambda data: data.update(elapsed=math.nan),
        lambda data: data.update(difficulty="UNKNOWN"),
    ],
)
def test_game_result_from_dict_rejects_invalid_data(change):
    data = {
        "player": "Ada",
        "difficulty": "EASY",
        "attempts": 2,
        "elapsed": 3.5,
        "score": 900,
    }
    change(data)

    with pytest.raises(ValueError):
        GameResult.from_dict(data)
