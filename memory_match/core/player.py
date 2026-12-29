def clean_player_name(text: str) -> str:
    """Trim and normalize a printable player name."""
    if not text.isprintable():
        raise ValueError("Name must contain printable characters only.")

    name = " ".join(text.split())
    if not 1 <= len(name) <= 20:
        raise ValueError("Name must be between 1 and 20 characters.")
    if not any(character.isalnum() for character in name):
        raise ValueError("Name must contain at least one letter or digit.")
    return name
