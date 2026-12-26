"""The asyncio interface. ``arcade_coder_reborn.ArcadeCoder`` wraps it for sync code."""

from __future__ import annotations

import asyncio
import logging
from typing import AsyncIterator, List, NamedTuple, Optional

from . import protocol
from .errors import ArcadeCoderError, BoardBusyError, NotConnectedError
from .frame import Color, Frame, scroll_text
from .transport import BluetoothTransport, Transport

log = logging.getLogger("arcade_coder_reborn")

_HISTORY = 4  # recent canvases kept for working out presses
_REPAINT_DELAY = 0.05  # lets a program answer a press with its own frame first
_ANIMATION_GAP = 0.3  # a frame more recent than this suggests another is coming


class Press(NamedTuple):
    """A pressed button; (0, 0) is the top left."""

    x: int
    y: int


class AsyncArcadeCoder:
    """An Arcade Coder running its original firmware.

    ``address`` picks a particular board; otherwise the first one found is used.
    ``min_frame_interval`` spaces frames out. The default allows short bursts of
    ten a second; others have seen connections drop when going faster than about
    five a second for long.
    """

    def __init__(
        self,
        address: Optional[str] = None,
        *,
        transport: Optional[Transport] = None,
        min_frame_interval: float = 0.1,
    ) -> None:
        self._transport = transport or BluetoothTransport(address)
        self.min_frame_interval = min_frame_interval
        self._connected = False
        self._reset()

    def _reset(self) -> None:
        self._module: Optional[str] = None
        self._shown: Optional[bytes] = None  # the last frame we sent
        self._baselines: List[bytes] = []  # newest first
        self._needs_repaint = False
        self._last_sent = 0.0
        self.write_time = 0.0  # seconds the last frame took to send
        self.messages = 0  # reports received from the board
        self.ignored_messages = 0  # reports that could not be understood
        self._repaint_task: Optional[asyncio.Task] = None

    # -- connection -----------------------------------------------------------

    @property
    def connected(self) -> bool:
        return self._connected

    async def connect(self) -> None:
        if self._connected:
            return
        self._reset()
        self._lock = asyncio.Lock()
        # None marks a lost connection, so that waiting readers wake up.
        self._presses: "asyncio.Queue[Optional[Press]]" = asyncio.Queue()
        self._connected = True  # the callbacks below may fire during connect
        try:
            await self._transport.connect(self._on_message, self._on_disconnect)
        except BaseException:
            self._connected = False
            raise
        self._require_connection()

    async def close(self) -> None:
        """Disconnect. The board keeps showing its last frame."""
        if self._repaint_task:
            self._repaint_task.cancel()
            await asyncio.gather(self._repaint_task, return_exceptions=True)
        try:
            await self._transport.disconnect()
        finally:
            if self._connected:
                self._on_disconnect()

    async def __aenter__(self) -> "AsyncArcadeCoder":
        await self.connect()
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.close()

    def _require_connection(self) -> None:
        if not self._connected:
            raise NotConnectedError("the board is not connected")

    def _on_disconnect(self) -> None:
        if self._connected:
            self._connected = False
            self._presses.put_nowait(None)

    # -- display --------------------------------------------------------------

    async def show(self, frame: Frame) -> None:
        """Show a frame, first waiting if the previous one was very recent."""
        await self._send_canvas(protocol.avoid_brush(frame.to_device()))

    async def clear(self) -> None:
        """Turn every light off."""
        await self.show(Frame())

    async def scroll(
        self, text: str, color: Color = "white", background: Color = "black"
    ) -> None:
        """Scroll text across the board once."""
        for frame in scroll_text(text, color, background):
            await self.show(frame)

    async def _send_canvas(self, canvas: bytes, *, repaint: bool = False) -> None:
        self._require_connection()
        async with self._lock:
            if repaint:
                if not self._needs_repaint or self._shown is None:
                    return
                canvas = self._shown  # may have changed while waiting
            await self._ensure_paint()
            loop = asyncio.get_running_loop()
            wait = self._last_sent + self.min_frame_interval - loop.time()
            if self._last_sent and wait > 0:
                await asyncio.sleep(wait)
            self._require_connection()
            self._needs_repaint = False
            self._remember(canvas)
            self._shown = canvas
            self._last_sent = loop.time()
            await self._write(self._transport.write_command, protocol.paint_frame(canvas))
            self.write_time = loop.time() - self._last_sent

    async def _write(self, write, data: bytes) -> None:
        self._require_connection()
        try:
            await write(data)
        except ArcadeCoderError:
            raise
        except Exception as exc:
            if not self._connected:
                raise NotConnectedError("the connection to the board was lost") from exc
            raise ArcadeCoderError(f"writing to the board failed: {exc!r}") from exc

    # -- buttons --------------------------------------------------------------

    async def wait_for_press(self, timeout: Optional[float] = None) -> Optional[Press]:
        """Return the next press, or None if ``timeout`` seconds pass first.

        Presses are queued, so none are missed between calls.
        """
        if self._connected and self._module != "paint":
            await self.clear()  # buttons are only reported in paint mode
        if not self._connected and (not hasattr(self, "_presses") or self._presses.empty()):
            self._require_connection()
        try:
            # Checked first because wait_for gives up at once on a zero timeout.
            press = self._presses.get_nowait()
        except asyncio.QueueEmpty:
            try:
                press = await asyncio.wait_for(self._presses.get(), timeout)
            except asyncio.TimeoutError:
                return None
        if press is None:
            raise NotConnectedError("the connection to the board was lost")
        return press

    async def presses(self) -> AsyncIterator[Press]:
        """Iterate over presses until the connection is lost."""
        while True:
            press = await self.wait_for_press()
            assert press is not None
            yield press

    async def poll_presses(self) -> List[Press]:
        """Return the presses since the last call, without waiting for more."""
        presses = []
        while True:
            press = await self.wait_for_press(0)
            if press is None:
                return presses
            presses.append(press)

    def discard_presses(self) -> None:
        """Forget presses that have not been read yet."""
        while self._connected and not self._presses.empty():
            self._presses.get_nowait()

    def _remember(self, canvas: bytes) -> None:
        self._baselines = [canvas] + self._baselines[: _HISTORY - 1]

    def _on_message(self, data: bytes) -> None:
        self.messages += 1
        canvas = protocol.extract_canvas(data)
        if canvas is None:
            self.ignored_messages += 1
            log.debug("ignoring message without a canvas: %s", data.hex())
            return
        pressed = protocol.find_presses(canvas, self._baselines)
        self._remember(canvas)
        for pixel in pressed:
            self._presses.put_nowait(Press(pixel % protocol.WIDTH, pixel // protocol.WIDTH))
        # The firmware has drawn over our frame. Put it back, both to keep the
        # picture right and so that pressing the same button again is noticed.
        self._needs_repaint = True
        if self._connected and (self._repaint_task is None or self._repaint_task.done()):
            self._repaint_task = asyncio.get_running_loop().create_task(self._repaint())

    async def _repaint(self) -> None:
        try:
            while self._needs_repaint and self._connected:
                # Stay out of the way of an animation, whose next frame will do.
                quiet = self._last_sent + _ANIMATION_GAP - asyncio.get_running_loop().time()
                await asyncio.sleep(max(_REPAINT_DELAY, quiet))
                await self._send_canvas(b"", repaint=True)
        except ArcadeCoderError as exc:
            log.warning("could not restore the frame after a press: %s", exc)

    # -- modules and on-board programs ----------------------------------------

    async def _ensure_paint(self) -> None:
        if self._module != "paint":
            await self._start("paint", protocol.start_module("paint"))
            await asyncio.sleep(self._transport.module_start_delay)

    async def _start(self, name: str, command: bytes) -> None:
        if self._module is not None:
            raise BoardBusyError(
                f"{self._module!r} is running, and the firmware cannot switch to "
                f"{name!r} until the board is turned off and on again"
            )
        await self._write(self._transport.write_command, command)
        self._module = name

    async def start_module(self, name: str) -> None:
        """Start a built-in module, such as "testmode" (a colour demo)."""
        self._require_connection()
        async with self._lock:
            await self._start(name, protocol.start_module(name))

    async def run_program(self, name: str, source: str, hz: float = 8.0) -> None:
        """Experimental: upload JavaScript and run it on the board itself.

        A faulty program can freeze the board until it is power cycled. See
        the README for what programs may contain.
        """
        self._require_connection()
        upload, start = protocol.program_upload(name, source), protocol.start_program(name, hz)
        async with self._lock:
            if self._module is None:
                await self._write(self._transport.write_program, upload)
                await asyncio.sleep(self._transport.program_save_delay)
            await self._start(name, start)
