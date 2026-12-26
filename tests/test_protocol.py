import random

import pytest

from arcade_coder_reborn import Frame, ProgramError, protocol

# Captured from real boards; published by LightyCoderDoodad.
CAPTURED_REPORT = bytes.fromhex("08021a120a100c0c6318050c4306b08adc0100")
CAPTURED_START = "080012060a047472696f1a050d00000041"
CAPTURED_PRESSES = {
    "0c0c6318050c4306b08adc0100": (11, 11),
    "0c0c6318050c4303b08adc6160600000": (10, 11),
    "0c0c6315b9c3300a1886066060600000": (0, 0),
    "0c0c6360606015b903244711c3a0070c0c0c00": (1, 0),
    "0c0c632002b08adc2142d5a812065a0306060600": (0, 1),
    "0c0c6320045845ee1052322acf401fc0c0c00000": (11, 0),
}
BLANK = bytes(432)


def pressed(canvas, *pixels):
    out = bytearray(canvas)
    for p in pixels:
        out[p * 3 : p * 3 + 3] = protocol.BRUSH
    return bytes(out)


def test_start_program_matches_command_proven_on_hardware():
    assert protocol.start_program("trio", 8).hex() == CAPTURED_START


def test_start_module_bytes():
    assert protocol.start_module("paint").hex() == "0802220c0a057061696e74150000803f"


def test_captured_report_is_bottom_right():
    canvas = protocol.extract_canvas(CAPTURED_REPORT)
    assert protocol.find_presses(canvas, [BLANK]) == [143]


@pytest.mark.parametrize("packed, position", CAPTURED_PRESSES.items())
def test_captured_presses(packed, position):
    canvas = protocol.extract_canvas(bytes.fromhex(packed))
    assert [(p % 12, p // 12) for p in protocol.find_presses(canvas, [BLANK])] == [position]


def test_random_frames_round_trip():
    rng = random.Random(1)
    for _ in range(50):
        canvas = bytes(rng.randrange(256) for _ in range(432))
        command = protocol.paint_frame(canvas)
        assert protocol.extract_canvas(command) == canvas
        assert len(command) <= 512


def test_frames_have_no_back_references():
    # Without them, every byte of even a blank canvas costs at least one bit.
    assert len(protocol.deflate(BLANK)) >= 432 / 8


def test_messages_without_a_canvas():
    assert protocol.extract_canvas(b"") is None
    assert protocol.extract_canvas(b"\x0c\x0c\xff\xff") is None


def test_presses_against_older_frame():
    old, new = bytes([9]) * 432, bytes([70]) * 432
    assert protocol.find_presses(pressed(old, 5), [new, old]) == [5]


def test_second_press_before_repaint_is_reported_once():
    first = pressed(BLANK, 5)
    assert protocol.find_presses(pressed(BLANK, 5, 6), [first, BLANK]) == [6]
    assert protocol.find_presses(first, [first, BLANK]) == []


def test_unrelated_canvas_is_ignored():
    assert protocol.find_presses(bytes([99]) * 432, [BLANK]) == []
    assert protocol.find_presses(BLANK, []) == []


def test_brush_coloured_pixels_can_still_be_pressed():
    frame = Frame((220, 20, 5))
    canvas = protocol.avoid_brush(frame.to_device())
    assert protocol.find_presses(pressed(canvas, 7), [canvas]) == [7]


@pytest.mark.parametrize(
    "source",
    [
        "var a = 1;",
        "x();\nvar a = 1;",
        "(function(){})();",
        "a=(function(){return 1})();",
        "(() => {})();",
        "x" * 512,
    ],
)
def test_dangerous_programs_are_refused(source):
    with pytest.raises(ProgramError):
        protocol.program_upload("p", source)


def test_ordinary_callbacks_are_allowed():
    source = ";var E=Engine;E.WhenGameUpdates(function(){f()});a.forEach((d,i)=>g(d));"
    fields = protocol.parse_message(protocol.program_upload("p", source))
    assert fields == {1: b"p", 2: b"p", 3: source.encode()}
