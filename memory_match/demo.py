import random
from pathlib import Path
import tempfile

from memory_match.core.card import CardState
from memory_match.core.difficulty import Difficulty
from memory_match.core.game import Game
from memory_match.storage.leaderboard import Leaderboard


SEED = 42
SECONDS_PER_CLICK = 1.0


class DemoClock:
    """Provide deterministic elapsed time for the automatic demo."""

    def __init__(self) -> None:
        self._time = 0.0

    def __call__(self) -> float:
        return self._time

    def advance(self, seconds: float) -> None:
        self._time += seconds


def _hidden_indexes(game: Game) -> list[int]:
    return [
        index
        for index, card in enumerate(game.board)
        if card.state is CardState.HIDDEN
    ]


def main() -> None:
    """Play an automatic Easy game and show its temporary leaderboard."""
    clock = DemoClock()
    game = Game(
        "Demo Player",
        Difficulty.EASY,
        rng=random.Random(SEED),
        clock=clock,
    )
    click_rng = random.Random(SEED)

    while not game.is_complete:
        first, second = click_rng.sample(_hidden_indexes(game), 2)
        game.select(first)
        clock.advance(SECONDS_PER_CLICK)
        outcome = game.select(second)
        clock.advance(SECONDS_PER_CLICK)
        if game.has_pending_mismatch:
            game.hide_mismatch()
        print(
            f"Attempt {game.attempts}: {outcome.name}; "
            f"pairs found {game.matched_pairs}/{game.difficulty.pairs}; "
            f"score {game.score}"
        )

    result = game.result()
    print(
        f"Result: {result.player} | {result.difficulty.label} | "
        f"{result.attempts} attempts | {result.elapsed:.2f} seconds | "
        f"score {result.score}"
    )
    with tempfile.TemporaryDirectory() as directory:
        leaderboard = Leaderboard(Path(directory) / "leaderboard.json")
        leaderboard.add(result)
        print("Temporary leaderboard:")
        for rank, entry in enumerate(leaderboard.top(Difficulty.EASY), start=1):
            print(
                f"{rank}. {entry.player} - {entry.score} points, "
                f"{entry.elapsed:.2f} seconds, {entry.attempts} attempts"
            )


if __name__ == "__main__":
    main()
