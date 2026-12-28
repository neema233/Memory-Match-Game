import pytest

from memory_match.core.card import Card, CardState
from memory_match.core.difficulty import Difficulty


@pytest.mark.parametrize(
    ("difficulty", "label", "rows", "columns", "pairs", "max_score"),
    [
        (Difficulty.EASY, "Easy", 3, 4, 6, 1000),
        (Difficulty.MEDIUM, "Medium", 4, 4, 8, 1500),
        (Difficulty.HARD, "Hard", 4, 6, 12, 2000),
    ],
)
def test_difficulty_metadata(
    difficulty, label, rows, columns, pairs, max_score
):
    assert difficulty.label == label
    assert difficulty.rows == rows
    assert difficulty.columns == columns
    assert difficulty.pairs == pairs
    assert difficulty.max_score == max_score


def test_new_card_is_hidden_with_read_only_properties():
    card = Card(3)

    assert card.value == 3
    assert card.state is CardState.HIDDEN
    with pytest.raises(AttributeError):
        card.value = 4
    with pytest.raises(AttributeError):
        card.state = CardState.MATCHED


def test_allowed_card_transitions():
    card = Card(0)

    card.reveal()
    assert card.state is CardState.REVEALED
    card.hide()
    assert card.state is CardState.HIDDEN
    card.reveal()
    card.match()
    assert card.state is CardState.MATCHED


@pytest.mark.parametrize(
    ("initial_state", "invalid_action"),
    [
        (CardState.HIDDEN, "hide"),
        (CardState.HIDDEN, "match"),
        (CardState.REVEALED, "reveal"),
        (CardState.MATCHED, "reveal"),
        (CardState.MATCHED, "hide"),
        (CardState.MATCHED, "match"),
    ],
)
def test_forbidden_transition_raises_without_changing_state(
    initial_state, invalid_action
):
    card = Card(0)
    if initial_state is CardState.REVEALED:
        card.reveal()
    elif initial_state is CardState.MATCHED:
        card.reveal()
        card.match()

    with pytest.raises(ValueError):
        getattr(card, invalid_action)()

    assert card.state is initial_state
