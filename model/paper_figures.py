"""원고용 그림 (PNG). 결과 CSV가 갱신되면 다시 실행한다. 출력은 drafts/figures/ (저장소에 올리지 않음).

    python model/paper_figures.py
"""
import glob
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'drafts', 'figures')
SERIES = ['#257de0', '#f47230', '#00b894', '#f2a600']   # 범주형 1~4번 (검증된 순서)
TEXT, MUTED, GRID = '#191919', '#666666', '#e5e5e5'

plt.rcParams.update({'font.size': 9, 'axes.edgecolor': MUTED, 'axes.labelcolor': TEXT, 'xtick.color': MUTED,
                     'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False})


def _latest(pattern):
    files = sorted(glob.glob(os.path.join(ROOT, pattern)))
    return files[-1] if files else None


def _style(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


SAME_ENV = False   # --same-env: D36 재실행(results/v3e/all) 결과로 그림


def fig_exp1(parts, out):
    """실험 1: 1단계 평가 방식별 E/T RPD (BKS 기준, BKS 배치 수에 도달한 실행).
    parts = [(csv 경로, {원래 방법 이름: 그림 이름})]. v3 결과가 있으면 표 4와 같은 BKS(paper_tables.load:
    원고에 보고하는 모든 실행 중 최선)를 쓰고, 없으면 실험 1 안의 최선을 쓴다."""
    frames = []
    for path, rename in parts:
        x = pd.read_csv(path, encoding='utf-8-sig')
        x = x[x['method'].isin(rename) & x['et'].notna()].copy()
        x['method'] = x['method'].map(rename)
        frames.append(x)
    d = pd.concat(frames, ignore_index=True)
    key = ['n', 'f', 'problem']
    d['score'] = d['bins'] * 10 ** 6 + d['et']
    best = d.loc[d.groupby(key)['score'].idxmin(), key + ['bins', 'et']].rename(columns={'bins': 'bb', 'et': 'be'})
    if 'mix' in set(d.method):
        from paper_tables import load
        allruns = load(ROOT, SAME_ENV)
        best = allruns.groupby(key)[['bks_bins', 'bks_et']].first().reset_index().rename(
            columns={'bks_bins': 'bb', 'bks_et': 'be'})
    d = d.merge(best, on=key)
    d = d[d['bins'] == d['bb']]
    d['rpd'] = (d['et'] - d['be']) / d['be'].clip(lower=1) * 100
    labels = {'mix': 'Mid-point of RCBS and bound (proposed)', 'rcbs': 'RCBS schedule',
              'relaxed': 'Relaxed bound', 'due_dev': 'Due-date dispersion'}
    methods = [m for m in labels if m in set(d.method)]
    sizes = sorted(d.groupby(['n', 'f']).groups)
    fig, ax = plt.subplots(figsize=(6.8, 3.0))
    width = 0.8 / len(methods)
    x = np.arange(len(sizes))
    for i, m in enumerate(methods):
        vals = [d[(d.n == n) & (d.f == f) & (d.method == m)]['rpd'].mean() for n, f in sizes]
        bars = ax.bar(x + (i - (len(methods) - 1) / 2) * width, vals, width, color=SERIES[i], label=labels[m],
                      edgecolor='white', lw=1)
        for b, v in zip(bars, vals):
            if not np.isnan(v):
                ax.text(b.get_x() + b.get_width() / 2, v + 0.3, f'{v:.1f}', ha='center', va='bottom',
                        fontsize=6.5, color=TEXT)
    ax.set_xticks(x, [f'{n}×{f}' for n, f in sizes])
    ax.set_xlabel('Instance size (jobs × families)')
    ax.set_ylabel('E/T RPD to best known (%)')
    _style(ax)
    ax.legend(frameon=False, fontsize=7.5, ncol=2, loc='upper left', bbox_to_anchor=(0, 1.22))
    fig.savefig(out, dpi=220, bbox_inches='tight')
    plt.close(fig)


def fig_cp_rank(path, out):
    """상위 후보 중 CP 기준 최선 후보의 RCBS 순위 분포"""
    d = pd.read_csv(path, encoding='utf-8-sig')
    g = d.groupby(['n', 'f', 'problem', 'seed'])
    best_rank = g.apply(lambda x: x.loc[x['cp_short'].idxmin(), 'rank']) + 1
    counts = best_rank.value_counts().reindex(range(1, int(d['rank'].max()) + 2), fill_value=0)
    fig, ax = plt.subplots(figsize=(4.2, 2.6))
    ax.bar(counts.index, counts.values, 0.7, color=SERIES[0], edgecolor='white', lw=1)
    for k, v in counts.items():
        if v:
            ax.text(k, v + 0.15, str(v), ha='center', va='bottom', fontsize=7, color=TEXT)
    ax.set_xticks(counts.index)
    ax.set_xlabel('First-stage rank of the grouping that is best after CP')
    ax.set_ylabel('Runs')
    _style(ax)
    fig.savefig(out, dpi=220, bbox_inches='tight')
    plt.close(fig)



def fig_cp_split(path, out, path_b=None):
    """실험 2: 같은 묶음에 CP 시간을 두 배(10->20초) vs 같은 10초를 상위 5개 묶음에 나눔 (최고 1개 10초 대비 E/T 감소율).
    path_b(실험 2b)가 있으면 상위 5개 묶음에 묶음마다 10초(동시 실행)도 함께 그린다 (기준은 같은 실행의 최고 1개 10초)."""
    d = pd.read_csv(path, encoding='utf-8-sig').drop_duplicates(['n', 'f', 'problem', 'seed'])
    d['x2'] = (d['k1'] - d['k1_2x']) / d['k1'] * 100
    d['t5'] = (d['k1'] - d['top5']) / d['k1'] * 100
    g = d.groupby(['n', 'f'])[['x2', 't5']].mean()
    series = [('x2', 'Best grouping, CP time doubled (20 s)'), ('t5', 'Best five groupings, 2 s each (10 s in total)')]
    if path_b:
        b = pd.read_csv(path_b, encoding='utf-8-sig').drop_duplicates(['n', 'f', 'problem', 'seed'])
        b['t5p'] = (b['k1'] - b['top5']) / b['k1'] * 100
        g = g.join(b.groupby(['n', 'f'])['t5p'].mean())
        series.append(('t5p', 'Best five groupings, 10 s each (run in parallel)'))
    fig, ax = plt.subplots(figsize=(5.6, 2.9 if path_b else 2.7))
    x = np.arange(len(g))
    width = 0.8 / len(series)
    for i, (col, label) in enumerate(series):
        vals = g[col].values
        bars = ax.bar(x + (i - (len(series) - 1) / 2) * width, vals, width, color=SERIES[i], label=label,
                      edgecolor='white', lw=1)
        for bar, v in zip(bars, vals):
            if np.isfinite(v):
                label = f'{0.0 if abs(v) < 0.05 else v:.1f}'   # -0.0 대신 0.0
                ax.text(bar.get_x() + bar.get_width() / 2, max(v, 0) + 0.04, label, ha='center', va='bottom',
                        fontsize=6.5 if path_b else 7, color=TEXT)
    ax.set_xticks(x, [f'{n}×{f}' for n, f in g.index])
    ax.set_xlabel('Instance size (jobs × families)')
    ax.set_ylabel('E/T reduction vs best\ngrouping, 10 s (%)')
    _style(ax)
    ax.legend(frameon=False, fontsize=7.5, ncol=1 if path_b else 2, loc='lower left', bbox_to_anchor=(0, 1.0))
    fig.savefig(out, dpi=220, bbox_inches='tight')
    plt.close(fig)


def fig_cp_gain(paths, out):
    """같은 묶음에서 RCBS 일정 대비 CP 일정의 E/T 감소율 (제안 방법, 크기별 평균)"""
    d = pd.concat([pd.read_csv(p, encoding='utf-8-sig') for p in paths], ignore_index=True)
    if 'rcbs_best' in d:
        # 실험 2 파일: 1단계 최고 묶음의 RCBS 일정 vs 같은 묶음의 CP 10초 (평가 방식과 무관하게 같은 정의)
        d = d.drop_duplicates(['n', 'f', 'problem', 'seed'])
        d['gain'] = (d['rcbs_best'] - d['k1']) / d['rcbs_best'] * 100
    else:
        # rcbs 평가 실행: P1_fitness = 선택된 묶음의 RCBS E/T
        d = d[(d['method'] == 'prop') & d['et'].notna() & d['P1_fitness'].notna()]
        d = d.drop_duplicates(['n', 'f', 'problem', 'seed'])  # exp1과 exp3에 같은 실행이 있으면 한 번만
        d['gain'] = (d['P1_fitness'] - d['et']) / d['P1_fitness'] * 100
    g = d.groupby(['n', 'f'])['gain'].mean()
    fig, ax = plt.subplots(figsize=(4.6, 2.6))
    x = np.arange(len(g))
    ax.bar(x, g.values, 0.6, color=SERIES[0], edgecolor='white', lw=1)
    for i, v in enumerate(g.values):
        ax.text(i, v + 0.3, f'{v:.1f}', ha='center', va='bottom', fontsize=7, color=TEXT)
    ax.set_xticks(x, [f'{n}×{f}' for n, f in g.index])
    ax.set_xlabel('Instance size (jobs × families)')
    ax.set_ylabel('E/T reduction by CP (%)')
    _style(ax)
    fig.savefig(out, dpi=220, bbox_inches='tight')
    plt.close(fig)


def _first(*paths):
    for p in paths:
        if p and os.path.exists(os.path.join(ROOT, p)):
            return os.path.join(ROOT, p)
    return None


def main_same_env():
    """D36 재실행 결과(먼저 model/merge_v3e.py로 results/v3e/all을 만든다)"""
    global SAME_ENV
    SAME_ENV = True
    os.makedirs(OUT, exist_ok=True)
    a = lambda name: _first(f'results/v3e/all/{name}.csv')
    made = []
    if a('exp1'):
        fig_exp1([(a('exp1'), {'prop': 'mix', 'sur_rcbs': 'rcbs', 'sur_relaxed': 'relaxed', 'sur_due_dev': 'due_dev'})],
                 os.path.join(OUT, 'fig_exp1_rpd.png'))
        made.append('fig_exp1_rpd.png')
    if a('exp2_cp'):
        fig_cp_split(a('exp2_cp'), os.path.join(OUT, 'fig_cp_split.png'), a('exp2b_cp'))
        fig_cp_gain([a('exp2_cp')], os.path.join(OUT, 'fig_cp_gain.png'))
        made += ['fig_cp_split.png', 'fig_cp_gain.png']
    if a('exp2_cp_candidates'):
        fig_cp_rank(a('exp2_cp_candidates'), os.path.join(OUT, 'fig_cp_rank.png'))
        made.append('fig_cp_rank.png')
    print('그림 (results/v3e/all):', made)


def main():
    import sys
    if '--same-env' in sys.argv:
        return main_same_env()
    os.makedirs(OUT, exist_ok=True)
    made = []
    exp1_v2 = _first('results/v2/exp1.csv')
    exp1_v3 = _first('results/v3/exp1_mix.csv')
    parts = []
    if exp1_v3:
        parts.append((exp1_v3, {'prop': 'mix'}))
    if exp1_v2:
        parts.append((exp1_v2, {'prop': 'rcbs', 'sur_relaxed': 'relaxed', 'sur_due_dev': 'due_dev'}))
    if parts:
        fig_exp1(parts, os.path.join(OUT, 'fig_exp1_rpd.png'))
        made.append('fig_exp1_rpd.png')
    exp2 = _first('results/v3/exp2_cp.csv', 'results/v2/exp2_cp.csv')
    if exp2:
        fig_cp_split(exp2, os.path.join(OUT, 'fig_cp_split.png'), _first('results/v3/exp2b_cp.csv'))
        made.append(f'fig_cp_split.png ({os.path.relpath(exp2, ROOT)})')
    cand = _first('results/v3/exp2_cp_candidates.csv', 'results/v2/exp2_cp_candidates.csv')
    if cand:
        fig_cp_rank(cand, os.path.join(OUT, 'fig_cp_rank.png'))
        made.append(f'fig_cp_rank.png ({os.path.relpath(cand, ROOT)})')
    exp2_v3 = _first('results/v3/exp2_cp.csv')
    exps = [exp2_v3] if exp2_v3 else [p for p in (exp1_v2, _first('results/v2/exp3.csv')) if p]
    if exps:
        fig_cp_gain(exps, os.path.join(OUT, 'fig_cp_gain.png'))
        made.append('fig_cp_gain.png (' + ', '.join(os.path.relpath(p, ROOT) for p in exps) + ')')
    print('그림:', made)


if __name__ == '__main__':
    main()
