import pytest

from arcade_coder_reborn import Frame, scroll_text


def test_pixels_and_colours():
    frame = Frame()
    frame[1, 2] = "red"
    frame[3, 4] = "#0a0B0c"
    frame[5, 6] = (7, 8, 9)
    assert (frame[1, 2], frame[3, 4], frame[5, 6]) == ((255, 0, 0), (10, 11, 12), (7, 8, 9))


@pytest.mark.parametrize("bad", ["reddish", "#12", "#gggggg", (1, 2), (0, 0, 256)])
def test_bad_colours(bad):
    with pytest.raises(ValueError):
        Frame(bad)


@pytest.mark.parametrize("bad", [(12, 0), (0, 12), (-1, 0)])
def test_outside_the_board(bad):
    with pytest.raises(IndexError):
        Frame()[bad]


def test_device_order_swaps_red_and_blue():
    frame = Frame((1, 2, 3))
    assert frame.to_device()[:3] == bytes((3, 2, 1))
    assert Frame.from_device(frame.to_device()) == frame


def test_shapes_are_clipped():
    frame = Frame()
    frame.rect(-5, 10, 7, 9, "blue")
    assert sum(frame[x, y] != (0, 0, 0) for x in range(12) for y in range(12)) == 4


def test_from_rows():
    frame = Frame.from_rows(["r" + "." * 11] + ["." * 12] * 11)
    assert frame[0, 0] == (255, 0, 0)
    with pytest.raises(ValueError):
        Frame.from_rows(["r"])


def test_copies_are_independent():
    frame = Frame()
    frame.copy()[0, 0] = "red"
    assert frame[0, 0] == (0, 0, 0)


def test_scrolling_starts_and_ends_empty():
    frames = list(scroll_text("Hi!"))
    assert frames[0] == frames[-1] == Frame()
    assert any(frame != Frame() for frame in frames)


def test_from_image(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    path = tmp_path / "wide.png"
    image = Image.new("RGB", (48, 24), "blue")
    image.paste((255, 0, 0), (12, 0, 36, 24))  # the part a centre crop keeps
    image.save(path)
    assert Frame.from_image(path) == Frame("red")
    assert Frame.from_image(Image.new("RGBA", (5, 5), (255, 0, 0, 0))) == Frame()
