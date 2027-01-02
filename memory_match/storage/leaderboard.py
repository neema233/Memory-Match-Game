import json
import os
from pathlib import Path
import tempfile
from typing import TextIO

from memory_match.core.difficulty import Difficulty
from memory_match.core.result import GameResult


class Leaderboard:
    """Read, rank, and safely persist completed game results."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    def add(self, result: GameResult) -> None:
        """Add a result and persist the updated leaderboard."""
        records = self._read_records()
        records.append(result)
        self._save(records)

    def top(
        self, difficulty: Difficulty, limit: int = 10
    ) -> list[GameResult]:
        """Return the best results for one difficulty."""
        if limit < 0:
            raise ValueError("Limit cannot be negative.")
        records = [
            result
            for result in self._read_records()
            if result.difficulty is difficulty
        ]
        records.sort(
            key=lambda result: (
                -result.score,
                result.elapsed,
                result.attempts,
            )
        )
        return records[:limit]

    def _read_records(self) -> list[GameResult]:
        try:
            content = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        except UnicodeDecodeError:
            self._backup_damaged_file()
            return []

        data = self._parse_records(content)
        if data is None:
            self._backup_damaged_file()
            return []
        records, damaged = self._validated_records(data)
        if damaged:
            self._backup_damaged_file()
        return records

    @staticmethod
    def _parse_records(content: str) -> list[object] | None:
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            return None
        if not isinstance(data, list):
            return None
        return data

    @staticmethod
    def _validated_records(
        data: list[object],
    ) -> tuple[list[GameResult], bool]:
        records: list[GameResult] = []
        damaged = False
        for item in data:
            try:
                if not isinstance(item, dict):
                    raise ValueError("Leaderboard record must be an object.")
                records.append(GameResult.from_dict(item))
            except ValueError:
                damaged = True
        return records, damaged

    def _backup_damaged_file(self) -> None:
        backup_path = self._path.with_suffix(self._path.suffix + ".bak")
        backup_path.write_bytes(self._path.read_bytes())

    def _save(self, records: list[GameResult]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self._write_temporary_file(records)
        try:
            os.replace(temporary_path, self._path)
        finally:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)

    def _write_temporary_file(self, records: list[GameResult]) -> str:
        temporary_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self._path.parent,
                prefix=f".{self._path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = temporary_file.name
                self._write_records(temporary_file, records)
        except (OSError, TypeError, UnicodeError):
            if temporary_path is not None and os.path.exists(temporary_path):
                os.unlink(temporary_path)
            raise
        if temporary_path is None:
            raise RuntimeError("Temporary leaderboard file was not created.")
        return temporary_path

    @staticmethod
    def _write_records(
        temporary_file: TextIO, records: list[GameResult]
    ) -> None:
        json.dump(
            [record.to_dict() for record in records],
            temporary_file,
            ensure_ascii=False,
            indent=2,
        )
        temporary_file.write("\n")
