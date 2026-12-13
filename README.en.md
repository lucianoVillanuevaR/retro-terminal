![Retro Terminal: a modular Linux terminal environment with Fish and Starship](assets/retro-terminal-banner.svg)

# Retro Terminal

[Español](README.md) · [English](README.en.md)

A modular Linux terminal environment with Fish, a two-line Starship prompt and four retro palettes. An emulator-independent core, tools that run on demand and local XDG preferences.

[![Release](https://img.shields.io/github/v/release/lucianoVillanuevaR/retro-terminal?include_prereleases&label=release&color=A9C487)](https://github.com/lucianoVillanuevaR/retro-terminal/releases) [![CI](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml/badge.svg)](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml) [![MIT](https://img.shields.io/badge/license-MIT-E2B86B)](LICENSE)

[**1.0.0-rc.1 released**](https://github.com/lucianoVillanuevaR/retro-terminal/releases/tag/v1.0.0-rc.1) · [User guide](docs/user-guide.md) · [Compatibility](docs/compatibility.md)

The program version is defined in [VERSION](VERSION). The RC is a **prerelease**, ahead of the first stable version.

## Preview

<table>
<tr>
<td width="50%" align="center"><strong>Terminal · fastfetch + retro-info</strong><br><a href="assets/screenshots/konsole-terminal-desktop.png"><img src="assets/screenshots/konsole-terminal-desktop.png" alt="Terminal · fastfetch + retro-info — Konsole, Forest, KDE/X11" width="100%"></a></td>
<td width="50%" align="center"><strong>Control Center</strong><br><a href="assets/screenshots/konsole-control-center-desktop.png"><img src="assets/screenshots/konsole-control-center-desktop.png" alt="Control Center — Konsole, Forest, KDE/X11" width="100%"></a></td>
</tr>
<tr>
<td width="50%" align="center"><strong>Retro Settings</strong><br><a href="assets/screenshots/konsole-settings-desktop.png"><img src="assets/screenshots/konsole-settings-desktop.png" alt="Retro Settings — Konsole, Forest, KDE/X11" width="100%"></a></td>
<td width="50%" align="center"><strong>Workspace · Git / Files / Monitor / Tests</strong><br><a href="assets/screenshots/konsole-workspace-desktop.png"><img src="assets/screenshots/konsole-workspace-desktop.png" alt="Workspace · Git / Files / Monitor / Tests — Konsole, Forest, KDE/X11" width="100%"></a></td>
</tr>
</table>

Real Konsole captures on Debian 13/KDE/X11, with the existing black hole wallpaper, RetroTerminal profile, Forest and original 0.9 opacity. The inherited monospace font is enlarged to 16 pt in the isolated session. Click any image for full size. [Capture details](docs/screenshots.md).

<details>
<summary>Menus: Settings and themes (Kitty)</summary>

Opaque technical captures, with margins cropped for readability.

![Retro Settings menu](assets/screenshots/settings.png)

![Four-palette selector](assets/screenshots/theme-selector.png)

</details>

### Retro Experience

![Retro Experience gallery in Kitty](assets/screenshots/experience.png)

![Core animation captured in Kitty](assets/screenshots/experience-core.gif)

![Earlier technical Orbit recording in Konsole](assets/screenshots/experience-orbit.gif)

Existing technical recordings retained without changing their frames. Previews do not enable startup effects or sound.

## Key features

- **Fish and Starship:** two-line prompt, automatic variant for narrow panes, native completions and abbreviation profiles.
- **Control Center:** eight categories, fzf or a numeric menu, narrow windows and `NO_COLOR`. Enter/0 cancel without a selection; Esc goes back and Ctrl+C cancels.
- **Themes:** four official palettes and personal themes; application colors are generated from `palette.toml`.
- **Workspace:** Tmux on demand with a private socket; 1/2/4-pane layouts, names, paths and selection, without storing commands or terminal content.
- **Local tools:** marks, search scoped to the current directory and clipboard access on demand. Optional modules add no startup processes; Atuin does not enable sync or history hooks automatically.
- **Retro Experience:** Core/Orbit, banner, six original sounds and Smart mode for identifiable sessions. Effects, audio and notifications are off by default.
- **Recoverable state:** backups, portable exchange and recovery from interrupted operations; validation before writing.

## Quick installation

Requires Bash, Git and Python **3.11+**; Fish and Starship to use the core. fzf, zoxide, eza, bat, ripgrep and fd are recommended tools. A graphical emulator and Nerd Font are optional.

Run as a regular user and keep the clone in a permanent location: installation links to its files.

```bash
git clone https://github.com/lucianoVillanuevaR/retro-terminal.git
cd retro-terminal
./install.sh --core --dry-run
./install.sh --core
fish
```

The example configures the core without an emulator or package installation. For packages, first review `./install.sh --core --packages --dry-run`, then run `./install.sh --core --packages` if appropriate. Only the package manager uses `sudo`; do not run the whole installer as root. Local candidates are checked, with no remote scripts or optional packages in minimal mode.

| Mode | Scope |
| --- | --- |
| `--core` | Core without an emulator |
| `--minimal --emulator konsole` | Core and selected integration; Kitty is the default if the emulator is omitted |
| `--full --emulator kitty` | Additional configurations; packages only with `--packages` |
| `--config-only --emulator none` | Configuration without packages or an emulator |

`--minimal` and `--full` accept `--emulator none`. The installer stops on unrelated files: only `--replace` authorizes backing them up and replacing them; review `--dry-run --replace` first. The login shell changes only with `--set-default-shell` and is restored with `--restore-default-shell`; ordinary installation and uninstallation do not run `chsh`.

**Channels:** the example follows `main`, which may include unreleased changes. To pin the RC, see the [official tag](https://github.com/lucianoVillanuevaR/retro-terminal/releases/tag/v1.0.0-rc.1) and [version policy](docs/releases.md). A tag checkout leaves detached HEAD: `retro-update --apply` requires a clean clone on `main`, fast-forward advancement and a prior backup. The tarball supports installation, but not Git updates; verify its SHA-256 and retain the extracted directory.

## Main commands

Inside Fish, start with `retro` or `retro-help`.

| Command | Purpose |
| --- | --- |
| `retro`, `retro-settings` | Control Center and settings |
| `retro-theme list`, `retro-theme amber` | List or select themes |
| `retro-profile minimal` | Conditional abbreviations |
| `retro-experience on`, `retro-experience mode smart` | Optional welcome and Smart mode |
| `retro-experience off` | Disable audiovisual startup |
| `retro-workspace`, `retro-mark`, `retro-search` | Workspaces, marks and local search |
| `retro-doctor`, `retro-info` | Read-only diagnosis and status |
| `retro-backup`, `retro-update --check` | Backup and update query |
| `retro-benchmark 5` | Isolated local measurement |

Preferences live in `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/preferences/`; personal themes in `retro-terminal/themes/`. Do not edit generated formats or commit personal preferences to Git.

### Updates and recovery

`retro-update --check` only queries. `retro-update --apply` backs up and reapplies with `--config-only`, without packages or `chsh`. Updating `main` does not mean installing the latest stable release. Fish makes no network requests at startup.

`retro-export preferences.json`, `retro-import preferences.json` and `retro-restore ID` exchange and recover data. Exports omit the emulator, credentials and history; Marks/Workspace paths are omitted by default. Import and restore validate content and save a prior snapshot.

If Doctor reports pending operations, run `retro-restore --recover` first and then `retro-update --recover` when applicable. Keep markers and backups; do not delete state to bypass validation. See [integrity and recovery](docs/state-integrity.md).

To uninstall from Bash, review `./install.sh --dry-run --uninstall` and run `./install.sh --uninstall`. It restores backed-up originals and preserves modified paths and history; keep the clone until finished. If you changed the login shell, restore it explicitly. The manual `--backup` preserves links as links and is not a snapshot for `retro-restore`.

## Available themes

| Theme | Real view | Selection |
| --- | --- | --- |
| Dark | ![Dark](assets/screenshots/terminal-dark.png) | `retro-theme dark` |
| Amber | ![Amber](assets/screenshots/terminal-amber.png) | `retro-theme amber` |
| Forest | ![Forest](assets/screenshots/terminal-forest.png) | `retro-theme forest` |
| Midnight | ![Midnight](assets/screenshots/terminal-midnight.png) | `retro-theme midnight` |

Preview with `retro-theme preview forest`. Official palettes live in `themes/retro-*/palette.toml`; personal themes are generated from their own palette and validate contrast before saving.

## Performance

Reference reported by the user on Debian 13 during the 0.11.1 phase:

| Scenario | Reported time |
| --- | ---: |
| Fish startup | 52.7 ms |
| Prompt outside Git | 6.2 ms |
| Prompt in a small Git repository | 9.1 ms |
| Prompt in a large Git repository | 22.9 ms |

These are results from that machine, **not guarantees or new RC measurements**. Load, caches and the repository affect timings. The full protocol for this reference is unavailable; it is kept separate from the [reproducible five-sample comparison](docs/performance-0.11.1.md), which documents different figures, tools and scenarios. The animation's aesthetic duration does not represent core overhead. The [Retro Benchmark capture](assets/screenshots/benchmark.png) includes a separate real local five-sample run, recorded in [benchmark.txt](assets/screenshots/benchmark.txt). It is not a comparison between versions; module output identifying the user or host is omitted.

## Compatibility

| Environment | Evidence and limits |
| --- | --- |
| Debian 13 / Arch Linux | CI for syntax, installation, migrations, recovery and isolated Tmux |
| Debian KDE/X11 / CachyOS XFCE/X11 | Historical graphical checks in 0.9/0.10; full current validation pending |
| Konsole | Smart validated by the user; four-pane Workspace and its title photographed on Debian KDE/X11; other graphical operations pending |
| Kitty | Current RC captures on Debian 13/KDE/X11; prompt, menus, four palettes, Workspace and Experience reviewed |
| XFCE Terminal | Existing configuration and tests; historical graphical scope in the matrix |
| Alacritty / Ghostty / WezTerm / VS Code | Configuration and automated tests; current graphical inspection pending |
| Wayland | Real graphical session pending |

**Arch CI does not establish full CachyOS compatibility.** See the [matrix](docs/compatibility.md) and [manual validation](docs/cachyos-validation.md).

Opacity and shading are different; options depend on the emulator. Managed cursor shape is offered only in Kitty. Clipboard requires a local backend; audio requires activation and an available backend. Playback exit code 0 does not prove audible sound.

## Documentation

The detailed guides below are currently in Spanish.

| Topic | Document |
| --- | --- |
| Usage and commands | [Guide](docs/user-guide.md) · [Catalog](docs/commands.md) |
| Diagnosis | [Troubleshooting](docs/troubleshooting.md) |
| Data and recovery | [Integrity](docs/state-integrity.md) · [Schema](docs/config-schema.md) · [Manifest](docs/managed-manifest.md) |
| Architecture | [Shared core](docs/shared-core-audit.md) · [Workspace](docs/workspace-architecture.md) |
| Distribution | [Releases and channels](docs/releases.md) · [Checklist](docs/release-checklist.md) · [Attributions](docs/distribution.md) |
| Visual evidence | [Screenshots and gallery](docs/screenshots.md) |

## Roadmap

Summary of the existing state and [release checklist](docs/release-checklist.md), without committed dates or new feature promises:

- [x] Fish/Starship core, four themes and Control Center.
- [x] Workspace, Marks, search, optional modules and Retro Experience.
- [x] State validation, backups, recovery and an independent preference schema.
- [x] First prerelease [1.0.0-rc.1](https://github.com/lucianoVillanuevaR/retro-terminal/releases/tag/v1.0.0-rc.1) published.
- [ ] Complete and record pending manual checks, including CachyOS, Wayland and Workspace graphics.
- [x] Gallery of real RC screenshots in Kitty/KDE/X11.
- [ ] Resolve or document RC findings and complete the checklist for stable 1.0.0.

## License

[MIT](LICENSE). Original banner included under the project license. Screenshots come from real demo windows. See [distribution and attributions](docs/distribution.md) for dependencies and fonts; their binaries are not included in the tarball.
