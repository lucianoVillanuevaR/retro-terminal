#!/usr/bin/env python3
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock
import importlib.util


ROOT = Path(__file__).resolve().parent.parent


class XfceDoctorTests(unittest.TestCase):
    def test_helpers_variants_do_not_interrupt_doctor(self):
        cases = {
            'headerless': ('TerminalEmulator=custom-TerminalEmulator\n', 'custom-TerminalEmulator', None),
            'sectioned': ('[Default Applications]\nTerminalEmulator=konsole\n', 'konsole', None),
            'empty': ('', 'sin seleccionar', 'está vacío'),
            'malformed': ('broken line\nTerminalEmulator=kitty\n', 'kitty', 'líneas inválidas'),
            'missing': (None, 'sin seleccionar', 'no existe'),
        }
        for name, (content, expected, warning) in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as raw:
                home = Path(raw)
                path = home / 'config/xfce4/helpers.rc'
                path.parent.mkdir(parents=True)
                if content is not None:
                    path.write_text(content)
                env = {**os.environ, 'HOME': raw, 'XDG_CONFIG_HOME': str(home / 'config'),
                       'XDG_STATE_HOME': str(home / 'state'), 'XDG_DATA_HOME': str(home / 'data'),
                       'XDG_CURRENT_DESKTOP': 'XFCE'}
                run = subprocess.run([str(ROOT / 'scripts/doctor.sh')], env=env,
                                     capture_output=True, text=True)
                self.assertIn('Terminal escritorio', run.stdout)
                self.assertIn(expected, run.stdout)
                self.assertIn('Resultado', run.stdout)
                self.assertNotIn('Traceback', run.stderr)
                if warning:
                    self.assertIn(warning, run.stderr)
                self.assertEqual(path.read_text() if content is not None else None, content)

    def test_unreadable_source_is_reported(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / 'helpers.rc'
            path.mkdir()
            run = subprocess.run(['python3', str(ROOT / 'scripts/xfce-helper.py'), str(path)],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0)
            self.assertIn('no se puede leer', run.stderr)
            self.assertEqual(run.stdout.strip(), 'no disponible')

    def test_permission_error_is_reported(self):
        spec = importlib.util.spec_from_file_location('xfce_helper', ROOT / 'scripts/xfce-helper.py')
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        with mock.patch.object(Path, 'open', side_effect=PermissionError('Permiso denegado')):
            value, warning = helper.terminal(Path('/unreadable/helpers.rc'))
        self.assertEqual(value, 'no disponible')
        self.assertIn('Permiso denegado', warning)

    def test_setting_terminal_preserves_headerless_format(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / 'helpers.rc'
            original = '# XFCE\nTerminalEmulator=custom-TerminalEmulator\nOther=value\n'
            path.write_text(original)
            subprocess.run(['python3', str(ROOT / 'scripts/xfce-helper.py'), str(path),
                            '--set', 'konsole'], check=True)
            self.assertEqual(path.read_text(), original.replace('custom-TerminalEmulator', 'konsole'))


if __name__ == '__main__':
    unittest.main()
