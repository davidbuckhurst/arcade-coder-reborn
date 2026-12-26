"""Crosswind: paddle and ball on a windy court.

You are the green paddle at the bottom. Tap a column to move there. The ball
bends as it crosses the breeze in the middle, whose dots drift the way it is
blowing; it changes for every serve. Catch the ball on the end of the paddle to
angle your shot. The computer tires in a long rally. First to five wins.

Add --two for a second player, who taps in the top half.
"""

import random
import sys
import time

from arcade_coder_reborn import ArcadeCoder, ArcadeCoderError, Frame, run_game

SIZE = 12
WIN = 5
GUST = 0.35
YOU, RIVAL = "green", "orange"


class Rally:
    """One point, from the serve until somebody misses."""

    def __init__(self, two_players=False, towards_you=True):
        self.two_players = two_players
        self.you = self.rival = 5.0  # centre of each three-wide paddle
        self.x, self.y = float(random.randint(3, 8)), 5
        self.dx, self.dy = random.choice((-0.3, 0.3)), 1 if towards_you else -1
        self.wind = random.choice((-1, 1))
        self.age = self.returns = 0

    def tap(self, x, y):
        column = min(max(x, 1), SIZE - 2)
        if self.two_players and y < SIZE // 2:
            self.rival = column
        else:
            self.you = column

    def step(self, presses=()):
        """Advance one frame. Returns "you" or "rival" when a point is won."""
        for press in presses:
            self.tap(*press)
        self.age += 1
        if not self.two_players and self.dy < 0:  # the computer tires
            speed = max(0.6 - 0.04 * self.returns, 0.05)
            self.rival += min(max(self.x - self.rival, -speed), speed)
            self.rival = min(max(self.rival, 1), SIZE - 2)
        if self.age <= 4:  # a moment to get ready
            return None

        self.x += self.dx
        self.y += self.dy
        if self.x < 0 or self.x > SIZE - 1:
            self.dx = -self.dx
            self.x = -self.x if self.x < 0 else 2 * (SIZE - 1) - self.x
        if self.y in (5, 6):
            self.dx = min(max(self.dx + self.wind * GUST / 2, -1), 1)
        if self.y in (0, SIZE - 1):
            paddle = self.you if self.y else self.rival
            offset = round(self.x) - round(paddle)
            if abs(offset) > 1:
                return "rival" if self.y else "you"
            self.dy = -self.dy
            self.returns += 1
            self.y += self.dy
            spin = random.uniform(-0.4, 0.4) if self.dy > 0 and not self.two_players else 0
            self.dx = min(max(self.dx * 0.5 + offset * 0.5 + spin, -1), 1)
        return None

    def draw(self):
        frame = Frame()
        for start in (0, 4, 8):
            frame[(start + self.wind * self.age) % SIZE, 5] = "#002030"
            frame[(start + 2 + self.wind * self.age) % SIZE, 6] = "#002030"
        frame.rect(round(self.rival) - 1, 0, 3, 1, RIVAL)
        frame.rect(round(self.you) - 1, SIZE - 1, 3, 1, YOU)
        frame[round(self.x), self.y] = "white"
        return frame


def scoreboard(score):
    frame = Frame()
    for who, y, color in (("rival", 2, RIVAL), ("you", 8, YOU)):
        for point in range(WIN):
            frame.rect(1 + point * 2, y, 1, 2, color if point < score[who] else "#101010")
    return frame


def play(board, two_players=False):
    """Play one match and return the winner."""
    score = {"you": 0, "rival": 0}
    towards_you = True
    while max(score.values()) < WIN:
        rally = Rally(two_players, towards_you)
        winner = run_game(board, rally)
        board.show(rally.draw())
        score[winner] += 1
        towards_you = winner == "rival"
        time.sleep(0.4)
        board.show(scoreboard(score))
        time.sleep(1.2)
    return max(score, key=score.get)


def main():
    two_players = "--two" in sys.argv
    with ArcadeCoder() as board:
        while True:
            if play(board, two_players) == "you":
                board.scroll("GREEN WINS" if two_players else "YOU WIN", YOU)
            else:
                board.scroll("ORANGE WINS" if two_players else "GOOD TRY", RIVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except ArcadeCoderError as exc:
        sys.exit(str(exc))
