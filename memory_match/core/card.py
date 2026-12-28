from enum import Enum, auto


class CardState(Enum):
    """The possible states of a memory-match card."""

    HIDDEN = auto()
    REVEALED = auto()
    MATCHED = auto()


class Card:
    """A card with a fixed value and controlled state transitions."""

    def __init__(self, value: int) -> None:
        self._value = value
        self._state = CardState.HIDDEN

    @property
    def value(self) -> int:
        """Return this card's value."""
        return self._value

    @property
    def state(self) -> CardState:
        """Return this card's current state."""
        return self._state

    def reveal(self) -> None:
        """Reveal a hidden card."""
        self._transition(CardState.HIDDEN, CardState.REVEALED)

    def hide(self) -> None:
        """Hide a revealed card."""
        self._transition(CardState.REVEALED, CardState.HIDDEN)

    def match(self) -> None:
        """Mark a revealed card as matched."""
        self._transition(CardState.REVEALED, CardState.MATCHED)

    def _transition(self, expected: CardState, target: CardState) -> None:
        if self._state is not expected:
            raise ValueError(f"Cannot change card from {self._state.name}.")
        self._state = target
