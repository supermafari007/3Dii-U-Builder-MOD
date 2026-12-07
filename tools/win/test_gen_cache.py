"""The gen cache hands back exactly what gen.py wrote, and only for the same inputs."""
import os
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build3ds  # noqa: E402

GENERATED = {'code_000.c': 'int f0;\n', 'code_001.c': 'int f1;\n', 'table.c': 'int table;\n', 'guest.h': '#pragma once\n', 'funcs.txt': '0x100000\n'}


class GenCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        game = root / 'games/g_test'
        game.mkdir(parents=True)
        (game / 'info.json').write_text('{"program_id": "0004000000000000"}')
        (game / 'code.bin').write_bytes(bytes(range(256)) * 16)
        (game / 'romfs.bin').write_bytes(b'romfs' * 100)
        (game / 'functions.txt').write_text('0x00100000\n')
        self.g = types.SimpleNamespace(name='g_test', gen='gen_abi', mode='abi', dir=str(game), gen_dir=str(game / 'gen_abi'),
                                       extra_functions=str(game / 'functions.txt'), upstream_functions=None, verified_entries=(), safe_ranges=[])
        self.patches = [patch.object(build3ds, 'WORK', str(root / 'work')),
                        patch.dict(os.environ, {'THREEDII_GENCACHE': str(root / 'gencache')})]
        for p in self.patches:
            p.start()
        os.environ.pop('THREEDII_NO_GENCACHE', None)

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.temp.cleanup()

    def write_generation(self, files=GENERATED):
        os.makedirs(self.g.gen_dir, exist_ok=True)
        for name, text in files.items():
            Path(self.g.gen_dir, name).write_text(text)

    def read_generation(self):
        return {p.name: p.read_text() for p in Path(self.g.gen_dir).iterdir()}

    def test_key_follows_every_input(self):
        key = build3ds.gen_key(self.g)
        self.assertEqual(key, build3ds.gen_key(self.g))
        changes = [
            lambda: Path(self.g.dir, 'code.bin').write_bytes(b'\1' + Path(self.g.dir, 'code.bin').read_bytes()[1:]),
            lambda: Path(self.g.dir, 'romfs.bin').unlink(),
            lambda: Path(self.g.dir, 'update_romfs.bin').write_bytes(b'update'),
            lambda: Path(self.g.dir, 'info.json').write_text('{"program_id": "0004000000000001"}'),
            lambda: Path(self.g.extra_functions).write_text('0x00100000\n0x00100100\n'),
            lambda: setattr(self.g, 'safe_ranges', [(0x100000, 0x100100)]),
            lambda: setattr(self.g, 'mode', 'safe'),
            lambda: os.environ.__setitem__('RECOMP_TEST_SETTING', '1'),
        ]
        seen = {key}
        for change in changes:
            change()
            new = build3ds.gen_key(self.g)
            self.assertNotIn(new, seen)
            seen.add(new)
        os.environ.pop('RECOMP_TEST_SETTING')

    def test_round_trip_gives_the_same_files_with_new_dates(self):
        key = build3ds.gen_key(self.g)
        self.write_generation()
        build3ds.gen_store(self.g, key)
        stored = time.time()
        build3ds.shutil.rmtree(self.g.gen_dir)
        self.assertTrue(build3ds.gen_fetch(self.g, key))
        self.assertEqual(self.read_generation(), GENERATED)
        # new dates: stale() then sends every object back through objcache, which checks the C itself
        self.assertTrue(all(p.stat().st_mtime >= stored - 2 for p in Path(self.g.gen_dir).iterdir()))

    def test_other_key_is_a_miss_and_leaves_the_folder(self):
        self.write_generation()
        build3ds.gen_store(self.g, 'a' * 64)
        self.write_generation({'table.c': 'int other;\n'})
        self.assertFalse(build3ds.gen_fetch(self.g, 'b' * 64))
        self.assertEqual(self.read_generation()['table.c'], 'int other;\n')

    def test_interrupted_store_is_never_taken(self):
        self.write_generation()
        key = build3ds.gen_key(self.g)
        build3ds.gen_store(self.g, key)
        os.remove(os.path.join(build3ds._gen_slot(self.g), 'key'))  # as if the copy had stopped before its key was written
        self.assertFalse(build3ds.gen_fetch(self.g, key))

    def test_gen_runs_once_for_the_same_inputs(self):
        calls = []

        def fake_gen(g, args):
            calls.append(1)
            self.write_generation()

        with patch.object(build3ds, 'do_gen', fake_gen):
            build3ds.gen_or_fetch(self.g, None)
            build3ds.shutil.rmtree(self.g.gen_dir)  # the app makes the game's folder anew
            build3ds.gen_or_fetch(self.g, None)
            self.assertEqual(len(calls), 1)
            self.assertEqual(self.read_generation(), GENERATED)
            Path(self.g.dir, 'code.bin').write_bytes(b'changed')
            build3ds.gen_or_fetch(self.g, None)
            self.assertEqual(len(calls), 2)
            with patch.dict(os.environ, {'THREEDII_NO_GENCACHE': '1'}):
                build3ds.gen_or_fetch(self.g, None)
            self.assertEqual(len(calls), 3)

    def test_trim_keeps_the_newest(self):
        self.write_generation()
        build3ds.gen_store(self.g, 'a' * 64)
        first = build3ds._gen_slot(self.g)
        os.utime(os.path.join(first, 'key'), (1, 1))
        other = types.SimpleNamespace(**vars(self.g))
        other.name = 'g_other'
        build3ds.gen_store(other, 'b' * 64)
        build3ds._trim_gen_cache(build3ds._gen_slot(other), max_bytes=1)
        self.assertFalse(os.path.exists(first))
        self.assertTrue(os.path.isfile(os.path.join(build3ds._gen_slot(other), 'key')))


if __name__ == '__main__':
    unittest.main()
