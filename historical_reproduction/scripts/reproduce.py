"""Reproduce the historical Chinese-policy figures using actual MySQL 8 queries.

Excel is read locally; credentials are prompted, never stored. Raw sources are not
modified. Run from any directory. See README.md for Workbench and CLI instructions.
"""
import argparse
import bisect
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
from getpass import getpass
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

from openpyxl import load_workbook
import mysql.connector
from scipy.stats import ttest_1samp

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/source'
FIELDS = ['index', 'overnight', 'intraday']
LEGACY_FILES = dict(zip(FIELDS, [
    '会议日期匹配回报率python版.xlsx',
    '会议日期匹配回报率Overnight return.xlsx',
    '会议日期匹配回报率Intraday return.xlsx']))
TOL = 1e-10  # decimal return units; far below source precision


def read_excel(name):
    w = load_workbook(SOURCE / name, data_only=True, read_only=True)
    try:
        return w.worksheets[0].title, list(w.worksheets[0].values)
    finally:
        w.close()


def parse_date(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()
    return datetime.strptime(s[:10], '%Y-%m-%d').date() if '-' in s else datetime.strptime(s, '%Y%m%d').date()


def text(v):
    return None if v is None else v.isoformat() if isinstance(v, (date, datetime)) else str(v).strip()


def write_csv(path, rows, columns=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=columns or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def execute_file(cursor, path):
    # These delivered SQL files use only ordinary statements and full-line comments.
    sql = '\n'.join(line for line in path.read_text().splitlines() if not line.lstrip().startswith('--'))
    for statement in sql.split(';'):
        if statement.strip():
            cursor.execute(statement)
            if cursor.with_rows:
                cursor.fetchall()
            cursor.execute('SHOW WARNINGS')
            bad = [r for r in cursor.fetchall() if r[0] in ('Warning', 'Error')]
            if bad:
                raise ValueError(f'SQL warnings: {bad}')


def load_inputs():
    # Verify the preserved workbook snapshots have not changed unnoticed.
    for item in json.loads((ROOT/'docs/source_manifest.json').read_text()):
        if hashlib.sha256((ROOT/item['file']).read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Source hash changed: '+item['file'])
    _, raw = read_excel('会议总表.xlsx')
    assert raw[0][1:4] == ('Type', 'Name', 'Date1')
    events = []
    for rn, r in enumerate(raw[1:], 2):
        if all(v is None for v in r):
            continue
        parse_date(r[3])
        events.append((len(events)+1, rn, text(r[1]), text(r[2]), text(r[3])))
    legacy, date_map, excluded = {}, [], []
    for field, name in LEGACY_FILES.items():
        _, rr = read_excel(name)
        headers = [str(v) for v in rr[0]]
        positions = [headers.index(str(i)) for i in range(-7, 8)]
        good = []
        for rn, r in enumerate(rr[1:], 2):
            if all(v is None for v in r[:3]):
                excluded.append({'file': name, 'row': rn, 'reason': 'blank metadata / summary row; not an event'})
                continue
            good.append((rn, r))
        if len(good) != len(events):
            raise ValueError('Event count differs: '+name)
        used = set()
        for rn, r in good:
            candidates = [e for e in events if e[0] not in used and
                          (e[2], e[3]) == (text(r[0]), text(r[1]))]
            exact = [e for e in candidates if parse_date(e[4]) == parse_date(r[2])]
            candidates = exact or candidates
            if len(candidates) != 1:
                raise ValueError(f'Ambiguous or absent event identity at {name}:{rn}')
            e = candidates[0]
            eid, source_row, typ, nam, source_date = e
            used.add(eid)
            d = parse_date(r[2])
            if field == 'index':
                date_map.append((eid, d, rn, 'Date in original return-matching workbook; reproduction convention, not independently verified publication date'))
            elif d != dict((x[0],x[1]) for x in date_map)[eid]:
                raise ValueError('Dates differ across legacy return types')
            for offset, pos in zip(range(-7, 8), positions):
                v = r[pos]
                if not isinstance(v, (int,float)) or not math.isfinite(v):
                    raise ValueError(f'Missing/non-numeric legacy return {name}:{rn}:{pos+1}')
                legacy[eid, offset, field] = float(v)
    _, rr = read_excel('98-24数据.xlsx')
    assert rr[0][0:2] == ('交易所指数代码', '交易日期')
    assert rr[0][8:11] == ('指数回报率', 'Overnight return', 'Intraday return')
    market = []
    for rn, r in enumerate(rr[1:], 2):
        if all(v is None for v in r):
            continue
        parse_date(r[1])
        for v in r[8:11]:
            if v is not None and not math.isfinite(float(v)):
                raise ValueError('Nonfinite market value')
        market.append((len(market)+1, rn, text(r[0]), text(r[1]), *map(text, r[8:11])))
    keys = [(r[2], parse_date(r[3])) for r in market]
    if len(set(keys)) != len(keys):
        raise ValueError('Duplicate index/date in raw market file')
    return events, sorted(date_map), market, legacy, excluded


def plot_results(summary, legacy, windows, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    styles = {'index': ('Total return', '#228b22', '^'), 'overnight': ('Overnight return', '#2455d6', 'o'), 'intraday': ('Intraday return', '#ee9900', 's')}
    days = list(range(-7, 8))
    records = [r for r in summary if r['date_mode']=='legacy']
    for cumulative, filename in [(False, '01_return_trends.png'), (True, '02_cumulative_wealth.png')]:
        fig, ax = plt.subplots(figsize=(11, 5.8), layout='constrained')
        for field in ['overnight','intraday','index']:
            label, color, marker = styles[field]
            key = field+('_wealth' if cumulative else '_mean')
            ax.plot(days,[float(r[key]) for r in records],color=color,marker=marker,label=label,linewidth=1.8)
        ax.axvline(0,color='gray',linestyle='--',linewidth=1)
        ax.axhline(1 if cumulative else 0,color='gray',linewidth=.7)
        ax.set(xlabel='Relative trading day',ylabel='Cumulative wealth (initial value = 1)' if cumulative else 'Mean observed return',
               title='Chinese policy events: legacy cumulative-wealth reproduction' if cumulative else 'Chinese policy events: mean-return reproduction',xticks=days)
        if not cumulative:
            ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=2))
        ax.grid(alpha=.2); ax.legend()
        fig.get_layout_engine().set(rect=(0,.07,1,.89))
        fig.text(.5,.025,'Historical source data | 157 source records retained | Legacy event-date convention | Descriptive, not causal',ha='center',fontsize=9)
        fig.savefig(output/filename,dpi=180,bbox_inches='tight');plt.close(fig)
    fig, axes = plt.subplots(3,1,figsize=(11,9),sharex=True,layout='constrained')
    ids = sorted({r['event_id'] for r in windows})
    for ax, field in zip(axes,FIELDS):
        original = [statistics.mean(legacy[e,d,field] for e in ids) for d in days]
        new = [float(r[field+'_mean']) for r in records]
        ax.plot(days,original,color='black',linewidth=2,label='Original Excel mean')
        ax.plot(days,new,color=styles[field][1],linestyle='--',marker='o',markersize=3,label='MySQL reproduction')
        ax.set_ylabel(styles[field][0]);ax.yaxis.set_major_formatter(PercentFormatter(1));ax.grid(alpha=.2);ax.legend(fontsize=8)
    axes[0].set_title('Original Excel versus MySQL: daily means overlap')
    axes[-1].set(xlabel='Relative trading day',xticks=days)
    fig.savefig(output/'03_original_vs_sql.png',dpi=180);plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=3306)
    p.add_argument('--user',default='root');p.add_argument('--socket')
    p.add_argument('--no-password',action='store_true',help='Only for a disposable local test instance')
    args = p.parse_args()
    output = ROOT/'outputs';output.mkdir(exist_ok=True)
    events, mappings, market, legacy, excluded = load_inputs()
    print(f'Sources: {len(events)} events; {len(market)} daily market rows')
    conn_args = dict(user=args.user,password='' if args.no_password else getpass('MySQL password (hidden): '),connection_timeout=15)
    if args.socket: conn_args['unix_socket']=args.socket
    else: conn_args.update(host=args.host,port=args.port)
    conn = mysql.connector.connect(**conn_args)
    try:
        cur = conn.cursor()
        execute_file(cur,ROOT/'sql/01_schema.sql')
        tables = {'raw_events': events, 'legacy_dates': mappings, 'raw_returns': market}
        for table, values in tables.items():
            cur.execute(f'SELECT * FROM {table} ORDER BY 1');existing=cur.fetchall()
            if existing:
                if existing != values:
                    raise ValueError(f'{table} already contains different data. No overwrite; use a fresh reproduction database.')
            else:
                cur.executemany(f'INSERT INTO {table} VALUES ({",".join(["%s"]*len(values[0]))})',values)
        conn.commit()
        execute_file(cur,ROOT/'sql/02_clean_and_match.sql')
        cur.execute('SELECT VERSION()'); version=cur.fetchone()[0]
        dcur=conn.cursor(dictionary=True)
        dcur.execute('SELECT * FROM event_windows ORDER BY date_mode,event_id,relative_day');windows=dcur.fetchall()
        dcur.execute('SELECT * FROM legacy_cumulative ORDER BY date_mode,relative_day');summary=dcur.fetchall()
    finally:
        conn.close()
    write_csv(output/'event_windows.csv',windows)
    write_csv(output/'daily_summary.csv',summary)
    differences=[]; comparisons=[]; independent=[]
    sorted_market=sorted([r for r in market if r[2]=='000001'],key=lambda r:parse_date(r[3]))
    dates=[parse_date(r[3]) for r in sorted_market]
    mapping={r[0]:r[1] for r in mappings}; event_map={e[0]:e for e in events}
    for r in windows:
        eid,day,mode=r['event_id'],r['relative_day'],r['date_mode']
        event_date=mapping[eid] if mode=='legacy' else parse_date(event_map[eid][4])
        anchor=bisect.bisect_left(dates,event_date); target=anchor+day
        if anchor>=len(dates) or not 0<=target<len(dates):
            raise ValueError('Unexpected incomplete Python window')
        mr=sorted_market[target]
        if r['event_date']!=event_date or r['anchor_trade_date']!=dates[anchor] or r['trade_date']!=dates[target] or r['return_id']!=mr[0]:
            independent.append({'event_id':eid,'day':day,'mode':mode,'field':'date_or_id'})
        for field,pos,scale in [('index',4,100),('overnight',5,1),('intraday',6,1)]:
            expected=float(mr[pos])/scale; actual=float(r[field+'_return'])
            if abs(expected-actual)>TOL: independent.append({'event_id':eid,'day':day,'mode':mode,'field':field})
            if mode=='legacy':
                ref=legacy[eid,day,field]; delta=actual-ref
                record=dict(event_id=eid,relative_day=day,return_type=field,legacy_value=ref,sql_value=actual,difference=delta)
                comparisons.append(record)
                if abs(delta)>TOL:differences.append(record)
    write_csv(output/'legacy_cell_comparison.csv',comparisons)
    write_csv(output/'legacy_mismatches.csv',differences,list(comparisons[0]))
    write_csv(output/'independent_mismatches.csv',independent,['event_id','day','mode','field'])
    date_changes=[dict(event_id=e[0],event_name=e[3],source_date=parse_date(e[4]),legacy_date=mapping[e[0]],reason='Explicit legacy reproduction date; historical date not adjudicated') for e in events if parse_date(e[4])!=mapping[e[0]]]
    write_csv(output/'date_differences.csv',date_changes,['event_id','event_name','source_date','legacy_date','reason'])
    write_csv(output/'event_identity_mapping.csv',[
        dict(event_id=e[0],source_row=e[1],event_type=e[2],event_name=e[3],source_event_date=parse_date(e[4]),
             legacy_event_date=mapping[e[0]],reference_row=next(m[2] for m in mappings if m[0]==e[0])) for e in events])
    sensitivity=[]
    for day in range(-7,8):
        a=next(s for s in summary if s['date_mode']=='legacy' and s['relative_day']==day)
        b=next(s for s in summary if s['date_mode']=='source' and s['relative_day']==day)
        for field in FIELDS:
            sensitivity.append(dict(relative_day=day,return_type=field,legacy_mean=float(a[field+'_mean']),
                source_mean=float(b[field+'_mean']),mean_difference=float(b[field+'_mean'])-float(a[field+'_mean']),
                legacy_wealth=float(a[field+'_wealth']),source_wealth=float(b[field+'_wealth'])))
    write_csv(output/'date_sensitivity.csv',sensitivity)
    means=[];stats=[]
    for s in summary:
        for field in FIELDS:
            values=[float(r[field+'_return']) for r in windows if r['date_mode']==s['date_mode'] and r['relative_day']==s['relative_day']]
            avg=statistics.mean(values)
            assert abs(avg-float(s[field+'_mean']))<TOL
            t,pvalue=ttest_1samp(values,0)
            stats.append(dict(date_mode=s['date_mode'],relative_day=s['relative_day'],return_type=field,n=len(values),mean_return=avg,t_statistic=float(t),p_value_unadjusted=float(pvalue),test='Two-sided naive one-sample t-test vs zero; overlapping windows / duplicates not corrected'))
            if s['date_mode']=='legacy':
                old=statistics.mean(legacy[e[0],s['relative_day'],field] for e in events)
                means.append(dict(relative_day=s['relative_day'],return_type=field,legacy_mean=old,sql_mean=float(s[field+'_mean']),difference=float(s[field+'_mean'])-old))
    write_csv(output/'mean_comparison.csv',means);write_csv(output/'daily_naive_ttests.csv',stats)
    cumulative=[]
    for field in FIELDS:
        wealth=1.0
        for s in [x for x in summary if x['date_mode']=='legacy']:
            wealth*=1+statistics.mean(legacy[e[0],s['relative_day'],field] for e in events)
            cumulative.append(dict(relative_day=s['relative_day'],return_type=field,legacy_wealth=wealth,sql_wealth=float(s[field+'_wealth']),difference=float(s[field+'_wealth'])-wealth))
    write_csv(output/'cumulative_comparison.csv',cumulative)
    keys=[(r['date_mode'],r['event_id'],r['relative_day']) for r in windows]
    checks=dict(row_count=len(windows)==len(events)*15*2,unique_keys=len(set(keys))==len(keys),
        complete_windows=all(r['match_status']=='matched' for r in windows),independent_python=not independent,
        legacy_returns=not differences,legacy_means=all(abs(r['difference'])<TOL for r in means),
        legacy_cumulative=all(abs(r['difference'])<TOL for r in cumulative))
    report=dict(status='PASS' if all(checks.values()) else 'FAIL',generated_utc=datetime.now(timezone.utc).isoformat(),
        mysql_version=version,events=len(events),market_rows=len(market),rows_per_date_mode=len(events)*15,
        return_cells_compared=len(comparisons),absolute_tolerance=TOL,legacy_cell_mismatches=len(differences),
        max_return_error=max(abs(r['difference']) for r in comparisons),max_mean_error=max(abs(r['difference']) for r in means),
        max_wealth_error=max(abs(r['difference']) for r in cumulative),checks=checks,
        date_overrides=date_changes,excluded_reference_rows=excluded,
        anchor_counts={mode:{label:sum(r['relative_day']==0 and r['date_mode']==mode and ((r['event_date']==r['anchor_trade_date']) == (label=='same_day')) for r in windows) for label in ['same_day','shifted_forward']} for mode in ['legacy','source']})
    (output/'validation_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str))
    if report['status']!='PASS':
        raise RuntimeError('Validation failed; inspect outputs. Figures were not regenerated.')
    plot_results(summary,legacy,windows,output)
    lines=['# new sql：复现结果','',f"验证：{report['status']}。实际引擎：MySQL {version}。",
        f'157 条事件记录，6543 个日度观测，每个日期版本 2355 行窗口。',
        f"逐项比较旧表的 {len(comparisons)} 个收益值，不一致数 {len(differences)}，容差 {TOL}。",
        f"最大收益误差 {report['max_return_error']:.3g}；最大均值误差 {report['max_mean_error']:.3g}；最大累计净值误差 {report['max_wealth_error']:.3g}。",'',
        '| 收益类型 | 原版口径 T+7 累计净值 | 对应净收益 |','|---|---:|---:|']
    last=next(s for s in summary if s['date_mode']=='legacy' and s['relative_day']==7)
    for field,label in [('index','全天'),('overnight','隔夜'),('intraday','日内')]:
        v=float(last[field+'_wealth']);lines.append(f'| {label} | {v:.9f} | {(v-1)*100:.6f}% |')
    lines+=['','## 图表','- 01_return_trends.png：三类每日平均收益，对应原 return_trends.png。',
        '- 02_cumulative_wealth.png：先平均再复利的净值，对应原 cumulative_returns.png。',
        '- 03_original_vs_sql.png：旧表与 SQL 的均值叠加核对图。','',
        '## 差异与范围','原版复现采用旧收益表的 2012-11-08；原事件总表采用 2012-11-15。两版都运行并保留，未裁定哪一天最符合政策发布时间。',
        '旧全天收益表第159行是均值汇总行，不作为第158条事件；其值与157条记录的均值一致，因此剔除它不改变旧均值图。',
        '重复候选源记录保留。收益是观察到的指数收益，不是经模型扣除正常收益的 AAR/CAR。',
        't检验作为重新计算的探索性结果，未核对旧版所有显著性表；未处理事件重叠、重复记录和多重检验，不能作为因果结论。',
        '本次范围：中国政策和三类指数收益。未复现FOMC、行业异质性或整个poster。']
    (output/'复现结果.md').write_text('\n'.join(lines)+'\n')
    (ROOT/'STATUS.md').write_text('# new sql\n\n已完成本地 MySQL 复现与 Python 验证。详见 outputs/复现结果.md。\n未修改原数据库、原Excel或GitHub仓库。\n')
    print(json.dumps(report,ensure_ascii=False,indent=2,default=str))


if __name__=='__main__':
    main()
