"""실험 2(CP 단계) 분석: results/v2/exp2_cp.csv, exp2_cp_candidates.csv -> 마크다운

    python model/analyze_exp2.py [--prefix results/v2/exp2_cp] [--out docs/exp2_summary.md]

- CP 효과: 같은 묶음에서 RCBS 일정 -> CP(10초) E/T 감소율
- CP 설정: 예전 방식(웜스타트 없음, 휴리스틱 범위) / 2배 시간 대비
- 상위 k개: top-5(2초×5) vs 최고 1개(10초), top-10(2초×10) vs 최고 1개(20초)
- CP 기준 최고 후보가 RCBS 순위로 몇 위였나
- 평가 방식별 충실도: 후보 10개 안에서 각 평가(RCBS, relaxed, RCBS-S, mix)와 CP 값의 순위 상관,
  그 평가로 1위를 골랐을 때 CP 값이 후보 중 최선보다 얼마나 나쁜가(regret)
"""
import argparse

import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prefix', default='results/v2/exp2_cp')
    parser.add_argument('--out', default=None)
    args = parser.parse_args()
    run = pd.read_csv(args.prefix + '.csv', encoding='utf-8-sig').drop_duplicates(['n', 'f', 'problem', 'seed'])
    cand = pd.read_csv(args.prefix + '_candidates.csv', encoding='utf-8-sig').drop_duplicates(
        ['n', 'f', 'problem', 'seed', 'rank'])
    cand['mix'] = (cand['rcbs'] + cand['relaxed']) / 2
    lines = [f'## 실험 2 요약 ({args.prefix})', '',
             f'- 실행 {len(run)}회, 검증 통과 {int(run["valid"].astype(str).str.lower().eq("true").sum())}회, '
             f'후보 행 {len(cand)}개', '']

    run['gain'] = (run['rcbs_best'] - run['k1']) / run['rcbs_best'].clip(lower=1) * 100
    run['old_vs'] = (run['k1_old'] - run['k1']) / run['k1'].clip(lower=1) * 100
    run['x2_vs'] = (run['k1'] - run['k1_2x']) / run['k1'].clip(lower=1) * 100
    run['top5_vs'] = (run['k1'] - run['top5']) / run['k1'].clip(lower=1) * 100
    run['top10_vs'] = (run['k1_2x'] - run['top10']) / run['k1_2x'].clip(lower=1) * 100
    g = run.groupby(['n', 'f'])
    t = pd.DataFrame({
        'runs': g.size(),
        'CP gain %': g['gain'].mean(),
        'old - new %': g['old_vs'].mean(),
        '2x time gain %': g['x2_vs'].mean(),
        'top5 gain %': g['top5_vs'].mean(),
        'top5 W/T/L': g.apply(lambda d: f'{(d.top5 < d.k1).sum()}/{(d.top5 == d.k1).sum()}/{(d.top5 > d.k1).sum()}'),
        'top10 gain %': g['top10_vs'].mean(),
        'top10 W/T/L (vs 20s)': g.apply(
            lambda d: f'{(d.top10 < d.k1_2x).sum()}/{(d.top10 == d.k1_2x).sum()}/{(d.top10 > d.k1_2x).sum()}'),
        'best CP = RCBS-best': g.apply(lambda d: f'{(d.best_cp_rank == 0).sum()}/{len(d)}'),
    })
    lines += ['### CP 단계', '', t.to_markdown(floatfmt='.2f'), '']
    status = run.groupby('n')['k1_status'].value_counts().unstack(fill_value=0)
    lines += ['CP(10초) 상태:', '', status.to_markdown(), '']

    # 후보 안에서 값의 퍼짐: (최대-최소)/최소
    key = ['n', 'f', 'problem', 'seed']
    spread = cand.groupby(key).agg(rcbs_spread=('rcbs', lambda s: (s.max() - s.min()) / s.min() * 100),
                                   cp_spread=('cp_short', lambda s: (s.max() - s.min()) / max(s.min(), 1) * 100))
    lines += [f'- 후보 10개 안 값의 차이(중앙값): RCBS {spread.rcbs_spread.median():.1f}%, '
              f'CP(2초) {spread.cp_spread.median():.1f}%', '']

    # 평가 방식별 충실도: 후보가 3개 이상인 실행만, 모든 평가를 같은 실행 집합에서 비교
    evs = ['rcbs', 'relaxed', 'bws', 'mix']
    groups = [d for _, d in cand.groupby(key) if len(d) >= 3]
    rho_groups = [d for d in groups if all(d[c].nunique() > 1 for c in evs + ['cp_short'])]
    rows = []
    for ev in evs:
        rho = [d[ev].rank().corr(d['cp_short'].rank()) for d in rho_groups]
        regret, hit = [], []
        for d in groups:
            chosen = d.loc[d[ev].idxmin(), 'cp_short']   # 동률이면 앞 순위(GA fitness 순)
            best = d['cp_short'].min()
            regret.append((chosen - best) / max(best, 1) * 100)
            hit.append(chosen == best)
        rows.append([ev, np.mean(rho) if rho else np.nan, np.mean(regret), np.mean(hit) * 100])
    fid = pd.DataFrame(rows, columns=['evaluation', 'Spearman rho (mean)', 'regret % (mean)', 'picks CP-best %'])
    lines += [f'### 평가 방식의 충실도 (후보 3개 이상인 실행 {len(groups)}회; 순위 상관은 모든 값이 다른 {len(rho_groups)}회)',
              '', fid.to_markdown(index=False, floatfmt='.2f'), '']
    by_size = []
    for (n, f), dd in cand.groupby(['n', 'f']):
        r = {'n': n, 'f': f}
        for ev in ['rcbs', 'relaxed', 'bws', 'mix']:
            reg = [(d.loc[d[ev].idxmin(), 'cp_short'] - d['cp_short'].min()) / max(d['cp_short'].min(), 1) * 100
                   for _, d in dd.groupby(key)]
            r[ev] = np.mean(reg)
        by_size.append(r)
    lines += ['크기별 regret % (평가로 고른 후보의 CP 값 - 후보 중 최선):', '',
              pd.DataFrame(by_size).to_markdown(index=False, floatfmt='.2f'), '']
    text = '\n'.join(lines)
    print(text)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')


if __name__ == '__main__':
    main()
