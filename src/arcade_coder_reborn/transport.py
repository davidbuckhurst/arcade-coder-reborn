"""How bytes reach a board: over Bluetooth, or to an in-memory simulator."""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from typing import Callable, Iterator, List, NamedTuple, Optional

from . import protocol
from .errors import BluetoothError, BoardNotFoundError, NotConnectedError
from .frame import Frame


class FoundBoard(NamedTuple):
    address: str
    name: str
    rssi: int


def _looks_like_board(name: str, service_uuids: List[str]) -> bool:
    if protocol.SERVICE_UUID in (uuid.lower() for uuid in service_uuids):
        return True
    # Seen in the wild: "Gamer-TSW", "Gamer-13B"
    return name.lower().startswith(("gamer-", "arcade coder"))


@contextmanager
def _bluetooth_errors() -> Iterator[None]:
    from bleak.exc import BleakError

    try:
        yield
    except BleakError as exc:
        message = str(exc)
        if "turned off" in message:
            # bleak also says this if macOS is slow to answer, for example
            # while its permission prompt is open.
            message = (
                "Bluetooth is not ready. Check it is switched on, answer any "
                "permission prompt, then try again"
            )
        elif "not authorized" in message:
            message = (
                "This app is not allowed to use Bluetooth. On a Mac, allow it in "
                "System Settings > Privacy & Security > Bluetooth"
            )
        raise BluetoothError(message) from exc
    except asyncio.TimeoutError as exc:
        raise BluetoothError("Connecting to the board timed out") from exc


async def scan(timeout: float = 8.0, *, all_devices: bool = False) -> List[FoundBoard]:
    """Find nearby Arcade Coders, strongest signal first.

    ``all_devices`` includes everything else that is advertising too.
    """
    from bleak import BleakScanner

    with _bluetooth_errors():
        results = await BleakScanner.discover(timeout=timeout, return_adv=True)
    boards = []
    for device, adv in results.values():
        name = adv.local_name or device.name or ""
        if all_devices or _looks_like_board(name, adv.service_uuids or []):
            boards.append(FoundBoard(device.address, name, adv.rssi))
    return sorted(boards, key=lambda board: board.rssi, reverse=True)


class Transport:
    """Interface between the board classes and a connection."""

    # Seconds the firmware needs before it accepts the next command.
    module_start_delay = 0.8
    program_save_delay = 2.0

    async def connect(
        self, on_message: Callable[[bytes], None], on_disconnect: Callable[[], None]
    ) -> None:
        raise NotImplementedError

    async def disconnect(self) -> None:
        raise NotImplementedError

    async def write_command(self, data: bytes) -> None:
        raise NotImplementedError

    async def write_program(self, data: bytes) -> None:
        raise NotImplementedError


class BluetoothTransport(Transport):
    def __init__(
        self,
        address: Optional[str] = None,
        *,
        scan_timeout: float = 15.0,
        connect_timeout: float = 25.0,
        write_timeout: float = 8.0,
    ) -> None:
        self.address = address
        self.scan_timeout = scan_timeout
        self.connect_timeout = connect_timeout
        self.write_timeout = write_timeout
        self._client = None

    async def connect(
        self, on_message: Callable[[bytes], None], on_disconnect: Callable[[], None]
    ) -> None:
        with _bluetooth_errors():
            await self._connect(on_message, on_disconnect)

    async def _connect(
        self, on_message: Callable[[bytes], None], on_disconnect: Callable[[], None]
    ) -> None:
        from bleak import BleakClient, BleakScanner

        if self.address:
            device = await BleakScanner.find_device_by_address(
                self.address, timeout=self.scan_timeout
            )
        else:
            device = await BleakScanner.find_device_by_filter(
                lambda dev, adv: _looks_like_board(
                    adv.local_name or dev.name or "", adv.service_uuids or []
                ),
                timeout=self.scan_timeout,
            )
        if device is None:
            raise BoardNotFoundError(
                "No Arcade Coder found. Check it is switched on, charged, nearby "
                "and not in use by another program, computer or phone"
            )
        client = BleakClient(
            device,
            disconnected_callback=lambda _client: on_disconnect(),
            timeout=self.connect_timeout,
        )
        await client.connect()
        try:
            await asyncio.sleep(1.5)  # the board needs a moment to settle
            await client.start_notify(
                protocol.CALLBACK_CHAR, lambda _char, data: on_message(bytes(data))
            )
        except BaseException:
            await client.disconnect()
            raise
        self._client = client

    async def disconnect(self) -> None:
        client, self._client = self._client, None
        if client is not None:
            await client.disconnect()

    async def write_command(self, data: bytes) -> None:
        await self._write(protocol.COMMAND_CHAR, data)

    async def write_program(self, data: bytes) -> None:
        await self._write(protocol.GAME_CHAR, data)

    async def _write(self, characteristic: str, data: bytes) -> None:
        if self._client is None:
            raise NotConnectedError("not connected")
        # response=True is required: macOS silently drops other writes here.
        await asyncio.wait_for(
            self._client.write_gatt_char(characteristic, data, response=True),
            self.write_timeout,
        )


class SimulatedTransport(Transport):
    """A pretend board, for tests and for trying code without hardware.

    It models the documented behaviour of the stock firmware: modules cannot
    be switched, only ``paint`` shows frames, and presses paint a pixel and
    report the whole canvas.
    """

    module_start_delay = program_save_delay = 0.0

    def __init__(self, on_frame: Optional[Callable[[Frame], None]] = None) -> None:
        self.on_frame = on_frame
        self.module: Optional[str] = None
        self.programs: dict = {}
        self.canvas = bytes(protocol.CANVAS_BYTES)
        self.frames_received = 0
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._on_message: Callable[[bytes], None] = lambda data: None
        self._on_disconnect: Callable[[], None] = lambda: None

    @property
    def frame(self) -> Frame:
        """What the board is showing."""
        return Frame.from_device(self.canvas)

    async def connect(
        self, on_message: Callable[[bytes], None], on_disconnect: Callable[[], None]
    ) -> None:
        self._loop = asyncio.get_running_loop()
        self._on_message, self._on_disconnect = on_message, on_disconnect

    async def disconnect(self) -> None:
        if self._loop is not None:
            self._loop = None
            self._on_disconnect()

    async def write_program(self, data: bytes) -> None:
        fields = protocol.parse_message(data)
        self.programs[fields[2].decode()] = fields[3].decode()  # type: ignore[union-attr]

    async def write_command(self, data: bytes) -> None:
        command = protocol.parse_message(data)
        kind = command[1]
        if kind == 4:
            canvas = protocol.extract_canvas(data)
            if self.module == "paint" and canvas is not None:
                self.canvas = canvas
                self.frames_received += 1
                if self.on_frame:
                    self.on_frame(self.frame)
        elif self.module is None and kind in (0, 2):
            name = protocol.parse_message(command[2 if kind == 0 else 4])[1]  # type: ignore[arg-type]
            self.module = name.decode()  # type: ignore[union-attr]

    def press(self, x: int, y: int) -> None:
        """Pretend a button was pressed. Safe to call from any thread."""
        if self._loop is None:
            raise NotConnectedError("not connected")
        self._loop.call_soon_threadsafe(self._press, y * protocol.WIDTH + x)

    def _press(self, pixel: int) -> None:
        if self.module != "paint":
            return
        canvas = bytearray(self.canvas)
        canvas[pixel * 3 : pixel * 3 + 3] = protocol.BRUSH
        self.canvas = bytes(canvas)
        packed = bytes((protocol.WIDTH, protocol.HEIGHT)) + protocol.deflate(self.canvas)
        self._on_message(
            protocol._field(1, 2) + protocol._field(3, protocol._field(1, packed))
        )

    def drop_connection(self) -> None:
        """Pretend the board went out of range. Safe to call from any thread."""
        if self._loop is not None:
            loop, self._loop = self._loop, None
            loop.call_soon_threadsafe(self._on_disconnect)
