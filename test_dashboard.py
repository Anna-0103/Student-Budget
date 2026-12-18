"""Aggregation and chart-schema checks; requires the app dependencies."""
import unittest
from unittest.mock import MagicMock, patch

import dashboard
from budget import example, summarize


class DashboardTests(unittest.TestCase):
    def test_monthly_history_is_sorted_and_does_not_invent_missing_months(self):
        rows = example('2026-03', 'Surplus') + example('2026-01', 'Deficit')
        history = dashboard.monthly_history(rows)
        self.assertEqual([r['Month'] for r in history], ['2026-01', '2026-03'])
        self.assertEqual(history[0]['Remaining balance'], -200.0)
        self.assertEqual(history[1]['Income'], 1200.0)
        self.assertEqual(history[1]['Expenses'], 1050.0)
        self.assertEqual(dashboard.monthly_history([]), [])

    def test_history_window_keeps_twelve_most_recent_recorded_months(self):
        rows = example('2025-12', 'Surplus')
        for month in range(1, 13):
            rows += example(f'2026-{month:02}', 'Surplus')
        history = dashboard.monthly_history(rows)
        self.assertEqual(len(history), 12)
        self.assertEqual(history[0]['Month'], '2026-01')

    def test_explicit_period_uses_month_totals_and_keeps_missing_month_blank(self):
        rows = (example('2026-10', 'Surplus') + example('2026-12', 'Deficit')
                + example('2027-01', 'Surplus'))
        history = dashboard.monthly_history(rows, '2026-10', '2026-12')
        self.assertEqual([r['Month'] for r in history], ['2026-10', '2026-11', '2026-12'])
        self.assertEqual(history[0]['Income'], 1200.0)
        self.assertIsNone(history[1]['Remaining balance'])
        self.assertEqual(history[2]['Remaining balance'], -200.0)

    def test_all_five_chart_schemas_including_deficit_are_valid(self):
        for case in ['Surplus', 'Deficit', 'Irregular income']:
            with self.subTest(case=case):
                rows = example('2026-12', case)
                charts = []
                with patch.object(dashboard, 'st') as ui, patch.object(dashboard, 'show', side_effect=lambda chart: charts.append(chart.to_dict())):
                    ui.columns.return_value = [MagicMock(), MagicMock()]
                    dashboard.render_dashboard(rows, '2026-12', summarize(rows, '2026-12', 20000))
                self.assertEqual(len(charts), 5)
                self.assertIn('xOffset', charts[0]['encoding'])
                # Streamlit modifies padding.bottom, so scalar Vega-Lite padding
                # can pass schema validation yet fail in its browser renderer.
                for spec in charts[2:]:
                    self.assertIsInstance(spec['padding'], dict)
                    self.assertEqual(spec['padding']['bottom'], 20)


if __name__ == '__main__':
    unittest.main()
