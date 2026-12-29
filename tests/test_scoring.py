import random

import pytest

from memory_match.core.difficulty import Difficulty
from memory_match.core.game import Game, SelectOutcome
from memory_match.core.scoring import calculate_score


@pytest.mark.parametrize(
    ("difficulty", "attempts", "elapsed", "expected"),
    [
        (Difficulty.EASY, 6, 15, 900),
        (Difficulty.EASY, 10, 45, 540),
        (Difficulty.EASY, 20, 120, 270),
        (Difficulty.MEDIUM, 8, 20, 1350),
        (Difficulty.MEDIUM, 14, 60, 780),
        (Difficulty.MEDIUM, 30, 180, 362),
        (Difficulty.HARD, 12, 30, 1800),
        (Difficulty.HARD, 24, 120, 900),
        (Difficulty.HARD, 50, 300, 436),
    ],
)
def test_completed_game_reference_scores(difficulty, attempts, elapsed, expected):
    assert calculate_score(
        difficulty, difficulty.pairs, attempts, elapsed
    ) == expected


@pytest.mark.parametrize(
    ("matched_pairs", "attempts", "elapsed", "expected"),
    [(1, 2, 8, 112), (1, 3, 12, 87)],
)
def test_in_play_reference_scores(matched_pairs, attempts, elapsed, expected):
    assert calculate_score(
        Difficulty.MEDIUM, matched_pairs, attempts, elapsed
    ) == expected


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_zero_attempts_gives_zero(difficulty):
    assert calculate_score(difficulty, 0, 0, 0.0) == 0


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_score_bounds_and_monotonicity_for_valid_values(difficulty):
    for matched_pairs in range(difficulty.pairs + 1):
        first_attempt = max(matched_pairs, 1)
        attempt_scores = [
            calculate_score(difficulty, matched_pairs, attempts, 20.0)
            for attempts in range(first_attempt, first_attempt + 8)
        ]
        assert all(
            score >= next_score
            for score, next_score in zip(attempt_scores, attempt_scores[1:])
        )

        time_scores = [
            calculate_score(difficulty, matched_pairs, first_attempt, elapsed)
            for elapsed in (0.0, 5.0, 20.0, 100.0, 500.0)
        ]
        assert all(
            score >= next_score
            for score, next_score in zip(time_scores, time_scores[1:])
        )

        for attempts in range(first_attempt, first_attempt + 8):
            for elapsed in (0.0, 5.0, 20.0, 100.0, 500.0):
                score = calculate_score(
                    difficulty, matched_pairs, attempts, elapsed
                )
                assert 0 <= score <= difficulty.max_score


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_adding_a_match_never_decreases_score_at_same_moment(difficulty):
    for attempts in range(1, difficulty.pairs + 2):
        for matched_pairs in range(min(attempts, difficulty.pairs)):
            before = calculate_score(
                difficulty, matched_pairs, attempts, 20.0
            )
            after = calculate_score(
                difficulty, matched_pairs + 1, attempts, 20.0
            )
            assert after >= before


class FakeClock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


def test_game_score_stays_frozen_after_completion():
    clock = FakeClock()
    game = Game(
        "Player", Difficulty.EASY, rng=random.Random(9), clock=clock
    )
    indexes_by_value = {}
    for index, card in enumerate(game.board):
        indexes_by_value.setdefault(card.value, []).append(index)

    for value in range(game.difficulty.pairs):
        first, second = indexes_by_value[value]
        game.select(first)
        clock.advance(1)
        outcome = game.select(second)
        clock.advance(1)

    assert outcome is SelectOutcome.COMPLETED
    score_at_completion = game.score
    clock.advance(100)

    assert game.score == score_at_completion
