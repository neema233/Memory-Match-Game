from enum import Enum


class Difficulty(Enum):
    """Available board sizes and their scoring limits."""

    EASY = ("Easy", 3, 4, 1000)
    MEDIUM = ("Medium", 4, 4, 1500)
    HARD = ("Hard", 4, 6, 2000)

    def __init__(
        self, label: str, rows: int, columns: int, max_score: int
    ) -> None:
        self._label = label
        self._rows = rows
        self._columns = columns
        self._max_score = max_score

    @property
    def label(self) -> str:
        """Return the display label."""
        return self._label

    @property
    def rows(self) -> int:
        """Return the board's row count."""
        return self._rows

    @property
    def columns(self) -> int:
        """Return the board's column count."""
        return self._columns

    @property
    def pairs(self) -> int:
        """Return the number of card pairs."""
        return self.rows * self.columns // 2

    @property
    def max_score(self) -> int:
        """Return the maximum possible score."""
        return self._max_score
