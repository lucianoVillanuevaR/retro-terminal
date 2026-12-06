#!/usr/bin/env python3
"""Manifest security and compatibility using disposable HOME/XDG trees."""
import io
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / 'scripts/manifest.py'


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='retro manifiesto ü-')
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.env = {**os.environ, 'HOME': str(self.base / 'home'),
                    'XDG_CONFIG_HOME': str(self.base / 'config con espacios ü'),
                    'XDG_DATA_HOME': str(self.base / 'datos ü'),
                    'XDG_STATE_HOME': str(self.base / 'estado ü')}
        Path(self.env['HOME']).mkdir()
        self.config = Path(self.env['XDG_CONFIG_HOME'])
        (self.config / 'fish').mkdir(parents=True)
        (self.config / 'fish/config.fish').write_text('archivo personal\n')
        self.history = Path(self.env['XDG_DATA_HOME']) / 'fish/fish_history'
        self.history.parent.mkdir(parents=True)
        self.history.write_text('historial personal\n')
        self.command(ROOT / 'install.sh', '--core', '--replace')
        self.manifest = Path(self.env['XDG_STATE_HOME']) / 'retro-terminal/managed.tsv'
        self.original = self.manifest.read_bytes()
        self.first = self.original.decode().splitlines()[0]
        self.personal = self.base / 'personal-externo.txt'
        self.personal.write_text('no tocar\n')

    def command(self, *command, env=None, check=True):
        result = subprocess.run([str(x) for x in command], env=env or self.env,
                                capture_output=True, text=True, timeout=30)
        if check and result.returncode:
            self.fail(f'{command}: {result.returncode}: {result.stderr}\n{result.stdout}')
        return result

    def validate(self, success=True):
        result = self.command(sys.executable, VALIDATOR, 'validate', check=False)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def test_new_install_unicode_spaces_and_restoration(self):
        self.validate()
        self.command(ROOT / 'install.sh', '--core', '--dry-run')
        self.assertEqual(self.manifest.read_bytes(), self.original)
        self.command(ROOT / 'install.sh', '--uninstall')
        self.assertEqual((self.config / 'fish/config.fish').read_text(), 'archivo personal\n')
        self.assertEqual(self.history.read_text(), 'historial personal\n')

    def test_reject_bad_rows_before_any_operation(self):
        dest = str(self.config / 'fish/config.fish')
        backup_root = Path(self.env['XDG_STATE_HOME']) / 'retro-terminal/backups'
        cases = {
            'external': f'{self.personal}\t\n'.encode(),
            'relative': b'fish/config.fish\t\n',
            'traversal': f'{self.config}/fish/../config.fish\t\n'.encode(),
            'duplicate': self.original + (self.first + '\n').encode(),
            'extra column': (self.first + '\textra\n').encode(),
            'missing column': f'{dest}\n'.encode(),
            'truncated': self.original.rstrip(b'\n'),
            'oversized': b'x' * 262145,
            'control': f'{dest}\t\r\n'.encode(),
            'backup external': f'{dest}\t{self.personal}\n'.encode(),
            'backup mismatch': f'{dest}\t{backup_root}/20261205-000000-1/tmp/other\n'.encode(),
            'too many rows': ''.join(f'{self.config}/fish/functions/retro-extra-{i}.fish\t\n' for i in range(513)).encode(),
        }
        for label, content in cases.items():
            with self.subTest(label=label):
                self.manifest.write_bytes(content)
                self.validate(success=False)
                for command in ((ROOT / 'install.sh', '--uninstall'),
                                (ROOT / 'install.sh', '--core', '--dry-run'),
                                (sys.executable, ROOT / 'scripts/snapshot.py', 'create'),
                                (sys.executable, ROOT / 'scripts/theme.py', 'amber'),
                                (ROOT / 'scripts/doctor.sh',)):
                    result = self.command(*command, check=False)
                    self.assertNotEqual(result.returncode, 0, f'{label}: {command}')
                self.assertEqual(self.manifest.read_bytes(), content)
                self.assertTrue((self.config / 'fish/config.fish').is_symlink())
                self.assertEqual(self.personal.read_text(), 'no tocar\n')
                self.assertEqual(self.history.read_text(), 'historial personal\n')
        self.manifest.write_bytes(self.original)
        self.validate()

    def test_manifest_symlink_hardlink_and_backup_redirection(self):
        saved = self.manifest.with_name('managed.saved')
        self.manifest.rename(saved)
        self.manifest.symlink_to(saved)
        self.validate(success=False)
        self.manifest.unlink()
        saved.rename(self.manifest)
        alias = self.base / 'manifest-hardlink'
        os.link(self.manifest, alias)
        self.validate(success=False)
        alias.unlink()
        backups = self.manifest.parent / 'backups'
        saved_backups = self.manifest.parent / 'backups.saved'
        backups.rename(saved_backups)
        backups.symlink_to(saved_backups, target_is_directory=True)
        self.validate(success=False)
        backups.unlink()
        saved_backups.rename(backups)
        self.validate()
        fish_row = next(row for row in self.original.decode().splitlines()
                        if row.startswith(str(self.config / 'fish/config.fish') + '\t'))
        backup = Path(fish_row.split('\t')[1])
        os.link(backup, alias)
        self.validate(success=False)
        alias.unlink()
        backup.rename(alias)
        os.mkfifo(backup)
        self.validate(success=False)
        backup.unlink()
        alias.rename(backup)
        self.validate()
        fish = self.config / 'fish/config.fish'
        managed_target = fish.readlink()
        fish.unlink()
        os.link(self.personal, fish)
        self.validate(success=False)
        fish.unlink()
        os.mkfifo(fish)
        self.validate(success=False)
        fish.unlink()
        fish.symlink_to(managed_target)
        self.validate()

    def test_missing_backup_and_link_are_recoverable(self):
        fish = self.config / 'fish/config.fish'
        fish_row = next(row for row in self.original.decode().splitlines() if row.startswith(str(fish) + '\t'))
        backup = Path(fish_row.split('\t')[1])
        moved = self.base / 'temporarily-moved-backup'
        backup.rename(moved)
        self.validate()
        moved.rename(backup)
        fish.unlink()
        self.validate()
        self.command(ROOT / 'install.sh', '--core')
        self.assertTrue(fish.is_symlink())

    def test_validation_runs_inside_lifecycle_lock(self):
        lock = self.manifest.parent / 'lifecycle.lock'
        self.manifest.write_bytes(b'/ruta/ajena\t\n')
        with lock.open('rb') as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            result = self.command(ROOT / 'install.sh', '--uninstall', check=False)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('Otra operación', result.stderr)
        result = self.command(ROOT / 'install.sh', '--uninstall', check=False)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('manifiesto inválido', result.stderr)
        self.assertTrue((self.config / 'fish/config.fish').is_symlink())

    def test_external_destination_and_backup_cannot_move_personal_files(self):
        foreign_link = self.base / 'personal-link'
        foreign_link.symlink_to(ROOT / 'VERSION')
        self.manifest.write_text(f'{foreign_link}\t\n')
        result = self.command(ROOT / 'install.sh', '--uninstall', check=False)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertTrue(foreign_link.is_symlink())

        fish = self.config / 'fish/config.fish'
        fish.unlink()
        self.manifest.write_text(f'{fish}\t{self.personal}\n')
        result = self.command(ROOT / 'install.sh', '--uninstall', check=False)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(self.personal.read_text(), 'no tocar\n')
        self.assertFalse(fish.exists())

    def test_direct_snapshot_restore_validates_before_changes(self):
        created = self.command(sys.executable, ROOT / 'scripts/snapshot.py', 'create')
        identifier = created.stdout.split()[-1]
        snapshots = self.manifest.parent / 'snapshots'
        before = {path.name for path in snapshots.iterdir()}
        self.manifest.write_bytes(b'/ruta/ajena\t\n')
        result = self.command(sys.executable, ROOT / 'scripts/snapshot.py', 'restore', identifier,
                              check=False)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('destino fuera', result.stderr)
        self.assertEqual(before, {path.name for path in snapshots.iterdir()})
        self.assertTrue((self.config / 'fish/config.fish').is_symlink())

    def test_atomic_append_rejects_row_and_byte_limits(self):
        base = str(self.config / 'fish/functions')
        existing = len(self.original.splitlines())
        rows = self.original + ''.join(f'{base}/retro-limit-{n}.fish\t\n'
                                       for n in range(512 - existing)).encode()
        self.manifest.write_bytes(rows)
        result = self.command(sys.executable, VALIDATOR, 'append',
                              f'{base}/retro-overflow.fish', '', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.manifest.read_bytes(), rows)
        count = 511 - existing
        overhead = len(f'{base}/retro-{count}-.fish\t\n'.encode())
        padding = (262144 - len(self.original) - 1900) // count - overhead
        oversized = self.original + ''.join(f'{base}/retro-{n}-{"x" * padding}.fish\t\n'
                                            for n in range(count)).encode()
        self.assertLessEqual(len(oversized.splitlines()), 512)
        self.assertLessEqual(len(oversized), 262144)
        self.manifest.write_bytes(oversized)
        result = self.command(sys.executable, VALIDATOR, 'append',
                              f'{base}/retro-{"y" * 3900}.fish', '', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.manifest.read_bytes(), oversized)

    def test_uninstall_manifest_publication_and_removal_are_durable(self):
        pending = self.manifest.parent / '.managed-pending.ABCDEFGH'
        pending.write_bytes((self.first + '\n').encode())
        pending.chmod(0o600)
        code = '''
import sys
from unittest import mock
sys.path.insert(0, sys.argv[1])
import manifest
old = manifest.MANIFEST.read_bytes()
with mock.patch.object(manifest.atomic_state.os, 'fsync', side_effect=OSError('interrupted')):
    try:
        manifest.publish_remaining(sys.argv[2])
    except OSError:
        pass
    else:
        raise AssertionError('publication accepted an interrupted sync')
assert manifest.MANIFEST.read_bytes() == old
manifest.publish_remaining(sys.argv[2])
assert manifest.MANIFEST.read_bytes() == open(sys.argv[2], 'rb').read()
assert manifest.MANIFEST.stat().st_mode & 0o777 == 0o600
with mock.patch.object(manifest.atomic_state, 'remove', side_effect=OSError('interrupted')):
    try:
        manifest.remove_manifest()
    except OSError:
        pass
    else:
        raise AssertionError('removal bypassed atomic_state')
assert manifest.MANIFEST.is_file()
manifest.remove_manifest()
assert not manifest.MANIFEST.exists()
'''
        self.command(sys.executable, '-c', code, str(ROOT / 'scripts'), pending)

    def test_legacy_010_and_011_manifests(self):
        for revision in ('3bed214', 'f0d8918'):
            with self.subTest(revision=revision), tempfile.TemporaryDirectory(prefix='retro legacy ü-') as directory:
                old = Path(directory) / 'checkout'
                old.mkdir()
                archive = subprocess.check_output(
                    ['git', '-c', f'safe.directory={ROOT}', '-C', str(ROOT), 'archive', revision])
                with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
                    tar.extractall(old, filter='data')
                env = {**self.env, 'HOME': str(Path(directory) / 'home'),
                       'XDG_CONFIG_HOME': str(Path(directory) / 'config con espacios ü'),
                       'XDG_DATA_HOME': str(Path(directory) / 'data'),
                       'XDG_STATE_HOME': str(Path(directory) / 'state')}
                Path(env['HOME']).mkdir()
                personal = Path(env['XDG_CONFIG_HOME']) / 'fish/config.fish'
                personal.parent.mkdir(parents=True)
                personal.write_text('legado\n')
                self.command(old / 'install.sh', '--core', '--replace', env=env)
                self.command(sys.executable, VALIDATOR, 'validate', env=env)
                self.command(ROOT / 'install.sh', '--core', env=env)
                self.command(sys.executable, VALIDATOR, 'validate', env=env)
                self.command(ROOT / 'install.sh', '--uninstall', env=env)
                self.assertEqual(personal.read_text(), 'legado\n')

    def test_literal_backslash_in_xdg_path(self):
        env = {**self.env, 'HOME': str(self.base / 'backslash-home'),
               'XDG_CONFIG_HOME': str(self.base / 'config\\n literal'),
               'XDG_DATA_HOME': str(self.base / 'data\\n literal'),
               'XDG_STATE_HOME': str(self.base / 'state\\n literal')}
        Path(env['HOME']).mkdir()
        personal = Path(env['XDG_CONFIG_HOME']) / 'fish/config.fish'
        personal.parent.mkdir(parents=True)
        personal.write_text('backslash personal\n')
        self.command(ROOT / 'install.sh', '--core', '--replace', env=env)
        self.command(sys.executable, VALIDATOR, 'validate', env=env)
        checked = self.command(ROOT / 'install.sh', '--check', env=env)
        self.assertIn(f'OK {personal}', checked.stdout)
        self.command(ROOT / 'install.sh', '--uninstall', env=env)
        self.assertEqual(personal.read_text(), 'backslash personal\n')


if __name__ == '__main__':
    unittest.main()
