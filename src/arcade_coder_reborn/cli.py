"""The ``arcade-coder-reborn`` command."""

from __future__ import annotations

import argparse
import sys

from .speed import speed_test
from . import ArcadeCoder, ArcadeCoderError, Frame, SimulatedTransport, scan


def _print_frame(frame: Frame) -> None:
    print("\x1b[H\x1b[2J" + frame.to_ansi(), flush=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="arcade-coder-reborn", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scanning = commands.add_parser("scan", help="list nearby boards")
    scanning.add_argument(
        "--all", action="store_true", help="list every Bluetooth LE device"
    )

    connecting = argparse.ArgumentParser(add_help=False)
    connecting.add_argument("--address", help="board to use (default: first found)")
    connecting.add_argument(
        "--simulate", action="store_true", help="draw in the terminal instead"
    )
    text = commands.add_parser("text", parents=[connecting], help="scroll a message")
    text.add_argument("message")
    text.add_argument("--color", default="white", help="name or #rrggbb")
    image = commands.add_parser("image", parents=[connecting], help="show a picture")
    image.add_argument("path")
    commands.add_parser(
        "buttons", parents=[connecting], help="print presses and light them up"
    )
    speed = commands.add_parser(
        "speed", parents=[connecting], help="measure how quickly the board responds"
    )
    speed.add_argument("--taps", action="store_true", help="only test the buttons")
    args = parser.parse_args(argv)

    try:
        if args.command == "scan":
            boards = scan(all_devices=args.all)
            for board in boards:
                print(f"{board.address}  {board.name or '(no name)'}  {board.rssi} dBm")
            if not boards:
                print(
                    "No Arcade Coder found. Check it is charged, switched on and not "
                    "in use by another program or device, or try: arcade-coder-reborn scan --all",
                    file=sys.stderr,
                )
            return 0 if boards else 1

        picture = Frame.from_image(args.path) if args.command == "image" else Frame()
        transport = SimulatedTransport(_print_frame) if args.simulate else None
        with ArcadeCoder(args.address, transport=transport) as board:
            if args.command == "text":
                board.scroll(args.message, args.color)
            elif args.command == "speed":
                speed_test(board, taps_only=args.taps)
            elif args.command == "image":
                board.show(picture)
            else:
                board.show(picture)
                print("Press buttons on the board; Ctrl+C to stop.")
                for x, y in board.presses():
                    print(f"x={x} y={y}")
                    picture[x, y] = "green" if picture[x, y] == (0, 0, 0) else "black"
                    board.show(picture)
    except KeyboardInterrupt:
        return 130
    except (ArcadeCoderError, ImportError, OSError, ValueError) as exc:
        print(f"arcade-coder-reborn: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
