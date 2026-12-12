"""Tests of the report of what moved between two builds (tools/map/moved.py), on small made-up snapshots: no island is built. From the project root:
python -m unittest discover -s tools/map/tests
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import moved  # noqa: E402


def snap(things, cells=None):
    districts = [[-40.0, 0.0, 'church'], [40.0, 0.0, 'harbour']]
    return dict(source='', things=things, districts=districts, cells=cells or {})


HOUSE = ['house', '', 'fill', 30.0, 2.0, 5.0, 'house 5 x 5']


class MovedTest(unittest.TestCase):
    def test_the_same_snapshot_moves_nothing(self):
        s = snap([HOUSE, ['pine', '3 4', '', -30.0, 1.0, 20.0, '']])
        self.assertEqual(moved.compare(s, s), ({}, {}))
        self.assertEqual(moved.summary(s, s), 'moved since the last build: nothing')

    def test_a_house_with_no_name_is_the_nearest_of_its_row(self):
        near = snap([HOUSE[:3] + [31.0, 2.0, 5.0, HOUSE[6]]])
        lines, _ = moved.compare(snap([HOUSE]), near)
        self.assertEqual(list(lines), ['harbour'])
        self.assertTrue(lines['harbour'][0].startswith('moved    house of the row fill 1.00 m'), lines)
        far = snap([HOUSE[:3] + [30.0 + moved.MATCH_R + 1, 2.0, 5.0, HOUSE[6]]])
        lines, _ = moved.compare(snap([HOUSE]), far)
        self.assertEqual(sorted(s.split()[0] for s in lines['harbour']), ['added', 'removed'])

    def test_a_thing_is_put_in_the_district_of_the_nearest_find(self):
        lines, _ = moved.compare(snap([]), snap([['cypress', '7', '', -35.0, 3.0, 9.0, '']]))
        self.assertEqual(list(lines), ['church'])

    def test_a_cell_is_the_same_whatever_the_order_of_its_triangles(self):
        rng = np.random.default_rng(1)
        V = rng.uniform(0.0, 12.0, (40, 3, 3)).astype(np.float32)
        C = rng.uniform(0.0, 1.0, (40, 3)).astype(np.float32)
        a = moved.cell_prints(V, C)
        order = rng.permutation(40)
        self.assertEqual(a, moved.cell_prints(V[order], C[order]))
        V2 = V.copy()
        V2[0] += 0.002                                                       # one triangle moved by 2 mm: only its cell changes
        b = moved.cell_prints(V2, C)
        self.assertEqual([k for k in a if a[k] != b.get(k)], ['%d %d' % tuple(np.floor(V[0].mean(axis=0)[:2] / moved.CELL).astype(int))])


if __name__ == '__main__':
    unittest.main()
