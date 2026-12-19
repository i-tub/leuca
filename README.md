# leuca - snake for the terminal

`leuca` (Quenya for "snake") is a simple snake game for the terminal, written
in Python with `curses`. It draws with Unicode upper and lower half-block
characters, which doubles the vertical resolution, so the snake moves in
square "pixels" rather than tall character cells.

```
███ Score: 1 ███████████████████████████████████████████████
██                     ▄                                 ▀██
██                                                        ██
██                                    ▄                   ██
██                           ●    ▄ ▄▄▄▄▄▄▄▄▄             ██
██                           ▀        ▄     █             ██
██             ▄                            █             ██
██                                   ▄      █             ██
██       ▄                                  ▀             ██
██                                                        ██
██             ▄                                          ██
██                                                  ▀     ██
██                           ▄                          ▀ ██
██                                  ▄  ▀                  ██
██▀  ▀          ▄                 ▀                       ██
██                                                        ██
██                                                        ██
██          ▀                                             ██
██                                                        ██
████████████████████████████████████████████████████████████
```

(In the real game the snake and the fruit have their own colors; the border
and the scattered half-block obstacles share one.)

## Install and run

```
uv tool install .         # from a checkout; or: uv run leuca
leuca
```

It needs a POSIX terminal with Unicode support. The only dependency is `tomli`,
and only on Python older than 3.11.

## How to play

- Steer with the arrow keys. The directions are absolute (up is always up),
  and a key that would reverse the snake is ignored.
- Eat the fruit to score. The snake then grows by 8 pixels over the next 8
  steps.
- The game ends if the head hits the border, an obstacle, or the snake's own
  body. There are no levels; the game goes on until you lose.
- Your personal best is remembered between games, shown in the status line and
  on the game-over screen, which congratulates you when you beat it.
- After the game ends, press `R`, Enter or Space to play again, or `Q` or
  Esc to exit. Esc quits at any time.

## Options

```
usage: leuca [-h] [--config FILE] [-t TIMESTEP] [-l LENGTH] [-g GROWTH]
             [-d DENSITY] [-s SEED] [-b STEPS]
             [--snake-color {black,blue,cyan,green,magenta,red,white,yellow}]
             [--border-color {black,blue,cyan,green,magenta,red,white,yellow}]
             [--fruit-char FRUIT_CHAR]
             [--fruit-color {black,blue,cyan,green,magenta,red,white,yellow}]

Snake for the terminal, with obstacles. Arrow keys steer; Esc quits.

options:
  -h, --help            show this help message and exit
  --config FILE         config file with defaults for these options (default:
                        /home/tubert/.config/leuca/config.toml)
  -t, --timestep TIMESTEP
                        milliseconds per move (default: 60.0)
  -l, --length LENGTH   initial snake length in pixels (default: 8)
  -g, --growth GROWTH   pixels gained per fruit (default: 8)
  -d, --density DENSITY
                        obstacle density, as a percent of the playing field's
                        pixels (default: 1.0)
  -s, --seed SEED       random seed (default: random)
  -b, --blink STEPS     fruit toggles visibility every STEPS moves; 0 means no
                        blinking (default: 4)
  --snake-color {black,blue,cyan,green,magenta,red,white,yellow}
                        snake color (default: green)
  --border-color {black,blue,cyan,green,magenta,red,white,yellow}
                        border color (default: white)
  --fruit-char FRUIT_CHAR
                        character used to draw the fruit (default: ●)
  --fruit-color {black,blue,cyan,green,magenta,red,white,yellow}
                        fruit color (default: yellow)

Defaults for these options can be set in a TOML config file; see the README.
```

Colors may be any of black, red, green, yellow, blue, magenta, cyan or white.

## Configuration

Defaults for the options above can be set in a TOML file, by default
`~/.config/leuca/config.toml` (or `$XDG_CONFIG_HOME/leuca/config.toml`). Use
the long option names, with the same values as on the command line; options
given on the command line take precedence. Use `--config FILE` to read a
different file. For example:

```toml
# Slow and sparse
timestep = 90
density = 0.5
snake-color = "cyan"
fruit-char = "*"
```

An unknown option or invalid value in the file is reported as an error.

The personal best is not stored in the config file; the game keeps it in
`~/.local/state/leuca/best` (or under `$XDG_STATE_HOME`), so that it never
needs to rewrite your hand-edited config. It is a single number, shared by all
option settings. Delete the file to reset it.

## Development

```
uv sync
uv run pytest
uv run flake8 src tests
uv run yapf -r -d src tests
```

## License

BSD 3-Clause; see `LICENSE`.
