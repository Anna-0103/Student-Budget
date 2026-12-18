"""Browser-only durable storage; active calculations still run in Streamlit."""
from pathlib import Path
from uuid import uuid4

import streamlit as st
from streamlit.components.v2 import component

from browser_budget_data import encode_budget, initial_budget

_bridge = component(
    'student_budget_browser_storage',
    html='<span aria-hidden="true"></span>',
    css=':host { display:block; height:0; } span { display:none; }',
    js=Path(__file__).with_name('browser_storage_component.js').read_text(encoding='utf-8'))


def _forget_ai(state):
    state['messages'] = []
    state['advice'] = None
    state['ai_context'] = None


def browser_budget():
    """Mount once in the shared entrypoint; gate edits until restore/save is acknowledged."""
    state = st.session_state
    defaults = {'_browser_ready': False, '_browser_paused': False,
                '_browser_pending': None, '_browser_raw': None,
                '_browser_saved': None, '_browser_issue': None,
                '_browser_recovery': None, '_browser_clear': False,
                '_browser_restore_requested': False}
    for key, value in defaults.items():
        if key not in state:
            state[key] = value

    st.caption('Transactions and monthly goals are saved in this browser on this device. Clearing browser data removes them. Keep CSV backups; avoid saving personal budgets on shared computers.')
    st.caption('The saved copy stays in your browser. Streamlit processes the active budget on the server; there is no server-side budget database. Chat and API keys are not saved in browser storage.')

    if state['_browser_issue']:
        st.warning(state['_browser_issue'])
        st.caption('Automatic saving is paused. You can continue working and export CSV backups.')
        if state['_browser_recovery'] is not None:
            st.download_button('Download saved data for recovery', state['_browser_recovery'],
                               'student_budget_recovery.json', 'application/json')
        if st.button('Retry browser storage', key='browser_retry'):
            state['_browser_paused'] = False
            state['_browser_pending'] = None
            state['_browser_issue'] = None
            st.rerun()
        with st.expander('Restore the browser’s saved version'):
            st.caption('This replaces the active budget. Export your current CSV files first if you need to keep changes.')
            with st.form('browser_reload_form', clear_on_submit=True):
                confirmed = st.checkbox('Replace my active budget with the browser’s saved version')
                restore = st.form_submit_button('Restore saved version')
            if restore:
                if confirmed:
                    state['_browser_ready'] = False
                    state['_browser_restore_requested'] = True
                    state['_browser_paused'] = False
                    state['_browser_issue'] = None
                    state['_browser_pending'] = None
                    st.rerun()
                st.error('Confirm replacement before restoring.')

    if state['_browser_ready'] or state['_browser_paused']:
        with st.expander('Clear saved budget'):
            st.caption('Removes this website’s saved transactions and monthly goals from this browser and clears the active budget. It does not delete downloaded CSV files.')
            with st.form('browser_clear_form', clear_on_submit=True):
                confirmed_clear = st.checkbox('Permanently remove my saved budget from this browser')
                clear = st.form_submit_button('Clear saved budget')
            if clear:
                if confirmed_clear:
                    state['_browser_clear'] = True
                    state['_browser_pending'] = None
                    state['_browser_paused'] = False
                    state['_browser_issue'] = None
                else:
                    st.error('Select the confirmation checkbox before clearing.')

    payload = encode_budget(state['rows'], state['goals'], state['demo_label'])
    pending = state['_browser_pending']
    if pending is None and not state['_browser_paused']:
        operation = ('clear' if state['_browser_clear'] else
                     'load' if not state['_browser_ready'] else
                     'save' if payload != state['_browser_saved'] else 'idle')
        if operation != 'idle':
            pending = {'id': uuid4().hex, 'op': operation,
                       'expected': state['_browser_raw'], 'payload': payload}
            state['_browser_pending'] = pending
    result = _bridge(data=pending or {'op': 'idle'}, default={'reply': None},
                     on_reply_change=lambda: None, key='browser_budget_bridge')
    reply = result.reply
    if pending and isinstance(reply, dict) and reply.get('id') == pending['id']:
        operation = pending['op']
        state['_browser_pending'] = None
        if reply.get('ok') is True:
            if operation == 'load':
                raw = reply.get('raw')
                state['_browser_raw'] = raw
                try:
                    rows, goals, label = initial_budget(
                        raw, state['rows'], state['goals'], state['demo_label'],
                        replace=state['_browser_restore_requested'])
                except ValueError:
                    state['_browser_paused'] = True
                    state['_browser_recovery'] = raw
                    state['_browser_issue'] = 'The saved budget could not be read. Its browser copy has been kept intact.'
                else:
                    state['rows'], state['goals'], state['demo_label'] = rows, goals, label
                    state['_browser_ready'] = True
                    state['_browser_recovery'] = None
                    state['_browser_saved'] = (encode_budget(rows, goals, label)
                                               if raw is not None else encode_budget([], {}, None))
                    state['_browser_restore_requested'] = False
                    _forget_ai(state)
            elif operation == 'save':
                state['_browser_raw'] = pending['payload']
                state['_browser_saved'] = pending['payload']
            elif operation == 'clear':
                state['rows'], state['goals'], state['demo_label'] = [], {}, None
                state['_browser_raw'] = None
                state['_browser_saved'] = encode_budget([], {}, None)
                state['_browser_ready'] = True
                state['_browser_recovery'] = None
                state['_browser_clear'] = False
                state['_browser_restore_requested'] = False
                _forget_ai(state)
        else:
            state['_browser_paused'] = True
            state['_browser_clear'] = False
            reason = reply.get('reason')
            state['_browser_issue'] = (
                'The saved budget changed in another tab. It has not been overwritten. Export your current CSV files before restoring the saved version.'
                if reason == 'conflict' else
                'This browser has no storage space available. Your active budget is still available for CSV export.'
                if reason == 'quota' else
                'Browser storage is unavailable. Check your browser settings or private-browsing restrictions.')
        st.rerun()

    if pending:
        labels = {'load': 'Restoring your saved budget…', 'save': 'Saving in this browser…',
                  'clear': 'Clearing the saved budget…'}
        st.caption(labels[pending['op']])
        # A storage/component failure must not trap users indefinitely on a loading page.
        if st.button('Continue without automatic saving', key='browser_skip'):
            state['_browser_pending'] = None
            state['_browser_paused'] = True
            state['_browser_clear'] = False
            state['_browser_issue'] = 'Automatic browser saving is paused. Use CSV downloads to keep your work.'
            st.rerun()
        st.stop()
    if not state['_browser_paused']:
        st.caption('Saved in this browser ✓' if state['_browser_raw'] is not None else 'Browser saving is ready · no saved budget yet')
