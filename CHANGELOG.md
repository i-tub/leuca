# Changelog

## [Unreleased]

## [0.1.1] - 2026-12-23

- Colors can now be the bright variants (terminal colors 8-15), such as
  `bright-cyan`.
- The fruit is now bright red by default (plain red on terminals with fewer
  than 16 colors).
- Fix mypy errors when importing `tomllib`/`tomli`.

## [0.1.0] - 2026-12-19

- Initial version.
- Config file (`~/.config/leuca/config.toml`) with defaults for the options,
  and `--config` to choose another file.
- Remember the personal best, show it on the status line and the game-over
  screen, and congratulate the player on a new best.
- Press `P` to pause the game.
- New `--fruit-char` option.
