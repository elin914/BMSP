"""원고 표 (v3, 기본 평가 = mix). 최고해(BKS)는 원고에 보고하는 모든 실행(v3 + 평가와 무관한 v2 결과) 중 최선.

    python model/paper_tables.py [--out docs/paper_tables.md]

표 4: 실험 1 (1단계 평가 방식), 표 5: 실험 3 (내부 대안), 표 7: 문헌 방법과 시간 맞춤 비교.
각 표 뒤에 Friedman / Wilcoxon(Holm) 검정과 크기별 승/무/패를 붙인다. 없는 파일은 건너뛴다.
"""
import argparse
import os

import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIG = 10 ** 6
KEY = ['n', 'f', 'problem']

# (파일, 쓸 방법, 이름 바꾸기, 실험)
SOURCES = [
    ('results/v3/exp1_mix.csv', ['prop'], {'prop': 'mix'}, 'exp1'),
    ('results/v2/exp1.csv', ['prop', 'sur_relaxed', 'sur_due_dev'],
     {'prop': 'rcbs', 'sur_relaxed': 'relaxed', 'sur_due_dev': 'due_dev'}, 'exp1'),
    ('results/v3/exp3_a.csv', ['prop'], None, 'exp3'),
    # top-5 기본 설정 = 후보마다 10초(동시 실행 가정, 실험 2b). exp3_a.csv의 prop_top5(10초를 5개에 나눔)는 원고에 쓰지 않음
    ('results/v3/exp3_top5p.csv', ['prop_top5p'], {'prop_top5p': 'prop_top5'}, 'exp3'),
    ('results/v3/exp3_b.csv', ['gaga', 'sima_cp', 'tabu_cp'], None, 'exp3'),
    ('results/v3/exp3_eq_sa.csv', ['sima_eq'], None, 'exp3'),
    ('results/v3/exp3_eq_ts.csv', ['tabu_eq'], None, 'exp3'),
    ('results/v2/exp3.csv', ['edd_cp', 'sst_cp', 'la_cp'], None, 'exp3'),
    ('results/v3/alns_a.csv', ['alns_cp'], None, 'ext'),
    ('results/v3/alns_b.csv', ['alns_cp'], None, 'ext'),
    ('results/v3/timematch.csv', ['prop_t120', 'alns_t120'], None, 'ext'),
    ('results/v2/ext_batc.csv', ['batc', 'batc_cp'], None, 'ext'),
    ('results/v2/ext.csv', ['cpsat120'], None, 'ext'),
    ('results/v3/supp.csv', ['prop_gbff', 'rkga_b30k', 'brkga_b30k', 'obrkga_b30k'], None, 'supp'),
]

LABELS = {
    'mix': 'Mid-point of RCBS and bound (proposed)', 'rcbs': 'RCBS schedule', 'relaxed': 'Relaxed bound',
    'due_dev': 'Due-date dispersion',
    'prop_top5': 'Framework, top-5', 'prop': 'Framework, top-1', 'gaga': 'GA–GA (no CP)',
    'sima_cp': 'SA + CP', 'tabu_cp': 'Tabu search + CP', 'sima_eq': 'SA + CP, equal budget',
    'tabu_eq': 'Tabu search + CP, equal budget', 'la_cp': 'Largest area + CP', 'edd_cp': 'EDD + CP',
    'sst_cp': 'Smallest slack + CP',
    'batc': 'BATC dispatching', 'batc_cp': 'BATC + CP', 'alns_cp': 'ALNS + CP, same budget',
    'alns_t120': 'ALNS + CP, 120 s', 'cpsat120': 'CP-SAT model, 120 s', 'prop_t120': 'Framework, 120 s',
}


def load(root):
    frames = []
    for path, methods, rename, exp in SOURCES:
        p = os.path.join(root, path)
        if not os.path.exists(p):
            continue
        d = pd.read_csv(p, encoding='utf-8-sig')
        d = d[d['method'].isin(methods) & d['et'].notna()].copy()
        d['valid'] = d['valid'].astype(str).str.lower() == 'true'
        if rename:
            d['method'] = d['method'].replace(rename)
        d['exp'] = exp
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d = _top5_time(d)
    d['score'] = d['bins'] * BIG + d['et']
    ok = d[d['valid']]
    best = ok.loc[ok.groupby(KEY)['score'].idxmin(), KEY + ['bins', 'et']].rename(
        columns={'bins': 'bks_bins', 'et': 'bks_et'})
    d = d.merge(best, on=KEY)
    d['dbins'] = d['bins'] - d['bks_bins']
    d['hit'] = d['dbins'] == 0
    d['rpd'] = np.where(d['hit'], (d['et'] - d['bks_et']) / d['bks_et'].clip(lower=1) * 100, np.nan)
    return d


def _top5_time(d):
    """top-5(exp3_top5p)의 1단계는 같은 seed의 top-1 실행과 같은 계산이다(같은 묶음·같은 평가값, 확인함).
    top-5는 더 느린 기계에서 다시 돌렸으므로, 시간은 top-1 실행의 1단계 시간 + top-5의 2단계 벽시계 시간
    (후보 추출 + 가장 긴 CP)으로 보고한다. 측정값 그대로의 시간은 total_time_measured에 남긴다."""
    key = KEY + ['seed']
    t1 = d[(d.method == 'prop') & (d.exp == 'exp3')][key + ['P1_time', 'P1_fitness']]
    is5 = (d.method == 'prop_top5') & (d.exp == 'exp3')
    if not is5.any() or t1.empty:
        return d
    m = d[is5].merge(t1, on=key, how='left', suffixes=('', '_t1'))
    same = (m['P1_fitness'] == m['P1_fitness_t1']).to_numpy()
    if not same.all():
        print(f'경고: top-5 실행 {int((~same).sum())}개의 1단계 결과가 top-1과 다름 -> 측정 시간 그대로 사용')
    new_time = np.where(same, m['P1_time_t1'] + m['p2_time'], m['total_time'])
    d['total_time_measured'] = d['total_time']
    d.loc[is5, 'total_time'] = new_time
    return d


def table_by_n(d, methods):
    """작업 수별(패밀리 합침) ΔB / hit / RPD / time"""
    rows = []
    for m in [m for m in methods if m in set(d.method)]:
        r = [LABELS.get(m, m)]
        for n in (30, 60, 120):
            x = d[(d.method == m) & (d.n == n)]
            if not len(x):
                r += ['', '', '', '']
                continue
            rpd = x['rpd'].mean()
            r += [f'{x.dbins.mean():.2f}', f'{100 * x.hit.mean():.0f}', '–' if np.isnan(rpd) else f'{rpd:.1f}',
                  f'{x.total_time.mean():.0f}']
        rows.append(r)
    head = '| Method | ' + ' | '.join(f'{n} jobs: $\\Delta B$ | hit | RPD | time' for n in (30, 60, 120)) + ' |'
    sep = '|---' * 13 + '|'
    return '\n'.join([head, sep] + ['| ' + ' | '.join(r) + ' |' for r in rows])


def table_by_size(d, methods):
    """크기(n×f)별 RPD (hit %)"""
    sizes = sorted(d.groupby(['n', 'f']).groups)
    rows = []
    for m in [m for m in methods if m in set(d.method)]:
        r = [LABELS.get(m, m)]
        for n, f in sizes:
            x = d[(d.method == m) & (d.n == n) & (d.f == f)]
            rpd = x['rpd'].mean()
            r.append(('–' if np.isnan(rpd) else f'{rpd:.1f}') + f' ({100 * x.hit.mean():.0f})')
        rows.append(r)
    head = '| Evaluation | ' + ' | '.join(f'{n} × {f}' for n, f in sizes) + ' |'
    sep = '|---' * (len(sizes) + 1) + '|'
    return '\n'.join([head, sep] + ['| ' + ' | '.join(r) + ' |' for r in rows])


def tests(d, ref, methods):
    per = d[d.method.isin(methods)].groupby(KEY + ['method'])['score'].mean().unstack('method').dropna()
    if ref not in per or not len(per):
        return f'- ({ref}: no data yet)'
    out = []
    if per.shape[1] >= 3:
        stat, p = stats.friedmanchisquare(*[per[c] for c in per.columns])
        ranks = per.rank(axis=1).mean().sort_values()
        out.append(f'- Friedman: chi2 = {stat:.1f}, p = {p:.2g}, instances = {per.shape[0]}; mean ranks: '
                   + ', '.join(f'{m} {r:.2f}' for m, r in ranks.items()))
    rows = []
    for c in per.columns:
        if c == ref:
            continue
        diff = per[c] - per[ref]
        p = stats.wilcoxon(per[ref], per[c]).pvalue if (diff != 0).any() else 1.0
        rows.append([c, int((diff > 0).sum()), int((diff == 0).sum()), int((diff < 0).sum()), p])
    order = sorted(range(len(rows)), key=lambda i: rows[i][4])
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(rows) - rank) * rows[i][4]))
        rows[i].append(running)
    for c, better, same, worse, p, ph in rows:
        out.append(f'- {ref} vs {c}: better {better}, equal {same}, worse {worse}; Wilcoxon p = {p:.2g}, Holm {ph:.2g}')
    # 크기별 승/무/패
    lines = ['', f'| {ref} vs | 30 jobs | 60 jobs | 120 jobs |', '|---|---|---|---|']
    for c in per.columns:
        if c == ref:
            continue
        cells = []
        for n in (30, 60, 120):
            q = per.loc[n] if n in per.index.get_level_values('n') else None
            if q is None:
                cells.append('')
                continue
            cells.append(f'{(q[ref] < q[c]).sum()}/{(q[ref] == q[c]).sum()}/{(q[ref] > q[c]).sum()}')
        lines.append(f'| {c} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(out + lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=None)
    parser.add_argument('--root', default=ROOT)
    args = parser.parse_args()
    d = load(args.root)
    counts = d.groupby('method').agg(runs=('seed', 'size'), valid=('valid', 'sum'))
    out = ['# Paper tables (v3, mix)', '', 'Runs per method (valid / total): '
           + ', '.join(f'{m} {int(r.valid)}/{int(r.runs)}' for m, r in counts.iterrows()), '']

    e1 = d[d.exp == 'exp1']
    e1_methods = ['mix', 'rcbs', 'relaxed', 'due_dev']
    out += ['## Table 4. Experiment 1: mean E/T RPD (% of runs reaching the BKS number of batches)', '',
            table_by_size(e1, e1_methods), '', tests(e1, 'mix', e1_methods), '']

    e3_methods = ['prop_top5', 'prop', 'gaga', 'sima_cp', 'tabu_cp', 'sima_eq', 'tabu_eq', 'la_cp', 'edd_cp',
                  'sst_cp']
    e3 = d[d.method.isin(e3_methods) & (d.exp == 'exp3')]
    out += ['## Table 5. Experiment 3: alternative configurations', '', table_by_n(e3, e3_methods), '',
            tests(e3, 'prop_top5', e3_methods), '']

    lit_methods = ['prop_top5', 'prop_t120', 'alns_cp', 'alns_t120', 'cpsat120', 'batc_cp', 'batc']
    lit = d[d.method.isin(lit_methods)]
    out += ['## Table 7. Methods from the literature', '', table_by_n(lit, lit_methods), '',
            '### Framework (top-5) vs literature methods', '',
            tests(lit, 'prop_top5', ['prop_top5', 'alns_cp', 'cpsat120', 'batc_cp']), '',
            '### Time-matched (120 s in total)', '',
            tests(lit, 'prop_t120', ['prop_t120', 'alns_t120', 'cpsat120']), '']
    text = '\n'.join(out)
    print(text)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')


if __name__ == '__main__':
    main()
