"""A game loop that keeps the delay between a press and the display short."""

from __future__ import annotations

import time
from typing import Any, Optional

from .board import ArcadeCoder

TICK = 0.2
_TOO_LATE = 0.04  # this close to a tick, its frame will show the press anyway


def run_game(board: ArcadeCoder, game: Any, tick: Optional[float] = None) -> Any:
    """Run ``game`` until its ``step()`` returns something, and return that.

    ``game.step()`` is called every ``tick`` seconds and ``game.tap(x, y)`` for
    each press. ``game.draw()`` returns the frame to show. Presses are drawn
    between ticks when the board can take the extra frame.
    """
    tick = TICK if tick is None else tick
    board.poll_presses()  # forget anything pressed before the start
    board.show(game.draw())
    next_tick = time.monotonic() + tick
    while True:
        press = board.wait_for_press(max(next_tick - time.monotonic(), 0))
        if press is not None:
            game.tap(*press)
            for press in board.poll_presses():
                game.tap(*press)
            if next_tick - time.monotonic() > _TOO_LATE:
                board.show(game.draw())
        if time.monotonic() >= next_tick:
            result = game.step()
            if result is not None:
                return result
            board.show(game.draw())
            next_tick = max(next_tick + tick, time.monotonic())
