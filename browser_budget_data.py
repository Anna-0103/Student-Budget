"""Versioned browser payloads, validated with the same rules as CSV imports."""
import json

from budget import read_csv, write_csv

VERSION = 1
MAX_PAYLOAD = 4_100_000
LABELS = {None, 'Surplus', 'Deficit', 'Irregular income'}


def encode_budget(rows, goals, demo_label=None):
    payload = {'version': VERSION,
               'transactions_csv': write_csv(rows).decode('utf-8'),
               'monthly_settings_csv': write_csv(goals, settings=True).decode('utf-8'),
               'demo_label': demo_label}
    return json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def decode_budget(raw):
    if not isinstance(raw, str) or len(raw) > MAX_PAYLOAD:
        raise ValueError('Saved budget is too large or is not text.')
    try:
        payload = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise ValueError('Saved budget is not valid JSON.') from exc
    keys = {'version', 'transactions_csv', 'monthly_settings_csv', 'demo_label'}
    if not isinstance(payload, dict) or set(payload) != keys:
        raise ValueError('Saved budget has an unsupported structure.')
    if type(payload['version']) is not int or payload['version'] != VERSION:
        raise ValueError('Saved budget version is not supported.')
    if not isinstance(payload['transactions_csv'], str) or not isinstance(payload['monthly_settings_csv'], str):
        raise ValueError('Saved budget CSV data must be text.')
    label = payload['demo_label']
    if label is not None and not isinstance(label, str):
        raise ValueError('Saved example label is invalid.')
    if label not in LABELS:
        raise ValueError('Saved example label is not recognized.')
    try:
        rows = read_csv(payload['transactions_csv'].encode('utf-8'))
        goals = read_csv(payload['monthly_settings_csv'].encode('utf-8'), settings=True)
    except (ValueError, UnicodeError) as exc:
        raise ValueError('Saved budget contains invalid transactions or monthly goals.') from exc
    return rows, goals, label


def initial_budget(raw, current_rows, current_goals, current_label, replace=False):
    """Installing storage during a live session must not erase unsaved work."""
    if raw is not None:
        return decode_budget(raw)
    if replace:
        return [], {}, None
    return current_rows, current_goals, current_label
