"""A 12x12 picture, plus simple drawing helpers."""

from __future__ import annotations

from typing import Any, Dict, Iterator, List, Sequence, Tuple, Union

from .font import GLYPH_HEIGHT, glyph
from .protocol import HEIGHT, PIXELS, WIDTH

RGB = Tuple[int, int, int]
Color = Union[str, Sequence[int]]

COLORS: Dict[str, RGB] = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "yellow": (255, 255, 0),
    "cyan": (0, 255, 255),
    "magenta": (255, 0, 255),
    "orange": (255, 100, 0),
    "purple": (128, 0, 255),
    "pink": (255, 80, 150),
}

#: Letters understood by Frame.from_rows.
PALETTE: Dict[str, Color] = {
    ".": "black", " ": "black", "w": "white", "r": "red", "g": "green",
    "b": "blue", "y": "yellow", "c": "cyan", "m": "magenta", "o": "orange",
    "p": "purple", "k": "pink",
}  # fmt: skip


def parse_color(color: Color) -> RGB:
    """Accept a name ("red"), a hex string ("#ff0000") or an (r, g, b) triple."""
    if isinstance(color, str):
        if color.lower() in COLORS:
            return COLORS[color.lower()]
        digits = color[1:] if color.startswith("#") else ""
        try:
            if len(digits) == 6:
                value = int(digits, 16)
                return (value >> 16, value >> 8 & 255, value & 255)
        except ValueError:
            pass
        raise ValueError(f"unknown colour {color!r}")
    r, g, b = (int(c) for c in color)
    if not all(0 <= c <= 255 for c in (r, g, b)):
        raise ValueError(f"colour values must be 0-255, got {(r, g, b)}")
    return (r, g, b)


class Frame:
    """A 12x12 picture. ``frame[x, y]`` is a pixel; (0, 0) is the top left."""

    width, height = WIDTH, HEIGHT

    def __init__(self, fill: Color = "black") -> None:
        self._pixels: List[RGB] = [parse_color(fill)] * PIXELS

    @staticmethod
    def _index(position: Tuple[int, int]) -> int:
        x, y = position
        if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
            raise IndexError(f"pixel {(x, y)} is outside the 12x12 board")
        return y * WIDTH + x

    def __getitem__(self, position: Tuple[int, int]) -> RGB:
        return self._pixels[self._index(position)]

    def __setitem__(self, position: Tuple[int, int], color: Color) -> None:
        self._pixels[self._index(position)] = parse_color(color)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Frame) and self._pixels == other._pixels

    __hash__ = None  # type: ignore[assignment]

    def copy(self) -> "Frame":
        new = Frame()
        new._pixels = list(self._pixels)
        return new

    # -- drawing (anything outside the board is clipped) ----------------------

    def fill(self, color: Color) -> None:
        self._pixels = [parse_color(color)] * PIXELS

    def rect(self, x: int, y: int, width: int, height: int, color: Color) -> None:
        """Draw a filled rectangle."""
        rgb = parse_color(color)
        for py in range(max(0, y), min(HEIGHT, y + height)):
            for px in range(max(0, x), min(WIDTH, x + width)):
                self._pixels[py * WIDTH + px] = rgb

    def text(self, x: int, y: int, text: str, color: Color = "white") -> None:
        """Draw text in a 3x5 font; each character takes 4 columns."""
        rgb = parse_color(color)
        for n, char in enumerate(text):
            for row, bits in enumerate(glyph(char)):
                for col, bit in enumerate(bits):
                    px, py = x + n * 4 + col, y + row
                    if bit == "1" and 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        self._pixels[py * WIDTH + px] = rgb

    def dimmed(self, factor: float) -> "Frame":
        """Return a copy with brightness scaled by ``factor`` (0 to 1)."""
        if not 0 <= factor <= 1:
            raise ValueError("factor must be between 0 and 1")
        new = Frame()
        new._pixels = [
            (round(r * factor), round(g * factor), round(b * factor))
            for r, g, b in self._pixels
        ]
        return new

    # -- conversion -----------------------------------------------------------

    @classmethod
    def from_rows(cls, rows: Sequence[str]) -> "Frame":
        """Build a frame from 12 strings of 12 letters; see PALETTE."""
        if len(rows) != HEIGHT or any(len(row) != WIDTH for row in rows):
            raise ValueError("expected 12 rows of 12 characters")
        frame = cls()
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                if char not in PALETTE:
                    raise ValueError(f"unknown palette letter {char!r}")
                frame[x, y] = PALETTE[char]
        return frame

    @classmethod
    def from_image(cls, image: Any) -> "Frame":
        """Build a frame from a file path or PIL image (needs Pillow).

        The image is centre-cropped to a square and scaled down.
        """
        try:
            from PIL import Image
        except ImportError as exc:
            raise ImportError("Frame.from_image needs Pillow: pip install Pillow") from exc
        if not isinstance(image, Image.Image):
            with Image.open(image) as opened:
                image = opened.convert("RGBA")
        image = image.convert("RGBA")
        backdrop = Image.new("RGBA", image.size, (0, 0, 0, 255))
        flat = Image.alpha_composite(backdrop, image).convert("RGB")
        side = min(flat.size)
        left, top = (flat.width - side) // 2, (flat.height - side) // 2
        square = flat.crop((left, top, left + side, top + side))
        small = square.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        data = small.tobytes()
        frame = cls()
        frame._pixels = [
            (data[i], data[i + 1], data[i + 2]) for i in range(0, len(data), 3)
        ]
        return frame

    def to_device(self) -> bytes:
        """Raw bytes in the board's colour order, which is blue, green, red."""
        return b"".join(bytes((b, g, r)) for r, g, b in self._pixels)

    @classmethod
    def from_device(cls, canvas: bytes) -> "Frame":
        frame = cls()
        frame._pixels = [
            (canvas[i + 2], canvas[i + 1], canvas[i]) for i in range(0, len(canvas), 3)
        ]
        return frame

    def to_ansi(self) -> str:
        """Render for a terminal with 24-bit colour."""
        rows = []
        for y in range(HEIGHT):
            cells = self._pixels[y * WIDTH : (y + 1) * WIDTH]
            rows.append("".join(f"\x1b[48;2;{r};{g};{b}m  " for r, g, b in cells) + "\x1b[0m")
        return "\n".join(rows)


def scroll_text(
    text: str, color: Color = "white", background: Color = "black"
) -> Iterator[Frame]:
    """Yield the frames of ``text`` scrolling from right to left."""
    top = (HEIGHT - GLYPH_HEIGHT) // 2
    for x in range(WIDTH, -4 * len(text) - 1, -1):
        frame = Frame(background)
        frame.text(x, top, text, color)
        yield frame
