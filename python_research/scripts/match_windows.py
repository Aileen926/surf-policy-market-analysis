"""Refactored SURF trading-day matching for documented CSV inputs.

Input names/columns match sql_extension/sample_data. Returns are percentage units.
Fail on incomplete coverage rather than silently losing source events.
"""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def build_windows(events, returns):
    if not events or not returns:
        raise ValueError('Both inputs must contain records')
    market = {}
    for row in returns:
        if row['index_code_raw'].strip() != '000001':
            raise ValueError('This workflow supports only index 000001')
        day = date.fromisoformat(row['trade_date_raw'].strip()[:10])
        value = Decimal(row['index_return_raw'].strip()) / 100
        if not value.is_finite() or value < -1:
            raise ValueError('Invalid simple return')
        if day in market:
            raise ValueError(f'Duplicate market date: {day}')
        market[day] = value
    dates = sorted(market)
    parsed = []
    for source_row, row in enumerate(events, 2):
        kind, name = row['event_type_raw'].strip(), row['event_name_raw'].strip()
        if not kind or not name:
            raise ValueError('Missing event label')
        d = datetime.strptime(row['event_date_raw'].strip(), '%Y%m%d').date()
        parsed.append((source_row, kind, name, d))
    groups = Counter((kind, d) for _, kind, _, d in parsed)
    result = []
    for source_row, kind, name, d in parsed:
        pos = bisect_left(dates, d)
        if pos < 7 or pos + 7 >= len(dates):
            raise ValueError(f'Incomplete window for event source row {source_row}')
        for offset in range(-7, 8):
            target = dates[pos + offset]
            result.append(dict(event_id=source_row, event_source_row=source_row,
                event_type=kind, event_name=name, event_date=d,
                anchor_trade_date=dates[pos], relative_day=offset,
                trade_date=target, index_code='000001', index_return=market[target],
                same_type_date_count=groups[(kind, d)]))
    return result


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--events', type=Path, required=True)
    p.add_argument('--returns', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    rows = build_windows(read_csv(args.events), read_csv(args.returns))
    write_csv(args.output, rows)
    print(f'Python matching: {len(rows)} window rows -> {args.output}')
