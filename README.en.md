# Retro Terminal

Retro Terminal is a modular Fish and Starship environment for Debian 13 and Arch Linux. The core works without a graphical emulator. Optional visual integrations cover Kitty, Konsole, Alacritty, Ghostty, WezTerm, and XFCE Terminal. Effects and sound are disabled by default.

## Quick install

```bash
git clone https://github.com/lucianoVillanuevaR/retro-terminal.git
cd retro-terminal
./install.sh --dry-run --minimal
./install.sh --minimal
fish
```

The installer does not change your login shell. Package installation requires `--packages`. Existing unrelated configuration requires `--replace`, which makes a backup first. `--dry-run` makes no changes.

## Features

- `retro` opens the eight category Control Center with fzf or a numeric menu. Enter, 0, Esc, and Ctrl+C cancel. Direct `retro-*` commands remain available.
- Four official palettes and custom XDG palettes control supported terminal integrations. `retro-theme preview NAME` and `retro-settings` offer previews before applying changes.
- Kitty supports a verified `block`, `beam`, or `underline` cursor preference. Other integrations report this control as unavailable.
- Retro Experience offers optional Core and Orbit animations, six original sounds, separate banner and audio preferences, and an interactive gallery (`retro-experience gallery`). It does not run in noninteractive shells or SSH sessions.
- Sound events now match specific actions: `startup` for an interactive Experience welcome, `navigation` for a menu selection, `confirm` for an applied setting, `theme` for a theme change, and `complete`/`error` for long Fish commands. `retro-sound test startup` reports backend, effective volume and outcome; `--preview` tests a WAV without changing preferences. Exit code 0 means a backend accepted playback, not that it was audibly heard. `retro-notify on 5` enables a five-second threshold (valid range 5–3600 seconds); Ctrl+C does not notify.
- Retro Workspace uses a private Tmux socket. Definitions persist in XDG and can capture window order, 1/2/4 panel layouts, paths and names per panel, selection, and optional mouse navigation. `retro-workspace save NAME` captures layout and paths from an active Retro session; it never stores running commands or terminal contents.
- Project marks, local search, and a stateless X11 or Wayland clipboard work on demand. Backups, portable imports, diagnostics, and updates validate their input.

## 0.11.1 polish

The Control Center uses eight categories; Retro Settings has seven submenus. Menus show the version, active theme, current category and navigation hints. fzf sizes to the options; the numeric fallback also accepts arrows, Enter, Esc and Ctrl+C. Visual changes require confirmation.

Workspace pane labels are kept in private Tmux metadata, so shell title updates do not erase them. Four panes always map to top left, top right, bottom left, bottom right. `save` captures compatible resized layouts. The private Tmux server requests a `Retro Workspace — NAME` terminal title where supported. Below 64 columns Fish selects a shorter two-line Starship prompt without changing saved preferences.

## Workspace example

```fish
retro-workspace create project --path '/path/with spaces' --template developer
retro-workspace edit project --panel-path frontend 2 '/path/to/logs'
retro-workspace edit project --panel-name frontend 2 logs --mouse on
retro-workspace open project
retro-workspace save project
retro-workspace stop project
```

After a restart, `retro-workspace open project` recreates Fish panels from the saved definition. Closing a definition does not close an active session. Stopping a session requires confirmation. Legacy 0.10.0 definitions load and migrate when edited.

## Personalization and privacy

Official colors live in `themes/retro-*/palette.toml`; generated application files come from `scripts/build-themes.py`. Custom themes and preferences live under `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/`. Portable exports exclude personal paths by default. Workspace definitions contain paths and layout only, never shell history, credentials, or terminal content. Effects, sound, and task notifications are opt in.

## Compatibility and testing

CI runs syntax, installation, migration, and integration checks on Debian 13 and Arch Linux. Existing manual checks cover Debian KDE/X11 and CachyOS XFCE/X11. This branch has no real Wayland graphical validation. See [compatibility](docs/compatibility.md), [command guide](docs/commands.md), and [troubleshooting](docs/troubleshooting.md).

## Contributions and license

Use a feature branch, preserve XDG isolation in tests, and run the checks in `.github/workflows/tests.yml`. Changes should use Conventional Commits. Retro Terminal is licensed under [MIT](LICENSE).

## Isolated validation

Use a fresh temporary HOME and XDG directories before running `./install.sh --config-only --minimal --emulator none`, `./tests/check-syntax.sh`, `./tests/test-ui.sh`, and `python3 tests/test-workspace.py`. The Spanish README has exact copyable commands. A local seven-sample comparison under matching isolated conditions measured Fish startup at 66/62 ms and Starship prompt at 40/43 ms for 0.11.0/0.11.1. The prompt was 3 ms slower in that run. New graphical checks on Debian KDE/X11, CachyOS and real Wayland remain pending; Arch CI does not validate CachyOS graphics.

Portable Workspace exports omit Tmux-version-specific geometry; local definitions and backups retain it. Names, pane order, selection and permitted paths remain portable.
