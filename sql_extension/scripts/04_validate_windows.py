"""Independently reconstruct windows from Excel and compare with MySQL.

Run from a terminal for hidden password entry. Only SELECTs are sent to MySQL.
--reference-only checks Excel and prints expected counts; it is NOT SQL validation.
"""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
from getpass import getpass
import hashlib
import json
from pathlib import Path
import sys

from openpyxl import load_workbook

PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / 'local_inputs'
TOLERANCE = Decimal('0.000000000001')  # 1e-12 in decimal-return units


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if len(text) == 8 and text.isdigit():
        return datetime.strptime(text, '%Y%m%d').date()
    return date.fromisoformat(text)


def read_excel(path, headers):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = book.worksheets[0]
        rows = sheet.iter_rows(values_only=True)
        first = next(rows)
        for col, name in headers.items():
            if first[col] != name:
                raise ValueError(f'{path.name}: unexpected column {col + 1}')
        records = [(n, values) for n, values in enumerate(rows, 2)
                   if any(v is not None for v in values)]
        return sheet.title, hashlib.sha256(path.read_bytes()).hexdigest(), records
    finally:
        book.close()


def build_reference(source_dir):
    """No SQL output or importer helpers are used to calculate expected dates."""
    ep = source_dir / '会议总表.xlsx'
    rp = source_dir / '98-24数据.xlsx'
    es, eh, erows = read_excel(ep, {1: 'Type', 2: 'Name', 3: 'Date1'})
    rs, rh, rrows = read_excel(rp, {0: '交易所指数代码', 1: '交易日期', 8: '指数回报率'})
    events = []
    for n, v in erows:
        if any(v[i] is None for i in [1, 2, 3]):
            raise ValueError(f'Event source row {n}: required field missing')
        events.append((n, str(v[1]).strip(), str(v[2]).strip(), parse_date(v[3])))
    market = {}
    for n, v in rrows:
        code = str(v[0]).strip()
        if code != '000001':
            raise ValueError(f'Unexpected index at source row {n}: {code}')
        d = parse_date(v[1])
        if d in market:
            raise ValueError(f'Duplicate index date in Excel: {d}')
        if v[8] is None:
            raise ValueError(f'Missing index return: source row {n}')
        ret = Decimal(str(v[8])) / Decimal(100)
        if not ret.is_finite():
            raise ValueError(f'Non-finite return: source row {n}')
        market[d] = (n, ret)
    dates = sorted(market)
    if not dates or not events:
        raise ValueError('Empty source')
    group_counts = Counter((typ, d) for _, typ, _, d in events)
    expected = []
    statuses = Counter()
    for n, typ, name, event_date in events:
        i = bisect_left(dates, event_date)
        # Current project expects complete coverage. Refuse to bless truncated data.
        if event_date < dates[0] or i < 7 or i + 7 >= len(dates):
            raise ValueError(f'Event source row {n}: insufficient calendar coverage')
        anchor = dates[i]
        status = 'same_day' if anchor == event_date else 'shifted_forward'
        statuses[status] += 1
        for offset in range(-7, 8):
            target = dates[i + offset]
            market_row, ret = market[target]
            expected.append(dict(
                event_source_file=ep.name, event_source_sheet=es,
                event_source_row=n, event_source_sha256=eh,
                event_type=typ, event_name=name, event_date=event_date,
                same_type_date_count=group_counts[(typ, event_date)],
                index_code='000001', anchor_trade_date=anchor,
                anchor_trade_seq=i + 1,
                shift_calendar_days=(anchor - event_date).days,
                anchor_status=status, relative_day=offset,
                trade_seq=i + offset + 1, trade_date=target,
                index_return=ret, return_source_file=rp.name,
                return_source_sheet=rs, return_source_row=market_row,
                return_source_sha256=rh, match_status='matched'))
    meta = dict(source_events=len(events), source_market_rows=len(market),
                expected_window_rows=len(expected), anchor_counts=dict(statuses),
                candidate_duplicate_source_rows=sum(group_counts[(t, d)] > 1
                                                     for _, t, _, d in events),
                source_sha256={ep.name: eh, rp.name: rh})
    return expected, meta


def source_key(row):
    return (row['event_source_file'], row['event_source_sheet'],
            row['event_source_row'], row['relative_day'])


def compare(expected, actual):
    """Match by Excel provenance, never assume AUTO_INCREMENT IDs equal row numbers."""
    exp = {source_key(r): r for r in expected}
    counts = Counter(source_key(r) for r in actual)
    actual_keys = set(counts)
    checks = {
        'row_count_matches': len(actual) == len(expected),
        'source_offset_keys_unique': all(v == 1 for v in counts.values()),
        'source_offset_key_set_matches': actual_keys == set(exp),
        'event_offset_keys_unique': len({(r['event_id'], r['relative_day']) for r in actual}) == len(actual),
    }
    issues = []
    for key in set(exp) - actual_keys:
        issues.append({'key': key, 'field': '__row__', 'expected': 'present', 'actual': 'missing'})
    for key in actual_keys - set(exp):
        issues.append({'key': key, 'field': '__row__', 'expected': 'absent', 'actual': 'unexpected'})
    by_field = Counter()
    event_ids, source_ids, return_ids, return_sources = (defaultdict(set) for _ in range(4))
    for row in actual:
        key = source_key(row)
        event_source = key[:3]
        event_ids[event_source].add(row['event_id'])
        source_ids[row['event_id']].add(event_source)
        return_source = (row['return_source_file'], row['return_source_sheet'], row['return_source_row'])
        return_ids[return_source].add(row['return_id'])
        return_sources[row['return_id']].add(return_source)
        if key not in exp:
            continue
        for field, value in exp[key].items():
            observed = row[field]
            if field == 'index_return':
                if observed is None:
                    equal = False
                else:
                    number = Decimal(str(observed))
                    equal = number.is_finite() and abs(number - value) <= TOLERANCE
            else:
                equal = observed == value
            if not equal:
                by_field[field] += 1
                issues.append({'key': key, 'field': field, 'expected': value, 'actual': observed})
    checks['event_ids_match_source_records'] = all(len(v) == 1 for v in event_ids.values()) and all(len(v) == 1 for v in source_ids.values()) and None not in source_ids
    checks['return_ids_match_source_records'] = all(len(v) == 1 for v in return_ids.values()) and all(len(v) == 1 for v in return_sources.values()) and None not in return_sources
    checks['all_compared_fields_match'] = not issues
    return checks, issues, dict(by_field)


def write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir', type=Path, default=SOURCE)
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', type=int, default=3306)
    p.add_argument('--user', default='surf_user')
    p.add_argument('--reference-only', action='store_true')
    args = p.parse_args()
    expected, meta = build_reference(args.source_dir)
    print(f"Excel reference: {meta['source_events']} events, {meta['source_market_rows']} trading dates")
    print(f"Expected windows: {len(expected)} rows; anchors: {meta['anchor_counts']}")
    if args.reference_only:
        print('REFERENCE ONLY: MySQL output has NOT been validated.')
        return
    if not sys.stdin.isatty():
        raise ValueError('Run this script in the PyCharm Terminal (not Run console) for hidden password entry.')
    import mysql.connector
    connection = mysql.connector.connect(
        host=args.host, port=args.port, user=args.user,
        password=getpass('Password for surf_user / selected MySQL user (hidden): '),
        database='surf_sql_extension', connection_timeout=10, charset='utf8mb4')
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute('SELECT VERSION() AS version')
        server_version = cursor.fetchone()['version']
        cursor.execute('SELECT * FROM event_window_returns ORDER BY event_source_row, relative_day')
        actual = cursor.fetchall()  # No Workbench display limit of 1000 rows.
        cursor.close()
    finally:
        connection.close()
    checks, issues, fields = compare(expected, actual)
    passed = all(checks.values())
    run_dir = PROJECT / 'outputs' / datetime.now(timezone.utc).strftime('validation_%Y%m%dT%H%M%S_%fZ')
    run_dir.mkdir(parents=True)
    report = dict(status='PASS' if passed else 'FAIL',
                  validated_at_utc=datetime.now(timezone.utc).isoformat(),
                  mysql_version=server_version, reference=meta,
                  actual_window_rows=len(actual), return_tolerance=str(TOLERANCE),
                  checks=checks, mismatch_count=len(issues), mismatches_by_field=fields,
                  limitations=[
                      'Trading calendar is derived from source index data; no independent exchange-calendar verification.',
                      '157 refers to source records in the inspected dataset; duplicate candidates are retained.',
                      'Meeting dates are not corrected for publication time; no causal inference is validated.',
                      'Reference returns use cached Excel values; formula correctness is not established.'
                  ])
    (run_dir / 'validation_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    write_csv(run_dir / 'validation_mismatches.csv', issues, ['key', 'field', 'expected', 'actual'])
    if passed:
        write_csv(run_dir / 'event_window_returns.csv', actual, list(actual[0]))
    for name, ok in checks.items():
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    print(f"RESULT: {report['status']}; MySQL rows={len(actual)}; field/row mismatches={len(issues)}")
    print(f'Output folder: {run_dir}')
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(f'Validation stopped (not passed): {error}')
