"""leuca: a terminal snake game using curses and half-block characters.

Each terminal cell holds two vertically stacked "pixels", drawn with the
upper/lower half-block characters.  Since a terminal cell is roughly twice as
tall as it is wide, the pixels come out roughly square.

Controls: arrow keys to move, P to pause, Esc to quit at any time.
"""

import argparse
import collections
import curses
import locale
import os
import random
import time

from . import config

UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

KEYS = {
    curses.KEY_UP: UP,
    curses.KEY_DOWN: DOWN,
    curses.KEY_LEFT: LEFT,
    curses.KEY_RIGHT: RIGHT,
}

ESC = 27
FULL, UPPER, LOWER = "\u2588", "\u2580", "\u2584"
GLYPHS = {0b01: UPPER, 0b10: LOWER, 0b11: FULL}  # bit0 = top, bit1 = bottom

BORDER_PAIR, SNAKE_PAIR, FRUIT_PAIR, TEXT_PAIR = 1, 2, 3, 4
# Upper-half-block pairs for a cell holding one obstacle pixel and one
# snake pixel: (fg, bg) = (obstacle, snake) and (snake, obstacle).
OBST_OVER_SNAKE_PAIR, SNAKE_OVER_OBST_PAIR = 5, 6

# Pixels kept obstacle-free ahead of the snake's starting head.
CLEAR_AHEAD = 12

# Border thickness in terminal cells.  Two columns are as thick as one row
# (two pixels) because pixels are about as wide as they are tall.
BORDER_COLS = 2
BORDER_ROWS = 1


def apply_config(p, path, explicit):
    """Use the config file's values as the parser's defaults."""
    if not os.path.exists(path):
        if explicit:
            p.error(f"{path}: no such config file")
        return
    try:
        values = config.load_config(path)
    except config.ConfigError as e:
        p.error(str(e))
    actions = {
        a.dest: a for a in p._actions if a.dest not in ("help", "config")
    }
    defaults = {}
    for key, value in values.items():
        action = actions.get(key.replace("-", "_"))
        if action is None:
            p.error(f"{path}: unknown option {key!r}")
        try:
            if action.type is not None:
                value = action.type(str(value))
        except ValueError:
            p.error(f"{path}: invalid value for {key!r}: {value!r}")
        if action.choices and value not in action.choices:
            p.error(f"{path}: invalid value for {key!r}: {value!r}"
                    f" (choose from {', '.join(action.choices)})")
        defaults[action.dest] = value
    p.set_defaults(**defaults)


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        prog="leuca",
        description="Snake for the terminal, with obstacles. Arrow keys"
        " steer; Esc quits.",
        epilog="Colors are black, red, green, yellow, blue, magenta, cyan and"
        " white, or bright-<color> for terminal colors 8-15 (for example"
        " bright-red). Defaults for these options can be set in a TOML config"
        " file; see the README.")
    p.add_argument("--config",
                   metavar="FILE",
                   help="config file with defaults for these options"
                   f" (default: {config.default_config_path()})")
    p.add_argument("-t",
                   "--timestep",
                   type=float,
                   default=60.0,
                   help="milliseconds per move (default: %(default)s)")
    p.add_argument("-l",
                   "--length",
                   type=int,
                   default=8,
                   help="initial snake length in pixels (default: %(default)s)")
    p.add_argument("-g",
                   "--growth",
                   type=int,
                   default=8,
                   help="pixels gained per fruit (default: %(default)s)")
    p.add_argument("-d",
                   "--density",
                   type=float,
                   default=1.0,
                   help="obstacle density, as a percent of the playing field's"
                   " pixels (default: %(default)s)")
    p.add_argument("-s",
                   "--seed",
                   type=int,
                   default=None,
                   help="random seed (default: random)")
    p.add_argument("-b",
                   "--blink",
                   type=int,
                   default=4,
                   metavar="STEPS",
                   help="fruit toggles visibility every STEPS moves; 0 means"
                   " no blinking (default: %(default)s)")
    p.add_argument("--snake-color",
                   default="green",
                   choices=COLOR_NAMES,
                   metavar="COLOR",
                   help="snake color; see below (default: %(default)s)")
    p.add_argument("--border-color",
                   default="white",
                   choices=COLOR_NAMES,
                   metavar="COLOR",
                   help="border color and obstacles (default: %(default)s)")
    p.add_argument(
        "--fruit-char",
        default="\u25cf",
        help="character used to draw the fruit (default: %(default)s)")
    p.add_argument("--fruit-color",
                   default="bright-red",
                   choices=COLOR_NAMES,
                   metavar="COLOR",
                   help="fruit color (default: %(default)s)")
    # Find the config file first, then let it override the defaults above.
    path = p.parse_known_args(argv)[0].config
    apply_config(p, path or config.default_config_path(), bool(path))
    args = p.parse_args(argv)
    if args.timestep <= 0:
        p.error("--timestep must be positive")
    if args.length < 1:
        p.error("--length must be at least 1")
    if not 0 <= args.density <= 100:
        p.error("--density must be between 0 and 100")
    if len(args.fruit_char) != 1:
        p.error("--fruit-char must be a single character")
    if args.blink < 0:
        p.error("--blink must be non-negative")
    if args.growth < 0:
        p.error("--growth must be non-negative")
    return args


BASE_COLORS = ("black", "red", "green", "yellow", "blue", "magenta", "cyan",
               "white")
# Terminal colors 0-7, then the bright variants 8-15.
COLOR_NAMES = BASE_COLORS + tuple("bright-" + c for c in BASE_COLORS)


def color_number(name):
    """Return the terminal color number (0-15) for a color name.

    The bright colors need a terminal with at least 16 colors; on one with
    only 8, they fall back to the normal color.
    """
    n = COLOR_NAMES.index(name)
    if n >= 8 and curses.COLORS < 16:
        n -= 8
    return n


class Game:

    def __init__(self, stdscr, args):
        self.scr = stdscr
        self.args = args
        self.rng = random.Random(args.seed)
        self.best = config.load_best()
        self.reset()

    # ---- setup -----------------------------------------------------------

    def reset(self):
        rows, cols = self.scr.getmaxyx()
        self.rows, self.cols = rows, cols
        # Pixel coordinates: x in [0, cols), y in [0, 2*rows).
        self.x_min, self.x_max = BORDER_COLS, cols - BORDER_COLS - 1
        self.y_min, self.y_max = 2 * BORDER_ROWS, 2 * (rows - BORDER_ROWS) - 1
        self.too_small = (self.x_max - self.x_min + 1 < self.args.length + 4 or
                          self.y_max - self.y_min + 1 < 6)
        self.dir = RIGHT
        self.queue = collections.deque()
        self.growing = 0
        self.score = 0
        self.paused = False
        self.new_best = False
        self.steps = 0
        self.over = False
        self.fruit = None
        if self.too_small:
            return
        cy = (self.y_min + self.y_max) // 2
        head_x = (self.x_min + self.x_max) // 2 + self.args.length // 2
        # snake[0] is the head, snake[-1] the tail.
        self.snake = collections.deque(
            (head_x - i, cy) for i in range(self.args.length))
        self.occupied = set(self.snake)
        self.place_obstacles(head_x, cy)
        self.place_fruit()

    def place_obstacles(self, head_x, cy):
        """Scatter obstacle pixels, keeping the snake's start area clear."""
        tail_x = head_x - self.args.length + 1
        candidates = [
            (x, y)
            for x in range(self.x_min, self.x_max + 1)
            for y in range(self.y_min, self.y_max + 1)
            if not (tail_x - 1 <= x <= head_x + CLEAR_AHEAD and abs(y -
                                                                    cy) <= 2)
        ]
        area = (self.x_max - self.x_min + 1) * (self.y_max - self.y_min + 1)
        count = min(len(candidates), round(area * self.args.density / 100))
        self.obstacles = set(self.rng.sample(candidates, count))

    def place_fruit(self):
        """Put the fruit in a random free terminal cell."""
        free = [(x, r)
                for x in range(self.x_min, self.x_max + 1)
                for r in range(self.y_min // 2, self.y_max // 2 + 1)
                if not {(x, 2 * r), (x, 2 * r + 1)} &
                (self.occupied | self.obstacles)]
        self.fruit = self.rng.choice(free) if free else None

    # ---- game logic ------------------------------------------------------

    def turn(self, d):
        last = self.queue[-1] if self.queue else self.dir
        if d == last or d == (-last[0], -last[1]):
            return  # no-op or reversal: ignore
        if len(self.queue) < 3:
            self.queue.append(d)

    def end_game(self):
        self.over = True
        if self.score > self.best:
            self.best = self.score
            self.new_best = True
            config.save_best(self.score)

    def step(self):
        self.steps += 1
        if self.queue:
            self.dir = self.queue.popleft()
        hx, hy = self.snake[0]
        head = (hx + self.dir[0], hy + self.dir[1])

        in_field = (self.x_min <= head[0] <= self.x_max and
                    self.y_min <= head[1] <= self.y_max)
        if not in_field or head in self.obstacles:
            self.end_game()
            return

        # The tail moves out of the way unless the snake is growing.
        if self.growing > 0:
            self.growing -= 1
        else:
            self.occupied.discard(self.snake.pop())
        if head in self.occupied:
            self.end_game()
            return
        self.snake.appendleft(head)
        self.occupied.add(head)

        if self.fruit and head[0] == self.fruit[0] \
                and head[1] // 2 == self.fruit[1]:
            self.score += 1
            self.growing += self.args.growth
            self.place_fruit()

    # ---- drawing ---------------------------------------------------------

    def put(self, y, x, s, attr=0):
        try:
            self.scr.addstr(y, x, s, attr)
        except curses.error:
            pass  # writing the bottom-right cell raises; harmless

    def draw(self):
        scr = self.scr
        scr.erase()
        if self.too_small:
            self.put(0, 0, "Terminal too small. Resize, or Esc to quit.")
            scr.refresh()
            return

        border = curses.color_pair(BORDER_PAIR)
        for r in range(self.rows):
            if r < BORDER_ROWS or r >= self.rows - BORDER_ROWS:
                self.put(r, 0, FULL * self.cols, border)
            else:
                self.put(r, 0, FULL * BORDER_COLS, border)
                self.put(r, self.cols - BORDER_COLS, FULL * BORDER_COLS, border)

        blink = self.args.blink
        if self.fruit and (not blink or self.steps // blink % 2 == 0):
            fx, fr = self.fruit
            self.put(fr, fx, self.args.fruit_char,
                     curses.color_pair(FRUIT_PAIR) | curses.A_BOLD)

        # Per-cell pixel bitmasks (bit 0 = top, bit 1 = bottom).
        snake = collections.defaultdict(int)
        obst = collections.defaultdict(int)
        for x, y in self.snake:
            snake[(x, y // 2)] |= 1 << (y % 2)
        for x, y in self.obstacles:
            obst[(x, y // 2)] |= 1 << (y % 2)
        for cell, bits in obst.items():
            if cell not in snake:
                self.put(cell[1], cell[0], GLYPHS[bits], border)
        for cell, bits in snake.items():
            ob = obst.get(cell, 0)
            if not ob:
                self.put(cell[1], cell[0], GLYPHS[bits],
                         curses.color_pair(SNAKE_PAIR))
            elif ob == 0b01:  # obstacle on top, snake on the bottom
                self.put(cell[1], cell[0], UPPER,
                         curses.color_pair(OBST_OVER_SNAKE_PAIR))
            else:  # obstacle on the bottom, snake on top
                self.put(cell[1], cell[0], UPPER,
                         curses.color_pair(SNAKE_OVER_OBST_PAIR))

        self.put(0, BORDER_COLS + 1,
                 f" Score: {self.score}  Best: {max(self.best, self.score)} ",
                 curses.color_pair(TEXT_PAIR) | curses.A_REVERSE)

        if self.over:
            self.draw_game_over()
        elif self.paused:
            self.draw_box(["PAUSED", "", "P / Space: resume", "Esc: exit"])
        scr.refresh()

    def draw_game_over(self):
        lines = [
            "GAME OVER",
            f"Score: {self.score}",
            f"Personal best: {self.best}",
            "",
            "R / Enter / Space: restart",
            "Q / Esc: exit",
        ]
        if self.new_best:
            lines[3:3] = ["*** New personal best! ***"]
        self.draw_box(lines)

    def draw_box(self, lines):
        """Draw a centered message box."""
        w = max(map(len, lines)) + 4
        top = max(0, (self.rows - len(lines) - 2) // 2)
        left = max(0, (self.cols - w) // 2)
        attr = curses.color_pair(TEXT_PAIR) | curses.A_REVERSE
        for i in range(len(lines) + 2):
            text = "" if i in (0, len(lines) + 1) else lines[i - 1]
            self.put(top + i, left, text.center(w), attr)

    # ---- main loop -------------------------------------------------------

    def read_key(self, timeout_ms):
        self.scr.timeout(max(0, int(timeout_ms)))
        return self.scr.getch()

    def run(self):
        """Run until the user quits.  Returns when Esc/Q is pressed."""
        step_s = self.args.timestep / 1000.0
        while True:
            self.draw()
            if self.too_small or self.over or self.paused:
                key = self.read_key(-1)  # block until a key arrives
                if key in (ESC, ord("q"), ord("Q")):
                    return
                if self.paused and key in (ord("p"), ord("P"), ord(" ")):
                    self.paused = False
                elif key == curses.KEY_RESIZE or (
                        self.over and key in (ord("r"), ord("R"), ord("\n"),
                                              ord(" "), curses.KEY_ENTER)):
                    self.reset()
                continue

            deadline = time.monotonic() + step_s
            while (remaining := deadline - time.monotonic()) > 0:
                key = self.read_key(remaining * 1000)
                if key == ESC:
                    return
                if key == curses.KEY_RESIZE:
                    self.reset()  # restart with the new dimensions
                    break
                if key in (ord("p"), ord("P")):
                    self.paused = True
                    break
                if key in KEYS:
                    self.turn(KEYS[key])
            else:
                self.step()


def run(stdscr, args):
    curses.curs_set(0)
    stdscr.keypad(True)
    if curses.has_colors():
        curses.start_color()
        try:
            curses.use_default_colors()
            bg = -1
        except curses.error:
            bg = curses.COLOR_BLACK
        border = color_number(args.border_color)
        snake = color_number(args.snake_color)
        curses.init_pair(BORDER_PAIR, border, bg)
        curses.init_pair(SNAKE_PAIR, snake, bg)
        curses.init_pair(OBST_OVER_SNAKE_PAIR, border, snake)
        curses.init_pair(SNAKE_OVER_OBST_PAIR, snake, border)
        curses.init_pair(FRUIT_PAIR, color_number(args.fruit_color), bg)
        curses.init_pair(TEXT_PAIR, curses.COLOR_WHITE, bg)
    Game(stdscr, args).run()


def main(argv=None):
    """Command-line entry point."""
    args = parse_args(argv)
    locale.setlocale(locale.LC_ALL, "")
    os.environ.setdefault("ESCDELAY", "25")  # make Esc respond promptly
    try:
        curses.wrapper(run, args)
    except KeyboardInterrupt:
        pass
