"""Check the shipped CSV examples against the importer and current period rules."""
from pathlib import Path
import unittest

from budget import read_csv, summarize_period, monthly_totals, write_csv
from transaction_filters import transaction_indices


class SampleBudgetsTests(unittest.TestCase):
    def test_examples_are_importable_and_match_expected_range_totals(self):
        root = Path(__file__).with_name('sample_budgets')
        expected = {
            'surplus': (365000, 323000, 42000, 60000, 18000),
            'deficit': (270000, 334000, -64000, 30000, 94000),
            'irregular_income': (310000, 310000, 0, 45000, 45000)}
        for scenario, totals in expected.items():
            with self.subTest(scenario=scenario):
                rows = read_csv((root / (scenario + '_transactions.csv')).read_bytes())
                goals = read_csv((root / (scenario + '_monthly_settings.csv')).read_bytes(), settings=True)
                self.assertEqual(len(rows), 48)
                self.assertEqual(set(goals), {'2026-10', '2026-11', '2026-12'})
                summary = summarize_period(rows, '2026-10', '2026-12', goals)
                self.assertEqual(tuple(summary[key] for key in [
                    'income_cents', 'expense_cents', 'remaining_cents', 'goal_cents', 'goal_gap_cents']), totals)
                monthly = monthly_totals(rows, '2026-10', '2026-12', goals)
                self.assertEqual(len(monthly), 3)
                self.assertTrue(all(month['recorded'] for month in monthly))
                filtered = transaction_indices(rows, '2026-10', '2026-10')
                self.assertEqual(len(filtered), 16)
                self.assertEqual(len(read_csv(write_csv(rows))), 48)


if __name__ == '__main__':
    unittest.main()
