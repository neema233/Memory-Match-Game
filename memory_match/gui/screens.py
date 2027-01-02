from collections.abc import Callable
import tkinter as tk
from tkinter import messagebox, ttk

from memory_match.core.card import CardState
from memory_match.core.difficulty import Difficulty
from memory_match.core.game import Game, SelectOutcome
from memory_match.core.player import clean_player_name
from memory_match.core.result import GameResult
from memory_match.gui import theme
from memory_match.storage.leaderboard import Leaderboard

MISMATCH_HIDE_DELAY_MS = 800
TIMER_REFRESH_DELAY_MS = 200
COMPLETION_DELAY_MS = 600
SECONDS_PER_MINUTE = 60
SMALL_PADDING = 4
BOARD_VERTICAL_PADDING = 8
MENU_BUTTON_WIDTH = 16
FORM_BUTTON_WIDTH = 12
PLAYER_ENTRY_WIDTH = 24
RESULT_BUTTON_WIDTH = 13
STANDARD_BUTTON_WIDTH = 14
LEADERBOARD_ROW_COUNT = 10
LEADERBOARD_COLUMNS = (
    ("rank", "Rank", 60),
    ("player", "Player", 180),
    ("attempts", "Attempts", 100),
    ("time", "Time", 100),
    ("score", "Score", 100),
)


def _format_time(elapsed: float) -> str:
    total_seconds = int(elapsed)
    minutes, seconds = divmod(total_seconds, SECONDS_PER_MINUTE)
    return f"{minutes:02}:{seconds:02}"


def _action_button(
    parent: tk.Frame,
    text: str,
    command: Callable[[], None],
    width: int = STANDARD_BUTTON_WIDTH,
) -> tk.Button:
    return tk.Button(
        parent,
        text=text,
        command=command,
        font=(theme.FONT_FAMILY, theme.BUTTON_FONT_SIZE),
        background=theme.ACCENT,
        foreground="white",
        activebackground=theme.ACCENT,
        activeforeground="white",
        width=width,
    )


class MenuScreen(tk.Frame):
    """Show the main menu."""

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, background=theme.BACKGROUND)
        self._build()

    def _build(self) -> None:
        self._build_heading()
        self._build_actions()

    def _build_heading(self) -> None:
        tk.Label(
            self,
            text="Memory Match",
            font=(theme.FONT_FAMILY, theme.TITLE_FONT_SIZE, "bold"),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=(theme.SPACING * 3, theme.SPACING))

    def _build_actions(self) -> None:
        button_frame = tk.Frame(self, background=theme.BACKGROUND)
        button_frame.pack(pady=theme.SPACING)
        buttons = (
            ("New Game", self._new_game),
            ("Leaderboard", self._leaderboard),
            ("How to Play", self._how_to_play),
            ("Exit", self.master.destroy),
        )
        for text, command in buttons:
            _action_button(
                button_frame,
                text,
                command,
                width=MENU_BUTTON_WIDTH,
            ).pack(pady=theme.SPACING // 2)

    def _new_game(self) -> None:
        self.master.show(SetupScreen)

    def _leaderboard(self) -> None:
        self.master.show(
            LeaderboardScreen,
            selected_difficulty=Difficulty.EASY,
        )

    def _how_to_play(self) -> None:
        messagebox.showinfo(
            "How to Play",
            "Flip two cards at a time. Match all pairs to complete the game.",
        )


class SetupScreen(tk.Frame):
    """Collect a player name and difficulty."""

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, background=theme.BACKGROUND)
        self.difficulty = tk.StringVar(value=Difficulty.EASY.name)
        self.name_entry: tk.Entry
        self.error_label: tk.Label
        self._build()

    def _build(self) -> None:
        self._build_heading()
        self._build_form()
        self._build_actions()

    def _build_heading(self) -> None:
        tk.Label(
            self,
            text="New Game",
            font=(theme.FONT_FAMILY, theme.TITLE_FONT_SIZE, "bold"),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=(theme.SPACING * 2, theme.SPACING))

    def _build_form(self) -> None:
        form = tk.Frame(self, background=theme.BACKGROUND)
        form.pack(padx=theme.SPACING, pady=theme.SPACING)
        self._build_name_fields(form)
        self._build_difficulty(form)

    def _build_name_fields(self, form: tk.Frame) -> None:
        tk.Label(
            form,
            text="Player name",
            font=(theme.FONT_FAMILY, theme.FONT_SIZE),
            background=theme.BACKGROUND,
        ).pack(anchor="w")
        self.name_entry = tk.Entry(
            form,
            font=(theme.FONT_FAMILY, theme.FONT_SIZE),
            width=PLAYER_ENTRY_WIDTH,
        )
        self.name_entry.pack(pady=(theme.SPACING // 2, theme.SPACING // 3))
        self.name_entry.bind("<Return>", self._start_from_enter)
        self.name_entry.focus_set()

        self.error_label = tk.Label(
            form,
            text="",
            font=(theme.FONT_FAMILY, theme.FONT_SIZE),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        )
        self.error_label.pack(anchor="w")

    def _build_difficulty(self, form: tk.Frame) -> None:
        difficulty_frame = tk.Frame(form, background=theme.BACKGROUND)
        difficulty_frame.pack(pady=theme.SPACING)
        for difficulty in Difficulty:
            tk.Radiobutton(
                difficulty_frame,
                text=difficulty.label,
                variable=self.difficulty,
                value=difficulty.name,
                font=(theme.FONT_FAMILY, theme.FONT_SIZE),
                background=theme.BACKGROUND,
                activebackground=theme.BACKGROUND,
                selectcolor=theme.ACCENT,
            ).pack(side="left", padx=theme.SPACING // 2)

    def _build_actions(self) -> None:
        actions = tk.Frame(self, background=theme.BACKGROUND)
        actions.pack(pady=theme.SPACING)
        _action_button(
            actions,
            "Start",
            self._start,
            width=FORM_BUTTON_WIDTH,
        ).pack(side="left", padx=theme.SPACING // 2)
        _action_button(
            actions,
            "Back",
            lambda: self.master.show(MenuScreen),
            width=FORM_BUTTON_WIDTH,
        ).pack(side="left", padx=theme.SPACING // 2)

    def _start_from_enter(self, event: tk.Event) -> str:
        self._start()
        return "break"

    def _start(self) -> None:
        try:
            player = clean_player_name(self.name_entry.get())
        except ValueError as error:
            self.error_label.configure(text=str(error))
            self.name_entry.focus_set()
            return
        difficulty = Difficulty[self.difficulty.get()]
        self.error_label.configure(text="")
        self.master.show(
            GameScreen,
            game=Game(player, difficulty),
        )


class GameScreen(tk.Frame):
    """Display one game and forward player selections to its game model."""

    def __init__(self, master: tk.Tk, game: Game) -> None:
        super().__init__(master, background=theme.BACKGROUND)
        self.game = game
        self.card_buttons: list[tk.Button] = []
        self._after_jobs: set[str] = set()
        self._is_destroyed = False
        self._first_card_index: int | None = None
        self._mismatch_indexes: tuple[int, int] | None = None
        self._completion_handled = False
        self._notice = tk.StringVar()
        self._stats = {
            "Time": tk.StringVar(value="Time 00:00"),
            "Attempts": tk.StringVar(value="Attempts 0"),
            "Matched pairs": tk.StringVar(value="Matched pairs 0"),
            "Remaining pairs": tk.StringVar(
                value=f"Remaining pairs {game.difficulty.pairs}"
            ),
            "Score": tk.StringVar(value="Score 0"),
        }
        self._build()
        self._schedule(TIMER_REFRESH_DELAY_MS, self._refresh_timer)

    def _build(self) -> None:
        self._build_header()
        self._build_stats()
        self._build_notice()
        self._build_board()
        self._build_actions()

    def _build_header(self) -> None:
        tk.Label(
            self,
            text=(
                f"Player: {self.game.player}    "
                f"Difficulty: {self.game.difficulty.label}"
            ),
            font=(theme.FONT_FAMILY, theme.FONT_SIZE, "bold"),
            background=theme.BACKGROUND,
        ).pack(fill="x", pady=(theme.SPACING, theme.SPACING // 2))

    def _build_stats(self) -> None:
        stats_frame = tk.Frame(self, background=theme.BACKGROUND)
        stats_frame.pack(fill="x", padx=theme.SPACING)
        for column, value in enumerate(self._stats.values()):
            tk.Label(
                stats_frame,
                textvariable=value,
                font=(theme.FONT_FAMILY, theme.FONT_SIZE),
                background=theme.BACKGROUND,
            ).grid(
                row=0,
                column=column,
                sticky="ew",
                padx=SMALL_PADDING,
            )
            stats_frame.grid_columnconfigure(column, weight=1)

    def _build_notice(self) -> None:
        tk.Label(
            self,
            textvariable=self._notice,
            font=(theme.FONT_FAMILY, theme.FONT_SIZE),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack()

    def _build_board(self) -> None:
        board_frame = tk.Frame(self, background=theme.BACKGROUND)
        board_frame.pack(
            fill="both",
            expand=True,
            padx=theme.SPACING,
            pady=BOARD_VERTICAL_PADDING,
        )
        for row in range(self.game.difficulty.rows):
            board_frame.grid_rowconfigure(row, weight=1)
        for column in range(self.game.difficulty.columns):
            board_frame.grid_columnconfigure(column, weight=1)
        for index in range(len(self.game.board)):
            self._add_card_button(board_frame, index)

    def _add_card_button(self, parent: tk.Frame, index: int) -> None:
        button = tk.Button(
            parent,
            text="?",
            command=lambda card_index=index: self._select_card(card_index),
            font=(theme.FONT_FAMILY, theme.TITLE_FONT_SIZE, "bold"),
            background=theme.ACCENT,
            foreground="white",
            activebackground=theme.ACCENT,
            activeforeground="white",
        )
        button.grid(
            row=index // self.game.difficulty.columns,
            column=index % self.game.difficulty.columns,
            sticky="nsew",
            padx=SMALL_PADDING,
            pady=SMALL_PADDING,
        )
        self.card_buttons.append(button)

    def _build_actions(self) -> None:
        actions = tk.Frame(self, background=theme.BACKGROUND)
        actions.pack(fill="x", pady=(theme.SPACING // 2, theme.SPACING))
        _action_button(
            actions,
            "Restart",
            lambda: self.master.show(
                GameScreen,
                game=Game(self.game.player, self.game.difficulty),
            ),
        ).pack(side="left", expand=True)
        _action_button(
            actions,
            "Main Menu",
            lambda: self.master.show(MenuScreen),
        ).pack(side="left", expand=True)

    def _select_card(self, index: int) -> None:
        outcome = self.game.select(index)
        if outcome is SelectOutcome.IGNORED:
            return
        self._refresh_stats()
        if outcome is SelectOutcome.REVEALED:
            self._first_card_index = index
            self._render_card(index)
        elif outcome is SelectOutcome.MATCH:
            self._render_pair(index)
        elif outcome is SelectOutcome.MISMATCH:
            self._show_mismatch(index)
        elif outcome is SelectOutcome.COMPLETED:
            self._render_pair(index)
            self._complete_game()

    def _show_mismatch(self, second_index: int) -> None:
        if self._first_card_index is None:
            raise RuntimeError("Mismatch outcome has no first card.")
        self._mismatch_indexes = (self._first_card_index, second_index)
        self._render_card(second_index)
        self._schedule(MISMATCH_HIDE_DELAY_MS, self._hide_mismatch)

    def _complete_game(self) -> None:
        if self._completion_handled:
            return
        self._completion_handled = True
        result = self.game.result()
        save_error = None
        try:
            Leaderboard(self.master.leaderboard_path).add(result)
        except OSError as error:
            save_error = f"Could not save result: {error}"
            self._notice.set(save_error)
        self._schedule(
            COMPLETION_DELAY_MS,
            lambda: self.master.show(
                ResultScreen,
                result=result,
                save_error=save_error,
            ),
        )

    def _render_pair(self, second_index: int) -> None:
        if self._first_card_index is None:
            raise RuntimeError("Pair outcome has no first card.")
        self._render_card(self._first_card_index)
        self._render_card(second_index)
        self._first_card_index = None

    def _render_card(self, index: int) -> None:
        card = self.game.board[index]
        if card.state is CardState.HIDDEN:
            text = "?"
        else:
            text = theme.CARD_SYMBOLS[card.value]
            if card.state is CardState.MATCHED:
                text += " ✓"
        self.card_buttons[index].configure(text=text)

    def _hide_mismatch(self) -> None:
        if self._mismatch_indexes is None:
            return
        self.game.hide_mismatch()
        for index in self._mismatch_indexes:
            self._render_card(index)
        self._mismatch_indexes = None
        self._first_card_index = None
        self._refresh_stats()

    def _refresh_timer(self) -> None:
        self._refresh_stats()
        if not self.game.is_complete:
            self._schedule(TIMER_REFRESH_DELAY_MS, self._refresh_timer)

    def _refresh_stats(self) -> None:
        self._stats["Time"].set(f"Time {_format_time(self.game.elapsed)}")
        self._stats["Attempts"].set(f"Attempts {self.game.attempts}")
        self._stats["Matched pairs"].set(
            f"Matched pairs {self.game.matched_pairs}"
        )
        self._stats["Remaining pairs"].set(
            f"Remaining pairs {self.game.remaining_pairs}"
        )
        self._stats["Score"].set(f"Score {self.game.score}")

    def _schedule(
        self, delay_ms: int, callback: Callable[[], None]
    ) -> str:
        job_id = self.after(
            delay_ms,
            lambda: self._run_scheduled(job_id, callback),
        )
        self._after_jobs.add(job_id)
        return job_id

    def _run_scheduled(
        self, job_id: str, callback: Callable[[], None]
    ) -> None:
        self._after_jobs.discard(job_id)
        if not self._is_destroyed:
            callback()

    def destroy(self) -> None:
        self._is_destroyed = True
        for job_id in tuple(self._after_jobs):
            try:
                self.after_cancel(job_id)
            except tk.TclError:
                pass
        self._after_jobs.clear()
        super().destroy()


class ResultScreen(tk.Frame):
    """Show a completed result and the available next steps."""

    def __init__(
        self,
        master: tk.Tk,
        result: GameResult,
        save_error: str | None = None,
    ) -> None:
        super().__init__(master, background=theme.BACKGROUND)
        self.result = result
        self._build(save_error)

    def _build(self, save_error: str | None) -> None:
        self._build_heading()
        self._build_details(save_error)
        self._build_actions()

    def _build_heading(self) -> None:
        tk.Label(
            self,
            text="Game complete",
            font=(theme.FONT_FAMILY, theme.TITLE_FONT_SIZE, "bold"),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=(theme.SPACING * 2, theme.SPACING))

    def _build_details(self, save_error: str | None) -> None:
        details = (
            f"Player: {self.result.player}",
            f"Difficulty: {self.result.difficulty.label}",
            f"Attempts: {self.result.attempts}",
            f"Time: {_format_time(self.result.elapsed)}",
            f"Final score: {self.result.score}",
        )
        for detail in details:
            tk.Label(
                self,
                text=detail,
                font=(theme.FONT_FAMILY, theme.FONT_SIZE),
                background=theme.BACKGROUND,
            ).pack(pady=SMALL_PADDING)
        self._build_save_error(save_error)

    def _build_save_error(self, save_error: str | None) -> None:
        tk.Label(
            self,
            text=save_error or "",
            font=(theme.FONT_FAMILY, theme.FONT_SIZE),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=SMALL_PADDING)

    def _build_actions(self) -> None:
        actions = tk.Frame(self, background=theme.BACKGROUND)
        actions.pack(fill="x", pady=theme.SPACING)
        buttons = (
            ("Play Again", self._play_again),
            ("New Game", lambda: self.master.show(SetupScreen)),
            ("Leaderboard", self._leaderboard),
            ("Main Menu", lambda: self.master.show(MenuScreen)),
        )
        for text, command in buttons:
            _action_button(
                actions,
                text,
                command,
                width=RESULT_BUTTON_WIDTH,
            ).pack(
                side="left",
                expand=True,
                padx=SMALL_PADDING,
            )

    def _play_again(self) -> None:
        self.master.show(
            GameScreen,
            game=Game(self.result.player, self.result.difficulty),
        )

    def _leaderboard(self) -> None:
        self.master.show(
            LeaderboardScreen,
            selected_difficulty=self.result.difficulty,
        )


class LeaderboardScreen(tk.Frame):
    """Show ranked results for the selected difficulty."""

    def __init__(
        self,
        master: tk.Tk,
        selected_difficulty: Difficulty = Difficulty.EASY,
    ) -> None:
        super().__init__(master, background=theme.BACKGROUND)
        self._difficulty = tk.StringVar(value=selected_difficulty.label)
        self._status = tk.StringVar()
        self._build()
        self._load_results()

    def _build(self) -> None:
        self._build_heading()
        self._build_selector()
        self._build_table()
        self._build_status()
        self._build_actions()

    def _build_heading(self) -> None:
        tk.Label(
            self,
            text="Leaderboard",
            font=(theme.FONT_FAMILY, theme.TITLE_FONT_SIZE, "bold"),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=(theme.SPACING, theme.SPACING // 2))

    def _build_status(self) -> None:
        tk.Label(
            self,
            textvariable=self._status,
            font=(theme.FONT_FAMILY, theme.FONT_SIZE),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=theme.SPACING // 2)

    def _build_actions(self) -> None:
        _action_button(
            self,
            "Main Menu",
            lambda: self.master.show(MenuScreen),
        ).pack(pady=theme.SPACING)

    def _build_selector(self) -> None:
        self._selector = ttk.Combobox(
            self,
            textvariable=self._difficulty,
            values=tuple(difficulty.label for difficulty in Difficulty),
            state="readonly",
            width=16,
        )
        self._selector.pack(pady=theme.SPACING // 2)
        self._selector.bind("<<ComboboxSelected>>", self._load_results)

    def _build_table(self) -> None:
        columns = ("rank", "player", "attempts", "time", "score")
        self._table = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            height=LEADERBOARD_ROW_COUNT,
        )
        for column, title, width in LEADERBOARD_COLUMNS:
            self._table.heading(column, text=title)
            self._table.column(column, width=width, anchor="center")
        self._table.pack(fill="both", expand=True, padx=theme.SPACING)

    def _load_results(self, event: tk.Event | None = None) -> None:
        if event is not None and event.widget is not self._selector:
            return
        self._clear_table()
        difficulty = self._selected_difficulty()
        try:
            results = Leaderboard(self.master.leaderboard_path).top(difficulty)
        except OSError as error:
            self._status.set(f"Could not read leaderboard: {error}")
            return
        self._display_results(difficulty, results)

    def _clear_table(self) -> None:
        for item in self._table.get_children():
            self._table.delete(item)

    def _selected_difficulty(self) -> Difficulty:
        return next(
            item for item in Difficulty if item.label == self._difficulty.get()
        )

    def _display_results(
        self, difficulty: Difficulty, results: list[GameResult]
    ) -> None:
        if not results:
            self._status.set(f"No results for {difficulty.label} yet.")
            return
        self._status.set("")
        for rank, result in enumerate(results, start=1):
            self._table.insert(
                "",
                "end",
                values=(
                    rank,
                    result.player,
                    result.attempts,
                    _format_time(result.elapsed),
                    result.score,
                ),
            )
