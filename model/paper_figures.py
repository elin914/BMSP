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
SERIES = ['#257de0', '#f47230', '#00b894']   # 범주형 1~3번 (검증된 순서)
TEXT, MUTED, GRID = '#191919', '#666666', '#e5e5e5'

plt.rcParams.update({'font.size': 9, 'axes.edgecolor': MUTED, 'axes.labelcolor': TEXT, 'xtick.color': MUTED,
                     'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False})


def _latest(pattern):
    files = sorted(glob.glob(os.path.join(ROOT, pattern)))
    return files[-1] if files else None


def _style(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def fig_exp1(path, out):
    """실험 1: 1단계 평가 방식별 E/T RPD (인스턴스별 최고해 기준, 배치 수가 같은 실행)"""
    d = pd.read_csv(path, encoding='utf-8-sig')
    d = d[d['et'].notna()]
    key = ['n', 'f', 'problem']
    d['score'] = d['bins'] * 10 ** 6 + d['et']
    best = d.loc[d.groupby(key)['score'].idxmin(), key + ['bins', 'et']].rename(columns={'bins': 'bb', 'et': 'be'})
    d = d.merge(best, on=key)
    d = d[d['bins'] == d['bb']]
    d['rpd'] = (d['et'] - d['be']) / d['be'].clip(lower=1) * 100
    methods = [('prop', 'RCBS (proposed)'), ('sur_relaxed', 'Relaxed (no capacity/loading)'),
               ('sur_due_dev', 'Due-date dispersion')]
    sizes = sorted(d.groupby(['n', 'f']).groups)
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    width = 0.26
    x = np.arange(len(sizes))
    for i, (m, label) in enumerate(methods):
        vals = [d[(d.n == n) & (d.f == f) & (d.method == m)]['rpd'].mean() for n, f in sizes]
        bars = ax.bar(x + (i - 1) * width, vals, width, color=SERIES[i], label=label, edgecolor='white', lw=1)
        for b, v in zip(bars, vals):
            if not np.isnan(v):
                ax.text(b.get_x() + b.get_width() / 2, v + 0.3, f'{v:.1f}', ha='center', va='bottom',
                        fontsize=7, color=TEXT)
    ax.set_xticks(x, [f'{n}×{f}' for n, f in sizes])
    ax.set_xlabel('Instance size (jobs × families)')
    ax.set_ylabel('E/T RPD to best known (%)')
    _style(ax)
    ax.legend(frameon=False, fontsize=7.5, ncol=3, loc='upper left', bbox_to_anchor=(0, 1.15))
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
    ax.set_xlabel('RCBS rank of the grouping that is best after CP')
    ax.set_ylabel('Runs')
    _style(ax)
    fig.savefig(out, dpi=220, bbox_inches='tight')
    plt.close(fig)



def fig_cp_split(path, out):
    """실험 2: 같은 묶음에 CP 시간을 두 배(10->20초) vs 같은 10초를 상위 5개 묶음에 나눔 (최고 1개 10초 대비 E/T 감소율)"""
    d = pd.read_csv(path, encoding='utf-8-sig').drop_duplicates(['n', 'f', 'problem', 'seed'])
    d['x2'] = (d['k1'] - d['k1_2x']) / d['k1'] * 100
    d['t5'] = (d['k1'] - d['top5']) / d['k1'] * 100
    g = d.groupby(['n', 'f'])[['x2', 't5']].mean()
    fig, ax = plt.subplots(figsize=(5.6, 2.7))
    x = np.arange(len(g))
    width = 0.36
    series = [('x2', 'Best grouping, CP time doubled (20 s)'), ('t5', 'Best five groupings, 2 s each (10 s)')]
    for i, (col, label) in enumerate(series):
        bars = ax.bar(x + (i - 0.5) * width, g[col].values, width, color=SERIES[i], label=label,
                      edgecolor='white', lw=1)
        for b, v in zip(bars, g[col].values):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.04, f'{v:.1f}', ha='center', va='bottom', fontsize=7,
                    color=TEXT)
    ax.set_xticks(x, [f'{n}×{f}' for n, f in g.index])
    ax.set_xlabel('Instance size (jobs × families)')
    ax.set_ylabel('E/T reduction vs best\ngrouping, 10 s (%)')
    _style(ax)
    ax.legend(frameon=False, fontsize=7.5, ncol=2, loc='upper left', bbox_to_anchor=(0, 1.17))
    fig.savefig(out, dpi=220, bbox_inches='tight')
    plt.close(fig)


def fig_cp_gain(paths, out):
    """같은 묶음에서 RCBS 일정 대비 CP 일정의 E/T 감소율 (제안 방법, 크기별 평균)"""
    d = pd.concat([pd.read_csv(p, encoding='utf-8-sig') for p in paths], ignore_index=True)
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


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []
    exp1 = os.path.join(ROOT, 'results/v2/exp1.csv')
    if os.path.exists(exp1):
        fig_exp1(exp1, os.path.join(OUT, 'fig_exp1_rpd.png'))
        made.append('fig_exp1_rpd.png')
    exp2 = os.path.join(ROOT, 'results/v2/exp2_cp.csv')
    if os.path.exists(exp2):
        fig_cp_split(exp2, os.path.join(OUT, 'fig_cp_split.png'))
        made.append('fig_cp_split.png')
    cand = os.path.join(ROOT, 'results/v2/exp2_cp_candidates.csv')
    if not os.path.exists(cand):
        cand = _latest('results/v2_pilots/cp_candidates_2*.csv')
    if cand:
        fig_cp_rank(cand, os.path.join(OUT, 'fig_cp_rank.png'))
        made.append('fig_cp_rank.png')
    exps = [p for p in (exp1, os.path.join(ROOT, 'results/v2/exp3.csv')) if os.path.exists(p)]
    if exps:
        fig_cp_gain(exps, os.path.join(OUT, 'fig_cp_gain.png'))
        made.append('fig_cp_gain.png')
    print('그림:', made)


if __name__ == '__main__':
    main()
