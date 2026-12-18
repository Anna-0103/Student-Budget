"""Run with: py -m streamlit run app.py"""
import json
import os
from html import escape
from datetime import date
from zoneinfo import ZoneInfo
from datetime import datetime

import pandas as pd
import streamlit as st
from streamlit.components.v1 import html as component_html

from budget import (EXPENSES, INCOME, cents, money, read_csv,
                    scenario, summarize_period, monthly_totals, validate, write_csv)
from ai_assistant import generate
from dashboard import render_dashboard
from period_selector import select_period
from budget_controls import select_goal_month, transaction_filter_controls
from transaction_filters import transaction_indices
from browser_storage import browser_budget

st.set_page_config(page_title='Student Budget', layout='wide')
st.markdown('''<style>
.block-container {max-width:1250px; padding-top:5rem;}
.stMain {background:#FFFFFF; overflow-anchor:none; scroll-behavior:auto;}
header[data-testid="stHeader"] {background:#FFFFFF !important;
 border-bottom:none; box-shadow:none;}
[data-testid="stMetric"] {background:white; border:1px solid #E1E7EC;
 border-radius:14px; padding:18px;}
.st-key-summary_cards [data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] {
 border-top:4px solid #6688B5;}
.st-key-summary_cards [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] {
 border-top:4px solid #8B78A8;}
.st-key-summary_cards [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {
 border-top:4px solid #147D73;}
.st-key-summary_cards [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {
 border-top:4px solid #C79545;}
[data-testid="stSidebar"] {background:#F7F8FA; border-right:1px solid #E1E7EC;}
[data-testid="stSidebar"] [data-testid="stPageLink"] {margin:3px 0;}
[data-testid="stSidebar"] [data-testid="stPageLink"] a {
 border-radius:8px; padding:10px 12px; color:#172B4D;}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
 background:#E3F2EF; color:#147D73;}
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] {
 background:#E3F2EF; color:#147D73; font-weight:600;}
.page-heading {background:#E3F2EF; border-left:5px solid #147D73;
 border-radius:0; padding:16px 22px; margin-bottom:12px;}
.page-heading h1 {color:#172B4D; margin:0; padding:0; font-size:1.85rem; line-height:1.25;}
.page-heading p {color:#526378; margin:6px 0 0; font-size:.95rem;}
.sidebar-brand {display:flex; align-items:center; gap:11px; margin:4px 0 10px;}
.sidebar-brand .wallet-icon {display:flex; align-items:center; justify-content:center;
 width:42px; height:42px; flex-shrink:0; background:#E3F2EF; border-radius:10px; color:#147D73;}
.sidebar-brand h2 {margin:0; padding:0; color:#172B4D; font-size:1.4rem; line-height:1.2;}
h1,h2,h3 {letter-spacing:-.025em;}
[data-testid="stChatMessage"] {background:white; border:1px solid #E1E7EC;
 border-radius:18px; padding:16px; max-width:85%; margin-bottom:12px;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
 background:#E3F2EF; border-color:#BEDDD5; margin-left:auto; border-bottom-right-radius:4px;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
 margin-right:auto; border-bottom-left-radius:4px;}
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] {
 background:#147D73; color:white;}
@media (max-width:640px) {
 [data-testid="stChatMessage"] {max-width:96%;}
 .block-container {padding-left:1rem; padding-right:1rem; padding-top:4.75rem;}
 .page-heading {padding:14px 16px;}
 .page-heading h1 {font-size:1.6rem;}
}
</style>''', unsafe_allow_html=True)

for key, default in [('rows', []), ('goals', {}), ('messages', []), ('advice', None),
                     ('demo_label', None), ('ai_context', None)]:
    if key not in st.session_state:
        st.session_state[key] = default
state = st.session_state


def secret(name, default=''):
    if os.environ.get(name):
        return os.environ[name]
    try:
        return str(st.secrets.get(name, default))
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        return default


def changed():
    state.messages = []
    state.advice = None
    state.ai_context = None


def page_header(title, subtitle):
    st.markdown(f'<header class="page-heading"><h1>{escape(title)}</h1>'
                f'<p>{escape(subtitle)}</p></header>', unsafe_allow_html=True)


def summary_cards(summary, is_single_month):
    """Responsive cards keep full labels and values visible at narrow widths."""
    cards = [
        ('Income', summary['income_cents'], '#6688B5'),
        ('Expenses', summary['expense_cents'], '#8B78A8'),
        ('Remaining balance', summary['remaining_cents'], '#147D73'),
        ('Savings goal' if is_single_month else 'Combined savings goal', summary['goal_cents'], '#C79545')]
    markup = ''.join(
        f'<article class="budget-summary-card" style="--card-accent:{color}">'
        f'<p class="budget-summary-label">{escape(label)}</p>'
        f'<p class="budget-summary-amount">{escape(money(value))}</p></article>'
        for label, value, color in cards)
    st.markdown('''<style>
      .budget-summary-region {container-type:inline-size; container-name:budget-summary;}
      .budget-summary-grid {
        display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));
        gap:16px; margin:4px 0 12px;
      }
      @container budget-summary (max-width:900px) {
        .budget-summary-grid {grid-template-columns:repeat(2,minmax(0,1fr));}
      }
      @container budget-summary (max-width:460px) {
        .budget-summary-grid {grid-template-columns:minmax(0,1fr);}
      }
      .budget-summary-card {
        min-width:0; background:#FFFFFF; border:1px solid #E1E7EC;
        border-top:4px solid var(--card-accent); border-radius:14px;
        padding:18px; container-type:inline-size;
      }
      .budget-summary-label {
        color:#172B4D; font-size:.95rem; line-height:1.4;
        white-space:normal; overflow-wrap:anywhere; margin:0 0 12px;
      }
      .budget-summary-amount {
        color:#172B4D; font-size:clamp(1.15rem,9cqi,2rem);
        font-variant-numeric:tabular-nums; font-weight:600; line-height:1.25;
        white-space:normal; overflow-wrap:anywhere; margin:0;
      }
    </style><div class="budget-summary-region"><section class="budget-summary-grid" aria-label="Budget summary">'''
                + markup + '</section></div>', unsafe_allow_html=True)


def render_sidebar(editing, destinations):
    with st.sidebar:
        st.markdown('''<div class="sidebar-brand">
      <span class="wallet-icon" aria-hidden="true">
        <svg xmlns="http://www.w3.org/2000/svg" width="29" height="29" viewBox="0 0 32 32"
             fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <path d="M7 9V7a2 2 0 0 1 2-2h15v4"/>
          <rect x="4" y="9" width="24" height="18" rx="3"/>
          <path d="M28 15h-6a3 3 0 0 0 0 6h6"/>
          <circle cx="23" cy="18" r=".8" fill="currentColor" stroke="none"/>
        </svg>
      </span><h2>Student Budget</h2>
    </div>''', unsafe_allow_html=True)
        st.caption('Understand your money.\nPlan your next step.')
        sidebar_navigation = st.container()
        with sidebar_navigation:
            for destination, label in zip(destinations, ['Overview', 'My Budget', 'Budget Assistant']):
                st.page_link(destination, label=label, use_container_width=True)
        st.caption('All amounts in EUR · English')
        today = datetime.now(ZoneInfo('Europe/Berlin')).date()
        if editing:
            # My Budget has section-specific controls, not a page-wide period filter.
            start = state.get('_period_preferences', {}).get('start', today.strftime('%Y-%m'))
            end = start
        else:
            start, end = select_period(False, state.rows, today)
        st.divider()
        browser_budget()
        if state.demo_label:
            st.info('Fictional data loaded: ' + state.demo_label + '. Edits apply to this example.')
    return start, end


def ai_controls():
    st.caption('AI sends the selected period’s category totals, essential/flexible totals, income, balance and goal to Google Gemini. It also receives aggregate monthly totals and any missing-month information. Chat questions and recent chat history are sent too. Raw transactions are excluded. Avoid identifying details in questions.')
    allowed = st.checkbox('I agree to send this data to Gemini for advice and chat.', key='ai_consent')
    if not allowed:
        state.messages = []
        state.advice = None
    if not api_key:
        st.info('AI is not connected yet. Add GEMINI_API_KEY to Streamlit secrets to enable it. Your budget works without AI.')
    st.caption(f'Model: {model} · AI explanations can contain mistakes; check them against the dashboard.')
    return bool(allowed and api_key and summary['transaction_count'])


def ask(question, history):
    try:
        with st.spinner('Looking at your budget…'):
            return generate(api_key, model, summary, question, history)
    except Exception:
        # Do not expose SDK errors that might contain credentials or request contents.
        st.error('Gemini could not return an answer. Check your API key, model access, quota and connection, then try again. Your budget has not changed.')
        return None


def overview_page():
    page_header('Your month, at a glance' if month == period_end else 'Your finances, at a glance', period_label + ' · A clearer view of where your money goes.')
    summary_cards(summary, month == period_end)
    st.caption('Remaining balance = recorded income − recorded expenses. It is not your bank balance or confirmed savings.')
    render_dashboard(state.rows, month, summary, end=period_end)
    if summary['transaction_count']:
        st.subheader('Explore a small change')
        flexible = sum(summary['flexible_category_cents'].values())
        st.caption('A hypothetical reduction in flexible spending across the selected period. Your recorded transactions stay as they are.')
        with st.form('scenario'):
            reduction_text = st.text_input('Reduce flexible expenses in this period by EUR', value='0.00')
            submitted = st.form_submit_button('Calculate scenario')
        if submitted:
            try:
                reduction = cents(reduction_text)
                remaining, gap = scenario(summary, reduction)
                st.info(f'With {money(reduction)} less in flexible expenses, your remaining balance would be {money(remaining)} and your goal gap would be {money(gap)}.')
            except ValueError as exc:
                st.error(str(exc))
        st.subheader('Ideas for your budget')
        enabled = ai_controls()
        if st.button('Generate three suggestions', type='primary', disabled=not enabled):
            answer = ask('Give up to three realistic, specific expense-reduction options based on this budget. Respect essential expenses. Do not invent savings estimates; refer to recorded flexible totals and ask what the student would realistically change.', [])
            if answer:
                state.advice = answer
        if state.advice:
            st.caption('AI-generated suggestions')
            st.markdown(state.advice)

def budget_page():
    page_header('Make your budget yours', 'Manage transactions across all dates and set your savings goals month by month.')
    today = datetime.now(ZoneInfo('Europe/Berlin')).date()
    st.subheader('Monthly savings goal')
    goal_month = select_goal_month(state.rows, state.goals, today)
    st.caption('This selector applies only to the savings goal. It does not filter or restrict transactions.')
    with st.form('goal'):
        goal_text = st.text_input('Monthly savings goal (EUR)', value=f"{state.goals.get(goal_month, 0)/100:.2f}", key=f'goal_{goal_month}_{state.goals.get(goal_month, 0)}')
        if st.form_submit_button('Save goal'):
            try:
                state.goals[goal_month] = cents(goal_text)
                changed()
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    st.subheader('Add or edit a transaction')
    st.caption('Add any date or select an existing transaction from any month or year. The list filter below only changes the table.')
    indices = [-1] + list(range(len(state.rows)))
    def label(index):
        if index == -1:
            return 'New transaction'
        row = state.rows[index]
        return f"#{index+1} · {row['date']} · {row['category']} · {money(row['cents'])}"
    selected = st.selectbox('Transaction to work on', indices, format_func=label)
    existing = state.rows[selected] if selected != -1 else None
    kind = st.radio('Type', ['expense', 'income'], horizontal=True,
                    index=1 if existing and existing['type'] == 'income' else 0,
                    key=f'kind_transaction_{selected}')
    categories = INCOME if kind == 'income' else EXPENSES
    prefix = f'transaction_{selected}_{kind}'
    with st.form('transaction_' + prefix):
        entry_date = st.date_input('Date', value=date.fromisoformat(existing['date']) if existing else today,
                                    min_value=date.min, max_value=date.max, key='date_' + prefix)
        category = st.selectbox('Source' if kind == 'income' else 'Category', categories,
                                index=categories.index(existing['category']) if existing and existing['category'] in categories else 0)
        amount = st.text_input('Amount (EUR)', value=f"{existing['cents']/100:.2f}" if existing else '0.00')
        essential = st.checkbox('Essential expense — difficult to reduce',
                                 value=bool(existing and existing['essential']) if kind == 'expense' else False,
                                 disabled=kind == 'income')
        if st.form_submit_button('Save transaction', type='primary'):
            try:
                row = validate({'date': entry_date.isoformat(), 'type': kind, 'category': category,
                                'amount': amount, 'essential': essential if kind == 'expense' else False})
                if selected == -1:
                    state.rows.append(row)
                else:
                    state.rows[selected] = row
                changed()
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    if existing:
        with st.form('delete_' + str(selected)):
            confirm = st.checkbox('Delete this transaction')
            if st.form_submit_button('Confirm deletion'):
                if confirm:
                    state.rows.pop(selected)
                    changed()
                    st.rerun()
                else:
                    st.error('Select the confirmation checkbox before deleting.')
    st.subheader('Recorded transactions')
    with st.expander('Filter the transaction list', expanded=False):
        filter_start, filter_end = transaction_filter_controls(state.rows, state.goals, today)
    try:
        selected_rows = transaction_indices(state.rows, filter_start, filter_end)
    except ValueError as exc:
        st.warning(str(exc))
        selected_rows = []
    st.caption('Showing all recorded months and years.' if filter_start is None else
               'List filter: ' + filter_start + (' – ' + filter_end if filter_start != filter_end else '') + '. Adding and editing dates remains unrestricted.')
    if selected_rows:
        st.dataframe(pd.DataFrame([{'Date': r['date'], 'Type': r['type'], 'Category': r['category'],
                                    'Amount': money(r['cents']), 'Essential': r['essential']}
                                   for _, r in selected_rows]), hide_index=True, use_container_width=True)
    else:
        st.info('No transactions match this list filter.' if state.rows else 'No transactions yet. Add your first entry above or upload a CSV below.')
    with st.expander('Import/export · All recorded periods'):
        st.caption('Both files cover all recorded months and years, regardless of the goal month or transaction list filter. Download transactions and monthly settings together for a complete backup. Imports replace the respective dataset across all periods after validation.')
        st.download_button('Download all transactions', write_csv(state.rows), 'transactions.csv', 'text/csv')
        st.download_button('Download all monthly goals', write_csv(state.goals, settings=True), 'monthly_settings.csv', 'text/csv')
        with st.form('import'):
            dataset = st.radio('Dataset', ['Transactions', 'Monthly settings'])
            upload = st.file_uploader('UTF-8 CSV file', type=['csv'])
            replace = st.checkbox('Replace all existing data in this dataset, across all months')
            imported = st.form_submit_button('Validate and replace')
        if imported:
            if not upload or not replace:
                st.error('Choose a file and confirm replacement first.')
            else:
                try:
                    is_settings = dataset == 'Monthly settings'
                    result = read_csv(upload.getvalue(), settings=is_settings)
                    if is_settings:
                        state.goals = result
                    else:
                        state.rows = result
                        state.demo_label = None
                    changed()
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        st.code('date,type,category,amount,essential\n2026-12-01,income,Wages,700.00,false\n2026-12-02,expense,Groceries,25.50,true', language='csv')
        st.code('month,savings_goal\n2026-12,200.00', language='csv')

def assistant_page():
    page_header('A little clarity, one question at a time', period_label + ' · Your conversation with the Budget assistant')
    with st.expander('Connection and privacy', expanded=not bool(api_key and state.get('ai_consent'))):
        enabled = ai_controls()
    if not summary['transaction_count']:
        st.info('No transactions in this period. Choose another period, add entries or upload a fictional budget in My Budget.')
    header, action = st.columns([4, 1])
    with header:
        st.subheader('Budget assistant')
        st.caption('Ready to help with the selected period’s budget' if enabled else 'Connect Gemini and allow data sharing to start chatting')
    with action:
        if st.button('New chat', use_container_width=True):
            state.messages = []
            st.rerun()
    with st.container(border=True):
        if not state.messages:
            with st.chat_message('assistant', avatar=':material/account_balance_wallet:'):
                st.caption('Budget assistant')
                st.markdown('Hello! I can help you make sense of your budget and explore realistic ways to reach your goal. What would you like to look at?')
            st.caption('For exact numerical scenarios, use the calculator on Overview.')
        for message in state.messages:
            is_user = message['role'] == 'user'
            with st.chat_message(message['role'], avatar=':material/person:' if is_user else ':material/account_balance_wallet:'):
                st.caption('You' if is_user else 'Budget assistant')
                st.markdown(message['content'])
    quick_question = None
    if not state.messages:
        for column, prompt in zip(st.columns(3), ['Where could I reduce spending?', 'How can I reach my goal?', 'What does my balance mean?']):
            if column.button(prompt, disabled=not enabled, use_container_width=True):
                quick_question = prompt
    # A regular inline form avoids chat_input's pinned composer and focus/scroll behavior.
    # It also lets navigation open at the heading instead of jumping to the composer.
    with st.form('assistant_composer', clear_on_submit=True):
        message = st.text_input('Message your Budget assistant',
                                placeholder='Type your message…', max_chars=2000,
                                disabled=not enabled)
        send = st.form_submit_button('Send message', type='primary', disabled=not enabled)
    question = message.strip() if send else None
    question = question or quick_question
    if question:
        with st.chat_message('user', avatar=':material/person:'):
            st.caption('You')
            st.markdown(question)
        answer = ask(question, state.messages)
        if answer:
            state.messages += [{'role': 'user', 'content': question}, {'role': 'assistant', 'content': answer}]
            st.rerun()


navigation_pages = [
    st.Page(overview_page, title='Overview', url_path='overview', default=True),
    st.Page(budget_page, title='My budget', url_path='budget'),
    st.Page(assistant_page, title='Budget assistant', url_path='assistant'),
]
navigation = st.navigation(navigation_pages, position='hidden')
month, period_end = render_sidebar(navigation.url_path == 'budget', navigation_pages)
chosen = date.fromisoformat(month + '-01')
end_date = date.fromisoformat(period_end + '-01')
period_label = chosen.strftime('%B %Y') if month == period_end else chosen.strftime('%B %Y') + ' – ' + end_date.strftime('%B %Y')
summary = summarize_period(state.rows, month, period_end, state.goals)
model = secret('GEMINI_MODEL', 'gemini-3.5-flash-lite')
api_key = secret('GEMINI_API_KEY')
# Aggregate history gives Gemini verified monthly figures for period comparisons.
summary['monthly_totals'] = monthly_totals(state.rows, month, period_end, state.goals)
context = json.dumps([summary, model], sort_keys=True)
if navigation.url_path != 'budget' and context != state.ai_context:
    state.messages = []
    state.advice = None
    state.ai_context = context
page_changed = state.get('_active_page_path') != navigation.url_path
state['_active_page_path'] = navigation.url_path
navigation.run()
if page_changed:
    # Run only on page entry, not when sending messages or changing budget controls.
    # This iframe contains only our static script; no user/model text is interpolated.
    component_html('''<script>
      requestAnimationFrame(() => requestAnimationFrame(() => {
        const doc = window.parent.document;
        const main = doc.querySelector('[data-testid="stMain"]');
        if (main) main.scrollTo({top: 0, left: 0, behavior: 'instant'});
        if (doc.scrollingElement) doc.scrollingElement.scrollTop = 0;
      }));
    </script>''', height=0, tab_index=-1)
