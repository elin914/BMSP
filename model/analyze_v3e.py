"""같은 환경 재실행(D36) 결과에서 원고 본문의 숫자를 모두 계산한다 (results/v3e/all; 먼저 merge_v3e.py).

    python model/merge_v3e.py && python model/analyze_v3e.py --out docs/v3e_numbers.md

표 4·5·7·A1·A2는 paper_tables.py --same-env, 실험 2 요약은 analyze_exp2.py --prefix results/v3e/all/exp2_cp.
여기서는 본문 문장에 들어가는 나머지 숫자(절 번호별)를 만든다.
"""
import argparse
import os

import numpy as np
import pandas as pd

import paper_tables as pt

ROOT = pt.ROOT
A = os.path.join(ROOT, 'results', 'v3e', 'all')
KEY = ['n', 'f', 'problem']
RKEY = KEY + ['seed']


def rd(name):
    p = os.path.join(A, f'{name}.csv')
    return pd.read_csv(p, encoding='utf-8-sig') if os.path.exists(p) else None


def wtl(a, b):
    """a가 b보다 작은(좋은)/같은/큰 개수"""
    return f'{int((a < b).sum())}/{int((a == b).sum())}/{int((a > b).sum())}'


def inst_score(d, m):
    x = d[d.method == m].groupby(KEY)['score'].mean()
    return x


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=None)
    args = parser.parse_args()
    d = pt.load(ROOT, same_env=True)
    out = ['# v3e 본문 숫자 (같은 환경 재실행)', '']
    S = lambda *x: out.append(' '.join(str(v) for v in x))

    # 기계
    import glob
    models = set()
    for mt in glob.glob(os.path.join(ROOT, 'results/v3e/p*/machine.txt')):
        for l in open(mt):
            if l.startswith('Model name'):
                models.add(l.split(':', 1)[1].strip())
    S('- 기계:', models)
    S('- 실행 수(방법별, 검증 통과/전체):', ', '.join(f'{m} {int(v.valid.sum())}/{len(v)}' for m, v in d.groupby('method')))
    out.append('')

    # 5.3 실험 1
    e1 = d[d.exp == 'exp1']
    S('## 5.3 실험 1')
    mix, rc = e1[e1.method == 'mix'].set_index(RKEY), e1[e1.method == 'rcbs'].set_index(RKEY)
    j = mix.join(rc, lsuffix='_m', rsuffix='_r', how='inner')
    same = j[j.bins_m == j.bins_r]
    S(f'- mix와 RCBS 같은 배치 수: {len(same)}/{len(j)}')
    rel = (same.et_m - same.et_r) / same.et_r * 100
    S(f'- 같은 배치 수에서 mix E/T 대비 RCBS: 평균 {rel.mean():.1f}%, 크기별 '
      + ', '.join(f'{k}: {v:.1f}' for k, v in rel.groupby(level=['n', 'f']).mean().items()))
    hit = e1.groupby(['method', 'n', 'f']).hit.mean().unstack(['n', 'f']).round(2)
    S('- hit (BKS 배치 수 도달 비율):'); out += ['', hit.to_markdown(), '']
    rpd = e1.groupby(['method', 'n', 'f']).rpd.mean().unstack(['n', 'f'])
    S('- RPD 크기별:'); out += ['', rpd.round(1).to_markdown(), '']
    byf = e1.groupby(['method', 'f']).rpd.mean().unstack('f').round(1)
    S('- RPD 패밀리 수별 (relaxed vs RCBS 대비 서술):'); out += ['', byf.to_markdown(), '']
    S(f'- 분산 측도 RPD 범위 {rpd.loc["due_dev"].min():.0f}–{rpd.loc["due_dev"].max():.0f}%, '
      f'RCBS {rpd.loc["rcbs"].min():.0f}–{rpd.loc["rcbs"].max():.0f}%, mix {rpd.loc["mix"].min():.1f}–{rpd.loc["mix"].max():.1f}%')
    # 120x3 배치 수
    b = e1[(e1.n == 120) & (e1.f == 3) & (~e1.hit)]
    if len(b):
        S(f'- 120x3에서 BKS 배치 수를 놓친 실행: 인스턴스 {sorted(b.problem.unique())}, '
          f'BKS {sorted(b.bks_bins.unique())}, 실행 배치 수 {sorted(b.bins.unique())}, 방법별 {b.groupby("method").size().to_dict()}')
    # 가중치
    mw = rd('mixw')
    if mw is not None:
        rc3 = d[(d.exp == 'exp1') & (d.method == 'rcbs') & d.seed.isin([42, 43, 44])].set_index(RKEY)
        mx3 = d[(d.exp == 'exp1') & (d.method == 'mix') & d.seed.isin([42, 43, 44])].set_index(RKEY)
        rows = []
        for name, src in [('w0.25', mw[mw.method == 'sur_mix25'].set_index(RKEY)),
                          ('w0.5 (mix)', mx3), ('w0.75', mw[mw.method == 'sur_mix75'].set_index(RKEY))]:
            jj = src[['bins', 'et']].join(rc3[['bins', 'et']], rsuffix='_r', how='inner')
            jj = jj[jj.bins == jj.bins_r]
            r = (jj.et - jj.et_r) / jj.et_r * 100
            rows.append({'weight': name, 'all': r.mean(), '60+120': r[r.index.get_level_values('n') >= 60].mean(),
                         '30x3': r[(r.index.get_level_values('n') == 30) & (r.index.get_level_values('f') == 3)].mean(),
                         'same bins': len(jj)})
        S('- 가중치 민감도 (같은 배치 수 실행에서 RCBS 대비 E/T 변화 %, seed 42~44):')
        out += ['', pd.DataFrame(rows).round(1).to_markdown(index=False), '']

    # 5.4 실험 2 (analyze_exp2.py 외 추가 숫자)
    S('## 5.4 실험 2 추가')
    r2, c2 = rd('exp2_cp'), rd('exp2_cp_candidates')
    if r2 is not None:
        S(f'- 실행 {len(r2)}, 후보 {len(c2)}, 검증 실패 {int((r2.valid.astype(str) != "True").sum())}')
        r2['t5'] = r2.top5 - r2.k1
        for n, g in r2.groupby('n'):
            S(f'  - n={n}: top5(2초) vs k1: 좋음 {(g.t5 < 0).sum()} 같음 {(g.t5 == 0).sum()} 나쁨 {(g.t5 > 0).sum()}')
        c0 = c2[c2['rank'] == 0].merge(r2[RKEY + ['k1']], on=RKEY)
        for n, g in c0.groupby('n'):
            S(f'  - n={n}: 최고 묶음 CP 2초 vs 10초: {((g.cp_short - g.k1) / g.k1 * 100).mean():.2f}% 나쁨')
        e3 = d[d.exp == 'exp3']
        gg = e3[e3.method == 'gaga'].set_index(RKEY)
        pr = e3[e3.method == 'prop'].set_index(RKEY)
        jj = r2.set_index(RKEY)[['rcbs_best', 'k1']].join(gg[['et']], how='inner')
        jj['ga_gain'] = (jj.rcbs_best - jj.et) / jj.rcbs_best * 100
        S('- GA–GA(같은 1단계)의 RCBS 대비 감소율 크기별: '
          + ', '.join(f'{k}: {v:.1f}' for k, v in jj.groupby(level=['n', 'f']).ga_gain.mean().items()))
        jp = pr[['et']].join(gg[['et']], rsuffix='_ga', how='inner')
        S(f'- CP(top-1) vs GA–GA 실행 단위: {wtl(jp.et, jp.et_ga)} (n={len(jp)})')
    b2 = rd('exp2b_cp')
    if b2 is not None:
        b2['gain'] = (b2.k1 - b2.top5) / b2.k1 * 100
        S(f'- 실험 2b: 실행 {len(b2)}, top5(10초씩) vs k1 {wtl(b2.top5, b2.k1)}; 크기별 평균 이득 '
          + ', '.join(f'{k}: {v:.2f}' for k, v in b2.groupby(['n', 'f']).gain.mean().items()))
        for n, g in b2.groupby('n'):
            S(f'  - n={n}: {wtl(g.top5, g.k1)}')
        if r2 is not None:
            m = b2.merge(r2[RKEY + ['top5']], on=RKEY, suffixes=('', '_2s'))
            for n, g in m.groupby('n'):
                S(f'  - n={n}: 10초씩 vs 2초씩: {wtl(g.top5, g.top5_2s)}')
    out.append('')

    # 5.5 실험 3
    S('## 5.5 실험 3')
    e3 = d[d.exp == 'exp3']
    S('- 규칙 기반 ΔB 최대(크기별 평균):', e3[e3.method.isin(['edd_cp', 'sst_cp', 'la_cp'])].groupby(['method', 'n']).dbins.mean().max())
    S('- top-1 RPD by n:', e3[e3.method == 'prop'].groupby('n').rpd.mean().round(1).to_dict(),
      '| GA–GA RPD by n:', e3[e3.method == 'gaga'].groupby('n').rpd.mean().round(1).to_dict())
    S('- 평가 횟수 n_eval 평균 by n:', e3[e3.method.isin(['prop', 'sima_cp', 'tabu_cp', 'sima_eq', 'tabu_eq'])]
      .groupby(['method', 'n']).n_eval.mean().round(0).unstack().to_dict('index'))
    h = e3[(e3.n == 120) & (e3.f == 3)].groupby('method').hit.mean().round(2)
    S('- 120x3 hit:', h.to_dict())
    t = e3.groupby(['method', 'n']).total_time.mean().round(1).unstack()
    S('- 시간 by n:'); out += ['', t.to_markdown(), '']
    p5, sa = inst_score(e3, 'prop_top5'), inst_score(e3, 'sima_eq')
    for n in (30, 60, 120):
        S(f'  - top5 vs SA eq, n={n}: {wtl(p5.xs(n, level="n"), sa.xs(n, level="n"))}')
    p1 = inst_score(e3, 'prop')
    diff = (p5 - p1)
    S(f'- top5 vs top1 인스턴스: {wtl(p5, p1)}; 나빠진 인스턴스 차이 %:',
      [(i, round(float((p5[i] - p1[i]) / p1[i] * 100), 2)) for i in diff[diff > 0].index])
    x5 = e3[e3.method == 'prop_top5']
    S('- top5 2단계: 동시 실행(p2_time) by n', x5.groupby('n').p2_time.mean().round(1).to_dict(),
      '차례로(p2_seq)', x5.groupby('n').p2_seq.mean().round(1).to_dict(),
      '| top1 p2_time', e3[e3.method == 'prop'].groupby('n').p2_time.mean().round(1).to_dict())
    S('- 추가 시간 top5 - top1 (total_time) by n:',
      (x5.groupby('n').total_time.mean() - e3[e3.method == 'prop'].groupby('n').total_time.mean()).round(1).to_dict())
    out.append('')

    # 5.6 정확해
    S('## 5.6 소규모 정확해')
    ex = rd('exact_small')
    if ex is not None:
        ex['best_et'] = ex[['exact1_et', 'exact2_et']].min(axis=1)
        ex['et_opt'] = (ex.exact1_status2 == 'OPTIMAL') | (ex.exact2_status2 == 'OPTIMAL')
        ex['bins_opt'] = (ex.exact1_status1 == 'OPTIMAL') | (ex.exact2_status1 == 'OPTIMAL')
        ex['match'] = ex.prop_top5 <= ex.best_et
        ex['gap'] = (ex.prop_top5 - ex.best_et) / ex.best_et.clip(lower=1) * 100
        ex['prop_time'] = ex.prop_P1_time + ex.prop_cp_wall
        ex['ex_time'] = ex[['exact1_time', 'exact2_time']].mean(axis=1)
        S(f'- 배치 수 최적 증명 {int(ex.bins_opt.sum())}/{len(ex)}, 제안 방법 배치 수 = 정확해 {int((ex.prop_bins == ex.exact1_bins).sum())}, '
          f'E/T 최적 증명 {int(ex.et_opt.sum())}, 일치 {int(ex.match.sum())}, 제안 방법 시간 최대 {ex.prop_time.max():.1f}s')
        miss = ex[~ex.match]
        S('- 불일치:', miss[['n', 'f', 'problem', 'prop_top5', 'best_et', 'gap', 'et_opt']].round(1).to_dict('records'))
        t6 = ex.groupby(['n', 'f']).agg(et_opt=('et_opt', 'sum'), bins=('bins_opt', 'sum'), match=('match', 'sum'),
                                        gap=('gap', 'mean'), gap_max=('gap', 'max'), ex_time=('ex_time', 'mean'),
                                        prop_time=('prop_time', 'mean'))
        out += ['', t6.round(1).to_markdown(), '']
        S(f'- 두 정확해 실행이 다른 인스턴스: {int((ex.exact1_et != ex.exact2_et).sum())}')
    out.append('')

    # 5.7 문헌
    S('## 5.7 문헌 방법')
    lit = d[d.exp == 'ext']
    p5 = inst_score(e3, 'prop_top5')
    S('- BATC ΔB by n:', lit[lit.method == 'batc'].groupby('n').dbins.mean().round(1).to_dict(),
      '| BATC+CP hit by n:', lit[lit.method == 'batc_cp'].groupby('n').hit.mean().round(2).to_dict())
    S(f'- top5 vs BATC+CP: {wtl(p5, inst_score(lit, "batc_cp"))}')
    al = lit[lit.method == 'alns_cp']
    S('- ALNS hit by n:', al.groupby('n').hit.mean().round(2).to_dict(), '| RPD:', al.groupby('n').rpd.mean().round(1).to_dict(),
      '| time:', al.groupby('n').total_time.mean().round(0).to_dict())
    S('- ALNS n_eval(서로 다른 묶음) / n_gen(반복) by n:', al.groupby('n').n_eval.mean().round(0).to_dict(),
      al.groupby('n').n_gen.mean().round(0).to_dict())
    budget = {30: 35000, 60: 100000, 120: 150000}
    S('- ALNS 예산 소진 실행 수 by n:', {n: int((g.n_eval >= budget[n] * 0.99).sum()) for n, g in al.groupby('n')})
    S('- GA n_eval by n (top-1):', e3[e3.method == 'prop'].groupby('n').n_eval.mean().round(0).to_dict())
    alsc = inst_score(lit, 'alns_cp')
    for n in (30, 60, 120):
        S(f'  - top5 vs ALNS n={n}: {wtl(p5.xs(n, level="n"), alsc.xs(n, level="n"))}')
    cs = lit[lit.method == 'cpsat120']
    S('- CP-SAT hit/ΔB/RPD by n:', cs.groupby('n').hit.mean().round(2).to_dict(), cs.groupby('n').dbins.mean().round(2).to_dict(),
      cs.groupby('n').rpd.mean().round(1).to_dict())
    S(f'- CP-SAT 30-job에서 BKS와 같은 인스턴스 수: {int(((cs.n == 30) & (cs.dbins == 0) & (cs.rpd == 0)).sum())}/10')
    css = inst_score(lit, 'cpsat120')
    for n in (30, 60, 120):
        S(f'  - top5 vs CP-SAT n={n}: {wtl(p5.xs(n, level="n"), css.xs(n, level="n"))}')
    t120 = inst_score(lit, 'prop_t120')
    for other in ('alns_t120', 'cpsat120'):
        o = inst_score(lit, other)
        for n in (30, 60, 120):
            S(f'  - 120초 framework vs {other} n={n}: {wtl(t120.xs(n, level="n"), o.xs(n, level="n"))}')
    pt120 = lit[lit.method == 'prop_t120']
    S('- 120초 framework 시간 by n:', pt120.groupby('n').total_time.mean().round(0).to_dict(),
      '| 후보 수 by n:', pt120.groupby('n').n_cands.mean().round(0).to_dict(),
      '| 30-job 후보 1~3개 인스턴스:', int((pt120[pt120.n == 30].n_cands <= 3).sum()))
    at = lit[lit.method == 'alns_t120']
    S('- 120초 비교, 120-job: GA n_eval/P1', pt120[pt120.n == 120].n_eval.mean().round(0), pt120[pt120.n == 120].P1_time.mean().round(0),
      '| ALNS n_eval/P1', at[at.n == 120].n_eval.mean().round(0), at[at.n == 120].P1_time.mean().round(0))
    out.append('')

    # 5.8
    S('## 5.8 구성요소')
    sp = d[d.exp == 'supp']
    gb = sp[sp.method == 'prop_gbff'].set_index(RKEY)
    hb = e3[(e3.method == 'prop')].set_index(RKEY)
    jj = gb[['bins', 'et']].join(hb[['bins', 'et']], rsuffix='_h', how='inner')
    S(f'- GBFF 배치 수 다름 {int((jj.bins != jj.bins_h).sum())}/{len(jj)} (차이 {sorted((jj.bins - jj.bins_h)[jj.bins != jj.bins_h].tolist())})')
    s2 = jj[jj.bins == jj.bins_h]
    r = (s2.et - s2.et_h) / s2.et_h * 100
    S(f'- GBFF E/T 변화(같은 배치 수) 평균 {r.mean():.1f}%, 크기별', r.groupby(level=['n', 'f']).mean().round(1).to_dict())
    ga = sp[sp.method.isin(['rkga_b30k', 'brkga_b30k', 'obrkga_b30k'])].copy()
    ga['score'] = ga.bins * pt.BIG + ga.et
    best = ga.groupby(KEY).score.min().rename('b')
    ga = ga.join(best, on=KEY)
    bb = ga.groupby(KEY).apply(lambda x: x.loc[x.score.idxmin(), ['bins', 'et']]).rename(columns={'bins': 'bb', 'et': 'be'})
    ga = ga.join(bb, on=KEY)
    ga['hit3'] = ga.bins == ga.bb
    ga['rpd3'] = np.where(ga.hit3, (ga.et - ga.be) / ga.be.clip(lower=1) * 100, np.nan)
    S('- GA 변형 (세 변형 중 최선 기준) hit/RPD by n:')
    out += ['', ga.groupby(['method', 'n']).agg(hit=('hit3', 'mean'), rpd=('rpd3', 'mean')).round(2).unstack().to_markdown(), '']

    # 6 사례
    S('## 6 사례')
    c = rd('case')
    if c is not None:
        c['gain'] = (c.k1_et - c.top5_et) / c.k1_et * 100
        S(f'- 실행 {len(c)}, 검증 {int(c.valid.astype(str).eq("True").sum())}, top5 vs k1 {wtl(c.top5_et, c.k1_et)}, '
          f'평균 개선 {c.gain.mean():.1f}%, 최대 {c.gain.max():.1f}%, 위반 {c.rcbs_violations.min()}–{c.rcbs_violations.max()}, '
          f'k1 상태 {c.k1_status.value_counts().to_dict()}, k1 시간 평균 {c.k1_time.mean():.1f}s, '
          f'후보 최적 증명 {int(c.top5_optimal.sum())}/{int(c.top5_n_cands.sum())}')
        t8 = c.groupby('window').agg(jobs=('jobs', 'mean'), voyages=('bins', 'mean'), viol=('rcbs_violations', 'mean'),
                                     k1=('k1_et', 'mean'), top5=('top5_et', 'mean'), gain=('gain', 'mean'),
                                     ga_time=('P1_time', 'mean'))
        out += ['', t8.round(1).to_markdown(), '']
    text = '\n'.join(out)
    print(text)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')


if __name__ == '__main__':
    main()
