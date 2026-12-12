"""v2 본 실험 분석: 인스턴스별 최고해(BKS) 기준 지표 + 통계 검정 (마크다운 출력).

    python model/analyze_v2.py results/v2/exp3.csv [다른 CSV ...] [--ref prop] [--out docs/exp3_summary.md]

지표 (사전식 목적: 배치 수 먼저, 다음 E/T)
- BKS: 인스턴스마다 모든 방법·seed 중 (배치 수, E/T)가 사전식으로 가장 작은 해
- Δbins  : 배치 수 - BKS 배치 수
- hit    : BKS 배치 수를 달성한 실행 비율
- RPD_ET : BKS 배치 수를 달성한 실행에 대해 (E/T - BKS E/T) / BKS E/T × 100
- 검정: 인스턴스별 평균 점수(배치 수 × 큰 수 + E/T)로 Friedman, 기준 방법 vs 각 방법 Wilcoxon 부호순위
"""
import argparse
import os

import numpy as np
import pandas as pd
from scipy import stats

BIG = 10 ** 6  # 사전식 점수: 배치 수 1개 차이가 어떤 E/T 차이보다 크게


def load(paths):
    frames = [pd.read_csv(p, encoding='utf-8-sig') for p in paths]
    d = pd.concat(frames, ignore_index=True)
    d = d[d['et'].notna()].copy()
    d['valid'] = d['valid'].astype(str).str.lower() == 'true'
    return d


def add_metrics(d):
    key = ['n', 'f', 'problem']
    d['score'] = d['bins'] * BIG + d['et']
    ok = d[d['valid']]  # 최고해(BKS)는 검증을 통과한 해 중에서만
    best = ok.loc[ok.groupby(key)['score'].idxmin(), key + ['bins', 'et']].rename(
        columns={'bins': 'bks_bins', 'et': 'bks_et'})
    d = d.merge(best, on=key)
    d['dbins'] = d['bins'] - d['bks_bins']
    d['hit'] = d['dbins'] == 0
    d['rpd_et'] = np.where(d['hit'], (d['et'] - d['bks_et']) / d['bks_et'].clip(lower=1) * 100, np.nan)
    return d


def summary(d):
    g = d.groupby(['n', 'f', 'method'])
    t = g.agg(runs=('seed', 'size'), dbins=('dbins', 'mean'), hit=('hit', 'mean'), rpd_et=('rpd_et', 'mean'),
              time=('total_time', 'mean'), valid=('valid', 'all'))
    t['hit'] *= 100
    return t


def tests(d, ref):
    key = ['n', 'f', 'problem']
    per = d.groupby(key + ['method'])['score'].mean().unstack('method').dropna()
    lines = []
    if per.shape[1] >= 3 and per.shape[0] >= 3:
        stat, p = stats.friedmanchisquare(*[per[c] for c in per.columns])
        ranks = per.rank(axis=1).mean().sort_values()
        lines.append(f'- Friedman: χ²={stat:.2f}, p={p:.3g} (인스턴스 {per.shape[0]}개)')
        lines.append('- 평균 순위: ' + ', '.join(f'{m} {r:.2f}' for m, r in ranks.items()))
    if ref in per:
        rows = []
        for c in per.columns:
            if c == ref:
                continue
            diff = per[c] - per[ref]
            p = stats.wilcoxon(per[ref], per[c]).pvalue if (diff != 0).any() else 1.0
            rows.append([c, int((diff > 0).sum()), int((diff == 0).sum()), int((diff < 0).sum()), p])
        # Holm 보정 (기준 방법 대 나머지 여러 방법 비교)
        order = sorted(range(len(rows)), key=lambda i: rows[i][4])
        running = 0.0
        for rank, i in enumerate(order):
            running = max(running, min(1.0, (len(rows) - rank) * rows[i][4]))
            rows[i].append(running)
        for c, better, same, worse, p, p_holm in rows:
            lines.append(f'- Wilcoxon {ref} vs {c}: {ref}가 더 좋음 {better}, 같음 {same}, 더 나쁨 {worse}, '
                         f'p={p:.3g} (Holm 보정 {p_holm:.3g})')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('paths', nargs='+')
    parser.add_argument('--ref', default='prop')
    parser.add_argument('--out', default=None)
    args = parser.parse_args()
    d = add_metrics(load(args.paths))
    text = '\n'.join([
        f'## 결과 요약 ({", ".join(os.path.basename(p) for p in args.paths)})', '',
        f'- 실행 {len(d)}회, 검증 통과 {int(d.valid.sum())}회', '',
        summary(d).to_markdown(floatfmt='.2f'), '', '### 통계 검정', tests(d, args.ref), ''])
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            f.write(text)
    print(text)


if __name__ == '__main__':
    main()
