from enum import Enum, auto
import random
import time
from typing import Callable

from memory_match.core.board import Board
from memory_match.core.card import CardState
from memory_match.core.difficulty import Difficulty
from memory_match.core.result import GameResult
from memory_match.core.scoring import calculate_score


class SelectOutcome(Enum):
    """The result of selecting a card."""

    IGNORED = auto()
    REVEALED = auto()
    MATCH = auto()
    MISMATCH = auto()
    COMPLETED = auto()


class Game:
    """Track player selections and matching progress for one game."""

    def __init__(
        self,
        player: str,
        difficulty: Difficulty,
        *,
        rng: random.Random | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._player = player
        self._difficulty = difficulty
        self._board = Board(difficulty, rng=rng)
        self._clock = clock
        self._started_at: float | None = None
        self._completed_at: float | None = None
        self._open_cards: list[int] = []
        self._attempts = 0
        self._matched_pairs = 0
        self._has_pending_mismatch = False

    @property
    def player(self) -> str:
        """Return the player's name."""
        return self._player

    @property
    def difficulty(self) -> Difficulty:
        """Return this game's difficulty."""
        return self._difficulty

    @property
    def board(self) -> Board:
        """Return this game's board."""
        return self._board

    @property
    def attempts(self) -> int:
        """Return the number of completed two-card attempts."""
        return self._attempts

    @property
    def elapsed(self) -> float:
        """Return elapsed time since the first valid selection."""
        if self._started_at is None:
            return 0.0
        end_time = (
            self._completed_at
            if self._completed_at is not None
            else self._clock()
        )
        return end_time - self._started_at

    @property
    def score(self) -> int:
        """Return the current score."""
        return calculate_score(
            self.difficulty,
            self.matched_pairs,
            self.attempts,
            self.elapsed,
        )

    @property
    def matched_pairs(self) -> int:
        """Return the number of pairs matched so far."""
        return self._matched_pairs

    @property
    def remaining_pairs(self) -> int:
        """Return the number of pairs not yet matched."""
        return self.difficulty.pairs - self.matched_pairs

    @property
    def is_complete(self) -> bool:
        """Return whether every pair has been matched."""
        return self.matched_pairs == self.difficulty.pairs

    @property
    def has_pending_mismatch(self) -> bool:
        """Return whether a mismatch is waiting to be hidden."""
        return self._has_pending_mismatch

    def select(self, index: int) -> SelectOutcome:
        """Select a hidden card and resolve the attempt when its second card opens."""
        if index < 0 or index >= len(self.board):
            raise IndexError("Card index out of range.")
        if self.is_complete or self.has_pending_mismatch:
            return SelectOutcome.IGNORED
        if self.board[index].state is not CardState.HIDDEN:
            return SelectOutcome.IGNORED

        if self._started_at is None:
            self._started_at = self._clock()
        self.board[index].reveal()
        self._open_cards.append(index)
        if len(self._open_cards) == 1:
            return SelectOutcome.REVEALED
        return self._resolve_attempt()

    def hide_mismatch(self) -> None:
        """Hide both cards from a pending mismatch."""
        if not self.has_pending_mismatch:
            return
        for index in self._open_cards:
            self.board[index].hide()
        self._open_cards.clear()
        self._has_pending_mismatch = False

    def result(self) -> GameResult:
        """Return this game's result once every pair has been matched."""
        if not self.is_complete:
            raise ValueError("Game is not complete.")
        return GameResult(
            self.player,
            self.difficulty,
            self.attempts,
            self.elapsed,
            self.score,
        )

    def _resolve_attempt(self) -> SelectOutcome:
        self._attempts += 1
        first, second = self._open_cards
        first_card = self.board[first]
        second_card = self.board[second]
        if first_card.value != second_card.value:
            self._has_pending_mismatch = True
            return SelectOutcome.MISMATCH

        first_card.match()
        second_card.match()
        self._matched_pairs += 1
        self._open_cards.clear()
        if self.is_complete:
            self._completed_at = self._clock()
            return SelectOutcome.COMPLETED
        return SelectOutcome.MATCH
