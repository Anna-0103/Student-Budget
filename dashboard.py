"""Calendar-month totals and breakdowns for a selected month or range."""
import altair as alt
import pandas as pd
import streamlit as st
from datetime import date

from budget import money, summarize, monthly_totals

TEAL = '#147D73'
BLUE = '#6688B5'
RED = '#B55353'
PALETTE = ['#147D73', '#6688B5', '#C79545', '#8B78A8', '#689A85',
           '#A76F83', '#7895A1', '#9C8E6C', '#576F89']


def monthly_history(rows, start=None, end=None):
    """Only observed months; gaps are not presented as zero-spending months."""
    if start is not None:
        return [{'Month': s['month'], 'Income': s['income_cents'] / 100 if s['recorded'] else None,
                 'Expenses': s['expense_cents'] / 100 if s['recorded'] else None,
                 'Remaining balance': s['remaining_cents'] / 100 if s['recorded'] else None}
                for s in monthly_totals(rows, start, end or start)]
    months = sorted({row['date'][:7] for row in rows})[-12:]
    return [{'Month': month, 'Income': s['income_cents'] / 100,
             'Expenses': s['expense_cents'] / 100,
             'Remaining balance': s['remaining_cents'] / 100}
            for month in months for s in [summarize(rows, month)]]


def show(chart):
    st.altair_chart(chart.configure_view(stroke=None).configure_axis(
        labelColor='#526378', titleColor='#526378', gridColor='#E9EEF2'
    ).configure_legend(labelColor='#526378'), use_container_width=True)


def category_ring(amounts, kind):
    """Matching responsive rings without a fixed outer radius that can clip."""
    if not amounts:
        st.info(f'No positive {kind.lower()} recorded in this period.')
        return
    frame = pd.DataFrame(amounts).sort_values('EUR', ascending=False)
    total = sum(item['EUR'] for item in amounts)
    frame['Share (%)'] = frame['EUR'] / total * 100
    ring = alt.Chart(frame).mark_arc(innerRadius=58).encode(
        theta=alt.Theta('EUR:Q', stack=True),
        color=alt.Color('Category:N', scale=alt.Scale(range=PALETTE),
                        legend=alt.Legend(orient='bottom', columns=2, labelLimit=160)),
        tooltip=['Category:N', alt.Tooltip('EUR:Q', format=',.2f'),
                 alt.Tooltip('Share (%):Q', format='.1f')])
    show(ring.properties(height=300, padding={'top': 20, 'right': 20, 'bottom': 20, 'left': 20}))
    st.dataframe(frame, hide_index=True, use_container_width=True,
                 column_config={'Category': kind, 'EUR': st.column_config.NumberColumn('EUR', format='%.2f'),
                                'Share (%)': st.column_config.NumberColumn('Share (%)', format='%.1f')})


def render_dashboard(rows, month, summary, end=None):
    end = end or month
    period = month if month == end else month + ' – ' + end
    history = monthly_history(rows, month, end)
    if not summary['transaction_count']:
        st.info('No transactions in the selected period. Choose another period, add entries or upload a fictional budget in My Budget.')
        return
    st.subheader('Your finances over time')
    st.caption('Calendar-month totals for the selected period. Months without entries are left blank, not treated as confirmed zero spending. Figures depend on how complete your records are.')
    monthly = pd.DataFrame(history)
    monthly['Month'] = monthly['Month'].map(lambda value: date.fromisoformat(value + '-01').strftime('%b %Y'))
    month_order = monthly['Month'].tolist()
    # Keep missing months as visible gaps rather than joining a line across them.
    segment = 0
    segments = []
    for value in monthly['Remaining balance']:
        if pd.isna(value):
            segment += 1
        segments.append(segment)
    monthly['Segment'] = segments
    flow = monthly.melt(id_vars=['Month'], value_vars=['Income', 'Expenses'],
                        var_name='Type', value_name='EUR')
    with st.container(border=True):
        st.markdown('#### Income and expenses by month')
        show(alt.Chart(flow).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
            x=alt.X('Month:O', title=None, sort=month_order, axis=alt.Axis(labelAngle=-35)),
            xOffset=alt.XOffset('Type:N', sort=['Income', 'Expenses']),
            y=alt.Y('EUR:Q', title='EUR'),
            color=alt.Color('Type:N', scale=alt.Scale(domain=['Income', 'Expenses'], range=[BLUE, TEAL]),
                            legend=alt.Legend(orient='top')),
            tooltip=['Month:N', 'Type:N', alt.Tooltip('EUR:Q', format=',.2f')]
        ).properties(height=260))
    with st.container(border=True):
        st.markdown('#### Remaining monthly balance')
        st.caption('Each point is that month’s income minus expenses; the line does not show accumulated savings.')
        line = alt.Chart(monthly).mark_line(color=TEAL, point=True, strokeWidth=3).encode(
            x=alt.X('Month:O', title=None, sort=month_order, axis=alt.Axis(labelAngle=-35)),
            y=alt.Y('Remaining balance:Q', title='EUR', scale=alt.Scale(zero=True)),
            detail=alt.Detail('Segment:N'),
            tooltip=['Month:N', alt.Tooltip('Remaining balance:Q', format=',.2f')])
        zero = alt.Chart(pd.DataFrame({'zero': [0]})).mark_rule(color='#AEBBC6', strokeDash=[4, 4]).encode(y='zero:Q')
        show((line + zero).properties(height=220))
    st.subheader('A closer look · ' + period)
    if summary.get('missing_months'):
        st.info('No entries for: ' + ', '.join(summary['missing_months']) + '. Period totals use the available records.')
    with st.container(border=True):
        st.markdown('#### Your savings goal')
        if summary['goal_cents']:
            goal = summary['goal_cents']
            balance = summary['remaining_cents']
            covered = min(goal, max(0, balance))
            goal_data = pd.DataFrame([
                {'Part': 'Covered by balance', 'EUR': covered / 100},
                {'Part': 'Still to go', 'EUR': (goal - covered) / 100}])
            ring = alt.Chart(goal_data).mark_arc(innerRadius=80).encode(
                theta=alt.Theta('EUR:Q', stack=True),
                color=alt.Color('Part:N', scale=alt.Scale(
                    domain=['Covered by balance', 'Still to go'], range=[TEAL, '#E1E7EC']),
                    legend=alt.Legend(orient='bottom')),
                tooltip=['Part:N', alt.Tooltip('EUR:Q', format=',.2f')])
            labels = pd.DataFrame({'amount': [money(covered) + ' of ' + money(goal)],
                                   'progress': [f'{covered / goal:.0%} of goal']})
            amount = alt.Chart(labels).mark_text(fontSize=16, color='#172B4D', dy=-9).encode(text='amount:N')
            percent = alt.Chart(labels).mark_text(fontSize=13, color='#526378', dy=17).encode(text='progress:N')
            show((ring + amount + percent).properties(height=280, padding={'top': 20, 'right': 20, 'bottom': 20, 'left': 20}))
            st.write('Gap to your goal: **' + money(summary['goal_gap_cents']) + '**')
            if balance > goal:
                st.success('Above your goal by ' + money(balance - goal) + '.')
            st.caption('Remaining balance toward your goal—not confirmed savings transfers. For a range, the target is the sum of its monthly goals.')
        else:
            st.info('Set monthly savings goals in My Budget to see your progress ring.')
        if summary.get('goal_missing_months'):
            st.caption('No goal set for: ' + ', '.join(summary['goal_missing_months']) + '. Only saved goals are included in the target.')
        if summary['remaining_cents'] < 0:
            st.warning('Period deficit: ' + money(-summary['remaining_cents']) + ' more spent than recorded income. Goal progress is zero.')
        else:
            st.success('Period surplus: ' + money(summary['remaining_cents']) + ' remains after recorded expenses.')
    expense_col, income_col = st.columns(2)
    with expense_col, st.container(border=True):
        st.markdown('#### Expenses by category')
        amounts = [{'Category': name, 'EUR': value / 100}
                   for name, value in summary['category_cents'].items() if value > 0]
        category_ring(amounts, 'Expense category')
        st.caption('Essential: ' + money(summary['essential_cents']) + ' · Flexible: ' + money(sum(summary['flexible_category_cents'].values())))
    with income_col, st.container(border=True):
        st.markdown('#### Income by source')
        incomes = {}
        for row in rows:
            if month <= row['date'][:7] <= end and row['type'] == 'income':
                incomes[row['category']] = incomes.get(row['category'], 0) + row['cents']
        amounts = [{'Category': name, 'EUR': value / 100} for name, value in incomes.items() if value > 0]
        category_ring(amounts, 'Income source')
