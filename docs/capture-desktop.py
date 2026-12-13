#!/usr/bin/env python3
"""Photograph a separate Konsole/X11 window over an owned neutral backdrop.
Only temporary demonstration data; never benchmarks or personal settings.
"""
import argparse
import ctypes as C
import ctypes.util
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import socket
import subprocess
import tempfile
import time

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/screenshots'


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def until(check, label, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = check()
        if result:
            return result
        time.sleep(.08)
    raise RuntimeError('Not ready: ' + label)


class Backdrop:
    """An opaque, unstyled X11 window; no wallpaper/compositor changes."""
    def __init__(self):
        self.x = C.CDLL(ctypes.util.find_library('X11'))
        signatures = {
            'XOpenDisplay': ([C.c_char_p], C.c_void_p),
            'XDefaultRootWindow': ([C.c_void_p], C.c_ulong),
            'XDefaultScreen': ([C.c_void_p], C.c_int),
            'XDefaultDepth': ([C.c_void_p, C.c_int], C.c_int),
            'XCreatePixmap': ([C.c_void_p, C.c_ulong, C.c_uint, C.c_uint, C.c_uint], C.c_ulong),
            'XSetWindowBackgroundPixmap': ([C.c_void_p, C.c_ulong, C.c_ulong], C.c_int),
            'XClearWindow': ([C.c_void_p, C.c_ulong], C.c_int),
            'XQueryTree': ([C.c_void_p, C.c_ulong, C.POINTER(C.c_ulong), C.POINTER(C.c_ulong), C.POINTER(C.POINTER(C.c_ulong)), C.POINTER(C.c_uint)], C.c_int),
            'XFree': ([C.c_void_p], C.c_int),
            'XDisplayWidth': ([C.c_void_p, C.c_int], C.c_int),
            'XDisplayHeight': ([C.c_void_p, C.c_int], C.c_int),
            'XCreateSimpleWindow': ([C.c_void_p, C.c_ulong, C.c_int, C.c_int, C.c_uint, C.c_uint, C.c_uint, C.c_ulong, C.c_ulong], C.c_ulong),
            'XChangeWindowAttributes': ([C.c_void_p, C.c_ulong, C.c_ulong, C.c_void_p], C.c_int),
            'XStoreName': ([C.c_void_p, C.c_ulong, C.c_char_p], C.c_int),
            'XMapRaised': ([C.c_void_p, C.c_ulong], C.c_int),
            'XRaiseWindow': ([C.c_void_p, C.c_ulong], C.c_int),
            'XInternAtom': ([C.c_void_p, C.c_char_p, C.c_int], C.c_ulong),
            'XSendEvent': ([C.c_void_p, C.c_ulong, C.c_int, C.c_long, C.c_void_p], C.c_int),
            'XCreateGC': ([C.c_void_p, C.c_ulong, C.c_ulong, C.c_void_p], C.c_void_p),
            'XSetForeground': ([C.c_void_p, C.c_void_p, C.c_ulong], C.c_int),
            'XFillRectangle': ([C.c_void_p, C.c_ulong, C.c_void_p, C.c_int, C.c_int, C.c_uint, C.c_uint], C.c_int),
            'XSync': ([C.c_void_p, C.c_int], C.c_int),
            'XDestroyWindow': ([C.c_void_p, C.c_ulong], C.c_int),
            'XCloseDisplay': ([C.c_void_p], C.c_int),
            'XTranslateCoordinates': ([C.c_void_p, C.c_ulong, C.c_ulong, C.c_int, C.c_int, C.POINTER(C.c_int), C.POINTER(C.c_int), C.POINTER(C.c_ulong)], C.c_int),
            'XGetGeometry': ([C.c_void_p, C.c_ulong, C.POINTER(C.c_ulong), C.POINTER(C.c_int), C.POINTER(C.c_int), C.POINTER(C.c_uint), C.POINTER(C.c_uint), C.POINTER(C.c_uint), C.POINTER(C.c_uint)], C.c_int),
        }
        for name, (args, result) in signatures.items():
            fn = getattr(self.x, name); fn.argtypes = args; fn.restype = result
        self.display = self.x.XOpenDisplay(None)
        if not self.display:
            raise RuntimeError('No local X11 display')
        self.root = self.x.XDefaultRootWindow(self.display)
        self.composite = C.CDLL(ctypes.util.find_library('Xcomposite'))
        self.composite.XCompositeGetOverlayWindow.argtypes = [C.c_void_p, C.c_ulong]
        self.composite.XCompositeGetOverlayWindow.restype = C.c_ulong
        self.composite.XCompositeReleaseOverlayWindow.argtypes = [C.c_void_p, C.c_ulong]
        self.overlay = self.composite.XCompositeGetOverlayWindow(self.display, self.root)
        class XImage(C.Structure):
            _fields_ = [('width', C.c_int), ('height', C.c_int), ('xoffset', C.c_int), ('format', C.c_int),
                        ('data', C.c_void_p), ('byte_order', C.c_int), ('bitmap_unit', C.c_int),
                        ('bitmap_bit_order', C.c_int), ('bitmap_pad', C.c_int), ('depth', C.c_int),
                        ('bytes_per_line', C.c_int), ('bits_per_pixel', C.c_int),
                        ('red_mask', C.c_ulong), ('green_mask', C.c_ulong), ('blue_mask', C.c_ulong)]
        self.x.XGetImage.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_int, C.c_uint, C.c_uint, C.c_ulong, C.c_int]
        self.x.XGetImage.restype = C.POINTER(XImage)
        self.x.XDestroyImage.argtypes = [C.POINTER(XImage)]
        screen = self.x.XDefaultScreen(self.display)
        self.width = self.x.XDisplayWidth(self.display, screen)
        self.height = self.x.XDisplayHeight(self.display, screen)
        self.window = self.x.XCreateSimpleWindow(self.display, self.root, 0, 0, self.width, self.height, 0, 0, 0x101715)
        class Attributes(C.Structure):
            _fields_ = [('background_pixmap', C.c_ulong), ('background_pixel', C.c_ulong),
                        ('border_pixmap', C.c_ulong), ('border_pixel', C.c_ulong), ('bit_gravity', C.c_int),
                        ('win_gravity', C.c_int), ('backing_store', C.c_int), ('backing_planes', C.c_ulong),
                        ('backing_pixel', C.c_ulong), ('save_under', C.c_int), ('event_mask', C.c_long),
                        ('do_not_propagate_mask', C.c_long), ('override_redirect', C.c_int),
                        ('colormap', C.c_ulong), ('cursor', C.c_ulong)]
        attrs = Attributes(); attrs.override_redirect = 0
        self.x.XChangeWindowAttributes(self.display, self.window, 1 << 9, C.byref(attrs))
        self.x.XStoreName(self.display, self.window, b'Retro Docs Neutral Backdrop')
        self.x.XMapRaised(self.display, self.window)
        pixmap = self.x.XCreatePixmap(self.display, self.window, self.width, self.height,
                                      self.x.XDefaultDepth(self.display, screen))
        gc = self.x.XCreateGC(self.display, pixmap, 0, None)
        # Persistent neutral wallpaper survives Expose/reparent events.
        for index, start in enumerate(range(0, self.width, 500)):
            color = (0x151B18, 0x424B45, 0x26322B)[index % 3]
            self.x.XSetForeground(self.display, gc, color)
            self.x.XFillRectangle(self.display, pixmap, gc, start, 0, 500, self.height)
        self.x.XSetWindowBackgroundPixmap(self.display, self.window, pixmap)
        self.x.XClearWindow(self.display, self.window)
        self.x.XSync(self.display, 0)

    def geometry(self, window):
        root = C.c_ulong(); x = C.c_int(); y = C.c_int()
        w = C.c_uint(); h = C.c_uint(); border = C.c_uint(); depth = C.c_uint()
        assert self.x.XGetGeometry(self.display, window, C.byref(root), C.byref(x), C.byref(y), C.byref(w), C.byref(h), C.byref(border), C.byref(depth))
        child = C.c_ulong()
        assert self.x.XTranslateCoordinates(self.display, window, self.root, 0, 0, C.byref(x), C.byref(y), C.byref(child))
        return x.value, y.value, w.value, h.value

    def tree(self, window):
        root = C.c_ulong(); parent = C.c_ulong(); children = C.POINTER(C.c_ulong)(); count = C.c_uint()
        assert self.x.XQueryTree(self.display, window, C.byref(root), C.byref(parent), C.byref(children), C.byref(count))
        items = [children[i] for i in range(count.value)]
        if children: self.x.XFree(children)
        return parent.value, items

    def frame(self, window):
        while True:
            parent, _ = self.tree(window)
            if parent == self.root: return window
            window = parent

    def raise_owned(self, window):
        self.x.XRaiseWindow(self.display, self.frame(self.window))
        frame = self.frame(window)
        bx, by, bw, bh = self.geometry(self.window)
        x, y, w, h = self.geometry(window)
        fx, fy, _, _ = self.geometry(frame)
        assert bw >= w + 40 and bh >= h + 40, ('Backdrop too small', (bx, by, bw, bh), (x, y, w, h))
        class Message(C.Structure):
            _fields_ = [('type', C.c_int), ('serial', C.c_ulong), ('send_event', C.c_int),
                        ('display', C.c_void_p), ('window', C.c_ulong), ('message_type', C.c_ulong),
                        ('format', C.c_int), ('data', C.c_long * 5)]
        class Event(C.Union):
            _fields_ = [('message', Message), ('pad', C.c_long * 24)]
        event = Event(); event.message.type = 33; event.message.display = self.display
        event.message.window = window; event.message.format = 32
        event.message.message_type = self.x.XInternAtom(self.display, b'_NET_MOVERESIZE_WINDOW', 0)
        event.message.data[0] = 1 | (1 << 8) | (1 << 9) | (2 << 12)
        event.message.data[1] = bx + (bw - w) // 2 - (x - fx)
        event.message.data[2] = by + (bh - h) // 2 - (y - fy)
        self.x.XSendEvent(self.display, self.root, 0, (1 << 19) | (1 << 20), C.byref(event))
        self.x.XRaiseWindow(self.display, frame)
        self.x.XSync(self.display, 0)

    def photograph(self, x, y, width, height, path):
        # Read the compositor overlay directly: import -window root descends
        # into raw client surfaces and can discard alpha composition.
        image = self.x.XGetImage(self.display, self.overlay, x, y, width, height, C.c_ulong(-1).value, 2)
        if not image: raise RuntimeError('Cannot read composed X11 pixels')
        try:
            info = image.contents
            assert info.bits_per_pixel == 32 and info.byte_order == 0 and info.red_mask == 0xff0000
            pixels = C.string_at(info.data, info.bytes_per_line * height)
            Image.frombytes('RGB', (width, height), pixels, 'raw', 'BGRX', info.bytes_per_line, 1).save(path)
        finally:
            self.x.XDestroyImage(image)

    def close(self):
        self.x.XDestroyWindow(self.display, self.window)
        self.x.XSync(self.display, 0)
        self.composite.XCompositeReleaseOverlayWindow(self.display, self.root)
        self.x.XCloseDisplay(self.display)


def make_project(project, env):
    for folder in ('src', 'tests', 'docs', 'tools'):
        (project / folder).mkdir(parents=True, exist_ok=True)
    (project / 'README.md').write_text('# Retro Demo\n\nA tiny, local task board for documentation.\n')
    (project / '.gitignore').write_text('__pycache__/\n*.pyc\n')
    (project / 'src/board.py').write_text('def pending(tasks):\n    return [task for task in tasks if not task["done"]]\n')
    (project / 'tests/test_board.py').write_text('import unittest\nfrom src.board import pending\n\nclass BoardTests(unittest.TestCase):\n    def test_pending(self):\n        self.assertEqual(pending([{"done": False}]), [{"done": False}])\n\n    def test_empty(self):\n        self.assertEqual(pending([]), [])\n')
    (project / 'docs/design.md').write_text('# Design\n\nLocal files, simple functions, no services.\n')
    (project / 'tools/monitor.py').write_text('''import pathlib, subprocess, time
root = pathlib.Path.cwd()
while True:
    changes = subprocess.check_output(['git', 'status', '--porcelain'], text=True).splitlines()
    tracked = subprocess.check_output(['git', 'ls-files'], text=True).splitlines()
    print('\\033[2J\\033[HDEMO PROJECT / FILE MONITOR', flush=True)
    print('Scope: this temporary repository only')
    print('Tracked files:', len(tracked))
    print('Worktree changes:', len(changes))
    print('Python files:', len(list(root.glob('**/*.py'))))
    print('\\nRefresh: 1 second | Ctrl+C to stop', flush=True)
    time.sleep(1)
''')
    def git(*args):
        return run('git', '-c', 'core.hooksPath=/dev/null', '-C', str(project), *args, env=env, stdout=subprocess.DEVNULL)
    git('init', '-q', '-b', 'main'); git('config', 'user.name', 'Demo Developer')
    git('config', 'user.email', 'demo@example.invalid'); git('add', '.')
    git('commit', '-qm', 'Add local task board and tests'); git('checkout', '-qb', 'feature/task-board')
    with (project / 'src/board.py').open('a') as stream:
        stream.write('\n\ndef completed(tasks):\n    return [task for task in tasks if task["done"]]\n')
    (project / 'TODO.md').write_text('# Next steps\n\n- Add tests for completed tasks.\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-benchmark', type=Path, default=OUT / 'benchmark.txt', help='Reviewed existing record; no measurements are run')
    args = parser.parse_args()
    for tool in ('konsole', 'qdbus6', 'magick', 'fish', 'tmux', 'starship', 'git', 'eza', 'xprop', 'xwininfo'):
        if not shutil.which(tool): parser.error('Missing dependency: ' + tool)
    if os.environ.get('XDG_SESSION_TYPE') != 'x11' or not os.environ.get('DISPLAY'):
        parser.error('Requires a real local X11 session')
    def bus(service, path, method, *values):
        return subprocess.check_output(['qdbus6', service, path, method, *values], text=True, stderr=subprocess.PIPE, timeout=8).rstrip('\n')
    def require_unlocked():
        if bus('org.freedesktop.ScreenSaver', '/ScreenSaver', 'org.freedesktop.ScreenSaver.GetActive') != 'false':
            raise RuntimeError('Session locked; unlock manually before capturing')
    require_unlocked()
    if bus('org.kde.KWin', '/Compositor', 'org.kde.kwin.Compositing.active') != 'true':
        parser.error('Requires existing active composition; no settings will be changed')
    # Only read the chosen personal visual files and explicit metadata. Never history or session text.
    home = Path.home()
    personal_config = Path(os.environ.get('XDG_CONFIG_HOME', str(home / '.config')))
    personal_data = Path(os.environ.get('XDG_DATA_HOME', str(home / '.local/share')))
    sources = {'profile': personal_data / 'konsole/RetroTerminal.profile',
               'colors': personal_data / 'konsole/RetroTerminal.colorscheme',
               'ui': personal_config / 'konsolerc', 'kde': personal_config / 'kdeglobals'}
    original = {key: path.read_bytes() for key, path in sources.items() if path.is_file()}
    if 'profile' not in original or 'colors' not in original: parser.error('RetroTerminal profile/colorscheme unavailable')
    import configparser
    profile = configparser.ConfigParser(interpolation=None); profile.optionxform = str
    profile.read_string(original['profile'].decode())
    colors = configparser.ConfigParser(interpolation=None); colors.optionxform = str
    colors.read_string(original['colors'].decode())
    source_opacity = colors.getfloat('General', 'Opacity', fallback=1)
    if not .5 <= source_opacity < 1: parser.error('Selected profile does not specify transparent colors')
    personal_service = os.environ.get('KONSOLE_DBUS_SERVICE')
    width, height = 1278, 661
    if personal_service:
        size = bus(personal_service, '/konsole/MainWindow_1', 'org.qtproject.Qt.QWidget.size')
        numbers = re.findall(r'\b\d+\b', size)
        if len(numbers) >= 2: width, height = map(int, numbers[-2:])
    benchmark_hash = hashlib.sha256(args.reuse_benchmark.read_bytes()).hexdigest()
    forbidden = [str(home), socket.gethostname(), pwd.getpwuid(os.getuid()).pw_name]
    # Core was already photographed: verify motion of the shape, then keep it unchanged.
    with Image.open(OUT / 'experience-core.gif') as animation:
        shapes = set()
        for index in range(animation.n_frames):
            animation.seek(index); frame = animation.convert('RGB')
            box = (frame.width // 4, frame.height // 6, 3 * frame.width // 4, 3 * frame.height // 5)
            shapes.add(hashlib.sha256(frame.crop(box).tobytes()).hexdigest())
        assert len(shapes) >= 3, 'Core does not contain distinct shape frames'
    with tempfile.TemporaryDirectory(prefix='retro-docs-konsole-') as temporary:
        base = Path(temporary)
        env = {key: os.environ[key] for key in ('PATH', 'DISPLAY', 'XAUTHORITY', 'LANG', 'LC_ALL', 'DBUS_SESSION_BUS_ADDRESS') if key in os.environ}
        env.update(HOME=str(base / 'home'), USER='demo', LOGNAME='demo',
                   XDG_CONFIG_HOME=str(base / 'config'), XDG_DATA_HOME=str(base / 'data'),
                   XDG_STATE_HOME=str(base / 'state'), XDG_CACHE_HOME=str(base / 'cache'),
                   XDG_RUNTIME_DIR=str(base / 'runtime'), XDG_SESSION_TYPE='x11', QT_QPA_PLATFORM='xcb',
                   XDG_CONFIG_DIRS='/etc/xdg', XDG_DATA_DIRS='/usr/local/share:/usr/share',
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull, GIT_CONFIG_NOSYSTEM='1',
                   fish_history='', PYTHONDONTWRITEBYTECODE='1', RETRO_DOCS_READY=str(base / 'ready'))
        project = base / 'home/retro-demo'; project.mkdir(parents=True)
        (base / 'runtime').mkdir(mode=0o700)
        make_project(project, env)
        run(str(ROOT / 'install.sh'), '--config-only', '--emulator', 'none', '--theme', 'forest', env=env, stdout=subprocess.DEVNULL)
        # Copy only visual profile fields. Do not transport personal commands or paths.
        visual = configparser.ConfigParser(interpolation=None); visual.optionxform = str
        visual['General'] = {'Name': 'RetroTerminal', 'Parent': 'FALLBACK/', 'Command': shutil.which('fish')}
        visual['Appearance'] = {key: value for key, value in profile.items('Appearance')
                                if key in ('ColorScheme', 'Font', 'AntiAliasFonts', 'BoldIntense', 'LineSpacing')}
        visual['Appearance']['ColorScheme'] = 'RetroTerminal'
        target = base / 'data/konsole'; target.mkdir(parents=True)
        with (target / 'RetroTerminal.profile').open('w') as stream: visual.write(stream)
        (target / 'RetroTerminal.colorscheme').write_bytes(original['colors'])
        visual['General']['Name'] = 'RetroOpaque'; visual['Appearance']['ColorScheme'] = 'RetroOpaque'
        with (target / 'RetroOpaque.profile').open('w') as stream: visual.write(stream)
        colors['General']['Opacity'] = '1'
        with (target / 'RetroOpaque.colorscheme').open('w') as stream: colors.write(stream)
        # UI preferences and inherited fixed font only; never recent files or session state.
        if 'ui' in original:
            source = configparser.ConfigParser(interpolation=None); source.optionxform = str
            source.read_string(original['ui'].decode())
            safe = configparser.ConfigParser(interpolation=None); safe.optionxform = str
            for section, keys in {'UiSettings': ('ColorScheme',), 'KonsoleWindow': ('ShowMenuBarByDefault',), 'TabBar': ('TabBarVisibility',)}.items():
                values = {key: source.get(section, key) for key in keys if source.has_option(section, key)}
                if values: safe[section] = values
            with (base / 'config/konsolerc').open('w') as stream: safe.write(stream)
        if 'kde' in original:
            source = configparser.ConfigParser(interpolation=None); source.optionxform = str
            source.read_string(original['kde'].decode())
            safe = configparser.ConfigParser(interpolation=None); safe.optionxform = str
            for section, keys in {'General': ('fixed', 'font', 'ColorScheme'), 'KDE': ('widgetStyle',)}.items():
                values = {key: source.get(section, key) for key in keys if source.has_option(section, key)}
                if values: safe[section] = values
            with (base / 'config/kdeglobals').open('w') as stream: safe.write(stream)
        theme = base / 'theme'; shutil.copytree(ROOT / 'themes/retro-forest', theme)
        for prompt in theme.glob('starship*.toml'):
            lines = prompt.read_text().splitlines(); section = ''
            for index, line in enumerate(lines):
                if line.startswith('['): section = line
                if line.startswith('format = ') and section in ('[username]', '[hostname]'):
                    label = 'demo' if section == '[username]' else 'retro-demo'
                    lines[index] = re.sub(r'\$user(?:name)?|\$hostname', label, line)
            prompt.write_text('\n'.join(lines) + '\n')
        # Preserve the actual installed prompt mode; copy no history or arbitrary preferences.
        mode = personal_config / 'retro-terminal/preferences/prompt'
        if mode.is_file() and mode.read_text().strip() in ('standard', 'compact'):
            (base / 'config/retro-terminal/preferences/prompt').write_text(mode.read_text())
        config = base / 'config/fish/config.fish'
        initial = config.read_text(); config.unlink()
        config.write_text(initial + f'''
functions -c __retro_starship_config __retro_original_starship_config
function __retro_starship_config
    __retro_original_starship_config
    set -l resolved (path resolve "$STARSHIP_CONFIG")
    set -gx STARSHIP_CONFIG (string replace "{ROOT}/themes/retro-forest" "{theme}" "$resolved")
end
__retro_starship_config
function __retro_docs_ready --on-event fish_postexec
    printf x >> "$RETRO_DOCS_READY"
end
''')
        ready = base / 'ready'; tmux_socket = base / 'state/retro-terminal/workspace-tmux.sock'
        process = None; backdrop = None; service = None; session = None; window = None
        def own(method, *values, path=None):
            assert service == 'org.kde.konsole-' + str(process.pid)
            return bus(service, path or session, method, *values)
        def count(): return ready.stat().st_size if ready.exists() else 0
        def screen(): return own('org.kde.konsole.Session.getAllDisplayedText', 'true')
        def privacy(text):
            if any(value and value in text for value in forbidden): raise RuntimeError('Personal identity detected')
            if re.search(r'gh[pousr]_[A-Za-z0-9]{25,}|github_pat_|PRIVATE KEY|/home/(?!retro-demo)', text): raise RuntimeError('Sensitive data detected')
        def stable(markers=()):
            previous = None; repeats = 0
            def check():
                nonlocal previous, repeats
                text = screen(); privacy(text)
                repeats = repeats + 1 if previous == text else 0; previous = text
                return text if all(m in text for m in markers) and repeats >= 2 else None
            return until(check, ', '.join(markers) or 'stable terminal')
        def send(text): own('org.kde.konsole.Session.sendText', text)
        def command(text):
            before = count(); send(text + '\n'); until(lambda: count() > before, 'command completion'); stable(('└',))
        def photograph(path):
            require_unlocked(); privacy(screen())
            assert int(bus('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus.GetConnectionUnixProcessID', service)) == process.pid
            assert int(own('org.kde.KMainWindow.winId', path='/konsole/MainWindow_1')) == window
            x, y, w, h = backdrop.geometry(window); bx, by, bw, bh = backdrop.geometry(backdrop.window)
            assert bx <= x and by <= y and x + w <= bx + bw and y + h <= by + bh, 'Neutral backdrop does not cover region'
            _, order = backdrop.tree(backdrop.root)
            back_index = order.index(backdrop.frame(backdrop.window))
            assert order.index(backdrop.frame(window)) > back_index
            stacking = subprocess.check_output(['xprop', '-root', '_NET_CLIENT_LIST_STACKING'], text=True)
            for other in (int(value, 16) for value in re.findall(r'0x[0-9a-f]+', stacking)):
                if other in (window, backdrop.window) or order.index(backdrop.frame(other)) < back_index: continue
                info = subprocess.check_output(['xwininfo', '-id', str(other)], text=True, stderr=subprocess.DEVNULL)
                if 'Map State: IsViewable' in info:
                    ox, oy, ow, oh = backdrop.geometry(other)
                    if ox < x + w and ox + ow > x and oy < y + h and oy + oh > y: raise RuntimeError('Foreign window overlaps region')
            backdrop.photograph(x, y, w, h, path); require_unlocked()
        def capture(name):
            path = base / (name + '.png'); photograph(path)
            with Image.open(path) as image: image.convert('RGB').save(OUT / (name + '.png'), optimize=True, compress_level=9)
            print('Captured Konsole:', name, flush=True)
        try:
            backdrop = Backdrop()
            with (base / 'konsole.log').open('w') as log:
                process = subprocess.Popen(['konsole', '--separate', '--profile', 'RetroTerminal',
                                            '--workdir', str(project), '--qwindowgeometry', f'{width}x{height}',
                                            '-e', 'fish', '--private'], env=env, stdout=log, stderr=log)
                service = 'org.kde.konsole-' + str(process.pid)
                def connection():
                    if process.poll() is not None: raise RuntimeError('Owned Konsole exited')
                    try: return bus(service, '/Windows/1', 'org.kde.konsole.Window.currentSession')
                    except subprocess.SubprocessError: return None
                session = '/Sessions/' + until(connection, 'owned Konsole DBus service')
                window = int(own('org.kde.KMainWindow.winId', path='/konsole/MainWindow_1'))
                backdrop.raise_owned(window)
                own('org.qtproject.Qt.QWidget.raise', path='/konsole/MainWindow_1')
                stable(('└',)); command('clear')
                # Compare real composed pixels against an otherwise identical opaque temporary profile.
                own('org.kde.konsole.Session.setProfile', 'RetroOpaque')
                opaque = base / 'opaque.png'
                def opaque_ready():
                    photograph(opaque); image = Image.open(opaque).convert('RGB')
                    points = [(image.width // 4, image.height - 70), (image.width // 2, image.height - 70)]
                    return all(image.getpixel(p) == (28, 37, 32) for p in points)
                until(opaque_ready, 'opaque calibration profile')
                own('org.kde.konsole.Session.setProfile', 'RetroTerminal')
                def blended():
                    path = base / 'transparent.png'; photograph(path)
                    a, b = Image.open(opaque).convert('RGB'), Image.open(path).convert('RGB')
                    points = [(a.width // 4, a.height - 70), (a.width // 2, a.height - 70)]
                    return all(a.getpixel(p) != b.getpixel(p) for p in points)
                until(blended, 'actual personal-profile transparency')
                print('Konsole transparency verified:', source_opacity, '| requested size:', width, height, flush=True)
                command('clear')
                command('git status --short --branch')
                command('eza --tree --level=2 --icons=never --git-ignore')
                command('python3 -m unittest discover -s tests -v')
                command('git diff --stat')
                stable(('feature/task-board', 'Ran 2 tests', 'OK')); capture('terminal-demo')
                # The technical Kitty menus/themes and the validated Core GIF are reused.
                if not (OUT / 'experience-orbit.gif').exists():
                    command('retro-animation duration 2600')
                    before = count(); send('clear; retro-animation preview orbit\n')
                    until(lambda: re.search(r'\[[= ]{20}\]', screen()), 'Orbit first rendered frame')
                    frames = []; shapes = set()
                    while count() == before and len(frames) < 18:
                        text = screen(); privacy(text); shapes.add(re.sub(r'\[[= ]{20}\]', '', text))
                        frame = base / f'orbit-{len(frames):02}.png'; photograph(frame)
                        if count() != before: break
                        frames.append(str(frame)); time.sleep(.08)
                    until(lambda: count() > before, 'Orbit completion')
                    assert len(shapes) >= 3 and len(frames) >= 5, 'Orbit shape is not animated'
                    run('magick', '-delay', '16', *frames, '-resize', '800x', '-strip', '-loop', '0', '-layers', 'Optimize', str(OUT / 'experience-orbit.gif'))
                    run('magick', frames[len(frames) // 2], '-strip', '-define', 'png:compression-level=9', str(OUT / 'experience-orbit.png'))
                    print('Orbit motion verified:', len(shapes), 'distinct shape views; Core reused', flush=True)
                command('retro-workspace create demo --path "$PWD"; retro-workspace edit demo --layout terminal 4')
                for i, label in enumerate(('Git', 'Files', 'Monitor', 'Work'), 1): command(f'retro-workspace edit demo --panel-name terminal {i} {label}')
                send('clear; retro-workspace open demo\n'); until(lambda: tmux_socket.exists(), 'owned Tmux socket')
                def tmux(*args): return subprocess.check_output(['tmux', '-S', str(tmux_socket), *args], env=env, text=True)
                until(lambda: len(tmux('list-panes', '-t', 'retro-demo', '-F', '#{pane_id}').splitlines()) == 4, 'four panes')
                def labeled_panes():
                    rows = tmux('list-panes', '-t', 'retro-demo', '-F', '#{pane_id}\t#{@retro_panel_name}').splitlines()
                    values = dict(row.split('\t')[::-1] for row in rows)
                    return values if set(values) == {'Git', 'Files', 'Monitor', 'Work'} else None
                panes = until(labeled_panes, 'all four persistent panel names')
                commands = {'Git': 'clear; git status --short --branch; git log -1 --oneline',
                            'Files': 'clear; eza --tree --level=2 --icons=never --git-ignore',
                            'Monitor': 'clear; python3 tools/monitor.py',
                            'Work': 'clear; python3 -m unittest discover -s tests -v; git diff --stat'}
                for label, text in commands.items():
                    tmux('send-keys', '-t', panes[label], '-l', text); tmux('send-keys', '-t', panes[label], 'Enter')
                for label, marker in (('Git', 'feature/task-board'), ('Files', 'test_board.py'), ('Monitor', 'Tracked files:'), ('Work', 'Ran 2 tests')):
                    until(lambda p=panes[label], m=marker: m in tmux('capture-pane', '-pt', p), label + ' readiness')
                stable(('feature/task-board', 'test_board.py', 'Tracked files:', 'Ran 2 tests')); capture('workspace')
                assert hashlib.sha256(args.reuse_benchmark.read_bytes()).hexdigest() == benchmark_hash
                assert all(path.read_bytes() == original[key] for key, path in sources.items() if key in original), 'Personal visual files changed externally during capture'
                print('Personal visual files and benchmark unchanged; only owned Konsole/Tmux will close', flush=True)
        finally:
            if tmux_socket.exists():
                subprocess.run(['tmux', '-S', str(tmux_socket), 'kill-server'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if process and process.poll() is None:
                try: own('org.qtproject.Qt.QWidget.close', path='/konsole/MainWindow_1'); process.wait(timeout=5)
                except (subprocess.SubprocessError, OSError): process.terminate(); process.wait(timeout=5)
            if backdrop: backdrop.close()


if __name__ == '__main__':
    main()
