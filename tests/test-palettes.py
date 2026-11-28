#!/usr/bin/env python3
"""All emulator formats must encode the same core and ANSI colors."""
import configparser
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parent.parent
ANSI = ('black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
        'bright_black', 'bright_red', 'bright_green', 'bright_yellow',
        'bright_blue', 'bright_magenta', 'bright_cyan', 'bright_white')


def rgb(value):
    return '#' + ''.join(f'{int(part):02X}' for part in value.split(','))


for theme in sorted((ROOT / 'themes').glob('retro-*')):
    palette = tomllib.loads((theme / 'palette.toml').read_text())
    expected = [palette[key].upper() for key in ANSI]
    kitty = dict(re.findall(r'^(\w+) (#[0-9A-Fa-f]{6})$', (theme / 'kitty.conf').read_text(), re.M))
    assert [kitty[f'color{i}'].upper() for i in range(16)] == expected, theme
    assert kitty['background'].upper() == palette['background'].upper(), theme
    assert kitty['foreground'].upper() == palette['foreground'].upper(), theme

    alacritty = tomllib.loads((theme / 'alacritty.toml').read_text())['colors']
    assert alacritty['primary']['background'].upper() == palette['background'].upper(), theme
    assert alacritty['primary']['foreground'].upper() == palette['foreground'].upper(), theme
    assert [alacritty['normal' if i < 8 else 'bright'][key.removeprefix('bright_')].upper()
            for i, key in enumerate(ANSI)] == expected, theme

    ghostty = (theme / 'ghostty.conf').read_text()
    ghostty_colors = dict((int(i), color.upper()) for i, color in
                          re.findall(r'^palette = (\d+)=(#[0-9A-Fa-f]{6})$', ghostty, re.M))
    assert [ghostty_colors[i] for i in range(16)] == expected, theme
    assert f'background = {palette["background"]}' in ghostty, theme
    assert f'foreground = {palette["foreground"]}' in ghostty, theme

    wezterm = (theme / 'wezterm.lua').read_text()
    wezterm_arrays = re.findall(r'(?:ansi|brights) = \{([^}]+)\}', wezterm)
    assert len(wezterm_arrays) == 2, theme
    assert [color.upper() for group in wezterm_arrays for color in re.findall(r'#[0-9A-Fa-f]{6}', group)] == expected, theme
    assert f'background = "{palette["background"]}"' in wezterm, theme
    assert f'foreground = "{palette["foreground"]}"' in wezterm, theme

    xfce = configparser.ConfigParser(interpolation=None)
    xfce.read(theme / 'xfce-terminalrc')
    xfce_colors = xfce['Configuration']
    assert [color.upper() for color in xfce_colors['ColorPalette'].split(';')] == expected, theme
    assert xfce_colors['ColorBackground'].upper() == palette['background'].upper(), theme
    assert xfce_colors['ColorForeground'].upper() == palette['foreground'].upper(), theme

    konsole = configparser.ConfigParser(interpolation=None)
    konsole.read(theme / 'konsole.colorscheme')
    assert rgb(konsole['Background']['Color']) == palette['background'].upper(), theme
    assert rgb(konsole['Foreground']['Color']) == palette['foreground'].upper(), theme
    assert [rgb(konsole[f'Color{i}' if i < 8 else f'Color{i-8}Intense']['Color'])
            for i in range(16)] == expected, theme
print('Colores equivalentes en seis emuladores: OK')
