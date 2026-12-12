#!/usr/bin/env python3
"""Isolated XDG and tmux-server regression tests for Retro Workspace 0.10.0."""
import json
import os
from pathlib import Path
import pty
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'


class WorkspaceTests(unittest.TestCase):
    def test_missing_paths_are_reported_without_removing_them(self):
        sys.path.insert(0, str(SCRIPTS))
        import workspace
        missing = str(Path(tempfile.gettempdir()) / 'retro-workspace-nonexistent-path')
        item = {'path': missing, 'windows': [{'path': None, 'panel_paths': [None, missing]}]}
        self.assertEqual(workspace.missing_paths(item), [missing])
        self.assertEqual(item['path'], missing)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='retro workspace test ')
        self.addCleanup(self.cleanup_temp)
        self.base = Path(self.temp.name)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.config = self.base / 'config'
        self.state = self.base / 'state'
        self.project = self.base / 'project with spaces'
        self.project.mkdir()
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.env = {**os.environ, 'HOME': str(self.home), 'XDG_CONFIG_HOME': str(self.config),
                    'XDG_STATE_HOME': str(self.state), 'XDG_DATA_HOME': str(self.base / 'data'),
                    'XDG_CACHE_HOME': str(self.base / 'cache'),
                    'PATH': str(self.bin) + os.pathsep + os.environ['PATH'], 'TERM': 'xterm-256color',
                    'LANG': 'es_ES.UTF-8'}
        self.socket = self.state / 'retro-terminal/workspace-tmux.sock'
        self.addCleanup(self.finish_tmux)

    def finish_tmux(self):
        if self.socket.exists() and shutil.which('tmux'):
            subprocess.run(['tmux', '-S', str(self.socket), 'kill-server'], env=self.env,
                           capture_output=True, check=False)
            time.sleep(0.4)

    def cleanup_temp(self):
        for attempt in range(10):
            try:
                self.temp.cleanup()
                return
            except OSError:
                if attempt == 9:
                    raise
                time.sleep(0.2)

    def run_script(self, script, *args, input=None, check=True, env=None, cwd=None):
        result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], input=input,
                                text=True, capture_output=True, check=False, env=env or self.env,
                                cwd=cwd or self.project)
        if check:
            self.assertEqual(result.returncode, 0, f'{script} {args}: {result.stderr}')
        return result

    def tmux(self, *args):
        return subprocess.run(['tmux', '-S', str(self.socket), *args], text=True,
                              capture_output=True, check=True, env=self.env).stdout

    def install(self):
        subprocess.run([str(ROOT / 'install.sh'), '--config-only', '--emulator', 'none'],
                       env=self.env, capture_output=True, check=True)

    def test_konsole_tab_title_is_temporary(self):
        qdbus = self.bin / 'qdbus6'
        qdbus.write_text('#!/bin/sh\n'
                         'if [ "$3" = org.kde.konsole.Session.tabTitleFormat ]; then\n'
                         '  printf "%s\\n" "%d : %n"\n'
                         'else\n'
                         '  printf "%s\\t%s\\n" "$3" "$5" >> "$RETRO_DBUS_LOG"\n'
                         'fi\n')
        qdbus.chmod(0o700)
        log = self.base / 'dbus.log'
        env = {**self.env, 'KONSOLE_VERSION': '250402', 'KONSOLE_DBUS_SERVICE': ':1.42',
               'KONSOLE_DBUS_SESSION': '/Sessions/2', 'RETRO_DBUS_LOG': str(log)}
        code = ('import sys\nsys.path.insert(0, %r)\nimport workspace\n'
                'with workspace.konsole_tab_title():\n    print("adjunto")\n' % str(SCRIPTS))
        result = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True,
                                text=True, check=True)
        self.assertIn('adjunto', result.stdout)
        self.assertEqual(log.read_text().splitlines(), [
            'org.kde.konsole.Session.setTabTitleFormat\t%w',
            'org.kde.konsole.Session.setTabTitleFormat\t%d : %n'])
        log.unlink()
        invalid = {**env, 'KONSOLE_DBUS_SERVICE': ':1.42;unsafe'}
        subprocess.run([sys.executable, '-c', code], env=invalid, capture_output=True,
                       text=True, check=True)
        self.assertFalse(log.exists())

    @unittest.skipUnless(shutil.which('tmux'), 'Tmux opcional ausente')
    def test_panel_paths_names_save_and_legacy_upgrade(self):
        self.install()
        other = self.base / 'second panel'
        other.mkdir()
        legacy = {'format': 'retro-workspaces', 'version': 1,
                  'workspaces': {'legacy': {'path': str(self.project),
                                            'windows': [{'name': 'terminal', 'panes': 1}]}}}
        target = self.config / 'retro-terminal/workspaces.json'
        target.write_text(json.dumps(legacy))
        target.chmod(0o600)
        self.run_script('workspace.py', 'edit', 'legacy', '--layout', 'terminal', '2')
        self.run_script('workspace.py', 'edit', 'legacy', '--panel-path', 'terminal', '2', other)
        self.run_script('workspace.py', 'edit', 'legacy', '--panel-name', 'terminal', '2', 'logs')
        self.run_script('workspace.py', 'edit', 'legacy', '--active-pane', 'terminal', '2')
        self.run_script('workspace.py', 'edit', 'legacy', '--mouse', 'on')
        self.run_script('workspace.py', 'open', 'legacy', '--no-attach')
        paths = self.tmux('list-panes', '-t', 'retro-legacy:terminal', '-F', '#{pane_current_path}').splitlines()
        self.assertEqual(paths, [str(self.project), str(other)])
        self.assertIn('logs', self.tmux('list-panes', '-t', 'retro-legacy:terminal', '-F', '#{@retro_panel_name}'))
        self.assertEqual(self.tmux('show-options', '-v', '-t', 'retro-legacy', 'mouse').strip(), 'on')
        self.run_script('workspace.py', 'save', 'legacy')
        saved = json.loads(target.read_text())
        self.assertEqual(saved['version'], 2)
        self.assertEqual(saved['workspaces']['legacy']['windows'][0]['panel_paths'][1], str(other))
        self.run_script('workspace.py', 'stop', 'legacy', '--yes')
        self.run_script('workspace.py', 'open', 'legacy', '--no-attach')
        self.assertEqual(len(self.tmux('list-panes', '-t', 'retro-legacy:terminal', '-F', '#{pane_id}').splitlines()), 2)

    @unittest.skipUnless(shutil.which('tmux'), 'Tmux opcional ausente')
    def test_four_panel_visual_order_and_stable_names(self):
        self.install()
        paths = [self.project / name for name in ('frontend', 'backend', 'docs with spaces')]
        for path in paths:
            path.mkdir()
        paths.append(self.project)
        names = ('Frontend', 'Backend', 'Documentacion', 'Docker')
        self.run_script('workspace.py', 'create', 'tesis', '--path', self.project)
        self.run_script('workspace.py', 'edit', 'tesis', '--layout', 'terminal', '4')
        self.assertNotEqual(self.run_script('workspace.py', 'edit', 'tesis', '--panel-name',
                                           'terminal', '1', 'evil\x1b]0;title', check=False).returncode, 0)
        for index, (name, path) in enumerate(zip(names, paths), 1):
            self.run_script('workspace.py', 'edit', 'tesis', '--panel-path', 'terminal', index, path)
            self.run_script('workspace.py', 'edit', 'tesis', '--panel-name', 'terminal', index, name)
        self.run_script('workspace.py', 'edit', 'tesis', '--mouse', 'on')
        self.run_script('workspace.py', 'open', 'tesis', '--no-attach')
        rows = self.tmux('list-panes', '-t', 'retro-tesis:terminal', '-F',
                         '#{pane_left}\t#{pane_top}\t#{pane_current_path}\t#{@retro_panel_name}').splitlines()
        visual = sorted((int(left), int(top), path, name) for left, top, path, name
                        in (row.split('\t') for row in rows))
        visual = sorted(visual, key=lambda row: (row[1], row[0]))
        self.assertEqual([(row[2], row[3]) for row in visual], list(zip(map(str, paths), names)))
        self.assertEqual(self.tmux('show-options', '-v', '-t', 'retro-tesis', 'mouse').strip(), 'on')
        self.assertIn('Retro Workspace', self.tmux('show-options', '-gv', 'set-titles-string'))
        border = self.tmux('show-options', '-gv', 'pane-border-format')
        self.assertIn('@retro_panel_name', border)
        first = self.tmux('list-panes', '-t', 'retro-tesis:terminal', '-F', '#{pane_id}').splitlines()[0]
        self.assertEqual(self.tmux('display-message', '-p', '-t', first,
                                   '#{?@retro_panel_name,#{@retro_panel_name},#{b:pane_current_path}}').strip(),
                         'Frontend')
        self.tmux('select-pane', '-t', first, '-T', 'fish changed this')
        self.tmux('resize-pane', '-t', first, '-R', '5')
        layout = self.tmux('display-message', '-p', '-t', 'retro-tesis:terminal', '#{window_layout}').strip()
        self.run_script('workspace.py', 'save', 'tesis')
        saved = json.loads((self.config / 'retro-terminal/workspaces.json').read_text())
        self.assertEqual(saved['workspaces']['tesis']['windows'][0]['panel_names'], list(names))
        self.assertEqual(saved['workspaces']['tesis']['windows'][0]['layout'], layout)
        portable = self.base / 'thesis-portable.json'
        self.run_script('workspace.py', 'export', portable)
        self.assertNotIn('layout', json.loads(portable.read_text())['workspaces']['tesis']['windows'][0])
        full_export = self.base / 'full-portable.json'
        self.run_script('portable.py', 'export', full_export, '--include-workspace')
        self.assertNotIn('layout', json.loads(full_export.read_text())['workspaces']['workspaces']['tesis']['windows'][0])
        self.run_script('workspace.py', 'stop', 'tesis', '--yes')
        self.run_script('workspace.py', 'open', 'tesis', '--no-attach')
        self.assertEqual(self.tmux('display-message', '-p', '-t', 'retro-tesis:terminal',
                                   '#{window_layout}').strip(), layout)
        recreated = self.tmux('list-panes', '-t', 'retro-tesis:terminal', '-F',
                              '#{pane_left}\t#{pane_top}\t#{@retro_panel_name}').splitlines()
        self.assertEqual([row[2] for row in sorted(((int(left), int(top), name)
                         for left, top, name in (row.split('\t') for row in recreated)),
                         key=lambda row: (row[1], row[0]))], list(names))

    @unittest.skipUnless(shutil.which('tmux'), 'Tmux opcional ausente')
    def test_tmux_create_reopen_layout_foreign_and_stop(self):
        self.install()
        self.assertFalse(self.socket.exists())
        self.run_script('workspace.py', 'create', 'proyecto', '--path', self.project,
                        '--template', 'developer')
        completed = subprocess.run(['fish', '-ic', 'complete -C "retro-workspace open pro"'],
                                   env=self.env, capture_output=True, text=True, check=True)
        self.assertIn('proyecto', completed.stdout)
        self.run_script('workspace.py', 'edit', 'proyecto', '--layout', 'frontend', '4')
        self.run_script('workspace.py', 'edit', 'proyecto', '--layout', 'backend', '2')
        self.run_script('workspace.py', 'edit', 'proyecto', '--move-window', 'aux', '2')
        self.run_script('workspace.py', 'open', 'proyecto', '--no-attach')
        names = self.tmux('list-windows', '-t', 'retro-proyecto', '-F', '#{window_name}').splitlines()
        self.assertEqual(names, ['frontend', 'aux', 'backend', 'git'])
        self.assertEqual(len(self.tmux('list-panes', '-t', 'retro-proyecto:frontend', '-F', '#{pane_id}').splitlines()), 4)
        self.assertEqual(len(self.tmux('list-panes', '-t', 'retro-proyecto:backend', '-F', '#{pane_id}').splitlines()), 2)
        self.assertTrue(all(line == 'fish' for line in self.tmux('list-panes', '-t', 'retro-proyecto:frontend', '-F', '#{pane_current_command}').splitlines()))
        self.assertIn('#S', self.tmux('show-options', '-gv', 'status-left'))
        self.env['LANG'] = 'en_US.UTF-8'
        self.run_script('workspace.py', 'open', 'proyecto', '--no-attach')
        self.assertEqual(self.tmux('list-windows', '-t', 'retro-proyecto', '-F', '#{window_name}').splitlines(), names)
        self.tmux('new-session', '-d', '-s', 'foreign')
        self.run_script('workspace.py', 'rename', 'proyecto', 'nuevo')
        self.run_script('workspace.py', 'remove', 'nuevo')
        self.assertIn('retro-nuevo', self.tmux('list-sessions', '-F', '#{session_name}'))
        self.assertIn('Cancelado', self.run_script('workspace.py', 'stop', 'nuevo').stdout)
        self.run_script('workspace.py', 'stop', 'nuevo', '--yes')
        self.tmux('new-session', '-d', '-s', 'retro-colision')
        self.run_script('workspace.py', 'create', 'colision', '--path', self.project)
        self.assertIn('ajena', self.run_script('workspace.py', 'open', 'colision',
                                              '--no-attach', check=False).stderr)
        self.assertIn('retro-colision', self.tmux('list-sessions', '-F', '#{session_name}'))
        self.assertIn('foreign', self.tmux('list-sessions', '-F', '#{session_name}'))
        self.tmux('kill-session', '-t', 'retro-colision')
        self.tmux('kill-session', '-t', 'foreign')

    def test_marks_fish_jump_export_and_import_security(self):
        self.install()
        self.run_script('marks.py', 'add', 'proyecto', self.project)
        completed = subprocess.run(['fish', '-ic', 'complete -C "retro-jump pro"'],
                                   env=self.env, capture_output=True, text=True, check=True)
        self.assertIn('proyecto', completed.stdout)
        self.assertIn('proyecto', self.run_script('marks.py', 'list').stdout)
        selected = subprocess.run(['fish', '-ic', 'retro-jump proyecto; pwd'], env=self.env,
                                  capture_output=True, text=True, check=True)
        self.assertIn(str(self.project), selected.stdout)
        self.run_script('marks.py', 'rename', 'proyecto', 'trabajo')
        self.run_script('marks.py', 'edit', 'trabajo', self.home)
        exported = self.base / 'marks.json'
        self.run_script('marks.py', 'export', exported)
        self.assertIsNone(json.loads(exported.read_text())['marks']['trabajo'])
        absolute = self.base / 'private.json'
        self.run_script('marks.py', 'export', absolute, '--include-paths')
        self.assertEqual(absolute.stat().st_mode & 0o777, 0o600)
        self.assertNotEqual(self.run_script('marks.py', 'import', absolute, check=False).returncode, 0)
        symlink = self.base / 'linked.json'
        symlink.symlink_to(absolute)
        self.assertNotEqual(self.run_script('marks.py', 'import', symlink, check=False).returncode, 0)
        oversized = self.base / 'oversized.json'
        oversized.write_bytes(b' ' * 65537)
        self.assertNotEqual(self.run_script('marks.py', 'import', oversized, check=False).returncode, 0)
        self.run_script('marks.py', 'remove', 'trabajo')

    def test_search_scope_content_editor_and_clipboard(self):
        self.install()
        file = self.project / 'file with spaces.txt'
        file.write_text('hola mundo\nsegundo mundo\n')
        (self.project / 'ignored.txt').write_text('mundo\n')
        (self.project / '.gitignore').write_text('ignored.txt\n')
        files = self.run_script('search.py', 'files', '--list').stdout
        self.assertIn('file with spaces.txt', files)
        self.assertNotIn('ignored.txt', files)
        content = self.run_script('search.py', 'content', 'mundo', '--list').stdout
        self.assertIn('file with spaces.txt:1:', content)
        self.assertNotIn('ignored.txt', content)
        hidden = self.run_script('search.py', 'files', '--hidden', '--list').stdout
        self.assertIn('.gitignore', hidden)
        editor_log = self.base / 'editor.log'
        self.env['RETRO_EDITOR_TEST'] = str(editor_log)
        editor = self.bin / 'test-editor'
        editor.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$RETRO_EDITOR_TEST"\n')
        editor.chmod(0o700)
        self.env['VISUAL'] = str(editor)
        opened = self.run_script('search.py', 'files', 'file with spaces', input='1\n', check=False)
        self.assertEqual(opened.returncode, 0, opened.stderr)
        self.assertEqual(editor_log.read_text().splitlines()[-1], str(file))
        folder = self.project / 'folder with spaces'
        folder.mkdir()
        selected = subprocess.run(['fish', '-ic', 'retro-search dirs; pwd'], input='1\n',
                                  cwd=self.project, env=self.env, text=True, capture_output=True, check=True)
        self.assertIn(str(folder), selected.stdout)
        data = self.base / 'clipboard.data'
        self.env['RETRO_CLIP_TEST'] = str(data)
        for name, body in {'wl-copy': 'cat > "$RETRO_CLIP_TEST"',
                           'wl-paste': 'cat "$RETRO_CLIP_TEST"',
                           'xclip': 'if [ "$3" = "-o" ]; then cat "$RETRO_CLIP_TEST"; else cat > "$RETRO_CLIP_TEST"; fi',
                           'xsel': 'if [ "$2" = "--output" ]; then cat "$RETRO_CLIP_TEST"; else cat > "$RETRO_CLIP_TEST"; fi'}.items():
            target = self.bin / name
            target.write_text('#!/bin/sh\n' + body + '\n')
            target.chmod(0o700)
        self.env['WAYLAND_DISPLAY'] = 'test-wayland'
        self.env.pop('DISPLAY', None)
        self.assertIn('Backend activo: wayland', self.run_script('clipboard.py', 'status').stdout)
        self.run_script('clipboard.py', 'copy', 'texto', 'secreto')
        self.assertEqual(self.run_script('clipboard.py', 'paste').stdout, 'texto secreto')
        self.env['WAYLAND_DISPLAY'] = ''
        self.env['DISPLAY'] = ':test'
        self.assertIn('Backend activo: xclip', self.run_script('clipboard.py', 'status').stdout)
        self.run_script('clipboard.py', 'copy', input='desde pipeline')
        self.assertEqual(self.run_script('clipboard.py', 'paste').stdout, 'desde pipeline')
        self.env['DISPLAY'] = ''
        self.assertNotEqual(self.run_script('clipboard.py', 'copy', 'x', check=False).returncode, 0)
        (self.bin / 'xclip').unlink()
        self.env['DISPLAY'] = ':test'
        self.assertIn('Backend activo: xsel', self.run_script('clipboard.py', 'status').stdout)

    def test_portable_and_snapshot(self):
        self.install()
        self.run_script('marks.py', 'add', 'foo', self.project)
        self.run_script('workspace.py', 'create', 'foo', '--path', self.project)
        backup = self.run_script('snapshot.py', 'create').stdout.split()[-1]
        self.run_script('marks.py', 'remove', 'foo')
        self.run_script('workspace.py', 'remove', 'foo')
        self.run_script('snapshot.py', 'restore', backup)
        self.assertIn('foo', self.run_script('marks.py', 'list').stdout)
        self.assertIn('foo', self.run_script('workspace.py', 'list').stdout)
        portable = self.base / 'portable.json'
        self.run_script('portable.py', 'export', portable, '--include-workspace')
        data = json.loads(portable.read_text())
        self.assertEqual(data['version'], 2)
        self.assertIsNone(data['marks']['marks']['foo'])
        self.assertIsNone(data['workspaces']['workspaces']['foo']['path'])
        workspace_file = self.base / 'workspace.json'
        self.run_script('workspace.py', 'export', workspace_file)
        self.run_script('workspace.py', 'remove', 'foo')
        self.run_script('workspace.py', 'import', workspace_file)
        self.assertIn('foo', self.run_script('workspace.py', 'list').stdout)
        self.run_script('workspace.py', 'remove', 'foo')
        self.run_script('portable.py', 'import', portable)
        self.assertIn('foo', self.run_script('workspace.py', 'list').stdout)
        data['workspaces']['workspaces']['foo']['command'] = 'sh -c unsafe'
        invalid = self.base / 'invalid.json'
        invalid.write_text(json.dumps(data))
        self.assertNotEqual(self.run_script('portable.py', 'import', invalid, check=False).returncode, 0)
        old = self.base / 'old.json'
        self.run_script('portable.py', 'export', old)
        self.assertEqual(json.loads(old.read_text())['version'], 1)
        subprocess.run([str(ROOT / 'install.sh'), '--uninstall'], env=self.env, capture_output=True, check=True)
        self.assertTrue((self.config / 'retro-terminal/marks.json').is_file())
        self.assertTrue((self.config / 'retro-terminal/workspaces.json').is_file())

    def test_workspace_panels_skip_repeated_experience(self):
        self.install()
        self.run_script('preferences.py', 'set', 'experience', 'on')
        self.run_script('preferences.py', 'set', 'sound', 'on')
        audio_log = self.base / 'workspace-audio.log'
        self.env['RETRO_WORKSPACE_AUDIO_LOG'] = str(audio_log)
        backend = self.bin / 'pw-play'
        backend.write_text('#!/bin/sh\necho played > "$RETRO_WORKSPACE_AUDIO_LOG"\n')
        backend.chmod(0o700)
        master, slave = pty.openpty()
        try:
            result = subprocess.run(['fish', '-ic', 'functions -q __retro_experience_postexec; echo NOTIFY:$status; echo PANEL_READY'], stdin=slave, stdout=slave,
                                    stderr=slave, env={**self.env, 'RETRO_WORKSPACE_PANEL': '1'}, timeout=3)
            self.assertEqual(result.returncode, 0)
            output = os.read(master, 65536)
            self.assertIn(b'PANEL_READY', output)
            self.assertIn(b'NOTIFY:0', output)
            self.assertNotIn('SISTEMA PREPARADO'.encode(), output)
            self.assertFalse(audio_log.exists())
        finally:
            os.close(master)
            os.close(slave)

    def test_missing_optional_tools_and_cancellation(self):
        self.run_script('workspace.py', 'create', 'demo', '--path', self.project)
        env = {**self.env, 'PATH': str(self.bin), 'DISPLAY': ':9'}
        env.pop('WAYLAND_DISPLAY', None)
        self.assertIn('Tmux es opcional', self.run_script('workspace.py', 'open', 'demo',
                                                          '--no-attach', check=False, env=env).stderr)
        self.assertNotEqual(self.run_script('search.py', 'files', '--list', check=False, env=env).returncode, 0)
        self.assertIn('instala xclip o xsel', self.run_script('clipboard.py', 'status', env=env).stdout)
        self.assertEqual(self.run_script('workspace.py', input='0\n').returncode, 0)
        self.assertFalse((self.config / 'retro-terminal/marks.json').exists())
        self.assertEqual(self.run_script('marks.py', 'jump', input='0\n').returncode, 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
