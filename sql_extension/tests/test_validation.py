"""Small failure-detection tests; these do not connect to MySQL."""
import importlib.util
from pathlib import Path
from copy import deepcopy
from datetime import timedelta
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('demo', ROOT / 'scripts/05_demo.py')
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.expected = demo.reference()
        self.actual = [dict(r, event_id=r['event_source_row'] + 100,
                            return_id=r['return_source_row'] + 500)
                       for r in self.expected]

    def passes(self, rows):
        return all(demo.validator.compare(self.expected, rows)[0].values())

    def test_reference_and_boundaries(self):
        self.assertEqual(len(self.expected), 75)
        self.assertTrue(self.passes(self.actual))
        anchors = {r['event_date']: r['anchor_trade_date'] for r in self.expected}
        self.assertEqual(str(anchors[demo.date(2026, 1, 19)]), '2026-01-20')
        self.assertEqual(str(anchors[demo.date(2026, 1, 24)]), '2026-01-26')

    def test_missing_and_duplicate_rows(self):
        self.assertFalse(self.passes(self.actual[:-1]))
        self.assertFalse(self.passes(self.actual + [self.actual[0]]))

    def test_wrong_date(self):
        self.actual[0]['trade_date'] += timedelta(days=1)
        self.assertFalse(self.passes(self.actual))

    def test_wrong_return_unit(self):
        self.actual[0]['index_return'] *= 100
        self.assertFalse(self.passes(self.actual))

    def test_wrong_lineage(self):
        self.actual[0]['event_source_sha256'] = 'wrong'
        self.assertFalse(self.passes(self.actual))

    def test_wrong_event_id(self):
        self.actual[0]['event_id'] = 9999
        self.assertFalse(self.passes(self.actual))


if __name__ == '__main__':
    unittest.main()
