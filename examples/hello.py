"""Scroll a greeting, then draw a heart."""

from arcade_coder_reborn import ArcadeCoder, Frame

HEART = Frame.from_rows([
    "............",
    "..rr....rr..",
    ".rrrr..rrrr.",
    ".rrrrrrrrrr.",
    ".rrrrrrrrrr.",
    ".rrrrrrrrrr.",
    "..rrrrrrrr..",
    "...rrrrrr...",
    "....rrrr....",
    ".....rr.....",
    "............",
    "............",
])  # fmt: skip

with ArcadeCoder() as board:
    board.scroll("HELLO", "cyan")
    board.show(HEART)
