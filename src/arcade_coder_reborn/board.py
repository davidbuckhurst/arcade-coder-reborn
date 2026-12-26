"""The ordinary, blocking interface."""

from __future__ import annotations

import asyncio
import threading
from typing import Any, Coroutine, Iterator, List, Optional, TypeVar

from . import transport as _transport
from .aio import AsyncArcadeCoder, Press
from .errors import NotConnectedError
from .frame import Color, Frame

T = TypeVar("T")


def scan(
    timeout: float = 8.0, *, all_devices: bool = False
) -> List[_transport.FoundBoard]:
    """Find nearby Arcade Coders, strongest signal first.

    ``all_devices`` includes everything else that is advertising too.
    """
    return asyncio.run(_transport.scan(timeout, all_devices=all_devices))


class ArcadeCoder:
    """An Arcade Coder running its original firmware.

    with ArcadeCoder() as board:
        board.scroll("HELLO", "cyan")
        for x, y in board.presses():
            ...

    Takes the same arguments as AsyncArcadeCoder. Bluetooth is serviced by a
    background thread, so presses are collected while your code is busy.
    """

    def __init__(self, address: Optional[str] = None, **options: Any) -> None:
        self._board = AsyncArcadeCoder(address, **options)
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None

    def _call(self, coroutine: Coroutine[Any, Any, T]) -> T:
        if self._loop is None:
            coroutine.close()
            raise NotConnectedError("the board is not connected")
        future = asyncio.run_coroutine_threadsafe(coroutine, self._loop)
        try:
            return future.result()
        except BaseException:
            future.cancel()  # for example, Ctrl+C while waiting
            raise

    @property
    def connected(self) -> bool:
        return self._board.connected

    @property
    def min_frame_interval(self) -> float:
        """Shortest time between frames, in seconds. Can be changed at any time."""
        return self._board.min_frame_interval

    @min_frame_interval.setter
    def min_frame_interval(self, seconds: float) -> None:
        self._board.min_frame_interval = seconds

    def connect(self) -> None:
        if self._board.connected:
            return
        self.close()  # tidy up if an earlier connection was lost
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._loop.run_forever, name="arcade-coder-reborn", daemon=True
        )
        self._thread.start()
        try:
            self._call(self._board.connect())
        except BaseException:
            self._stop_loop()
            raise

    def close(self) -> None:
        """Disconnect. The board keeps showing its last frame."""
        if self._loop is not None:
            try:
                self._call(self._board.close())
            finally:
                self._stop_loop()

    def _stop_loop(self) -> None:
        if self._loop is not None and self._thread is not None:
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join()
            self._loop.close()
            self._loop = self._thread = None

    def __enter__(self) -> "ArcadeCoder":
        self.connect()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def show(self, frame: Frame) -> None:
        """Show a frame, first waiting if the previous one was very recent."""
        self._call(self._board.show(frame))

    def clear(self) -> None:
        """Turn every light off."""
        self._call(self._board.clear())

    def scroll(
        self, text: str, color: Color = "white", background: Color = "black"
    ) -> None:
        """Scroll text across the board once."""
        self._call(self._board.scroll(text, color, background))

    def wait_for_press(self, timeout: Optional[float] = None) -> Optional[Press]:
        """Return the next press, or None if ``timeout`` seconds pass first."""
        return self._call(self._board.wait_for_press(timeout))

    def presses(self) -> Iterator[Press]:
        """Iterate over presses until the connection is lost."""
        while True:
            press = self.wait_for_press()
            assert press is not None
            yield press

    def poll_presses(self) -> List[Press]:
        """Return the presses since the last call, without waiting for more."""
        return self._call(self._board.poll_presses())

    def discard_presses(self) -> None:
        """Forget presses that have not been read yet."""

        async def discard() -> None:
            self._board.discard_presses()

        self._call(discard())

    def start_module(self, name: str) -> None:
        """Start a built-in module, such as "testmode" (a colour demo)."""
        self._call(self._board.start_module(name))

    def run_program(self, name: str, source: str, hz: float = 8.0) -> None:
        """Experimental: upload JavaScript and run it on the board itself.

        A faulty program can freeze the board until it is power cycled. See
        the README for what programs may contain.
        """
        self._call(self._board.run_program(name, source, hz))
