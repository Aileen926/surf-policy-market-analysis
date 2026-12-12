"""Run the SURF window calculation and independent check on fictional inputs."""
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
import hashlib
import importlib.util
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from openpyxl import Workbook

ROOT = Path(__file__).resolve().parent

def make_excel(path, headers, rows):
    wb = Workbook()
    wb.active.title = 'Example'
    wb.active.append(headers)
    for record in rows:
        wb.active.append(record)
    wb.save(path)
    wb.close()
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    spec = importlib.util.spec_from_file_location(
        'window_validator', ROOT / 'scripts' / '04_validate_windows.py')
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)

    day0 = date(2030, 1, 7)
    days = [day0 + timedelta(days=i) for i in range(26) if (day0 + timedelta(days=i)).weekday() < 5]
    events = [
        ('briefing', 'Event A', date(2030, 1, 21)),
        ('meeting', 'Event B', date(2030, 1, 19)),
        ('meeting', 'Event B, duplicate candidate', date(2030, 1, 19)),
    ]
    returns = [Decimal(i - 7) / Decimal(20) for i in range(len(days))]  # Percent units in Excel.
    group_sizes = Counter((kind, d) for kind, _, d in events)

    with TemporaryDirectory() as path:
        folder = Path(path)
        ename, mname = '会议总表.xlsx', '98-24数据.xlsx'
        eh = make_excel(folder / ename, ['ID', 'Type', 'Name', 'Date1'],
                        [(i, kind, name, d) for i, (kind, name, d) in enumerate(events, 1)])
        rh = make_excel(folder / mname,
                        ['交易所指数代码', '交易日期', 'c', 'd', 'e', 'f', 'g', 'h', '指数回报率'],
                        [('000001', d, None, None, None, None, None, None, float(ret))
                         for d, ret in zip(days, returns)])
        expected, meta = validator.build_reference(folder)
        with sqlite3.connect(':memory:') as db:
            db.row_factory = sqlite3.Row
            db.create_function('DATEDIFF', 2, lambda first, second: (
                date.fromisoformat(first) - date.fromisoformat(second)).days
                if first and second else None)
            db.executescript("""
                CREATE TABLE clean_policy_events (
                    event_id INTEGER PRIMARY KEY, event_type TEXT, event_name TEXT,
                    event_date TEXT, source_file TEXT, source_sheet TEXT, source_row INTEGER,
                    source_sha256 TEXT, same_type_date_count INTEGER
                );
                CREATE TABLE clean_index_returns (
                    return_id INTEGER PRIMARY KEY, index_code TEXT, trade_date TEXT,
                    index_return REAL, source_file TEXT, source_sheet TEXT, source_row INTEGER,
                    source_sha256 TEXT, UNIQUE (index_code, trade_date)
                );
            """)
            db.executemany('INSERT INTO clean_policy_events VALUES (?,?,?,?,?,?,?,?,?)',
                           [(i, kind, name, day.isoformat(), ename, 'Example', i+1,
                             eh, group_sizes[(kind, day)])
                            for i, (kind, name, day) in enumerate(events, 1)])
            db.executemany('INSERT INTO clean_index_returns VALUES (?,?,?,?,?,?,?,?)',
                           [(i, '000001', d.isoformat(), float(ret/100), mname,
                             'Example', i+1, rh) for i, (d, ret) in enumerate(zip(days, returns), 1)])

            # Only adapt MySQL view DDL for the local demo. Views run once on a fresh database.
            mysql_sql = (ROOT / 'sql' / '03a_event_windows.sql').read_text(encoding='utf-8')
            sqlite_sql = mysql_sql.replace('CREATE OR REPLACE SQL SECURITY INVOKER VIEW', 'CREATE VIEW')
            sqlite_sql = sqlite_sql.replace('USE surf_sql_extension;', '')
            db.executescript(sqlite_sql)
            rows = [dict(row) for row in db.execute('SELECT * FROM event_window_returns')]

        for row in rows:
            for key in ('event_date', 'anchor_trade_date', 'trade_date'):
                if row[key] is not None:
                    row[key] = date.fromisoformat(row[key])
        checks, issues, fields = validator.compare(expected, rows)
        assert len(rows) == 45 and all(checks.values()) and not issues, (checks, issues, fields)
        assert meta['anchor_counts'] == {'same_day': 1, 'shifted_forward': 2}
        assert meta['candidate_duplicate_source_rows'] == 2
        print('PASS: 45 rows, 0 discrepancies; 2 weekend records shifted forward.')
        bad_row = next(row for row in rows if row['event_id'] == 1 and row['relative_day'] == 0)
        bad_row['index_return'] = float(Decimal(str(bad_row['index_return'])) + Decimal('0.01'))
        bad_checks, bad_issues, bad_fields = validator.compare(expected, rows)
        assert not all(bad_checks.values()) and len(bad_issues) == 1, bad_issues
        assert bad_fields == {'index_return': 1}, bad_fields
        print('EXPECTED FAIL: 1 index_return discrepancy caught after changing one SQL output value.')

if __name__ == '__main__':
    main()
