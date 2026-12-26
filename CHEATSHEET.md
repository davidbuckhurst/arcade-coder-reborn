# Cheat sheet

The board is 12 across and 12 down. `(0, 0)` is the top left, `(11, 11)` the
bottom right. `x` goes across, `y` goes **down**.

You draw on a `Frame`, then send it with `board.show(frame)`. Nothing appears
until you call `show`.

## Start here

```python
from arcade_coder_reborn import ArcadeCoder, Frame

with ArcadeCoder() as board:
    frame = Frame()              # all black
    frame[5, 5] = "red"          # one light
    board.show(frame)            # send it to the board
```

The board keeps showing the last picture after the program ends.

The snippets below leave out this wrapper. They go inside the `with` block, where
`board` and `frame` already exist. The [drawing helpers](#drawing-helpers) go near
the top of your file, under the imports.

## At a glance

| I want to... | Code |
|---|---|
| Light one pixel | `frame[x, y] = "red"` |
| Turn one pixel off | `frame[x, y] = "black"` |
| Read a pixel | `frame[x, y]` gives `(r, g, b)` |
| Fill the whole board | `frame.fill("blue")` or `Frame("blue")` |
| Vertical line, full height | `frame.rect(x, 0, 1, 12, "red")` |
| Horizontal line, full width | `frame.rect(0, y, 12, 1, "red")` |
| Filled box | `frame.rect(x, y, width, height, "red")` |
| Line between any two points | `line(frame, x1, y1, x2, y2, "red")` (helper) |
| Grid | `grid(frame, 4, "blue")` (helper) |
| Box outline | `box(frame, x, y, width, height, "red")` (helper) |
| Circle | `circle(frame, x, y, radius, "red")` (helper) |
| Up to 3 letters or digits | `frame.text(0, 3, "ABC", "cyan")` |
| Scroll a message | `board.scroll("HELLO", "cyan")` |
| Copy a picture | `frame.copy()` |
| Make it dimmer | `frame.dimmed(0.3)` |
| Turn everything off | `board.clear()` |
| Wait for a button | `x, y = board.wait_for_press()` |

"Helper" means it isn't part of the library: copy it from the next section.

`rect` and `text` cut off anything outside the board. `frame[x, y]` gives an
`IndexError` instead, so check first if `x` or `y` might be out of range.

## Drawing helpers

```python
def dot(frame, x, y, color):
    """Light a pixel, ignoring anything outside the board."""
    if 0 <= x < 12 and 0 <= y < 12:
        frame[x, y] = color


def line(frame, x1, y1, x2, y2, color):
    """Draw a straight line between any two points."""
    steps = max(abs(x2 - x1), abs(y2 - y1), 1)
    for i in range(steps + 1):
        dot(frame, round(x1 + (x2 - x1) * i / steps), round(y1 + (y2 - y1) * i / steps), color)


def grid(frame, spacing, color, start=0):
    """Draw lines across and down, one every `spacing` pixels."""
    for i in range(start, 12, spacing):
        frame.rect(i, 0, 1, 12, color)
        frame.rect(0, i, 12, 1, color)


def box(frame, x, y, width, height, color):
    """Draw the outline of a rectangle."""
    frame.rect(x, y, width, 1, color)
    frame.rect(x, y + height - 1, width, 1, color)
    frame.rect(x, y, 1, height, color)
    frame.rect(x + width - 1, y, 1, height, color)


def circle(frame, cx, cy, radius, color, filled=False):
    """Draw a circle. Use 5.5, 5.5 as the centre for the middle of the board."""
    for y in range(12):
        for x in range(12):
            distance = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if distance <= radius + 0.5 and (filled or distance > radius - 0.5):
                frame[x, y] = color


def sprite(frame, x, y, rows, color):
    """Draw a small shape: # is lit, anything else is left alone."""
    for dy, row in enumerate(rows):
        for dx, char in enumerate(row):
            if char == "#":
                dot(frame, x + dx, y + dy, color)
```

## Lines

```python
line(frame, 5, 0, 5, 11, "red")        # straight down
line(frame, 2, 0, 9, 11, "green")      # top to bottom at an angle
line(frame, 0, 0, 11, 11, "yellow")    # corner to corner
board.show(frame)
```

A random line from the top row to the bottom row:

```python
import random

line(frame, random.randrange(12), 0, random.randrange(12), 11, "cyan")
board.show(frame)
```

## Grids

```python
grid(frame, 4, "blue")                 # lines at 0, 4 and 8
board.show(frame)
```

```python
grid(frame, 4, "white", start=3)       # noughts and crosses: lines at 3, 7 and 11
board.show(frame)
```

Tiles with gaps between them, usually better for games:

```python
SIZE = 3                               # 4 x 4 tiles, each 2 x 2 with a gap
for row in range(4):
    for col in range(4):
        frame.rect(col * SIZE, row * SIZE, 2, 2, "purple")
board.show(frame)
```

Checkerboard:

```python
for y in range(12):
    for x in range(12):
        if (x + y) % 2 == 0:
            frame[x, y] = "orange"
board.show(frame)
```

## Shapes and pictures

```python
box(frame, 0, 0, 12, 12, "white")                  # border round the edge
circle(frame, 5.5, 5.5, 4, "cyan")                 # ring in the middle
circle(frame, 5.5, 5.5, 1, "red", filled=True)     # solid dot
board.show(frame)
```

A shape you can place anywhere:

```python
ALIEN = [
    "#...#",
    ".###.",
    "#.#.#",
    "#####",
    ".#.#.",
]
sprite(frame, 3, 4, ALIEN, "green")
board.show(frame)
```

A whole picture, with one letter per light:

```python
picture = Frame.from_rows([
    "............",
    "..rr....rr..",
    ".rrrr..rrrr.",
    ".rrrrrrrrrr.",
    ".rrrrrrrrrr.",
    ".rrrrrrrrrr.",
    "..rrrrrrrr..",
    "...rrrrrr...",
    "....rrrr....",
    ".....rr.....",
    "............",
    "............",
])
board.show(picture)
```

Letters: `.` black, `w` white, `r` red, `g` green, `b` blue, `y` yellow, `c` cyan,
`m` magenta, `o` orange, `p` purple, `k` pink.

An image file (needs Pillow, which comes with the `[images]` install). It is
cropped to a square and shrunk, so simple, bold pictures work best:

```python
board.show(Frame.from_image("cat.png"))
```

## Colours

```python
frame[0, 0] = "orange"                 # a name
frame[1, 0] = "#ff8800"                # hex
frame[2, 0] = (255, 136, 0)            # red, green, blue: each 0 to 255
frame[3, 0] = (40, 20, 0)              # smaller numbers are dimmer
board.show(frame)
```

Names: `black`, `white`, `red`, `green`, `blue`, `yellow`, `cyan`, `magenta`,
`orange`, `purple`, `pink`.

A rainbow:

```python
import colorsys

for x in range(12):
    r, g, b = colorsys.hsv_to_rgb(x / 12, 1, 1)
    frame.rect(x, 0, 1, 12, (int(r * 255), int(g * 255), int(b * 255)))
board.show(frame)
```

## Text and numbers

Letters are 3 wide and 5 high, plus a gap, so three fit at once. Scroll anything
longer.

```python
board.scroll("GAME OVER", "red")                   # waits until it has finished
board.scroll("HI", "white", background="blue")
```

A score in the middle of the board, up to 999:

```python
score = 42
text = str(score)
frame.text((13 - 4 * len(text)) // 2, 3, text, "yellow")
board.show(frame)
```

A countdown:

```python
import time

for n in (3, 2, 1):
    frame = Frame()
    frame.text(4, 3, str(n), "green")
    board.show(frame)
    time.sleep(1)
```

Scroll until somebody presses a button:

```python
from arcade_coder_reborn import scroll_text

pressed = False
while not pressed:
    for picture in scroll_text("PRESS TO START", "cyan"):
        board.show(picture)
        if board.poll_presses():
            pressed = True
            break
```

## Buttons

Every light is also a button.

```python
x, y = board.wait_for_press()          # wait as long as it takes
frame[x, y] = "green"
board.show(frame)
```

```python
press = board.wait_for_press(timeout=5)
if press is None:
    print("Too slow!")
else:
    print("Pressed", press.x, press.y)
```

Turn lights on and off as they are pressed:

```python
for x, y in board.presses():           # runs until you press Ctrl+C
    frame[x, y] = "black" if frame[x, y] != (0, 0, 0) else "green"
    board.show(frame)
```

Work out which tile was pressed (4 x 4 tiles, as drawn above):

```python
x, y = board.wait_for_press()
col, row = x // 3, y // 3
print("Tile", col, row)
```

Use part of the board as a big button:

```python
frame.rect(0, 0, 6, 12, "red")
frame.rect(6, 0, 6, 12, "blue")
board.show(frame)
x, y = board.wait_for_press()
print("Left" if x < 6 else "Right")
```

| Code | What it does |
|---|---|
| `board.wait_for_press()` | Waits for the next press |
| `board.poll_presses()` | Presses since you last asked, without waiting |
| `board.discard_presses()` | Forgets old presses, such as those during an animation |

There is no way to tell when a button is let go or held down.

## Animation

Make a new frame, draw, show, wait a moment, repeat. Keep to about five a second:

```python
import time

for x in range(12):                    # a line sweeping across
    frame = Frame()
    frame.rect(x, 0, 1, 12, "cyan")
    board.show(frame)
    time.sleep(0.1)
```

A bouncing ball:

```python
import time

x, y, dx, dy = 3, 5, 1, 1
while True:                            # stop with Ctrl+C
    frame = Frame()
    frame[x, y] = "yellow"
    board.show(frame)
    if not 0 <= x + dx < 12:
        dx = -dx
    if not 0 <= y + dy < 12:
        dy = -dy
    x, y = x + dx, y + dy
    time.sleep(0.1)
```

Fade a picture out:

```python
frame.fill("magenta")
for step in range(10, -1, -1):
    board.show(frame.dimmed(step / 10))
```

Flash:

```python
import time

for _ in range(3):
    board.show(Frame("red"))
    time.sleep(0.2)
    board.show(Frame())
    time.sleep(0.2)
```

## A complete game

`run_game` does the timing for you. Give it an object with three methods:

- `tap(x, y)`: a button was pressed
- `step()`: called every `tick` seconds; return something to end the game
- `draw()`: return the frame to show

Tap the dot before it moves. Five hits wins, five misses loses:

```python
import random

from arcade_coder_reborn import ArcadeCoder, Frame, run_game


class TapTheDot:
    def __init__(self):
        self.hits = self.misses = 0
        self.move()

    def move(self):
        self.x, self.y = random.randrange(11), random.randrange(11)
        self.ticks = 0

    def tap(self, x, y):
        if self.x <= x <= self.x + 1 and self.y <= y <= self.y + 1:
            self.hits += 1
            self.move()

    def step(self):
        self.ticks += 1
        if self.ticks > 10:            # 10 ticks of 0.2 seconds
            self.misses += 1
            self.move()
        if self.hits >= 5:
            return "WIN"
        if self.misses >= 5:
            return "LOSE"
        return None                    # carry on

    def draw(self):
        frame = Frame()
        frame.rect(self.x, self.y, 2, 2, "yellow")
        return frame


with ArcadeCoder() as board:
    result = run_game(board, TapTheDot(), tick=0.2)
    board.scroll(result, "green" if result == "WIN" else "red")
```

## Try it without the board

```python
from arcade_coder_reborn import ArcadeCoder, Frame, SimulatedTransport

sim = SimulatedTransport()
with ArcadeCoder(transport=sim) as board:
    frame = Frame()
    frame.rect(5, 0, 1, 12, "red")
    board.show(frame)
    sim.press(3, 4)                    # pretend to press a button
    print(board.wait_for_press())      # Press(x=3, y=4)
```

Or print any frame in the terminal:

```python
print(frame.to_ansi())
```

macOS's own Terminal app may show the wrong colours before macOS 26.

## Choosing a board, and errors

```python
from arcade_coder_reborn import scan

for found in scan():
    print(found.name, found.address)   # then use ArcadeCoder("that address")
```

```python
from arcade_coder_reborn import ArcadeCoder, ArcadeCoderError

try:
    with ArcadeCoder() as board:
        board.scroll("HELLO")
except KeyboardInterrupt:
    pass                               # Ctrl+C
except ArcadeCoderError as error:
    print("Problem with the board:", error)
```

## If it doesn't do what you expect

- **Nothing appears:** did you call `board.show(frame)` after drawing?
- **Old drawings are left behind:** start each picture with `frame = Frame()`.
- **`IndexError`:** `x` or `y` is outside 0 to 11. Use `dot` from the helpers.
- **Upside down:** `y` counts down from the top, so `y = 0` is the top row.
- **Animation is slow or drops out:** send fewer frames, about five a second.
- **No board found:** only one program can use the board at a time. Stop any others.
