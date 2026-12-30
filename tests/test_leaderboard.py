import json
import os

import pytest

from memory_match.core.difficulty import Difficulty
from memory_match.core.result import GameResult
from memory_match.storage.leaderboard import Leaderboard


def result(
    player,
    score=500,
    elapsed=20.0,
    attempts=8,
    difficulty=Difficulty.EASY,
):
    return GameResult(player, difficulty, attempts, elapsed, score)


def test_missing_file_is_empty_and_first_add_creates_parent_and_file(tmp_path):
    path = tmp_path / "nested" / "data" / "leaderboard.json"
    leaderboard = Leaderboard(path)

    assert leaderboard.top(Difficulty.EASY) == []
    leaderboard.add(result("Ada"))

    assert path.is_file()
    assert len(leaderboard.top(Difficulty.EASY)) == 1


def test_results_persist_between_leaderboard_objects(tmp_path):
    path = tmp_path / "leaderboard.json"
    Leaderboard(path).add(result("Ada"))

    assert Leaderboard(path).top(Difficulty.EASY) == [result("Ada")]


def test_results_sort_by_score(tmp_path):
    leaderboard = Leaderboard(tmp_path / "leaderboard.json")
    leaderboard.add(result("Low score", score=400))
    leaderboard.add(result("High score", score=900))

    assert [item.player for item in leaderboard.top(Difficulty.EASY)] == [
        "High score",
        "Low score",
    ]


def test_equal_scores_sort_by_faster_time(tmp_path):
    leaderboard = Leaderboard(tmp_path / "leaderboard.json")
    leaderboard.add(result("Slower", score=900, elapsed=25, attempts=8))
    leaderboard.add(result("Faster", score=900, elapsed=20, attempts=10))

    assert [item.player for item in leaderboard.top(Difficulty.EASY)] == [
        "Faster",
        "Slower",
    ]


def test_equal_scores_and_times_sort_by_fewer_attempts(tmp_path):
    leaderboard = Leaderboard(tmp_path / "leaderboard.json")
    leaderboard.add(result("More attempts", score=900, elapsed=20, attempts=10))
    leaderboard.add(result("Fewer attempts", score=900, elapsed=20, attempts=8))

    assert [item.player for item in leaderboard.top(Difficulty.EASY)] == [
        "Fewer attempts",
        "More attempts",
    ]


def test_difficulties_are_separate_and_limit_is_applied(tmp_path):
    leaderboard = Leaderboard(tmp_path / "leaderboard.json")
    leaderboard.add(result("Easy top", score=900))
    leaderboard.add(result("Easy next", score=800))
    leaderboard.add(result("Hard top", score=1000, difficulty=Difficulty.HARD))

    assert [item.player for item in leaderboard.top(Difficulty.EASY, limit=1)] == [
        "Easy top"
    ]
    assert [item.player for item in leaderboard.top(Difficulty.HARD)] == [
        "Hard top"
    ]
    assert leaderboard.top(Difficulty.MEDIUM) == []


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"{ invalid json",
        b"\xff\xfe",
        b'{"not": "a list"}',
    ],
)
def test_damaged_file_returns_empty_and_creates_backup(tmp_path, content):
    path = tmp_path / "leaderboard.json"
    path.write_bytes(content)
    leaderboard = Leaderboard(path)

    assert leaderboard.top(Difficulty.EASY) == []
    assert path.with_suffix(".json.bak").read_bytes() == content


def test_invalid_record_is_backed_up_and_valid_records_are_kept(tmp_path):
    path = tmp_path / "leaderboard.json"
    valid = result("Valid").to_dict()
    invalid = result("Invalid").to_dict()
    invalid["score"] = -1
    content = json.dumps([valid, invalid]).encode("utf-8")
    path.write_bytes(content)

    results = Leaderboard(path).top(Difficulty.EASY)

    assert results == [result("Valid")]
    assert path.with_suffix(".json.bak").read_bytes() == content


def test_replace_failure_preserves_original_and_raises(tmp_path, monkeypatch):
    path = tmp_path / "leaderboard.json"
    original = json.dumps([result("Original").to_dict()]).encode("utf-8")
    path.write_bytes(original)
    leaderboard = Leaderboard(path)

    def fail_replace(source, destination):
        raise OSError("replace failed")

    monkeypatch.setattr(os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        leaderboard.add(result("New"))

    assert path.read_bytes() == original
    assert Leaderboard(path).top(Difficulty.EASY) == [result("Original")]
