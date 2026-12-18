"""Readable month/year controls shared by the dashboard and assistant."""
import streamlit as st
from budget import period_months

MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
          'July', 'August', 'September', 'October', 'November', 'December']


def month_year(label, value, key, years):
    st.markdown('**' + label + '**')
    month_column, year_column = st.columns([1.5, 1])
    with month_column:
        month = st.selectbox(label + ' month', range(1, 13),
                             index=int(value[5:]) - 1, format_func=lambda m: MONTHS[m - 1],
                             key=key + '_month', label_visibility='collapsed')
    with year_column:
        year = st.selectbox(label + ' year', years, index=years.index(int(value[:4])),
                            key=key + '_year', label_visibility='collapsed')
    return f'{year:04}-{month:02}'


def select_period(editing, rows, today):
    current = today.strftime('%Y-%m')
    prefs = st.session_state.setdefault('_period_preferences',
                                        {'mode': 'Single month', 'start': current,
                                         'end': current, 'edit': current})
    years = sorted(set(range(max(1, today.year - 5), min(9999, today.year + 5) + 1))
                   | {int(row['date'][:4]) for row in rows}
                   | {int(prefs[key][:4]) for key in ('start', 'end', 'edit')})
    if editing:
        selected = month_year('Budget month', prefs['edit'], 'edit_period', years)
        prefs['edit'] = selected
        st.caption('Edit transactions and the savings goal for one month at a time.')
        return selected, selected
    options = ['Single month', 'Month range']
    mode = st.selectbox('Budget period', options, index=options.index(prefs['mode']), key='view_period_mode')
    start = month_year('Month' if mode == 'Single month' else 'Start', prefs['start'], 'view_start', years)
    end = month_year('End', prefs['end'], 'view_end', years) if mode == 'Month range' else start
    prefs.update(mode=mode, start=start, end=end)
    try:
        months = period_months(start, end)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    if len(months) > 120:
        st.error('Please select a period of up to 120 months for the interactive charts.')
        st.stop()
    return start, end


