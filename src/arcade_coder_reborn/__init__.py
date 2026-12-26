"""Control a Tech Will Save Us Arcade Coder from Python over Bluetooth."""

from .aio import AsyncArcadeCoder, Press
from .board import ArcadeCoder, scan
from .errors import (
    ArcadeCoderError,
    BluetoothError,
    BoardBusyError,
    BoardNotFoundError,
    NotConnectedError,
    ProgramError,
)
from .frame import COLORS, Frame, scroll_text
from .game import run_game
from .transport import FoundBoard, SimulatedTransport

__version__ = "0.1.0"

__all__ = [
    "ArcadeCoder", "AsyncArcadeCoder", "Frame", "Press", "COLORS",
    "run_game", "scan", "scroll_text", "FoundBoard", "SimulatedTransport",
    "ArcadeCoderError", "BluetoothError", "BoardBusyError", "BoardNotFoundError",
    "NotConnectedError", "ProgramError",
]  # fmt: skip
