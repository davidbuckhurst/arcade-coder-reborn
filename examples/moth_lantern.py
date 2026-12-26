"""Moth Lantern: keep a lantern burning through five nights.

Tap a column to carry the lantern there and throw a spark straight up. Moths
flutter down towards the light, and each one that lands dims it: the glow beside
the lantern shows how much is left. Yellow-green fireflies are friends. Let them
land to brighten the lantern. On the last night, watch for the great moon moth.
"""

import math
import random
import sys
import time

from arcade_coder_reborn import ArcadeCoder, ArcadeCoderError, Frame, run_game

SIZE = 12
MAX_LIGHT = 3
MAX_SPARKS = 3

# moths, frames between arrivals, rows per frame, sway in columns, wing colour
NIGHTS = [
    (6, 14, 0.25, 0.0, "#5030a0"),
    (8, 12, 0.28, 1.5, "#a03070"),
    (10, 10, 0.32, 2.0, "#2060a0"),
    (12, 9, 0.36, 2.5, "#a04010"),
    (10, 10, 0.34, 3.0, "#707070"),
]


class Flyer:
    def __init__(self, kind, speed, sway, color):
        self.kind, self.speed, self.sway, self.color = kind, speed, sway, color
        self.hits_left = 4 if kind == "moon" else 1
        self.reach = 2 if kind == "moon" else 0 if kind == "firefly" else 1
        margin = min(int(sway) + self.reach, 5)
        self.home = random.randint(margin, SIZE - 1 - margin)
        self.phase = random.uniform(0, 2 * math.pi)
        self.y, self.age = 0.0, 0

    @property
    def x(self):
        x = round(self.home + self.sway * math.sin(self.phase + self.age * 0.25))
        return min(max(x, 0), SIZE - 1)

    @property
    def row(self):
        return min(int(self.y), SIZE - 1)

    def move(self):
        self.age += 1
        self.y += self.speed

    def draw(self, frame):
        if self.kind == "firefly":
            frame[self.x, self.row] = "#a0ff00" if self.age % 4 < 3 else "#203000"
            return
        wings_open = self.age % 4 < 2
        reach = self.reach if wings_open else self.reach - 1
        frame.rect(self.x - reach, self.row, 2 * reach + 1, 1, self.color)
        if self.kind == "moon":
            frame.rect(self.x - 1, self.row - 1, 3, 1, self.color)
        frame[self.x, self.row] = "white"


class Night:
    def __init__(self, number, light=MAX_LIGHT):
        count, self.gap, speed, sway, color = NIGHTS[number]
        self.light = light
        self.lantern = 5
        self.sparks = []  # [x, y]
        self.flyers = []
        self.age = 0
        self.waiting = [Flyer("moth", speed, sway, color) for _ in range(count)]
        for position in (count // 3, 2 * count // 3 + 1):
            self.waiting.insert(position, Flyer("firefly", 0.4, 1.0, color))
        if number == len(NIGHTS) - 1:
            self.waiting.append(Flyer("moon", 0.15, 3.0, "#90a0ff"))

    @property
    def over(self):
        return self.light <= 0 or not (self.waiting or self.flyers)

    def tap(self, x, _y):
        self.lantern = x
        if len(self.sparks) < MAX_SPARKS:
            self.sparks.append([x, SIZE - 1])

    def step(self, presses=()):
        """Advance one frame. Returns True when the night is over."""
        for press in presses:
            self.tap(*press)
        if self.waiting and self.age % self.gap == 0:
            self.flyers.append(self.waiting.pop(0))
        self.age += 1

        self._collide()
        for _ in range(2):  # sparks rise two rows a frame, checking each one
            for spark in self.sparks:
                spark[1] -= 1
            self._collide()
        self.sparks = [spark for spark in self.sparks if spark[1] > 0]
        for flyer in self.flyers:
            flyer.move()
        self._collide()

        for flyer in [f for f in self.flyers if f.y >= SIZE - 1]:
            self.flyers.remove(flyer)
            if flyer.kind == "firefly":
                self.light = min(self.light + 1, MAX_LIGHT)
            else:
                self.light -= MAX_LIGHT if flyer.kind == "moon" else 1
        return self.over or None

    def _collide(self):
        for spark in list(self.sparks):
            for flyer in self.flyers:
                if spark[1] == flyer.row and abs(spark[0] - flyer.x) <= flyer.reach:
                    self.sparks.remove(spark)
                    flyer.hits_left -= 1
                    if flyer.hits_left == 0:
                        self.flyers.remove(flyer)
                    break

    def draw(self):
        frame = Frame("#000006")
        for flyer in self.flyers:
            flyer.draw(frame)
        for x, y in self.sparks:
            frame[x, y] = "#ffb000"
        for step in range(self.light, 0, -1):
            level = 90 // step
            frame.rect(self.lantern - step, SIZE - 1, 2 * step + 1, 1, (level, level // 3, 0))
        frame[self.lantern, SIZE - 1] = "#ffd060"
        return frame


def play(board):
    """Play until dawn or darkness. Returns the number of nights survived."""
    light = MAX_LIGHT
    for number in range(len(NIGHTS)):
        title = Frame()
        title.text(1, 3, "N" + str(number + 1), "#ffb000")
        board.show(title)
        time.sleep(1.2)
        night = Night(number, light)
        run_game(board, night)
        light = night.light
        if light <= 0:
            return number
    return len(NIGHTS)


def main():
    with ArcadeCoder() as board:
        while True:
            nights = play(board)
            if nights == len(NIGHTS):
                board.scroll("DAWN!", "orange")
            else:
                board.scroll(f"NIGHTS: {nights}", "purple")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except ArcadeCoderError as exc:
        sys.exit(str(exc))
