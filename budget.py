"""Budget calculations and strict CSV handling. Money is stored in integer cents."""
import csv
import io
import re
from datetime import date
from decimal import Decimal, InvalidOperation

EXPENSES = ['Housing', 'Groceries', 'Transport', 'Education', 'Health',
            'Subscriptions', 'Eating out', 'Leisure', 'Other']
INCOME = ['Wages', 'Parental support', 'Scholarship', 'Other income']
FIELDS = ['date', 'type', 'category', 'amount', 'essential']


def cents(value):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or number < 0 or number > Decimal('999999999.99'):
            raise ValueError('Amount must be between 0 and 999,999,999.99.')
        scaled = number * 100
        if scaled != scaled.to_integral_value():
            raise ValueError('Use at most two decimal places.')
        return int(scaled)
    except InvalidOperation as exc:
        raise ValueError('Amount must be a decimal number.') from exc


def money(value):
    return f'€{Decimal(value) / 100:,.2f}'


def validate(row):
    raw_date = str(row['date'])
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', raw_date):
        raise ValueError('Date must use YYYY-MM-DD.')
    date.fromisoformat(raw_date)
    kind = row['type']
    if kind not in ('income', 'expense'):
        raise ValueError('Type must be income or expense.')
    if row['category'] not in (INCOME if kind == 'income' else EXPENSES):
        raise ValueError('Category does not match the transaction type.')
    essential = str(row['essential']).lower()
    if essential not in ('true', 'false'):
        raise ValueError('Essential must be true or false.')
    if kind == 'income' and essential == 'true':
        raise ValueError('Income must have essential=false.')
    return {'date': raw_date, 'type': kind, 'category': row['category'],
            'cents': cents(row['amount']), 'essential': essential == 'true'}


def read_csv(raw, settings=False):
    """Validate the entire upload before returning any replacement data."""
    if len(raw) > 2_000_000:
        raise ValueError('CSV exceeds the 2 MB limit.')
    try:
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')), strict=True)
        expected = ['month', 'savings_goal'] if settings else FIELDS
        if reader.fieldnames != expected:
            raise ValueError('Expected columns in this order: ' + ', '.join(expected))
        result = {} if settings else []
        for line, row in enumerate(reader, 2):
            if line > 10001:
                raise ValueError('Maximum 10,000 rows per file.')
            try:
                if None in row or any(v is None for v in row.values()):
                    raise ValueError('Incorrect number of columns.')
                if settings:
                    month = row['month']
                    if not re.fullmatch(r'\d{4}-\d{2}', month):
                        raise ValueError('Month must use YYYY-MM.')
                    date.fromisoformat(month + '-01')
                    if month in result:
                        raise ValueError('Duplicate month.')
                    result[month] = cents(row['savings_goal'])
                else:
                    result.append(validate(row))
            except (ValueError, KeyError) as exc:
                raise ValueError(f'Row {line}: {exc}') from exc
        return result
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError('Upload a valid UTF-8 CSV file.') from exc


def write_csv(data, settings=False):
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=['month', 'savings_goal'] if settings else FIELDS)
    writer.writeheader()
    if settings:
        for month, value in sorted(data.items()):
            writer.writerow({'month': month, 'savings_goal': f'{Decimal(value)/100:.2f}'})
    else:
        for row in data:
            writer.writerow({'date': row['date'], 'type': row['type'], 'category': row['category'],
                             'amount': f"{Decimal(row['cents'])/100:.2f}",
                             'essential': str(row['essential']).lower()})
    return output.getvalue().encode('utf-8')


def summarize(rows, month, goal=0):
    selected = [r for r in rows if r['date'][:7] == month]
    return _summarize_selected(selected, month, goal)


def _summarize_selected(selected, month, goal):
    income = sum(r['cents'] for r in selected if r['type'] == 'income')
    expenses = sum(r['cents'] for r in selected if r['type'] == 'expense')
    categories = {}
    flexible = {}
    for row in selected:
        if row['type'] == 'expense':
            category = row['category']
            categories[category] = categories.get(category, 0) + row['cents']
            if not row['essential']:
                flexible[category] = flexible.get(category, 0) + row['cents']
    return {'month': month, 'transaction_count': len(selected), 'income_cents': income,
            'expense_cents': expenses, 'remaining_cents': income - expenses,
            'goal_cents': goal, 'goal_gap_cents': max(0, goal - (income - expenses)),
            'category_cents': categories, 'flexible_category_cents': flexible,
            'essential_cents': expenses - sum(flexible.values())}


def period_months(start, end):
    """Inclusive calendar months, including year boundaries."""
    for value in (start, end):
        if not re.fullmatch(r'\d{4}-\d{2}', value):
            raise ValueError('Month must use YYYY-MM.')
        date.fromisoformat(value + '-01')
    if start > end:
        raise ValueError('The end month must not be before the start month.')
    first = int(start[:4]) * 12 + int(start[5:]) - 1
    last = int(end[:4]) * 12 + int(end[5:]) - 1
    return [f'{index // 12:04}-{index % 12 + 1:02}' for index in range(first, last + 1)]


def summarize_period(rows, start, end, goals):
    months = period_months(start, end)
    selected = [r for r in rows if start <= r['date'][:7] <= end]
    total_goal = sum(goals.get(month, 0) for month in months)
    label = start if start == end else start + ' to ' + end
    result = _summarize_selected(selected, label, total_goal)
    recorded = {r['date'][:7] for r in selected}
    result.update({'period_start': start, 'period_end': end, 'months_in_period': len(months),
                   'missing_months': [month for month in months if month not in recorded],
                   'goal_month_count': sum(month in goals for month in months),
                   'goal_missing_months': [month for month in months if month not in goals]})
    return result


def monthly_totals(rows, start, end, goals=None):
    """One observation per calendar month; money remains integer cents."""
    grouped = {month: [] for month in period_months(start, end)}
    for row in rows:
        month = row['date'][:7]
        if month in grouped:
            grouped[month].append(row)
    goals = goals or {}
    return [dict(_summarize_selected(entries, month, goals.get(month, 0)),
                 recorded=bool(entries), goal_set=month in goals)
            for month, entries in grouped.items()]


def scenario(summary, reduction):
    if reduction < 0 or reduction > sum(summary['flexible_category_cents'].values()):
        raise ValueError('Reduction must fit within flexible expenses.')
    remaining = summary['remaining_cents'] + reduction
    return remaining, max(0, summary['goal_cents'] - remaining)


def example(month, case):
    incomes = {'Surplus': [('Wages', '700'), ('Parental support', '500')],
               'Deficit': [('Wages', '450'), ('Parental support', '400')],
               'Irregular income': [('Wages', '850'), ('Scholarship', '300')]}
    entries = [(name, amount, 'income', False) for name, amount in incomes[case]]
    entries += [('Housing', '500', 'expense', True), ('Groceries', '220', 'expense', True),
                ('Transport', '50', 'expense', True), ('Subscriptions', '30', 'expense', False),
                ('Eating out', '150', 'expense', False), ('Leisure', '100', 'expense', False)]
    rows = [validate({'date': month + '-01', 'type': kind, 'category': category,
                      'amount': amount, 'essential': essential})
            for category, amount, kind, essential in entries]
    if case == 'Irregular income':
        current = date.fromisoformat(month + '-01')
        previous = date(current.year - (current.month == 1), 12 if current.month == 1 else current.month - 1, 1)
        rows += [dict(r, date=previous.isoformat(), cents=35000 if r['type'] == 'income' and r['category'] == 'Wages' else r['cents']) for r in rows.copy()]
    return rows
