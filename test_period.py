"""Range aggregation checks independent of Streamlit and Gemini."""
import unittest

from budget import (example, monthly_totals, period_months, summarize_period,
                    validate)


class PeriodTests(unittest.TestCase):
    def test_calendar_months_across_year_boundary(self):
        self.assertEqual(period_months('2026-11', '2027-02'),
                         ['2026-11', '2026-12', '2027-01', '2027-02'])
        self.assertEqual(period_months('2026-12', '2026-12'), ['2026-12'])
        for start, end in [('2027-01', '2026-12'), ('2026-13', '2027-01'),
                           ('2026-1', '2026-12')]:
            with self.assertRaises(ValueError):
                period_months(start, end)

    def test_range_totals_and_combined_goals_exclude_outside_months(self):
        rows = (example('2026-10', 'Surplus') + example('2026-11', 'Deficit')
                + example('2026-12', 'Surplus'))
        result = summarize_period(rows, '2026-10', '2026-11',
                                  {'2026-10': 20000, '2026-11': 10000, '2026-12': 99999})
        self.assertEqual(result['income_cents'], 205000)
        self.assertEqual(result['expense_cents'], 210000)
        self.assertEqual(result['remaining_cents'], -5000)
        self.assertEqual(result['goal_cents'], 30000)
        self.assertEqual(result['goal_gap_cents'], 35000)
        self.assertEqual(sum(result['category_cents'].values()), 210000)
        self.assertEqual(result['goal_missing_months'], [])
        self.assertEqual(result['goal_month_count'], 2)
        monthly = monthly_totals(rows, '2026-10', '2026-11',
                                 {'2026-10': 20000, '2026-11': 10000})
        self.assertEqual([r['goal_cents'] for r in monthly], [20000, 10000])
        self.assertTrue(all(r['goal_set'] for r in monthly))

    def test_daily_transactions_produce_one_exact_monthly_observation(self):
        rows = [validate({'date': day, 'type': kind, 'category': category,
                          'amount': amount, 'essential': False})
                for day, kind, category, amount in [
                    ('2026-12-01', 'income', 'Wages', '0.35'),
                    ('2026-12-02', 'expense', 'Leisure', '0.10'),
                    ('2026-12-29', 'expense', 'Leisure', '0.20')]]
        result = monthly_totals(rows, '2026-12', '2026-12')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['month'], '2026-12')
        self.assertEqual(result[0]['income_cents'], 35)
        self.assertEqual(result[0]['expense_cents'], 30)
        self.assertEqual(result[0]['remaining_cents'], 5)

    def test_missing_month_is_distinguished_from_a_recorded_zero(self):
        rows = example('2026-10', 'Surplus')
        rows.append(validate({'date': '2026-12-01', 'type': 'income',
                              'category': 'Wages', 'amount': '0.00', 'essential': False}))
        monthly = monthly_totals(rows, '2026-10', '2026-12')
        self.assertEqual([r['recorded'] for r in monthly], [True, False, True])
        result = summarize_period(rows, '2026-10', '2026-12', {'2026-10': 20000})
        self.assertEqual(result['missing_months'], ['2026-11'])
        self.assertEqual(result['goal_missing_months'], ['2026-11', '2026-12'])
        self.assertEqual(result['goal_cents'], 20000)


if __name__ == '__main__':
    unittest.main()
