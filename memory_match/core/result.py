from dataclasses import dataclass
import math

from memory_match.core.difficulty import Difficulty


@dataclass(frozen=True)
class GameResult:
    """The completed-game details stored or displayed by the application."""

    player: str
    difficulty: Difficulty
    attempts: int
    elapsed: float
    score: int

    def to_dict(self) -> dict[str, str | int | float]:
        """Return a JSON-compatible representation of this result."""
        return {
            "player": self.player,
            "difficulty": self.difficulty.name,
            "attempts": self.attempts,
            "elapsed": round(self.elapsed, 2),
            "score": self.score,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "GameResult":
        """Create a result from validated dictionary data."""
        required_fields = {"player", "difficulty", "attempts", "elapsed", "score"}
        if not required_fields.issubset(data):
            raise ValueError("Result is missing required fields.")

        player = data["player"]
        if not isinstance(player, str):
            raise ValueError("Player must be a string.")
        return cls(
            player,
            _read_difficulty(data["difficulty"]),
            _read_nonnegative_integer(data["attempts"], "Attempts"),
            _read_elapsed(data["elapsed"]),
            _read_nonnegative_integer(data["score"], "Score"),
        )


def _read_difficulty(value: object) -> Difficulty:
    if not isinstance(value, str):
        raise ValueError("Difficulty must be a string.")
    try:
        return Difficulty[value]
    except KeyError as error:
        raise ValueError("Unknown difficulty.") from error


def _read_nonnegative_integer(value: object, label: str) -> int:
    if type(value) is not int:
        raise ValueError(f"{label} must be an integer.")
    if value < 0:
        raise ValueError(f"{label} cannot be negative.")
    return value


def _read_elapsed(value: object) -> float:
    if type(value) not in (int, float):
        raise ValueError("Elapsed time must be a number.")
    if value < 0:
        raise ValueError("Elapsed time cannot be negative.")
    if not math.isfinite(value):
        raise ValueError("Elapsed time must be finite.")
    return float(value)
