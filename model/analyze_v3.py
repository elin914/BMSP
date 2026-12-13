"""v3 결과 종합 (기본 평가 = mix). 평가에 의존하지 않는 방법은 v2 결과를 함께 쓴다.

    python model/analyze_v3.py [--out docs/v3_summary.md]

표
1. 실험 1: mix(v3 exp1_mix의 prop) vs RCBS / relaxed / 납기 편차 (v2 exp1), seed 5
2. 실험 3: v3 (top-1, top-5, GA–GA, SA, 타부, 같은 예산 SA/타부, ALNS) + v2 (규칙 기반, BATC, CP-SAT)
3. 시간 맞춤: v3 prop_t120 vs CP-SAT 120초
4. 실험 2 (v3 exp2_cp): analyze_exp2.py로 따로
5. 부록(v3 supp), 사례(v3 case), 소규모 정확해(results/v2_pilots/exact_full_mix_*.csv)
없는 파일은 건너뛴다.
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd

from analyze_v2 import add_metrics, tests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path, methods=None, rename=None):
    path = os.path.join(ROOT, path)
    if not os.path.exists(path):
        return None
    d = pd.read_csv(path, encoding='utf-8-sig')
    d = d[d['et'].notna()].copy()
    d['valid'] = d['valid'].astype(str).str.lower() == 'true'
    if methods:
        d = d[d['method'].isin(methods)]
    if rename:
        d['method'] = d['method'].replace(rename)
    return d


def combine(parts):
    parts = [p for p in parts if p is not None and len(p)]
    if not parts:
        return None
    d = pd.concat(parts, ignore_index=True)
    return d.drop_duplicates(['n', 'f', 'problem', 'method', 'seed'])


def by_n(d, order):
    """작업 수별(패밀리 합침) ΔB, hit, RPD, 시간"""
    g = d.groupby(['method', 'n'])
    t = g.agg(runs=('seed', 'size'), dbins=('dbins', 'mean'), hit=('hit', 'mean'), rpd=('rpd_et', 'mean'),
              time=('total_time', 'mean')).reset_index()
    t['hit'] *= 100
    rows = []
    for m in [m for m in order if m in set(t.method)]:
        r = [m]
        for n in sorted(t.n.unique()):
            x = t[(t.method == m) & (t.n == n)]
            if len(x):
                x = x.iloc[0]
                r += [f'{x.dbins:.2f}', f'{x.hit:.0f}', '–' if np.isnan(x.rpd) else f'{x.rpd:.1f}', f'{x.time:.0f}']
            else:
                r += ['', '', '', '']
        rows.append(r)
    cols = ['method'] + [f'{n}:{c}' for n in sorted(t.n.unique()) for c in ('ΔB', 'hit%', 'RPD', 't(s)')]
    return pd.DataFrame(rows, columns=cols).to_markdown(index=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=None)
    parser.add_argument('--root', default=None, help='시험용: 다른 폴더의 results/를 읽음')
    args = parser.parse_args()
    global ROOT
    ROOT = args.root or ROOT
    out = ['# v3 결과 종합 (기본 평가 = mix)', '']

    # 1. 실험 1
    e1 = combine([read('results/v3/exp1_mix.csv', ['prop'], {'prop': 'mix'}),
                  read('results/v2/exp1.csv', ['prop', 'sur_relaxed', 'sur_due_dev'],
                       {'prop': 'rcbs', 'sur_relaxed': 'relaxed', 'sur_due_dev': 'due_dev'})])
    if e1 is not None and 'mix' in set(e1.method):
        d = add_metrics(e1)
        out += ['## 실험 1: 1단계 평가 (seed 5)', '', f'- 실행 {len(d)}회, 검증 통과 {int(d.valid.sum())}회', '',
                by_n(d, ['mix', 'rcbs', 'relaxed', 'due_dev']), '',
                d.groupby(['n', 'f', 'method'])['rpd_et'].mean().unstack().round(2).to_markdown(), '',
                tests(d, 'mix'), '']

    # 2. 실험 3 (+ 외부 비교)
    e3 = combine([
        read('results/v3/exp3_a.csv'), read('results/v3/exp3_b.csv'),
        read('results/v3/exp3_eq_sa.csv'), read('results/v3/exp3_eq_ts.csv'),
        read('results/v3/alns_a.csv'), read('results/v3/alns_b.csv'),
        read('results/v2/exp3.csv', ['edd_cp', 'sst_cp', 'la_cp']),
        read('results/v2/ext_batc.csv'),
        read('results/v2/ext.csv', ['cpsat120']), read('results/v3/timematch.csv')])
    order = ['prop_top5', 'prop_t120', 'alns_t120', 'prop', 'gaga', 'sima_cp', 'tabu_cp', 'sima_eq', 'tabu_eq', 'alns_cp', 'cpsat120',
             'batc_cp', 'batc_x', 'batc', 'la_cp', 'edd_cp', 'sst_cp']
    if e3 is not None:
        d = add_metrics(e3)
        out += ['## 실험 3: 방법 비교 (v3 + 평가 무관 v2)', '',
                f'- 실행 {len(d)}회, 검증 통과 {int(d.valid.sum())}회, 방법별 실행 수: '
                + ', '.join(f'{m} {c}' for m, c in d.method.value_counts().items()), '',
                by_n(d, order), '']
        main_methods = [m for m in ['prop_top5', 'prop', 'gaga', 'sima_cp', 'tabu_cp', 'sima_eq', 'tabu_eq',
                                    'alns_cp', 'cpsat120', 'batc_cp', 'la_cp', 'edd_cp', 'sst_cp'] if m in set(d.method)]
        dd = d[d.method.isin(main_methods)]
        out += ['### 검정 (기준 top-5)', '', tests(dd, 'prop_top5'), '',
                '### 검정 (기준 top-1)', '', tests(dd, 'prop'), '']
        # 크기별 승패: top-5 vs 각 방법
        per = dd.groupby(['n', 'f', 'problem', 'method'])['score'].mean().unstack('method')
        rows = []
        if 'prop_top5' not in per:
            main_methods = []
        for m in main_methods:
            if m == 'prop_top5' or m not in per:
                continue
            r = [m]
            for n in sorted(per.index.get_level_values('n').unique()):
                q = per.loc[n][['prop_top5', m]].dropna()
                r.append(f'{(q.prop_top5 < q[m]).sum()}/{(q.prop_top5 == q[m]).sum()}/{(q.prop_top5 > q[m]).sum()}')
            rows.append(r)
        if rows:
            out += ['top-5 승/무/패 (작업 수별 인스턴스 10개):', '',
                    pd.DataFrame(rows, columns=['vs'] + [str(n) for n in sorted(per.index.get_level_values('n').unique())])
                    .to_markdown(index=False), '']

    # 3. 시간 맞춤
    tm = combine([read('results/v3/timematch.csv'), read('results/v2/ext.csv', ['cpsat120']),
                  read('results/v3/exp3_a.csv', ['prop_top5'])])
    if tm is not None and 'prop_t120' in set(tm.method):
        tm = tm[(tm.method != 'prop_top5') | (tm.seed == 42)]
        d = add_metrics(tm)
        per = d.groupby(['n', 'f', 'problem', 'method'])['score'].mean().unstack('method')
        rows = []
        for other in [m for m in ('cpsat120', 'alns_t120') if m in per]:
            for n in sorted(per.index.get_level_values('n').unique()):
                q = per.loc[n][['prop_t120', other]].dropna()
                rows.append([other, n, len(q), (q.prop_t120 < q[other]).sum(), (q.prop_t120 == q[other]).sum(),
                             (q.prop_t120 > q[other]).sum()])
        out += ['## 시간 맞춤 (전체 120초): prop_t120 vs CP-SAT, ALNS', '',
                by_n(d, ['prop_t120', 'alns_t120', 'cpsat120', 'prop_top5']), '',
                pd.DataFrame(rows, columns=['vs', 'n', 'instances', 'prop_t120 better', 'same', 'worse'])
                .to_markdown(index=False), '']

    # 5. 부록
    sp = read('results/v3/supp.csv')
    a3 = read('results/v3/exp3_a.csv', ['prop'])
    if sp is not None:
        d = add_metrics(combine([sp[sp.method == 'prop_gbff'], a3]))
        out += ['## 부록: 패킹 규칙 (HBFF = prop vs GBFF, mix)', '', by_n(d, ['prop', 'prop_gbff']), '', tests(d, 'prop'), '']
        g = add_metrics(sp[sp.method != 'prop_gbff'].copy())
        out += ['## 부록: 같은 예산의 GA 변형 (mix)', '', by_n(g, ['obrkga_b30k', 'brkga_b30k', 'rkga_b30k']), '',
                tests(g, 'obrkga_b30k'), '']

    # 사례
    # 기본 설정(후보마다 60초, D35) 결과가 있으면 그것을, 없으면 예전 실행(60초를 후보 수로 나눔)
    cs = next((p for p in (os.path.join(ROOT, 'results/v3/case_top5p.csv'), os.path.join(ROOT, 'results/v3/case.csv'))
               if os.path.exists(p)), None)
    if cs:
        c = pd.read_csv(cs, encoding='utf-8-sig')
        c['gain'] = (c.k1_et - c.top5_et) / c.k1_et * 100
        t = c.groupby('window').agg(jobs=('jobs', 'mean'), bins=('bins', 'mean'), viol=('rcbs_violations', 'mean'),
                                    k1=('k1_et', 'mean'), top5=('top5_et', 'mean'), gain=('gain', 'mean'),
                                    ga_time=('P1_time', 'mean'), valid=('valid', 'all'))
        out += ['## 사례 (mix)', '', f'- 실행 {len(c)}회, 검증 통과 {int(c.valid.astype(str).str.lower().eq("true").sum())}회, '
                f'top5가 더 좋음 {(c.top5_et < c.k1_et).sum()}, 같음 {(c.top5_et == c.k1_et).sum()}, 더 나쁨 {(c.top5_et > c.k1_et).sum()}, '
                f'평균 개선 {c.gain.mean():.1f}%, 최대 {c.gain.max():.1f}%, RCBS 위반 {c.rcbs_violations.min()}~{c.rcbs_violations.max()}건', '',
                t.round(1).to_markdown(), '']
        if 'top5_optimal' in c:
            out += [f'- ({os.path.basename(cs)}) 후보 CP 최적 증명 {int(c.top5_optimal.sum())}/{int(c.top5_n_cands.sum())}, '
                    f'top-5 2단계 시간: 동시 실행 평균 {c.top5_wall.mean():.1f}초(최대 {c.top5_wall.max():.1f}), '
                    f'차례로 평균 {c.top5_time.mean():.1f}초(최대 {c.top5_time.max():.1f}), top-1 평균 {c.k1_time.mean():.1f}초', '']

    # 소규모 정확해
    ex = sorted(glob.glob(os.path.join(ROOT, 'results/v2_pilots/exact_full_mix_*.csv')))
    if ex:
        e = pd.read_csv(ex[-1], encoding='utf-8-sig')
        e['bins_opt'] = e.prop_bins == e.exact_bins
        e['et_eq'] = e.prop_top5 <= e.exact_et
        e['gap'] = (e.prop_top5 - e.exact_et) / e.exact_et.clip(lower=1) * 100
        out += [f'## 소규모 정확해 비교 ({os.path.basename(ex[-1])})', '',
                e.groupby(['n', 'f']).agg(bins_opt=('bins_opt', 'sum'), et_eq=('et_eq', 'sum'), gap=('gap', 'mean'),
                                          gap_max=('gap', 'max')).round(1).to_markdown(), '']

    text = '\n'.join(out)
    print(text)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')


if __name__ == '__main__':
    main()
