class ArcadeCoderError(Exception):
    """Base class for every error raised by this library."""


class BoardNotFoundError(ArcadeCoderError):
    """No Arcade Coder was seen while scanning."""


class BluetoothError(ArcadeCoderError):
    """This computer's Bluetooth is off, not permitted, or failed."""


class NotConnectedError(ArcadeCoderError):
    """The board is not connected, or the connection dropped."""


class BoardBusyError(ArcadeCoderError):
    """Another module is running; the firmware ignores requests to switch."""


class ProgramError(ArcadeCoderError, ValueError):
    """An on-board program would be rejected by, or could crash, the firmware."""
