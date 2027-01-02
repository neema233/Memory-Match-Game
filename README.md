# Memory Match

Memory Match is a Python memory-card game with a Tkinter interface, three
difficulty levels, and a persistent leaderboard. Game rules, storage, and the
graphical interface are kept in separate modules.

Run the tests from the project root with `pytest`.

Start the graphical game with `python -m memory_match`.

The score combines completion, accuracy, and speed:

```text
accuracy   = matched_pairs / attempts (0 when attempts is 0)
par_time   = 5 seconds * difficulty.pairs
speed      = par_time / (par_time + elapsed_seconds)
completion = matched_pairs / difficulty.pairs
score      = round(max_score * completion
                   * (0.7 * accuracy + 0.3 * speed))
```

Only completed games are saved. A completed game earns more for matching
pairs, fewer attempts, and less elapsed time.

Run the automatic, core-only text demo with `python -m memory_match.demo`.
It plays a seeded Easy game and saves its example ranking in a temporary directory.
