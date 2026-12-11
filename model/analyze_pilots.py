"""파일럿 결과 요약 (마크다운 표 출력).

    python model/analyze_pilots.py            # results/v2_pilots 의 최신 cp/surrogate/oed CSV
    python model/analyze_pilots.py --out docs/pilot_results.md
"""
import argparse
import glob
import os

import pandas as pd

PILOT_DIR = 'results/v2_pilots'


def latest(name):
    files = sorted(glob.glob(os.path.join(PILOT_DIR, f'{name}_2*.csv')))
    return files[-1] if files else None


def md(df, floatfmt='.1f'):
    return df.to_markdown(floatfmt=floatfmt)


def summarize_cp(path):
    d = pd.read_csv(path, encoding='utf-8-sig')
    out = [f'### CP 단계 파일럿 (`{os.path.basename(path)}`, 실행 {len(d)}회, 모두 검증 통과: {bool(d.valid.all())})', '']
    d['rcbs→k1_10 (%)'] = (d.rcbs_best - d.k1_10) / d.rcbs_best * 100
    for k in (5, 10):
        col = f'top{k}_short'
        if col in d:
            d[f'top{k} vs k1 동일시간 (%)'] = (d[('k1_10' if k == 5 else 'k1_20')] - d[col]) / d[('k1_10' if k == 5 else 'k1_20')] * 100
    d['old→k1_10 (%)'] = (d.k1_old - d.k1_10) / d.k1_old * 100
    g = d.groupby(['n', 'f'])
    table = g.agg(runs=('seed', 'size'), P1_time=('P1_time', 'mean'), bins=('P1_bins', 'mean'),
                  rcbs=('rcbs_best', 'mean'), k1_old=('k1_old', 'mean'), k1_10=('k1_10', 'mean'),
                  k1_20=('k1_20', 'mean'), top5_2s=('top5_short', 'mean'), top10_2s=('top10_short', 'mean'),
                  spearman_median=('spearman', 'median'))
    out += [md(table), '']
    gains = g[[c for c in d.columns if c.endswith('(%)')]].mean()
    out += ['개선율 평균 (양수 = 오른쪽이 더 좋음)', '', md(gains), '']
    wins5 = (d.top5_short < d.k1_10).sum(), (d.top5_short == d.k1_10).sum(), (d.top5_short > d.k1_10).sum()
    wins10 = (d.top10_short < d.k1_20).sum(), (d.top10_short == d.k1_20).sum(), (d.top10_short > d.k1_20).sum()
    out += [f'- top5(2초×5) vs k1(10초): 승/무/패 = {wins5}',
            f'- top10(2초×10) vs k1(20초): 승/무/패 = {wins10}',
            f'- 웜스타트+넓은 범위 vs 예전 방식(10초): 승/무/패 = '
            f'{((d.k1_10 < d.k1_old).sum(), (d.k1_10 == d.k1_old).sum(), (d.k1_10 > d.k1_old).sum())}',
            f'- 상태: k1_10 Optimal {int((d.k1_10_status == "Optimal").sum())}/{len(d)}, '
            f'k1_old Optimal {int((d.k1_old_status == "Optimal").sum())}/{len(d)}', '']
    return '\n'.join(out)


def summarize_surrogate(path):
    d = pd.read_csv(path, encoding='utf-8-sig')
    out = [f'### 1단계 평가 방식 파일럿 (`{os.path.basename(path)}`, 실행 {len(d)}회, 모두 검증 통과: {bool(d.valid.all())})', '']
    table = d.pivot_table(index=['n', 'f'], columns='mode', values='cp', aggfunc='mean')
    out += ['최종 E/T (CP 10초 후) 평균', '', md(table), '']
    bins = d.pivot_table(index=['n', 'f'], columns='mode', values='bins', aggfunc='mean')
    out += ['배치 수 평균', '', md(bins, '.2f'), '']
    t = d.pivot_table(index=['n', 'f'], columns='mode', values='P1_time', aggfunc='mean')
    out += ['1단계 시간(초) 평균', '', md(t), '']
    return '\n'.join(out)


def summarize_oed(path):
    d = pd.read_csv(path, encoding='utf-8-sig')
    out = [f'### OED 파일럿 (`{os.path.basename(path)}`, 실행 {len(d)}회, 평가 예산 {d.budget.iloc[0]})', '']
    d['E/T'] = d.P1_fitness
    table = d.pivot_table(index=['n', 'f'], columns=['shuffle', 'algorithm'], values=['P1_bins', 'E/T'],
                          aggfunc='mean')
    out += ['평균 (shuffle=True: job 번호를 섞은 같은 인스턴스)', '', md(table), '']
    ev = d.groupby('algorithm').n_eval.mean()
    out += ['실제 평가 횟수 평균', '', md(ev.to_frame(), '.0f'), '']
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=None)
    args = parser.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parts = ['## 파일럿 결과 요약', '']
    for name, fn in (('cp', summarize_cp), ('surrogate', summarize_surrogate), ('oed', summarize_oed)):
        path = latest(name)
        if path:
            try:
                parts.append(fn(path))
            except Exception as e:  # 진행 중인 파일 등
                parts.append(f'### {name}: 요약 실패 ({e})\n')
    text = '\n'.join(parts)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            f.write(text)
    print(text)


if __name__ == '__main__':
    main()
