"""Descriptive means and mean per-event compounded paths; optional naive t-tests.

These are observed returns, NOT abnormal returns. Overlapping event windows and
unresolved duplicate candidates invalidate an automatic independence assumption.
"""
import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import warnings


def summarize(rows, naive_tests=False):
    groups = defaultdict(dict)
    for row in rows:
        key, offset = str(row['event_id']), int(row['relative_day'])
        if offset in groups[key]:
            raise ValueError(f'Duplicate event/offset: {key}, {offset}')
        value = float(row['index_return'])
        if not math.isfinite(value) or value < -1:
            raise ValueError('Missing or invalid return')
        groups[key][offset] = value
    if not groups or any(set(g) != set(range(-7, 8)) for g in groups.values()):
        raise ValueError('Every event must have all 15 offsets; missing values are not zero-filled')
    wealth = {key: 1.0 for key in groups}
    result = []
    for day in range(-7, 8):
        values = [g[day] for g in groups.values()]
        for key, g in groups.items():
            wealth[key] *= 1 + g[day]
        out = dict(relative_day=day, source_record_count=len(values),
                   mean_return=sum(values)/len(values),
                   mean_compounded_return=sum(wealth.values())/len(wealth)-1)
        if naive_tests:
            from scipy.stats import ttest_1samp
            # Undefined sample variance is reported as missing, never p=0.
            if len(values) < 2 or len(set(values)) == 1:
                t, prob = None, None
            else:
                t, prob = map(float, ttest_1samp(values, 0))
            out.update(naive_t_stat=t, naive_p_value_uncorrected=prob)
        result.append(out)
    return result


def plot_summary(summary, target, synthetic):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    days = [r['relative_day'] for r in summary]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, field, title in zip(axes, ['mean_return', 'mean_compounded_return'],
                              ['Mean observed return', 'Mean compounded return from day -7']):
        ax.plot(days, [r[field] for r in summary], color='#176b87', marker='o', markersize=4)
        ax.axhline(0, color='#888888', lw=.7)
        ax.axvline(0, color='#b45b38', ls='--', lw=1)
        ax.set(title=title, xlabel='Relative trading day')
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_xticks([-7, -5, -3, 0, 3, 5, 7])
        ax.grid(alpha=.15)
    label = 'SYNTHETIC DEMO — not historical market evidence' if synthetic else 'Exploratory observed returns — not causal evidence'
    fig.suptitle(label, fontsize=13)
    fig.text(.5,.02,'Duplicate source records retained; cumulative path compounds each event before averaging.',ha='center',fontsize=9)
    fig.tight_layout(rect=[0,.06,1,.92])
    fig.savefig(target, dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--synthetic', action='store_true')
    p.add_argument('--naive-tests', action='store_true')
    args = p.parse_args()
    with args.input.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    summary = summarize(rows, args.naive_tests)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir/'return_summary.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    plot_summary(summary,args.output_dir/'return_summary.png',args.synthetic)
    report = dict(dataset='synthetic' if args.synthetic else 'user-supplied',
        source_records=len({r['event_id'] for r in rows}), window_rows=len(rows),
        duplicate_candidate_records=len({r['event_id'] for r in rows if int(r.get('same_type_date_count',1))>1}),
        naive_tests_requested=args.naive_tests,
        limitations=['Observed returns, not abnormal returns.',
            'Duplicates retained; event windows may overlap. No independence claim.',
            'Optional t-tests are unadjusted teaching diagnostics, not policy-effect evidence.'])
    (args.output_dir/'analysis_notes.json').write_text(json.dumps(report,indent=2))
    print(f'Analysis saved: {args.output_dir}; unadjusted tests={args.naive_tests}')
