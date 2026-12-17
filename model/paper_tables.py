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

# 같은 환경 재실행(D36): results/v3e/p0~p4. (파일 패턴, 쓸 방법, 이름 바꾸기, 실험, seed 제한)
SOURCES_V3E = [
    ('results/v3e/p*/exp1.csv', ['prop', 'sur_rcbs', 'sur_relaxed', 'sur_due_dev'],
     {'prop': 'mix', 'sur_rcbs': 'rcbs', 'sur_relaxed': 'relaxed', 'sur_due_dev': 'due_dev'}, 'exp1', None),
    ('results/v3e/p*/exp1.csv', ['prop'], None, 'exp3', [42, 43, 44]),   # 실험 3의 top-1 = 실험 1 mix의 seed 42~44
    ('results/v3e/p*/exp3.csv', ['prop_top5p', 'gaga', 'sima_cp', 'tabu_cp', 'sima_eq', 'tabu_eq'],
     {'prop_top5p': 'prop_top5'}, 'exp3', None),
    ('results/v3e/p*/rules.csv', ['edd_cp', 'sst_cp', 'la_cp'], None, 'exp3', None),
    ('results/v3e/p*/alns.csv', ['alns_cp'], None, 'ext', None),
    ('results/v3e/p*/ext.csv', ['batc', 'batc_cp', 'cpsat120'], None, 'ext', None),
    ('results/v3e/p*/timematch.csv', ['prop_t120', 'alns_t120'], None, 'ext', None),
    ('results/v3e/p*/supp.csv', ['prop_gbff', 'rkga_b30k', 'brkga_b30k', 'obrkga_b30k'], None, 'supp', None),
]

LABELS = {
    'mix': 'Mid-point of RCBS and bound (proposed)', 'rcbs': 'RCBS schedule', 'relaxed': 'Relaxed bound',
    'due_dev': 'Due-date dispersion',
    'prop_top5': 'Framework, top-5', 'prop': 'Framework, top-1', 'gaga': 'GA–GA (no CP)',
    'sima_cp': 'SA + CP', 'tabu_cp': 'Tabu search + CP', 'sima_eq': 'SA + CP, equal budget',
    'tabu_eq': 'Tabu search + CP, equal budget', 'la_cp': 'Largest area + CP', 'edd_cp': 'EDD + CP',
    'sst_cp': 'Smallest slack + CP',
    'batc': 'BATC dispatching', 'batc_cp': 'BATC + CP', 'alns_cp': 'ALNS + CP, equal budget',
    'alns_t120': 'ALNS + CP, 120 s', 'cpsat120': 'CP-SAT model, 120 s', 'prop_t120': 'Framework, 120 s ($k \\le 50$)',
    'hbff': 'HBFF packing', 'prop_gbff': 'Space-first packing', 'brkga_b30k': 'BRKGA, random start',
    'obrkga_b30k': 'OBRKGA (framework start)', 'rkga_b30k': 'RKGA',
}


def load(root, same_env=False):
    """same_env: D36 재실행 결과(results/v3e)만 쓴다. 모든 실행이 같은 종류의 기계라 top-5 시간은 측정값 그대로."""
    import glob
    frames = []
    sources = SOURCES_V3E if same_env else [(*s, None) for s in SOURCES]
    for pattern, methods, rename, exp, seeds in sources:
        for p in sorted(glob.glob(os.path.join(root, pattern))):
            d = pd.read_csv(p, encoding='utf-8-sig')
            # CP-SAT은 시간 안에 해를 못 찾으면 et가 비어 있다: 실패로 남겨 둔다(배치 수 미달로 세고, 검정에서는 최악)
            d = d[d['method'].isin(methods) & (d['et'].notna() | (d['method'] == 'cpsat120'))].copy()
            if seeds is not None:
                d = d[d['seed'].isin(seeds)]
            d['valid'] = d['valid'].astype(str).str.lower() == 'true'
            if rename:
                d['method'] = d['method'].replace(rename)
            d['exp'] = exp
            frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    if not same_env:
        d = _top5_time(d)
    d['score'] = (d['bins'] * BIG + d['et']).fillna(float(BIG) ** 2)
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


def pairwise(d, ref, methods):
    """ref 대 각 방법: 인스턴스 평균(배치 수 우선, 그다음 E/T) 기준 ref가 나은/같은/나쁜 인스턴스 수, Wilcoxon p, Holm 보정 p"""
    per = d[d.method.isin(methods)].groupby(KEY + ['method'])['score'].mean().unstack('method').dropna()
    rows = []
    for c in [m for m in methods if m != ref and m in per]:
        diff = per[c] - per[ref]
        p = stats.wilcoxon(per[ref], per[c]).pvalue if (diff != 0).any() else 1.0
        rows.append([c, int((diff > 0).sum()), int((diff == 0).sum()), int((diff < 0).sum()), p])
    order = sorted(range(len(rows)), key=lambda i: rows[i][4])
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(rows) - rank) * rows[i][4]))
        rows[i].append(running)
    for r in rows:   # 부호 검정 (동률 제외, 보정 없음): 크기와 무관하게 나은/나쁜 인스턴스 수만 본다
        w, l = r[1], r[3]
        r.append(stats.binomtest(w, w + l, 0.5).pvalue if w + l else 1.0)
    return rows


def friedman(d, methods):
    per = d[d.method.isin(methods)].groupby(KEY + ['method'])['score'].mean().unstack('method').dropna()
    stat, p = stats.friedmanchisquare(*[per[c] for c in per.columns])
    ranks = per.rank(axis=1).mean().sort_values()
    return stat, p, per.shape[0], ranks


def _p(p):
    return '< 0.001' if p < 0.001 else f'{p:.3f}'


def appendix(d, root, same_env=False):
    """부록 표 A1(쌍별 비교)과 A2(Friedman). 본문 검정값은 모두 여기로."""
    lab = lambda m: LABELS.get(m, m)
    e1 = d[d.exp == 'exp1']
    e3 = d[d.exp == 'exp3']
    lit = d[d.method.isin(['prop_top5', 'prop_t120', 'alns_cp', 'alns_t120', 'cpsat120', 'batc_cp'])]
    top1_alns = d[d.method.isin(['prop', 'alns_cp']) & d.exp.isin(['exp3', 'ext'])]
    sp = d[((d.exp == 'exp3') & (d.method == 'prop')) | (d.method == 'prop_gbff')].copy()
    sp['method'] = sp['method'].replace({'prop': 'hbff'})
    ga = d[d.method.isin(['rkga_b30k', 'brkga_b30k', 'obrkga_b30k'])]
    blocks = [
        ('Experiment 1 (Table 4)', e1, 'mix', ['mix', 'rcbs', 'relaxed', 'due_dev']),
        ('Experiment 3 (Table 5)', e3, 'prop_top5', ['prop_top5', 'prop', 'sima_eq', 'tabu_eq', 'sima_cp', 'tabu_cp',
                                                    'gaga', 'la_cp', 'edd_cp', 'sst_cp']),
        ('Experiment 3 (Table 5)', e3, 'prop', ['prop', 'gaga', 'sima_eq', 'tabu_eq']),
        ('Literature (Table 7)', lit, 'prop_top5', ['prop_top5', 'alns_cp', 'cpsat120', 'batc_cp']),
        ('Literature (Table 7)', top1_alns, 'prop', ['prop', 'alns_cp']),
        ('Literature, 120 s (Table 7)', lit, 'prop_t120', ['prop_t120', 'alns_t120', 'cpsat120']),
        ('Components (Section 5.8)', sp, 'hbff', ['hbff', 'prop_gbff']),
        ('Components (Section 5.8)', ga, 'brkga_b30k', ['brkga_b30k', 'obrkga_b30k', 'rkga_b30k']),
    ]
    out = ['## Table A1. Pairwise comparisons on the 30 instance means', '',
           '| Experiment | Method | Compared with | Better | Equal | Worse | Wilcoxon $p$ (Holm) | Sign test $p$ |',
           '|---|---|---|---|---|---|---|---|']
    for i, (name, dd, ref, methods) in enumerate(blocks):
        for c, better, same, worse, p, ph, ps in pairwise(dd, ref, methods):
            out.append(f'| {name} | {lab(ref)} | {lab(c)} | {better} | {same} | {worse} | {_p(ph)} | {_p(ps)} |')
        # 실험 2b(실험 1 다음): 같은 seed의 실행 쌍 (top-5 10초씩 vs top-1 10초), 인스턴스 평균
        import glob
        paths = sorted(glob.glob(os.path.join(root, 'results/v3e/p*/exp2b_cp.csv' if same_env
                                              else 'results/v3/exp2b_cp.csv')))
        if i == 0 and paths:
            b = pd.concat([pd.read_csv(x, encoding='utf-8-sig') for x in paths]).drop_duplicates(
                ['n', 'f', 'problem', 'seed'])
            per = b.groupby(KEY)[['k1', 'top5']].mean()
            diff = per.k1 - per.top5
            p = stats.wilcoxon(per.top5, per.k1).pvalue
            w, l = int((diff > 0).sum()), int((diff < 0).sum())
            out.append(f'| Experiment 2b (Section 5.4) | Five best groupings, 10 s each | Best grouping, 10 s | '
                       f'{w} | {int((diff == 0).sum())} | {l} | {_p(p)} | {_p(stats.binomtest(w, w + l, 0.5).pvalue)} |')
    out += ['', 'Better / equal / worse: number of instances on which the method in the second column has a '
            'lexicographically better / equal / worse mean solution than the method in the third column. '
            'Two-sided Wilcoxon signed-rank tests on the instance means of the lexicographic score, with the Holm adjustment '
            'within each block of rows that share the experiment and the method in the second column. '
            'The two-sided sign test uses only the numbers of better and worse instances and is not adjusted.', '',
            '## Table A2. Friedman tests on the 30 instance means', '',
            '| Experiment | Methods | $\\chi^2$ | $p$ | Mean ranks |', '|---|---|---|---|---|']
    fr = [('Experiment 1 (Table 4)', e1, ['mix', 'rcbs', 'relaxed', 'due_dev']),
          ('Experiment 3 (Table 5)', e3, ['prop_top5', 'prop', 'gaga', 'sima_cp', 'tabu_cp', 'sima_eq', 'tabu_eq', 'la_cp',
                                'edd_cp', 'sst_cp']),
          ('Literature (Table 7)', lit, ['prop_top5', 'alns_cp', 'cpsat120', 'batc_cp']),
          ('Literature, 120 s (Table 7)', lit, ['prop_t120', 'alns_t120', 'cpsat120']),
          ('Components (Section 5.8)', ga, ['brkga_b30k', 'obrkga_b30k', 'rkga_b30k'])]
    for name, dd, methods in fr:
        stat, p, k, ranks = friedman(dd, methods)
        out.append(f'| {name} | {len(methods)} | {stat:.1f} | {_p(p)} | '
                   + '; '.join(f'{lab(m)} {r:.2f}' for m, r in ranks.items()) + ' |')
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=None)
    parser.add_argument('--root', default=ROOT)
    parser.add_argument('--same-env', action='store_true', help='D36 재실행 결과(results/v3e)만 사용')
    args = parser.parse_args()
    d = load(args.root, args.same_env)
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
    out += [appendix(d, args.root, args.same_env), '']
    text = '\n'.join(out)
    print(text)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')


if __name__ == '__main__':
    main()
