"""Transaction-list filtering, independent of entry dates and goal settings."""
from budget import period_months


def transaction_indices(rows, start=None, end=None):
    if start is None and end is None:
        return list(enumerate(rows))
    period_months(start, end)
    return [(index, row) for index, row in enumerate(rows)
            if start <= row['date'][:7] <= end]
