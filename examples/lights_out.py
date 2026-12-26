"""Lights Out: pressing a tile flips it and its neighbours. Turn them all off."""

import random
import sys

from arcade_coder_reborn import ArcadeCoder, ArcadeCoderError, Frame

SIZE = 4  # tiles per side, each 3x3 pixels


def flip(lit, col, row):
    for c, r in ((col, row), (col + 1, row), (col - 1, row), (col, row + 1), (col, row - 1)):
        if 0 <= c < SIZE and 0 <= r < SIZE:
            lit ^= {(c, r)}


def draw(lit):
    frame = Frame()
    for col in range(SIZE):
        for row in range(SIZE):
            color = "yellow" if (col, row) in lit else "#000028"
            frame.rect(col * 3, row * 3, 2, 2, color)
    return frame


def main():
    with ArcadeCoder() as board:
        while True:
            lit = set()
            while not lit:
                for _ in range(8):  # shuffling with real moves keeps it solvable
                    flip(lit, random.randrange(SIZE), random.randrange(SIZE))
            board.show(draw(lit))
            while lit:
                x, y = board.wait_for_press()
                flip(lit, x // 3, y // 3)
                board.show(draw(lit))
            board.scroll("WIN!", "green")
            board.discard_presses()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except ArcadeCoderError as exc:
        sys.exit(str(exc))
