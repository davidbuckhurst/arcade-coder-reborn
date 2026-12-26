"""Wire format of the stock firmware's Bluetooth LE interface.

Pure functions only: nothing here performs I/O. Messages are protobuf, encoded
by hand because only a handful of fields are involved.

The protocol was reverse engineered by the Arcade Coder community; see the
credits in the README.
"""

from __future__ import annotations

import re
import struct
import zlib
from typing import Dict, Iterable, List, Optional, Union

from .errors import ProgramError

SERVICE_UUID = "778d5426-fa29-4363-91fd-a9f5cfcfce85"
COMMAND_CHAR = "e18d056b-7dae-49c1-b5f2-17684801e446"
CALLBACK_CHAR = "21acb4a0-24d0-42f4-8e61-c827daf68d12"
GAME_CHAR = "27f450db-9197-4e02-85fd-9cba87639a28"

WIDTH = HEIGHT = 12
PIXELS = WIDTH * HEIGHT
CANVAS_BYTES = PIXELS * 3

#: Device-order colour that the paint module puts under a pressed button.
BRUSH = bytes((5, 20, 220))

#: Largest program upload known to work (it must fit in a single write).
MAX_PROGRAM_BYTES = 512

_VARINT, _LEN, _FIXED32 = 0, 2, 5

# "(function" or "(() =>" where the bracket is not a call's argument list.
_IIFE = re.compile(r"(?:^|[^\w$)\]\s])\s*\(\s*(?:function\b|\([^()]*\)\s*=>)")


# -- protobuf ----------------------------------------------------------------


def _varint(value: int) -> bytes:
    out = bytearray()
    while value > 0x7F:
        out.append(value & 0x7F | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def _field(number: int, value: Union[int, float, str, bytes]) -> bytes:
    if isinstance(value, int):
        return _varint(number << 3 | _VARINT) + _varint(value)
    if isinstance(value, float):
        return _varint(number << 3 | _FIXED32) + struct.pack("<f", value)
    data = value.encode() if isinstance(value, str) else value
    return _varint(number << 3 | _LEN) + _varint(len(data)) + data


def parse_message(data: bytes) -> Dict[int, Union[int, float, bytes]]:
    """Decode one level of a protobuf message to ``{field number: value}``."""
    pos = 0

    def varint() -> int:
        nonlocal pos
        value = shift = 0
        while True:
            if pos >= len(data):
                raise ValueError("truncated message")
            byte = data[pos]
            pos += 1
            value |= (byte & 0x7F) << shift
            if byte < 0x80:
                return value
            shift += 7

    def take(count: int) -> bytes:
        nonlocal pos
        if pos + count > len(data):
            raise ValueError("truncated message")
        pos += count
        return data[pos - count : pos]

    fields: Dict[int, Union[int, float, bytes]] = {}
    while pos < len(data):
        key = varint()
        number, wire = key >> 3, key & 7
        if wire == _VARINT:
            fields[number] = varint()
        elif wire == _LEN:
            fields[number] = take(varint())
        elif wire == _FIXED32:
            fields[number] = struct.unpack("<f", take(4))[0]
        else:
            raise ValueError(f"unsupported wire type {wire}")
    return fields


# -- commands ----------------------------------------------------------------


def start_module(name: str) -> bytes:
    """Command that starts a module built in to the firmware."""
    return _field(1, 2) + _field(4, _field(1, name) + _field(2, 1.0))


def start_program(name: str, hz: float = 8.0) -> bytes:
    """Command that starts a previously uploaded program."""
    if hz <= 0:
        raise ValueError("hz must be greater than zero")
    return _field(1, 0) + _field(2, _field(1, name)) + _field(3, _field(1, float(hz)))


def paint_frame(canvas: bytes) -> bytes:
    """Command that shows a full canvas of 432 device-order bytes."""
    packed = bytes((WIDTH, HEIGHT)) + deflate(canvas)
    return _field(1, 4) + _field(7, _field(1, 0) + _field(2, packed))


def program_upload(name: str, source: str) -> bytes:
    """Payload for the game characteristic that stores a JavaScript program."""
    if not name:
        raise ProgramError("a program needs a name")
    if re.search(r"^var\b", source, re.MULTILINE):
        raise ProgramError(
            "a line may not start with 'var': the firmware runs such lines in a "
            "separate context. Prefix the line with ';' to avoid this"
        )
    if _IIFE.search(source):
        raise ProgramError("immediately invoked functions can crash the firmware")
    payload = _field(1, name) + _field(2, name) + _field(3, source)
    if len(payload) > MAX_PROGRAM_BYTES:
        raise ProgramError(
            f"program is {len(payload)} bytes; the limit is {MAX_PROGRAM_BYTES}"
        )
    return payload


# -- canvases ----------------------------------------------------------------


def deflate(canvas: bytes) -> bytes:
    if len(canvas) != CANVAS_BYTES:
        raise ValueError(f"canvas must be {CANVAS_BYTES} bytes, got {len(canvas)}")
    # Huffman-only is essential: the firmware's inflater corrupts ordinary
    # DEFLATE streams that contain back-references.
    packer = zlib.compressobj(9, zlib.DEFLATED, -15, 8, zlib.Z_HUFFMAN_ONLY)
    return packer.compress(canvas) + packer.flush()


def extract_canvas(message: bytes) -> Optional[bytes]:
    """Return the canvas carried by a message, or None if it has none."""
    marker = bytes((WIDTH, HEIGHT))
    start = message.find(marker)
    while start >= 0:
        try:
            canvas = zlib.decompressobj(-15).decompress(message[start + 2 :])
        except zlib.error:
            canvas = b""
        if len(canvas) == CANVAS_BYTES:
            return canvas
        start = message.find(marker, start + 1)
    return None


def avoid_brush(canvas: bytes) -> bytes:
    """Nudge pixels that match the brush, so a press on them stays visible."""
    out = bytearray(canvas)
    for i in range(0, len(out), 3):
        if out[i : i + 3] == BRUSH:
            out[i] += 1
    return bytes(out)


def find_presses(canvas: bytes, baselines: Iterable[bytes]) -> List[int]:
    """Work out which pixels were pressed to turn a baseline into ``canvas``.

    The firmware reports the whole canvas after a press, not the button. As
    reports can cross with frames being sent, several earlier canvases (newest
    first) are tried, and the one explaining the report best is used.
    """
    best = None
    for age, baseline in enumerate(baselines):
        changed = [
            i // 3
            for i in range(0, CANVAS_BYTES, 3)
            if canvas[i : i + 3] != baseline[i : i + 3]
        ]
        if not changed:
            if age == 0:
                return []  # nothing new since the last report
            continue
        pressed = [p for p in changed if canvas[p * 3 : p * 3 + 3] == BRUSH]
        score = (len(changed) - len(pressed), len(changed))
        if best is None or score < best[0]:
            best = (score, pressed)
    if best is None or best[0][0] > 3:  # unrelated canvas: do not guess
        return []
    return best[1]
