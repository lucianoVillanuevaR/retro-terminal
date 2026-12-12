#!/usr/bin/env python3
"""Render app-specific Retro Terminal themes from palette.toml files."""
from pathlib import Path
import re
import sys
import tomllib
import json

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / 'themes'
COLORS = ('background', 'background_alt', 'foreground', 'foreground_dim',
          'black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
          'bright_black', 'bright_red', 'bright_green', 'bright_yellow',
          'bright_blue', 'bright_magenta', 'bright_cyan', 'bright_white')
ANSI = ('black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
        'bright_black', 'bright_red', 'bright_green', 'bright_yellow',
        'bright_blue', 'bright_magenta', 'bright_cyan', 'bright_white')


def contrast(a, b):
    def light(hex_color):
        values = [int(hex_color[i:i+2], 16) / 255 for i in (1, 3, 5)]
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values]
        return sum(x * w for x, w in zip(linear, (.2126, .7152, .0722)))
    x, y = sorted((light(a), light(b)), reverse=True)
    return (x + .05) / (y + .05)


def validate_palette(p):
    if set(p) != set(COLORS) | {'name'} or not isinstance(p['name'], str) or not re.fullmatch(r'[\w .+()-]{1,60}', p['name'], re.UNICODE):
        raise ValueError('Campos de paleta inválidos')
    for key in COLORS:
        if not isinstance(p[key], str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}', p[key]):
            raise ValueError(f'Color inválido: {key}')
    if contrast(p['foreground'], p['background']) < 4.5:
        raise ValueError('Contraste de texto insuficiente (mínimo 4.5:1)')
    if contrast(p['background'], p['yellow']) < 4.5 or contrast(p['foreground'], p['background_alt']) < 4.5:
        raise ValueError('Contraste de acento o fondo secundario insuficiente (mínimo 4.5:1)')


def palette_toml(p):
    return ''.join(f'{key} = {json.dumps(p[key])}\n' for key in ('name', *COLORS))


def render(p):
    bg, alt, fg, dim = (p[k] for k in ('background', 'background_alt', 'foreground', 'foreground_dim'))
    green, cyan, yellow, red, magenta = (p[k] for k in ('green', 'cyan', 'yellow', 'red', 'magenta'))
    bright, muted = p['bright_white'], p['bright_black']
    kitty = [f'# Generated from {p["name"]} palette.toml', f'background {bg}', f'foreground {fg}',
             f'selection_background {muted}', f'selection_foreground {bright}',
             f'cursor {yellow}', f'cursor_text_color {bg}',
             f'active_border_color {yellow}', f'inactive_border_color {muted}',
             f'active_tab_foreground {bg}', f'active_tab_background {yellow}',
             f'inactive_tab_foreground {fg}', f'inactive_tab_background {alt}']
    kitty += [f'color{i} {p[key]}' for i, key in enumerate(ANSI)]
    konsole = [f'# Generated from {p["name"]} palette.toml', '[General]',
               'Description=RetroTerminal', 'Opacity=0.9', '']
    for section, color in (('Background', bg), ('Foreground', fg),
                           ('BackgroundIntense', alt), ('ForegroundIntense', bright)):
        konsole += [f'[{section}]', f'Color={",".join(str(int(color[i:i+2], 16)) for i in (1, 3, 5))}', '']
    for i, key in enumerate(ANSI):
        color = p[key]
        section = f'Color{i}' if i < 8 else f'Color{i-8}Intense'
        konsole += [f'[{section}]', f'Color={",".join(str(int(color[j:j+2], 16)) for j in (1, 3, 5))}', '']
    alacritty = [f'# Generated from {p["name"]} palette.toml', '[colors.primary]',
                 f'background = "{bg}"', f'foreground = "{fg}"', '', '[colors.cursor]',
                 f'text = "{bg}"', f'cursor = "{yellow}"', '']
    for section, keys in (('normal', ANSI[:8]), ('bright', ANSI[8:])):
        alacritty.append(f'[colors.{section}]')
        alacritty += [f'{key.removeprefix("bright_")} = "{p[key]}"' for key in keys]
        alacritty.append('')
    ghostty = [f'# Generated from {p["name"]} palette.toml', f'background = {bg}',
               f'foreground = {fg}', f'cursor-color = {yellow}',
               f'selection-background = {alt}', f'selection-foreground = {bright}']
    ghostty += [f'palette = {i}={p[key]}' for i, key in enumerate(ANSI)]
    wezterm = [f'-- Generated from {p["name"]} palette.toml', 'return {', '  colors = {',
               f'    foreground = "{fg}",', f'    background = "{bg}",',
               f'    cursor_bg = "{yellow}",', f'    cursor_fg = "{bg}",',
               f'    selection_bg = "{alt}",', f'    selection_fg = "{bright}",',
               '    ansi = {' + ', '.join(f'"{p[key]}"' for key in ANSI[:8]) + '},',
               '    brights = {' + ', '.join(f'"{p[key]}"' for key in ANSI[8:]) + '},',
               '  },', '}']
    xfce = [f'# Generated from {p["name"]} palette.toml', '[Configuration]',
            f'ColorForeground={fg}', f'ColorBackground={bg}', f'ColorCursor={yellow}',
            'ColorPalette=' + ';'.join(p[key] for key in ANSI)]
    fish = [f'# Generated from {p["name"]} palette.toml']
    fish_colors = dict(normal=fg, command=green, keyword=yellow, param=fg,
                       error=red, comment=dim, autosuggestion=muted,
                       valid_path=cyan, cwd=cyan)
    fish += [f'set -g fish_color_{key} {value[1:]}' for key, value in fish_colors.items()]
    fish += [f'set -g fish_color_search_match --background={alt[1:]}',
             f'set -g fish_color_selection --background={muted[1:]}',
             f"set -gx FZF_DEFAULT_OPTS '--color=bg:{bg},bg+:{alt},fg:{fg},fg+:{bright},hl:{yellow},hl+:{p['bright_yellow']},pointer:{green},info:{cyan},border:{muted}'"]
    starship = f'''# Generated from {p['name']} palette.toml
add_newline = false
format = "$username[@]({dim})$hostname[:]({dim}) $directory$git_branch$git_status$python$nodejs$cmd_duration$status\\n[└─]({dim})$character"
command_timeout = 500

[username]
show_always = true
format = '[$user]({fg})'

[hostname]
ssh_only = false
ssh_symbol = 'ssh '
format = '[$ssh_symbol]({yellow})[$hostname]({dim})'

[directory]
style = 'bold {cyan}'
truncation_length = 3
truncate_to_repo = true
format = '[$path]($style) '

[git_branch]
symbol = 'git:'
style = '{magenta}'
format = '[$symbol$branch]($style) '

[git_status]
style = '{yellow}'
format = '([$all_status$ahead_behind]($style) )'

[python]
format = '[py:$virtualenv]({green}) '

[nodejs]
format = '[node:$version]({green}) '
detect_extensions = ['js', 'cjs', 'mjs', 'ts', 'jsx', 'tsx']
detect_files = ['package.json', '.node-version', '.nvmrc']

[cmd_duration]
min_time = 2000
format = '[$duration]({dim}) '

[status]
disabled = false
format = '[exit:$status]({red}) '

[character]
success_symbol = '[>]({green} bold) '
error_symbol = '[>]({red} bold) '
'''
    compact_format = f'format = "$hostname$directory$git_branch$git_status$python$nodejs$cmd_duration$status\\n[└─]({dim})$character"'
    compact = re.sub(r'^format = ".*"$', lambda _: compact_format, starship, count=1, flags=re.M)
    compact = compact.replace('ssh_only = false', 'ssh_only = true')
    compact = compact.replace("format = '[$ssh_symbol]({yellow})[$hostname]({dim})'", "format = '[$ssh_symbol]({yellow})[$hostname]({dim}) '")
    narrow_format = f'format = "$hostname${{env_var.RETRO_SHORT_PWD}}$git_branch$git_status$status\\n[└─]({dim})$character"'
    narrow = re.sub(r'^format = ".*"$', lambda _: narrow_format, starship, count=1, flags=re.M)
    narrow = narrow.replace('ssh_only = false', 'ssh_only = true')
    narrow = narrow.replace("format = '[$ssh_symbol]({yellow})[$hostname]({dim})'", "format = '[$ssh_symbol]({yellow})[$hostname]({dim}) '")
    narrow = narrow.replace('truncation_length = 3', 'truncation_length = 1')
    narrow = narrow.replace('truncate_to_repo = true', "truncate_to_repo = false\ntruncation_symbol = '…/'")
    narrow = narrow.replace('[git_branch]\n', "[git_branch]\ntruncation_length = 12\ntruncation_symbol = '…'\n")
    narrow = narrow.replace('$all_status$ahead_behind', '$conflicted$modified$staged')
    narrow += f"\n[env_var.RETRO_SHORT_PWD]\nformat = '[$env_value]({cyan} bold) '\n"
    compact_narrow = narrow.replace('$git_branch$git_status$status', '$git_branch$status', 1)
    btop_map = dict(main_bg=bg, main_fg=fg, title=yellow, hi_fg=green,
                    selected_bg=alt, selected_fg=bright, inactive_fg=dim,
                    graph_text=cyan, meter_bg=alt, proc_misc=magenta,
                    cpu_box=yellow, mem_box=green, net_box=cyan, proc_box=magenta,
                    div_line=muted)
    for prefix, values in {
        'temp': (green, yellow, red), 'cpu': (green, yellow, red),
        'free': (cyan, green, yellow), 'cached': (cyan, yellow, red),
        'available': (cyan, green, yellow), 'used': (green, yellow, red),
        'download': (cyan, green, yellow), 'upload': (magenta, yellow, red),
    }.items():
        for suffix, value in zip(('start', 'mid', 'end'), values):
            btop_map[f'{prefix}_{suffix}'] = value
    btop = '\n'.join(f'theme[{key}]="{value}"' for key, value in btop_map.items()) + '\n'
    lazygit = f'''gui:
  showIcons: false
  nerdFontsVersion: ""
  theme:
    activeBorderColor: ["{yellow}", bold]
    inactiveBorderColor: ["{muted}"]
    searchingActiveBorderColor: ["{cyan}", bold]
    optionsTextColor: ["{cyan}"]
    selectedLineBgColor: ["{alt}"]
    cherryPickedCommitBgColor: ["{alt}"]
    cherryPickedCommitFgColor: ["{green}"]
    unstagedChangesColor: ["{red}"]
'''
    yazi = f'''[manager]
cwd = {{ fg = "{cyan}", bold = true }}
hovered = {{ fg = "{bg}", bg = "{yellow}" }}
preview_hovered = {{ underline = true }}
find_keyword = {{ fg = "{yellow}", bold = true }}
marker_selected = {{ fg = "{green}", bg = "{green}" }}
marker_copied = {{ fg = "{cyan}", bg = "{cyan}" }}
marker_cut = {{ fg = "{red}", bg = "{red}" }}

[status]
separator_open = ""
separator_close = ""
mode_normal = {{ fg = "{bg}", bg = "{green}", bold = true }}
mode_select = {{ fg = "{bg}", bg = "{yellow}", bold = true }}
mode_unset = {{ fg = "{bg}", bg = "{red}", bold = true }}
'''
    highlights = dict(Normal=f'guifg={fg} guibg={bg}', NormalFloat=f'guifg={fg} guibg={alt}',
                      Comment=f'guifg={dim} gui=italic', String=f'guifg={green}',
                      Function=f'guifg={cyan}', Keyword=f'guifg={red}',
                      Identifier=f'guifg={fg}', LineNr=f'guifg={muted}',
                      CursorLineNr=f'guifg={yellow}', Visual=f'guibg={muted}',
                      StatusLine=f'guifg={fg} guibg={alt}', Search=f'guifg={bg} guibg={yellow}',
                      Error=f'guifg={red}')
    nvim = "vim.opt.number = true\nvim.opt.relativenumber = true\nvim.opt.termguicolors = true\nvim.opt.signcolumn = 'yes'\nvim.opt.scrolloff = 4\nvim.opt.updatetime = 250\nvim.opt.mouse = 'a'\nvim.opt.laststatus = 2\n"
    nvim += ''.join(f"vim.cmd('highlight {group} {attrs}')\n" for group, attrs in highlights.items())
    tmux = f'''set -g default-terminal "tmux-256color"
set -as terminal-features ",xterm-kitty:RGB"
set -g mouse off
set -g history-limit 5000
set -g status-style 'bg={alt},fg={fg}'
set -g status-left-length 32
set -g status-right-length 16
set -g status-left '#[fg={yellow},bold] Retro Workspace: #S #[default]'
set -g status-right '#[fg={dim}]#{{?@retro_panel_name,#{{@retro_panel_name}},#{{b:pane_current_path}}}} '
set -g window-status-format '#[fg={dim}] #I:#W#{{?window_activity_flag,*,}} '
set -g window-status-current-format '#[fg={green},bold] #I:#W#{{?window_activity_flag,*,}} '
set -g window-status-current-style 'fg={green},bold'
set -g window-status-activity-style 'fg={yellow},bold'
set -g monitor-activity on
set -g visual-activity off
set -g pane-border-style 'fg={muted}'
set -g pane-active-border-style 'fg={yellow}'
set -g pane-border-format '#[fg={dim}]#{{?@retro_panel_name,#{{@retro_panel_name}},#{{b:pane_current_path}}}} '
set -g pane-border-status top
set -g message-style 'bg={alt},fg={yellow}'
bind r run-shell 'tmux source-file "${{XDG_CONFIG_HOME:-$HOME/.config}}/tmux/tmux.conf"' \\; display-message '{p['name']} recargado'
bind | split-window -h
bind - split-window -v
'''
    return {'kitty.conf': '\n'.join(kitty) + '\n',
            'konsole.colorscheme': '\n'.join(konsole).rstrip('\n') + '\n',
            'alacritty.toml': '\n'.join(alacritty).rstrip('\n') + '\n',
            'ghostty.conf': '\n'.join(ghostty) + '\n',
            'wezterm.lua': '\n'.join(wezterm) + '\n',
            'xfce-terminalrc': '\n'.join(xfce) + '\n',
            'fish.fish': '\n'.join(fish) + '\n',
            'starship.toml': starship, 'starship-compact.toml': compact,
            'starship-narrow.toml': narrow, 'starship-compact-narrow.toml': compact_narrow,
            'btop.theme': btop, 'lazygit.yml': lazygit,
            'yazi.toml': yazi, 'nvim.lua': nvim, 'tmux.conf': tmux}


def main():
    check = sys.argv[1:] == ['--check']
    if sys.argv[1:] and not check:
        raise SystemExit('Uso: build-themes.py [--check]')
    errors = []
    for directory in sorted(THEMES.glob('retro-*')):
        palette = tomllib.loads((directory / 'palette.toml').read_text())
        for key in COLORS:
            if not re.fullmatch(r'#[0-9A-Fa-f]{6}', palette.get(key, '')):
                errors.append(f'{directory.name}: color inválido {key}')
        if errors:
            continue
        if contrast(palette['foreground'], palette['background']) < 4.5:
            errors.append(f'{directory.name}: contraste de texto insuficiente')
        if contrast(palette['background'], palette['yellow']) < 4.5 or contrast(palette['foreground'], palette['background_alt']) < 4.5:
            errors.append(f'{directory.name}: contraste de pestañas insuficiente')
        for name, content in render(palette).items():
            path = directory / name
            if check:
                if not path.is_file() or path.read_text() != content:
                    errors.append(f'{path}: desactualizado')
            else:
                path.write_text(content)
        print(f'{directory.name}: OK')
    if errors:
        raise SystemExit('\n'.join(errors))


if __name__ == '__main__':
    main()
