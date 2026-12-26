"""Tideline: a two-player tug of war with paddles.

Sit at opposite ends of the board. Tap a column in your half to move your paddle
there, and catch the ball on its end to angle a shot. Each point pushes the tide
one row towards the player who missed. Push it four rows to win. If a rally goes
on for long enough, a second ball joins in.
"""

import random
import sys
import time

from arcade_coder_reborn import ArcadeCoder, ArcadeCoderError, Frame, run_game

SIZE = 12
ROWS_TO_WIN = 4
RETURNS_FOR_SECOND_BALL = 8
TOP, BOTTOM = "top", "bottom"
PADDLES = {TOP: "magenta", BOTTOM: "cyan"}
WATER = {TOP: "#140012", BOTTOM: "#001216"}


class Ball:
    def __init__(self, direction):
        self.x, self.dx = float(random.randint(3, 8)), random.choice((-0.4, 0.4))
        self.dy = direction
        self.y = 5 if direction > 0 else 6


class Rally:
    def __init__(self, tide=0, serve_to=BOTTOM):
        self.tide = tide  # rows gained by the bottom player; negative for the top
        self.paddles = {TOP: 5, BOTTOM: 5}  # centre of each three-wide paddle
        self.balls = [Ball(1 if serve_to == BOTTOM else -1)]
        self.returns = 0
        self.countdown = 5

    def tap(self, x, y):
        side = TOP if y < SIZE // 2 else BOTTOM
        self.paddles[side] = min(max(x, 1), SIZE - 2)

    def step(self, presses=()):
        """Advance one frame. Returns the winner once somebody misses."""
        for press in presses:
            self.tap(*press)
        if self.countdown:
            self.countdown -= 1
            return None
        for ball in self.balls:
            ball.x += ball.dx
            ball.y += ball.dy
            if not 0 <= ball.x <= SIZE - 1:
                ball.dx = -ball.dx
                ball.x = -ball.x if ball.x < 0 else 2 * (SIZE - 1) - ball.x
            if ball.y in (0, SIZE - 1):
                side = BOTTOM if ball.y else TOP
                offset = round(ball.x) - self.paddles[side]
                if abs(offset) > 1:
                    return TOP if side == BOTTOM else BOTTOM
                ball.dy = -ball.dy
                ball.y += ball.dy
                ball.dx = min(max(ball.dx * 0.6 + offset * 0.5, -1), 1)
                self.returns += 1
        if self.returns >= RETURNS_FOR_SECOND_BALL and len(self.balls) == 1:
            self.balls.append(Ball(-self.balls[0].dy))
        return None

    def draw(self):
        frame = Frame(WATER[TOP])
        shore = SIZE // 2 - self.tide
        frame.rect(0, shore, SIZE, SIZE - shore, WATER[BOTTOM])
        for side, y in ((TOP, 0), (BOTTOM, SIZE - 1)):
            frame.rect(self.paddles[side] - 1, y, 3, 1, PADDLES[side])
        for ball in self.balls:
            frame[round(ball.x), ball.y] = "white"
        return frame


def play(board):
    """Play one match and return the winner."""
    tide, serve_to = 0, random.choice((TOP, BOTTOM))
    while abs(tide) < ROWS_TO_WIN:
        rally = Rally(tide, serve_to)
        winner = run_game(board, rally)
        tide += 1 if winner == BOTTOM else -1
        serve_to = TOP if winner == BOTTOM else BOTTOM
        board.show(rally.draw())
        time.sleep(0.6)
    return winner


def main():
    with ArcadeCoder() as board:
        while True:
            winner = play(board)
            board.scroll("PINK WINS" if winner == TOP else "BLUE WINS", PADDLES[winner])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except ArcadeCoderError as exc:
        sys.exit(str(exc))
