"""Measures what a real board can manage; run it with ``arcade-coder-reborn speed``."""

from __future__ import annotations

import statistics
import time

from .board import ArcadeCoder
from .frame import Frame

TAPS = 20


def _busy_frame(n: int) -> Frame:
    """A colourful moving picture, which is harder to send than a plain one."""
    frame = Frame()
    for y in range(12):
        for x in range(12):
            frame[x, y] = ((x * 9 + n * 7) % 100, (y * 9 + n * 3) % 100, (x + y + n) * 5 % 100)
    return frame


def _simple_frame(n: int) -> Frame:
    frame = Frame()
    frame.rect(n % 10, 11, 3, 1, "green")
    frame[n % 12, n % 11] = "white"
    return frame


def speed_test(
    board: ArcadeCoder,
    seconds: float = 6.0,
    tap_seconds: float = 20.0,
    taps_only: bool = False,
) -> None:
    board.clear()
    if not taps_only:
        _test_sending(board, seconds)
    for label, picture in (("simple", _simple_frame), ("busy", _busy_frame)):
        _test_taps(board, label, picture, tap_seconds)
    board.clear()
    print("Done.")


def _test_sending(board: ArcadeCoder, seconds: float) -> None:
    usual = board.min_frame_interval
    print("Sending frames. Watch for stutters; do not press anything.")
    for interval in (0.2, 0.15, 0.1, 0.07):
        for label, picture in (("simple", _simple_frame), ("busy", _busy_frame)):
            board.min_frame_interval = interval
            writes = []
            start = time.monotonic()
            while time.monotonic() - start < seconds:
                board.show(picture(len(writes)))
                writes.append(board._board.write_time * 1000)
            rate = len(writes) / (time.monotonic() - start)
            print(
                f"  asked {1 / interval:4.1f}/s  {label:6}  got {rate:4.1f}/s  "
                f"send time {statistics.mean(writes):3.0f} ms, worst {max(writes):3.0f} ms",
                flush=True,
            )
    board.min_frame_interval = usual


def _test_taps(board: ArcadeCoder, label: str, picture, tap_seconds: float) -> None:
    board.clear()
    print(f"\nTaps on a {label} picture: tap different squares, exactly {TAPS} times.")
    input(f"You have {tap_seconds:g} seconds. Press Enter to start... ")
    inner = board._board
    before, unreadable = inner.messages, inner.ignored_messages
    board.poll_presses()
    seen = n = 0
    start = time.monotonic()
    while seen < TAPS and time.monotonic() - start < tap_seconds:
        board.show(picture(n))
        n += 1
        time.sleep(0.05)
        seen += len(board.poll_presses())
    print(
        f"  {seen} of {TAPS} taps seen; the board sent {inner.messages - before} "
        f"reports, {inner.ignored_messages - unreadable} unreadable",
        flush=True,
    )
