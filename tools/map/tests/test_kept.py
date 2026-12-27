"""Tests of the island that is kept between two programs (tools/map/kept.py), from the project root:  python -m unittest discover -s tools/map/tests

The builder is a stand-in here; that the kept island is the one a build gives now is held by test_island.py (test_the_same_plan_gives_the_same_island)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import kept  # noqa: E402
from island import world  # noqa: E402


class KeptTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = os.path.join(folder.name, "world.pickle")
        self.builds = 0
        for target, name, value in ((kept, "CACHE", folder.name), (kept, "WORLD", self.file), (kept, "key", lambda: self.key), (world, "build_world", self.build)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.key = "the plan"

    def build(self):
        self.builds += 1
        return {"Hc": np.full(3, float(self.builds))}, [{"tag": "hall"}]

    def test_one_build_serves_all_and_each_has_an_island_of_its_own(self):
        kept.world()
        t, blds = kept.world()
        t["Hc"][:] = 99.0
        blds.clear()
        t, blds = kept.world()
        self.assertEqual((self.builds, t["Hc"].tolist(), blds), (1, [1.0] * 3, [{"tag": "hall"}]))

    def test_another_plan_is_built(self):
        kept.world()
        self.key = "another plan"
        self.assertEqual(kept.world()[0]["Hc"][0], 2.0)
        self.assertEqual((kept.world()[0]["Hc"][0], self.builds), (2.0, 2))

    def test_a_town_is_made_of_a_fresh_island(self):
        kept.world()
        self.assertEqual(kept.world(fresh=True)[0]["Hc"][0], 2.0)
        self.assertEqual(kept.world()[0]["Hc"][0], 2.0)                     # and that one is kept

    def test_half_a_file_is_no_island(self):
        kept.world()
        with open(self.file, "r+b") as f:
            f.truncate(40)
        self.assertEqual(kept.world()[0]["Hc"][0], 2.0)

    def test_the_key_is_that_of_the_files(self):
        """A file that decides what the town is, saved with other contents, is another key; the end of its lines is not."""
        with open(os.path.join(kept.MAP, "dlt.py"), "rb") as f:
            text = f.read()
        real, before = open, kept.source_hash()

        def saved(changed):
            def opened(path, *a, **k):
                return changed if str(path).endswith("dlt.py") else real(path, *a, **k)
            with mock.patch.object(kept, "open", opened, create=True):
                return kept.source_hash()
        self.assertNotEqual(saved(mock.Mock(read=lambda: text + b"# more\n")), before)
        self.assertEqual(saved(mock.Mock(read=lambda: text.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))), before)


if __name__ == "__main__":
    unittest.main()
