import json
import unittest

from browser_budget_data import encode_budget, decode_budget, initial_budget
from budget import example


class BrowserBudgetDataTests(unittest.TestCase):
    def test_round_trip_preserves_transactions_goals_and_example(self):
        rows = example('2026-12', 'Irregular income')
        goals = {'2026-11': 15001, '2026-12': 20000}
        raw = encode_budget(rows, goals, 'Irregular income')
        self.assertEqual(decode_budget(raw), (rows, goals, 'Irregular income'))
        self.assertEqual(encode_budget(*decode_budget(raw)), raw)

    def test_empty_budget_and_zero_goal(self):
        self.assertEqual(decode_budget(encode_budget([], {'2026-12': 0})),
                         ([], {'2026-12': 0}, None))

    def test_initial_install_preserves_an_existing_live_budget(self):
        rows = example('2026-12', 'Surplus')
        goals = {'2026-12': 20000}
        self.assertEqual(initial_budget(None, rows, goals, 'Surplus'), (rows, goals, 'Surplus'))
        self.assertEqual(initial_budget(None, rows, goals, 'Surplus', replace=True), ([], {}, None))
        saved = encode_budget([], {'2027-01': 15000})
        self.assertEqual(initial_budget(saved, rows, goals, 'Surplus'), ([], {'2027-01': 15000}, None))

    def test_only_budget_fields_are_persisted(self):
        payload = json.loads(encode_budget([], {}))
        self.assertEqual(set(payload), {'version', 'transactions_csv',
                                        'monthly_settings_csv', 'demo_label'})

    def test_invalid_or_future_data_is_rejected_without_partial_restore(self):
        valid = json.loads(encode_budget(example('2026-12', 'Surplus'), {'2026-12': 20000}))
        samples = [None, '', '{broken', '[]', json.dumps(dict(valid, version=2)),
                   json.dumps(dict(valid, version=True)),
                   json.dumps(dict(valid, monthly_settings_csv='wrong,header\n1,2')),
                   json.dumps(dict(valid, transactions_csv='date,type,category,amount,essential\n2026-12-01,expense,Housing,-1,true')),
                   json.dumps(dict(valid, demo_label=[]))]
        for raw in samples:
            with self.subTest(raw=str(raw)[:80]), self.assertRaises(ValueError):
                decode_budget(raw)


if __name__ == '__main__':
    unittest.main()
