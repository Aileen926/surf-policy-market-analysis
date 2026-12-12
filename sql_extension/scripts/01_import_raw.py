"""Read original Excel values; import without event deduplication or return scaling.

Run with --dry-run to inspect files without a MySQL connection.
The database tables must be created using sql/01_raw_tables.sql first.
"""
import argparse
from datetime import date, datetime, time
from getpass import getpass
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT / 'local_inputs'


def as_text(value):
    """Serialize decoded Excel values; do not infer dates or scale returns."""
    if value is None:
        return None
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return str(value)


def read_source(path, expected_headers, positions):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    # data_only=False preserves formula expressions in provenance, if present.
    book = load_workbook(path, read_only=True, data_only=False)
    cached_book = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = book.worksheets[0]
        iterator = sheet.iter_rows()
        header = next(iterator)
        for position, expected in expected_headers.items():
            if header[position].value != expected:
                raise ValueError(f'{path.name}: unexpected header at column {position + 1}')
        cached_rows = cached_book.worksheets[0].iter_rows(min_row=2, values_only=True)
        output = []
        skipped = 0
        for row_number, (cells, cached_values) in enumerate(zip(iterator, cached_rows, strict=True), start=2):
            values = list(cached_values)
            # Ignore only wholly blank rows, not records with missing dates.
            if all(cell.value is None for cell in cells):
                skipped += 1
                continue
            if any(cells[i].data_type == 'f' and values[i] is None for i in positions):
                raise ValueError(f'{path.name}, row {row_number}: formula has no cached value; review required')
            provenance = json.dumps([
                {'column': i + 1, 'excel_type': cell.data_type,
                 'python_type': type(cell.value).__name__, 'value': as_text(cell.value),
                 'cached_value': as_text(values[i])}
                for i, cell in enumerate(cells)
            ], ensure_ascii=False)
            output.append((path.name, sheet.title, row_number, digest,
                           *(as_text(values[i]) for i in positions), provenance))
        print(f'{path.name}: {len(output):,} records; {skipped} wholly blank rows skipped')
        return output
    finally:
        book.close()
        cached_book.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=3306)
    parser.add_argument('--user', default='root')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    events = read_source(args.source_dir / '会议总表.xlsx',
                         {1: 'Type', 2: 'Name', 3: 'Date1'}, [1, 2, 3])
    returns = read_source(args.source_dir / '98-24数据.xlsx',
                          {0: '交易所指数代码', 1: '交易日期', 5: '收盘指数',
                           8: '指数回报率', 9: 'Overnight return', 10: 'Intraday return'},
                          [0, 1, 5, 8, 9, 10])
    if not events or not returns:
        raise ValueError('A source has no records; import cancelled.')
    if args.dry_run:
        print('Dry run complete. No database connection or writes performed.')
        return

    import mysql.connector
    connection = mysql.connector.connect(
        host=args.host, port=args.port, user=args.user,
        password=getpass('MySQL password (input hidden): '),
        database='surf_sql_extension', charset='utf8mb4', autocommit=False,
        connection_timeout=10,
    )
    cursor = connection.cursor()
    try:
        # Avoid appending a second copy or overwriting earlier project work.
        for table in ('raw_policy_events', 'raw_index_returns'):
            cursor.execute(f'SELECT COUNT(*) FROM {table}')
            if cursor.fetchone()[0] != 0:
                raise ValueError(f'{table} is not empty. No data imported. Run 01_check_import.sql.')
        cursor.executemany('''INSERT INTO raw_policy_events
            (source_file, source_sheet, source_row, source_sha256,
             event_type_raw, event_name_raw, event_date_raw, source_values_json)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)''', events)
        query = '''INSERT INTO raw_index_returns
            (source_file, source_sheet, source_row, source_sha256,
             index_code_raw, trade_date_raw, close_index_raw, index_return_raw,
             overnight_return_raw, intraday_return_raw, source_values_json)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)'''
        for start in range(0, len(returns), 500):
            cursor.executemany(query, returns[start:start + 500])
        for table, expected in [('raw_policy_events', len(events)),
                                ('raw_index_returns', len(returns))]:
            cursor.execute(f'SELECT COUNT(*) FROM {table}')
            actual = cursor.fetchone()[0]
            if actual != expected:
                raise ValueError(f'{table}: expected {expected}, found {actual}')
        connection.commit()
        print(f'Import committed: raw_policy_events={len(events)}, raw_index_returns={len(returns)}')
        print('Next: run sql/01_check_import.sql in Workbench.')
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(f'Import stopped: {error}')
