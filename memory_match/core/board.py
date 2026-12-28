import random
from collections.abc import Iterator

from memory_match.core.card import Card
from memory_match.core.difficulty import Difficulty


CARDS_PER_PAIR = 2


class Board:
    """Create and shuffle the cards for a difficulty level."""

    def __init__(
        self, difficulty: Difficulty, rng: random.Random | None = None
    ) -> None:
        self._cards = [
            Card(value)
            for value in range(difficulty.pairs)
            for _ in range(CARDS_PER_PAIR)
        ]
        randomizer = rng if rng is not None else random.Random()
        randomizer.shuffle(self._cards)

    def __len__(self) -> int:
        return len(self._cards)

    def __getitem__(self, index: int) -> Card:
        return self._cards[index]

    def __iter__(self) -> Iterator[Card]:
        return iter(self._cards)
