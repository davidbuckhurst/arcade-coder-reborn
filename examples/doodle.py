"""Doodle: a drawing pad.

Pick a colour from the bottom row, then tap above it to draw; tap a square again
to rub it out. The light just above the palette marks the chosen colour. The dim
square in the bottom right corner wipes the picture.
"""

import sys

from arcade_coder_reborn import ArcadeCoder, ArcadeCoderError, Frame

# Left to right along the bottom row
PALETTE = [
    "red", "orange", "yellow", "green", "cyan", "blue",
    "purple", "magenta", "pink", "white", "#402000",
]  # fmt: skip
CANVAS_ROWS = 10


class Doodle:
    def __init__(self):
        self.picture = {}  # (x, y): colour
        self.chosen = 0

    def press(self, x, y):
        if y < CANVAS_ROWS:
            color = PALETTE[self.chosen]
            if self.picture.get((x, y)) == color:
                del self.picture[x, y]
            else:
                self.picture[x, y] = color
        elif y == CANVAS_ROWS + 1:
            if x < len(PALETTE):
                self.chosen = x
            else:
                self.picture.clear()

    def draw(self):
        frame = Frame()
        for position, color in self.picture.items():
            frame[position] = color
        for x, color in enumerate(PALETTE):
            frame[x, 11] = color
        frame[11, 11] = "#181818"
        frame[self.chosen, 10] = PALETTE[self.chosen]
        return frame


def main():
    doodle = Doodle()
    with ArcadeCoder() as board:
        board.show(doodle.draw())
        while True:
            doodle.press(*board.wait_for_press())
            for press in board.poll_presses():
                doodle.press(*press)
            board.show(doodle.draw())


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except ArcadeCoderError as exc:
        sys.exit(str(exc))
