# arcade-coder-reborn

Control a **Tech Will Save Us Arcade Coder** from Python. The board's app was
withdrawn in 2021, but its original firmware still answers over Bluetooth, so
there is no need to open it up, solder anything or replace the firmware.

```python
from arcade_coder_reborn import ArcadeCoder, Frame

with ArcadeCoder() as board:
    board.scroll("HELLO", "cyan")

    frame = Frame()
    board.show(frame)
    for x, y in board.presses():     # light up whatever gets pressed
        frame[x, y] = "green"
        board.show(frame)
```

> **Tested on a real Arcade Coder**, with its original firmware and a Mac driving
> it over Bluetooth. See [what has been tested](#what-has-been-tested).

## Install

Needs Python 3.9 or later. From this folder:

```bash
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -e '.[images]'
```

Then switch the board on and look for it:

```bash
.venv/bin/arcade-coder-reborn scan
```

The board's USB port only charges it; everything happens over Bluetooth.

**On a Mac**, allow Bluetooth when asked (System Settings > Privacy & Security >
Bluetooth). The first scan may fail while macOS is waiting for your answer, so
run it again. If Python is killed outright, the app you launched it from cannot
ask for Bluetooth access: use Terminal instead.

### If something goes wrong

- **No board found:** check it is charged and switched on, and that no other
  program, computer or phone is using it. It accepts one connection at a time, so
  stop the last program with Ctrl+C and wait a few seconds. `scan --all` lists
  every device nearby; boards are usually called `Gamer-` and a short code.
- **It connects but nothing changes:** turn the board off and on.

## Try it

| Command | What it does |
|---|---|
| `arcade-coder-reborn scan` | List nearby boards (`--all` lists every device) |
| `arcade-coder-reborn text "HI" --color red` | Scroll a message |
| `arcade-coder-reborn image cat.png` | Show a picture |
| `arcade-coder-reborn buttons` | Print presses and light them up |
| `arcade-coder-reborn speed` | Measure how fast the board responds (`--taps` for just the buttons) |

All but `scan` accept `--address` to choose a board. With `--simulate`, `text`
and `image` draw in the terminal instead.

### Sample programs

Run these with `.venv/bin/python examples/<name>`, and stop them with Ctrl+C.
Only one program can use the board at a time.

| Program | |
|---|---|
| `crosswind.py` | Paddle and ball, with a breeze that bends each shot. Add `--two` for two players |
| `moth_lantern.py` | Shooter: throw sparks at moths, but let the fireflies through |
| `tideline.py` | Two players: paddle tug of war, with a second ball in long rallies |
| `dusk_duel.py` | Two players: one releases moths, the other defends the lantern |
| `doodle.py` | Drawing pad, and a handy check of the colours |
| `lights_out.py` | Turn off all the tiles |
| `hello.py` | Scrolling greeting and a heart |

## Library

**`ArcadeCoder(address=None, min_frame_interval=0.1)`** uses the first board it
finds unless given an address. Use it with `with`, or call `connect()` and
`close()`.

| Method | |
|---|---|
| `show(frame)` / `clear()` | Set all the lights |
| `scroll(text, color, background)` | Scroll text once |
| `wait_for_press(timeout=None)` | Next press as `(x, y)`, or `None` on timeout |
| `presses()` | Loop over presses |
| `poll_presses()` | List of presses since last asked, without waiting |
| `discard_presses()` | Forget unread presses |
| `start_module(name)` | Start a built-in module, e.g. `"testmode"` |
| `run_program(name, source, hz=8)` | Run JavaScript on the board (experimental) |

**`Frame(fill="black")`** is a 12x12 picture with (0, 0) at the top left. Set
pixels with `frame[x, y] = color`, or use `fill`, `rect`, `text`, `dimmed`,
`copy`, `Frame.from_rows` and `Frame.from_image`. Colours are names (`"red"`),
hex (`"#ff8800"`) or `(r, g, b)`.

**`run_game(board, game, tick=0.2)`** runs a game loop that reacts to presses as
soon as they arrive. `game` needs `tap(x, y)`, `draw()` returning a frame, and
`step()`, called every tick, returning `None` until the game is over.

**`AsyncArcadeCoder`** has the same methods as coroutines.

**`SimulatedTransport`** stands in for a board:

```python
from arcade_coder_reborn import ArcadeCoder, Frame, SimulatedTransport

sim = SimulatedTransport()
with ArcadeCoder(transport=sim) as board:
    board.show(Frame("blue"))
    sim.press(3, 4)
    print(board.wait_for_press())    # Press(x=3, y=4)
    print(sim.frame.to_ansi())       # what the board would show
```

All errors derive from `ArcadeCoderError`. If the connection drops, calls raise
`NotConnectedError`; call `connect()` to carry on.

## Limits of the original firmware

- **About five frames a second.** Simple pictures can go faster in bursts. Others
  have seen the connection drop when going faster than five for long, so keep
  steady animation to that. `arcade-coder-reborn speed` measures yours.
- **Presses only.** There are no release events, and a pressed light briefly
  shows red until the library restores your picture.
- **No tilt or shake over Bluetooth.** Only programs on the board see those.
- **One module per power-up.** The firmware ignores requests to switch, for
  example from `testmode` to drawing. The library raises `BoardBusyError`; turn
  the board off and on. It cannot detect a module started by something else, so
  if nothing appears, power cycle first.

### On-board programs

`run_program` uploads JavaScript to the board, where it can use tilt and shake.
A bad program can freeze the board until it is power cycled. The upload is
limited to 512 bytes, and code known to crash the firmware is refused: lines
starting with `var` and immediately invoked functions. Many JavaScript built-ins
are missing too. LightyCoderDoodad documents what is known about the engine.

## What has been tested

On one physical board with its original firmware, driven by an Apple silicon Mac
(macOS 27.3, Python 3.9, bleak 1.1.1):

| | Result |
|---|---|
| Finding the board and connecting | Works |
| Buttons | All 144 report; 40 of 40 taps seen in the final tap test |
| Colours | Correct |
| Speed | 4 to 5 frames a second for colourful pictures, up to 9 for simple ones |
| Scrolling text | Works |
| All seven sample programs | Work |

There is a short, noticeable delay between a tap and the display changing. Most of
it is the 90-210 ms the board takes to accept each picture. The games were judged
playable with it.

Not yet confirmed on a real board: showing images, two people tapping at the same
moment, `start_module` and `run_program`. Windows and Linux are untested, though bleak supports both. These
features, apart from the other systems, are covered by the simulator or the
automated tests.

## Automated tests

These need no board.


```bash
.venv/bin/pip install -e '.[dev]'
```

```bash
.venv/bin/pytest
```

## Credits

This is an independent implementation, made possible by the protocol work of:

- [LightyCoderDoodad](https://github.com/diggedypomme/LightyCoderDoodad): the
  stock Bluetooth protocol, the compression bug workaround and program uploads
- [arcade-coder-games](https://github.com/hansstam86/arcade-coder-games): button
  presses, macOS findings, and a collection of games with a browser emulator
- [awesome-arcade-coder](https://github.com/padraigfl/awesome-arcade-coder): the
  community's hub, including replacement firmware options

Not affiliated with Tech Will Save Us. MIT licensed.
