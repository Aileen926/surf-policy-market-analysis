import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
def load(name, relative):
    spec=importlib.util.spec_from_file_location(name,ROOT/relative)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
match=load('match','python_research/scripts/match_windows.py')
analysis=load('analysis','python_research/scripts/analyze_returns.py')

class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.events=match.read_csv(ROOT/'sql_extension/sample_data/events.csv')
        self.returns=match.read_csv(ROOT/'sql_extension/sample_data/index_returns.csv')
        self.rows=match.build_windows(self.events,self.returns)
    def test_matches_independent_reference(self):
        expected=match.read_csv(ROOT/'sql_extension/sample_data/expected_event_windows.csv')
        self.assertEqual(len(self.rows),75)
        from decimal import Decimal
        for a,b in zip(self.rows,expected):
            self.assertEqual(str(a['trade_date']),b['trade_date'])
            self.assertEqual(str(a['anchor_trade_date']),b['anchor_trade_date'])
            self.assertEqual(a['index_return'],Decimal(b['index_return']))
    def test_duplicate_market_rejected(self):
        with self.assertRaises(ValueError):match.build_windows(self.events,self.returns+[self.returns[0]])
    def test_short_window_rejected(self):
        with self.assertRaises(ValueError):match.build_windows(self.events,self.returns[10:])
    def test_analysis_rejects_missing_or_duplicate_offsets(self):
        with self.assertRaises(ValueError):analysis.summarize(self.rows[1:])
        with self.assertRaises(ValueError):analysis.summarize(self.rows+[self.rows[0]])
    def test_compound_each_event_before_averaging(self):
        rows=[dict(event_id=e,relative_day=d,index_return=(0.1 if e==1 else -0.1) if d in [-7,-6] else 0)
              for e in [1,2] for d in range(-7,8)]
        summary=analysis.summarize(rows)
        self.assertAlmostEqual(summary[1]['mean_compounded_return'],0.01)
        self.assertAlmostEqual(summary[1]['mean_return'],0)

if __name__=='__main__':unittest.main()
