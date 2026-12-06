#!/usr/bin/env python3
"""Interrupted writes leave the previous XDG state file intact."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import atomic_state


class AtomicStateTests(unittest.TestCase):
    def test_failed_sync_preserves_old_file(self):
        with tempfile.TemporaryDirectory(prefix='retro-atomic-') as directory:
            target = Path(directory) / 'managed.tsv'
            target.write_bytes(b'old\n')
            with mock.patch.object(atomic_state.os, 'fsync', side_effect=OSError('interrupted')):
                with self.assertRaises(OSError):
                    atomic_state.replace(target, b'new\n')
            self.assertEqual(target.read_bytes(), b'old\n')
            self.assertEqual({path.name for path in Path(directory).iterdir()}, {'managed.tsv'})
            atomic_state.replace(target, b'new\n')
            self.assertEqual(target.read_bytes(), b'new\n')
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)

    def test_rejects_symlink_without_touching_target(self):
        with tempfile.TemporaryDirectory(prefix='retro-atomic-') as directory:
            original = Path(directory) / 'original'
            original.write_bytes(b'private\n')
            link = Path(directory) / 'update-pending'
            link.symlink_to(original)
            with self.assertRaises(ValueError):
                atomic_state.replace(link, b'changed\n')
            self.assertEqual(original.read_bytes(), b'private\n')


if __name__ == '__main__':
    unittest.main()
