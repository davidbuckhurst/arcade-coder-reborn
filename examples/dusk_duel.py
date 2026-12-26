"""Dusk Duel: one player sends the moths, the other keeps the lantern lit.

MOTHS (top half): tap a column to release a moth there. Tap the three rows
nearest you for a small fast one, or the next three for a broad slow one that
sways. Each costs one light from the bar along your edge, which refills slowly.
Save up for a swarm!

LANTERN (bottom half): tap a column to move there and throw a spark. Only two
sparks can be in the air at once. Every moth that lands dims the lantern.

The sky brightens as dawn approaches. The lantern wins by lasting about a minute.
Swap seats and play again.
"""

import math
import sys
import time

from arcade_coder_reborn import ArcadeCoder, ArcadeCoderError, Frame, run_game

SIZE = 12
DAWN = 300  # frames, at about five a second
MAX_LIGHT = 4
MAX_SPARKS = 2
MAX_ENERGY = 6
REFILL = 4  # frames for each light on the moths' bar


class Moth:
    def __init__(self, column, fast):
        self.fast = fast
        self.reach = 0 if fast else 1  # how far the wings stretch each side
        self.speed = 0.75 if fast else 0.4
        self.home = min(max(column, self.reach), SIZE - 1 - self.reach)
        self.y, self.age = 1.0, 0

    @property
    def x(self):
        sway = 0 if self.fast else round(1.5 * math.sin(self.age * 0.4))
        return min(max(self.home + sway, self.reach), SIZE - 1 - self.reach)

    @property
    def row(self):
        return min(int(self.y), SIZE - 1)

    def move(self):
        self.age += 1
        self.y += self.speed

    def draw(self, frame):
        if self.fast:
            frame[self.x, self.row] = "#ff3060"
            return
        if self.age % 4 < 2:  # wings open
            frame.rect(self.x - 1, self.row, 3, 1, "#6030c0")
        frame[self.x, self.row] = "white"


class Duel:
    def __init__(self):
        self.age = 0
        self.light = MAX_LIGHT
        self.energy = 3
        self.lantern = 5
        self.moths = []
        self.sparks = []  # [x, y]

    @property
    def winner(self):
        if self.light <= 0:
            return "moths"
        return "lantern" if self.age >= DAWN else None

    def tap(self, x, y):
        if y >= SIZE // 2:
            self.lantern = x
            if len(self.sparks) < MAX_SPARKS:
                self.sparks.append([x, SIZE - 1])
        elif self.energy:
            self.energy -= 1
            self.moths.append(Moth(x, fast=y < 3))

    def step(self, presses=()):
        """Advance one frame. Returns the winner once there is one."""
        for press in presses:
            self.tap(*press)
        self.age += 1
        if self.age % REFILL == 0:
            self.energy = min(self.energy + 1, MAX_ENERGY)

        for _ in range(2):  # sparks rise two rows a frame, checking each one
            for spark in self.sparks:
                spark[1] -= 1
            self._collide()
        self.sparks = [spark for spark in self.sparks if spark[1] > 0]
        for moth in self.moths:
            moth.move()
        self._collide()
        landed = [moth for moth in self.moths if moth.y >= SIZE - 1]
        self.moths = [moth for moth in self.moths if moth not in landed]
        self.light = max(self.light - len(landed), 0)
        return self.winner

    def _collide(self):
        for spark in list(self.sparks):
            for moth in self.moths:
                if spark[1] == moth.row and abs(spark[0] - moth.x) <= moth.reach:
                    self.sparks.remove(spark)
                    self.moths.remove(moth)
                    break

    def draw(self):
        dawn = self.age / DAWN
        frame = Frame((int(24 * dawn), int(8 * dawn), 6))
        frame.rect(0, 0, 2 * self.energy, 1, "#5000a0")
        for moth in self.moths:
            moth.draw(frame)
        for x, y in self.sparks:
            frame[x, y] = "#ffb000"
        for step in range(self.light, 0, -1):
            level = 120 // step
            frame.rect(self.lantern - step, SIZE - 1, 2 * step + 1, 1, (level, level // 3, 0))
        frame[self.lantern, SIZE - 1] = "#ffd060"
        return frame


def play(board):
    """Play one duel and return the winner."""
    duel = Duel()
    run_game(board, duel)
    board.show(duel.draw())
    time.sleep(1)
    return duel.winner


def main():
    with ArcadeCoder() as board:
        while True:
            if play(board) == "moths":
                board.scroll("MOTHS WIN", "purple")
            else:
                board.scroll("DAWN!", "orange")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except ArcadeCoderError as exc:
        sys.exit(str(exc))
