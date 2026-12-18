import unittest

from budget import validate, write_csv, read_csv
from transaction_filters import transaction_indices


class TransactionFilterTests(unittest.TestCase):
    def setUp(self):
        self.rows = [validate({'date': day, 'type': 'expense', 'category': 'Groceries',
                               'amount': '12.34', 'essential': True})
                     for day in ['2027-01-15', '2026-12-01', '2026-12-31', '2026-11-30']]

    def test_all_dates_visible_by_default(self):
        self.assertEqual(transaction_indices(self.rows), list(enumerate(self.rows)))

    def test_single_month_includes_last_day_and_preserves_original_indices(self):
        filtered = transaction_indices(self.rows, '2026-12', '2026-12')
        self.assertEqual([index for index, _ in filtered], [1, 2])
        self.assertEqual(filtered[1][1]['date'], '2026-12-31')

    def test_cross_year_range_and_empty_filter(self):
        self.assertEqual(len(transaction_indices(self.rows, '2026-12', '2027-01')), 3)
        self.assertEqual(transaction_indices(self.rows, '2025-01', '2025-12'), [])
        with self.assertRaises(ValueError):
            transaction_indices(self.rows, '2027-01', '2026-12')

    def test_browsing_does_not_change_data_or_export_scope(self):
        before = write_csv(self.rows)
        transaction_indices(self.rows, '2026-12', '2026-12')
        self.assertEqual(write_csv(self.rows), before)
        self.assertEqual(read_csv(before), self.rows)
        self.assertEqual(len(read_csv(before)), 4)

    def test_transaction_can_move_outside_the_browsed_month(self):
        index, row = transaction_indices(self.rows, '2026-12', '2026-12')[0]
        updated = validate({'date': '2028-03-10', 'type': row['type'], 'category': row['category'],
                            'amount': '12.34', 'essential': True})
        self.rows[index] = updated
        self.assertEqual(self.rows[index]['date'], '2028-03-10')
        self.assertNotIn(index, [i for i, _ in transaction_indices(self.rows, '2026-12', '2026-12')])
        self.assertEqual(len(transaction_indices(self.rows)), 4)


if __name__ == '__main__':
    unittest.main()
