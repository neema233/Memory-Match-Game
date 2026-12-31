import tkinter as tk
from tkinter import messagebox

from memory_match.core.difficulty import Difficulty
from memory_match.core.player import clean_player_name
from memory_match.gui import theme


class MenuScreen(tk.Frame):
    """Show the main menu."""

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, background=theme.BACKGROUND)
        self._build()

    def _build(self) -> None:
        tk.Label(
            self,
            text="Memory Match",
            font=(theme.FONT_FAMILY, theme.TITLE_FONT_SIZE, "bold"),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=(theme.SPACING * 3, theme.SPACING))

        button_frame = tk.Frame(self, background=theme.BACKGROUND)
        button_frame.pack(pady=theme.SPACING)
        buttons = (
            ("New Game", self._new_game),
            ("Leaderboard", self._leaderboard),
            ("How to Play", self._how_to_play),
            ("Exit", self.master.destroy),
        )
        for text, command in buttons:
            tk.Button(
                button_frame,
                text=text,
                command=command,
                font=(theme.FONT_FAMILY, theme.BUTTON_FONT_SIZE),
                background=theme.ACCENT,
                foreground="white",
                activebackground=theme.ACCENT,
                activeforeground="white",
                width=16,
            ).pack(pady=theme.SPACING // 2)

    def _new_game(self) -> None:
        self.master.show(SetupScreen)

    def _leaderboard(self) -> None:
        self.master.show(
            PlaceholderScreen,
            title="Leaderboard",
            back_screen=MenuScreen,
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
        tk.Label(
            self,
            text="New Game",
            font=(theme.FONT_FAMILY, theme.TITLE_FONT_SIZE, "bold"),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=(theme.SPACING * 2, theme.SPACING))

        form = tk.Frame(self, background=theme.BACKGROUND)
        form.pack(padx=theme.SPACING, pady=theme.SPACING)
        tk.Label(
            form,
            text="Player name",
            font=(theme.FONT_FAMILY, theme.FONT_SIZE),
            background=theme.BACKGROUND,
        ).pack(anchor="w")
        self.name_entry = tk.Entry(
            form,
            font=(theme.FONT_FAMILY, theme.FONT_SIZE),
            width=24,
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

        actions = tk.Frame(self, background=theme.BACKGROUND)
        actions.pack(pady=theme.SPACING)
        tk.Button(
            actions,
            text="Start",
            command=self._start,
            font=(theme.FONT_FAMILY, theme.BUTTON_FONT_SIZE),
            background=theme.ACCENT,
            foreground="white",
            activebackground=theme.ACCENT,
            activeforeground="white",
            width=12,
        ).pack(side="left", padx=theme.SPACING // 2)
        tk.Button(
            actions,
            text="Back",
            command=lambda: self.master.show(MenuScreen),
            font=(theme.FONT_FAMILY, theme.BUTTON_FONT_SIZE),
            background=theme.ACCENT,
            foreground="white",
            activebackground=theme.ACCENT,
            activeforeground="white",
            width=12,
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
            PlaceholderScreen,
            title="Game",
            back_screen=SetupScreen,
            player=player,
            difficulty=difficulty,
        )


class PlaceholderScreen(tk.Frame):
    """Provide a temporary screen until later steps add its real screen."""

    def __init__(
        self,
        master: tk.Tk,
        title: str,
        back_screen: type[tk.Frame],
        **kwargs: object,
    ) -> None:
        super().__init__(master, background=theme.BACKGROUND)
        tk.Label(
            self,
            text=title,
            font=(theme.FONT_FAMILY, theme.TITLE_FONT_SIZE, "bold"),
            background=theme.BACKGROUND,
            foreground=theme.ACCENT,
        ).pack(pady=(theme.SPACING * 3, theme.SPACING))
        tk.Button(
            self,
            text="Back",
            command=lambda: master.show(back_screen),
            font=(theme.FONT_FAMILY, theme.BUTTON_FONT_SIZE),
            background=theme.ACCENT,
            foreground="white",
            activebackground=theme.ACCENT,
            activeforeground="white",
            width=12,
        ).pack(pady=theme.SPACING)
