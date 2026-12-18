"""Section-specific controls for My Budget, separate from the page-wide selector."""
import streamlit as st
from period_selector import month_year


def _years(rows, goals, today, selected):
    return sorted(set(range(max(1, today.year - 5), min(9999, today.year + 5) + 1))
                  | {int(row['date'][:4]) for row in rows}
                  | {int(month[:4]) for month in goals}
                  | {int(month[:4]) for month in selected})


def select_goal_month(rows, goals, today):
    selected = st.session_state.get('_goal_month', today.strftime('%Y-%m'))
    years = _years(rows, goals, today, [selected])
    selected = month_year('Goal month', selected, 'goal_period', years)
    st.session_state['_goal_month'] = selected
    return selected


def transaction_filter_controls(rows, goals, today):
    current = today.strftime('%Y-%m')
    prefs = st.session_state.setdefault('_transaction_filter',
                                        {'mode': 'All transactions', 'start': current, 'end': current})
    modes = ['All transactions', 'Single month', 'Month range']
    mode = st.selectbox('Show transactions', modes, index=modes.index(prefs['mode']),
                        key='transaction_filter_mode')
    prefs['mode'] = mode
    if mode == 'All transactions':
        return None, None
    years = _years(rows, goals, today, [prefs['start'], prefs['end']])
    start = month_year('Month' if mode == 'Single month' else 'Start', prefs['start'],
                       'transaction_filter_start', years)
    end = month_year('End', prefs['end'], 'transaction_filter_end', years) if mode == 'Month range' else start
    prefs.update(start=start, end=end)
    return start, end
