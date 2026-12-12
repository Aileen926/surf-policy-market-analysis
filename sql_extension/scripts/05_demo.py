"""Public synthetic demo. Reuses project SQL in a separate demo database.

python scripts/05_demo.py --build-sql
python scripts/05_demo.py --validate --user surf_user
"""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
from getpass import getpass
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

PROJECT = Path(__file__).resolve().parents[1]
DEMO_DATABASE = 'surf_sql_demo'
spec = importlib.util.spec_from_file_location('window_validator', PROJECT / 'scripts/04_validate_windows.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def read_csv(name):
    path = PROJECT / 'sample_data' / name
    with path.open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    return rows, hashlib.sha256(path.read_bytes()).hexdigest()


def reference():
    events, eh = read_csv('events.csv')
    returns, rh = read_csv('index_returns.csv')
    dates = sorted(date.fromisoformat(r['trade_date_raw'][:10]) for r in returns)
    if len(set(dates)) != len(dates):
        raise ValueError('Duplicate sample market date')
    market = {date.fromisoformat(r['trade_date_raw'][:10]): (n, r) for n, r in enumerate(returns, 2)}
    counts = Counter((r['event_type_raw'].strip(), r['event_date_raw']) for r in events)
    output = []
    for n, e in enumerate(events, 2):
        d = datetime.strptime(e['event_date_raw'], '%Y%m%d').date()
        i = bisect_left(dates, d)
        if i < 7 or i + 7 >= len(dates):
            raise ValueError('Incomplete synthetic event window')
        for offset in range(-7, 8):
            target = dates[i + offset]
            rn, r = market[target]
            output.append(dict(
                event_source_file='events.csv', event_source_sheet='synthetic_csv',
                event_source_row=n, event_source_sha256=eh,
                event_type=e['event_type_raw'].strip(), event_name=e['event_name_raw'].strip(),
                event_date=d, same_type_date_count=counts[(e['event_type_raw'].strip(), e['event_date_raw'])],
                index_code=r['index_code_raw'], anchor_trade_date=dates[i], anchor_trade_seq=i + 1,
                shift_calendar_days=(dates[i] - d).days,
                anchor_status='same_day' if dates[i] == d else 'shifted_forward',
                relative_day=offset, trade_seq=i + offset + 1, trade_date=target,
                index_return=Decimal(r['index_return_raw']) / 100,
                return_source_file='index_returns.csv', return_source_sheet='synthetic_csv',
                return_source_row=rn, return_source_sha256=rh, match_status='matched'))
    return output


def literal(value):
    # UTF-8 hex literals avoid quote/backslash and SQL-mode escaping differences.
    if value is None:
        return 'NULL'
    return "CONVERT(X'" + str(value).encode('utf-8').hex() + "' USING utf8mb4)"


def build_sql():
    out = PROJECT / 'outputs'
    out.mkdir(exist_ok=True)
    # Deliberately fail if demo DB already exists: no deletion or duplicate append.
    parts = [f'''-- SYNTHETIC DEMO ONLY. Does not modify surf_sql_extension.
-- Run in Workbench with Query > Stop Script Execution On Errors enabled.
-- If database already exists, STOP; do not rerun inserts.
CREATE DATABASE {DEMO_DATABASE} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE {DEMO_DATABASE};''']
    schema = (PROJECT / 'sql/01_raw_tables.sql').read_text()
    parts.append(schema.replace('USE surf_sql_extension;', f'USE {DEMO_DATABASE};'))
    for filename, table, columns in [
        ('events.csv', 'raw_policy_events', ['event_type_raw', 'event_name_raw', 'event_date_raw']),
        ('index_returns.csv', 'raw_index_returns', ['index_code_raw', 'trade_date_raw', 'index_return_raw']),
    ]:
        rows, digest = read_csv(filename)
        fields = ['source_file', 'source_sheet', 'source_row', 'source_sha256'] + columns + ['source_values_json']
        tuples = []
        for n, row in enumerate(rows, 2):
            values = [filename, 'synthetic_csv', n, digest] + [row[c] for c in columns] + [json.dumps(row)]
            tuples.append('(' + ','.join(literal(v) for v in values) + ')')
        parts.append('INSERT INTO ' + table + ' (' + ','.join(fields) + ') VALUES\n' + ',\n'.join(tuples) + ';')
    for name in ['02b_clean_views.sql', '03a_event_windows.sql']:
        parts.append((PROJECT / 'sql' / name).read_text().replace('USE surf_sql_extension;', f'USE {DEMO_DATABASE};'))
    parts.append('SELECT COUNT(*) AS demo_window_rows FROM event_window_returns; -- expected 75')
    target = out / 'demo_setup.sql'
    target.write_text('\n\n'.join(parts), encoding='utf-8')
    print(f'Synthetic setup SQL: {target}')
    print('Open it in Workbench and run once with an account allowed to create databases and views.')
    print('It creates surf_sql_demo only. Expected final row count: 75.')


def validate(user, host, port):
    expected = reference()
    if not sys.stdin.isatty():
        raise ValueError('Use a terminal for hidden password entry')
    import mysql.connector
    con = mysql.connector.connect(user=user, host=host, port=port,
        password=getpass(f'MySQL password for {user} (hidden): '),
        database=DEMO_DATABASE, connection_timeout=10)
    try:
        cur = con.cursor(dictionary=True)
        cur.execute('SELECT * FROM event_window_returns ORDER BY event_source_row, relative_day')
        actual = cur.fetchall()
        cur.close()
    finally:
        con.close()
    checks, issues, fields = validator.compare(expected, actual)
    passed = all(checks.values())
    output = PROJECT / 'outputs' / datetime.now(timezone.utc).strftime('demo_%Y%m%dT%H%M%S_%fZ')
    output.mkdir(parents=True)
    report = dict(dataset='SYNTHETIC; not historical market data',
                  status='PASS' if passed else 'FAIL', expected_rows=len(expected),
                  actual_rows=len(actual), checks=checks, mismatch_count=len(issues),
                  mismatches_by_field=fields)
    (output / 'validation_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    validator.write_csv(output / 'mismatches.csv', issues, ['key', 'field', 'expected', 'actual'])
    if passed:
        validator.write_csv(output / 'event_window_returns.csv', actual, list(actual[0]))
    print(json.dumps(report, indent=2))
    print(f'Output: {output}')
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument('--build-sql', action='store_true')
    action.add_argument('--validate', action='store_true')
    p.add_argument('--user', default='surf_user')
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', default=3306, type=int)
    args = p.parse_args()
    if args.build_sql:
        build_sql()
    else:
        validate(args.user, args.host, args.port)
