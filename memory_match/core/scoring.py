from memory_match.core.difficulty import Difficulty


ACCURACY_WEIGHT = 0.7
SPEED_WEIGHT = 0.3
SECONDS_PER_PAIR = 5.0


def calculate_score(
    difficulty: Difficulty,
    matched_pairs: int,
    attempts: int,
    elapsed: float,
) -> int:
    """Calculate a score from accuracy and speed."""
    if attempts == 0:
        return 0

    accuracy = matched_pairs / attempts
    par_time = SECONDS_PER_PAIR * difficulty.pairs
    speed = par_time / (par_time + elapsed)
    completion = matched_pairs / difficulty.pairs
    return round(
        difficulty.max_score
        * completion
        * (ACCURACY_WEIGHT * accuracy + SPEED_WEIGHT * speed)
    )
