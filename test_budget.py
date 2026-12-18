import unittest
from budget import cents, example, read_csv, scenario, summarize, write_csv


class BudgetTests(unittest.TestCase):
    def test_exact_money_and_invalid_values(self):
        self.assertEqual(cents('0.29'), 29)
        for value in ['NaN', 'Infinity', '-1', '1.001', 'text']:
            with self.assertRaises(ValueError):
                cents(value)

    def test_surplus_goal_and_nonmutating_scenario(self):
        rows = example('2026-12', 'Surplus')
        summary = summarize(rows, '2026-12', 20000)
        self.assertEqual((summary['income_cents'], summary['expense_cents']), (120000, 105000))
        self.assertEqual((summary['remaining_cents'], summary['goal_gap_cents']), (15000, 5000))
        self.assertEqual(scenario(summary, 3000), (18000, 2000))
        self.assertEqual(summarize(rows, '2026-12', 20000), summary)
        with self.assertRaises(ValueError):
            scenario(summary, 28001)

    def test_deficit_empty_and_month_boundaries(self):
        self.assertEqual(summarize(example('2026-12', 'Deficit'), '2026-12')['remaining_cents'], -20000)
        self.assertEqual(summarize([], '2026-12', 20000)['goal_gap_cents'], 20000)
        rows = example('2026-01', 'Irregular income')
        self.assertEqual(summarize(rows, '2026-01')['income_cents'], 115000)
        self.assertEqual(summarize(rows, '2025-12')['income_cents'], 65000)

    def test_csv_round_trips(self):
        rows = example('2026-12', 'Surplus')
        self.assertEqual(read_csv(write_csv(rows)), rows)
        goals = {'2026-12': 20001, '2027-01': 0}
        self.assertEqual(read_csv(write_csv(goals, True), True), goals)

    def test_bad_imports(self):
        header = 'date,type,category,amount,essential\n'
        for row in ['2026-02-30,expense,Housing,20,true',
                    '2026-12-01,income,Housing,20,false',
                    '2026-12-01,expense,Housing,20,yes',
                    '2026-12-01,expense,Housing,0.001,true',
                    '2026-12-01,income,Wages,20,true']:
            with self.assertRaises(ValueError):
                read_csv((header + row).encode())
        with self.assertRaises(ValueError):
            read_csv(b'month,savings_goal\n2026-12,10\n2026-12,20', True)


if __name__ == '__main__':
    unittest.main()
