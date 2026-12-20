"""Render a screenshot of the game (docs/screenshot.png) without a terminal.

Drives the real Game class with a simple fruit-chasing autopilot, then paints
its state with exact square pixels.  Usage (from the repository root):

    uv run --with pillow python tools/make_screenshot.py
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from leuca import game
from leuca.game import DOWN, LEFT, RIGHT, UP

ROWS, COLS = 16, 50
PIXEL = 14  # image pixels per game pixel; a terminal cell is 1x2 pixels
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

BACKGROUND = "#1e1e1e"
BORDER = "#d4d4d4"
SNAKE = "#3fc13f"
FRUIT = "#ffd23f"
TARGET_LENGTH = 64
BEST = 5


class FakeScreen:

    def getmaxyx(self):
        return ROWS, COLS


def autopilot(g):
    """Steer toward the fruit, avoiding anything deadly right ahead."""
    fx, fr = g.fruit
    fy = 2 * fr
    best = None
    for d in (UP, DOWN, LEFT, RIGHT):
        if d == (-g.dir[0], -g.dir[1]):
            continue
        x, y = g.snake[0][0] + d[0], g.snake[0][1] + d[1]
        if not (g.x_min <= x <= g.x_max and g.y_min <= y <= g.y_max):
            continue
        if (x, y) in g.obstacles or (x, y) in g.occupied:
            continue
        dist = abs(x - fx) + abs(y - fy)
        if best is None or dist < best[0]:
            best = (dist, d)
    if best:
        g.turn(best[1])


def make_game():
    args = game.parse_args(["--seed", "7", "--config", "/dev/null"])
    g = game.Game(FakeScreen(), args)
    g.best = BEST
    while len(g.snake) < TARGET_LENGTH and not g.over:
        autopilot(g)
        g.step()
    if g.over:
        sys.exit("autopilot died; try another seed")
    return g


def render(g, path):
    w, h = COLS * PIXEL, ROWS * 2 * PIXEL
    img = Image.new("RGB", (w, h), BACKGROUND)
    d = ImageDraw.Draw(img)

    def block(x, y, color):  # one game pixel
        d.rectangle([x * PIXEL, y * PIXEL, (x + 1) * PIXEL - 1,
                     (y + 1) * PIXEL - 1], fill=color)

    for y in range(2 * ROWS):
        for x in range(COLS):
            if not (g.x_min <= x <= g.x_max and g.y_min <= y <= g.y_max):
                block(x, y, BORDER)
    for x, y in g.obstacles:
        block(x, y, BORDER)
    for x, y in g.snake:
        block(x, y, SNAKE)

    fx, fr = g.fruit  # a circle filling most of its terminal cell
    cx, cy = (fx + 0.5) * PIXEL, (2 * fr + 1) * PIXEL
    r = 0.5 * PIXEL
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=FRUIT)

    # The status line, in reverse video over the top border.
    font = ImageFont.truetype(FONT, 20)
    text = f" Score: {g.score}  Best: {max(g.best, g.score)} "
    x0 = (game.BORDER_COLS + 1) * PIXEL
    d.rectangle([x0, 0, x0 + len(text) * PIXEL - 1, 2 * PIXEL - 1], fill=BORDER)
    for i, ch in enumerate(text):
        d.text((x0 + i * PIXEL, PIXEL), ch, font=font, fill=BACKGROUND,
               anchor="lm")
    img.save(path, optimize=True)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "docs" / "screenshot.png"
    render(make_game(), out)
    print(out)
