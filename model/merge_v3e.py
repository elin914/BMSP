"""같은 환경 재실행(D36) 결과 합치기: results/v3e/p0..p4/<이름>.csv -> results/v3e/all/<이름>.csv

    python model/merge_v3e.py [--src results/v3e] [--check]

--check: 인스턴스·방법·seed별로 빠진 실행, 검증 실패, 오류 로그, 기계 종류를 보고한다.
"""
import argparse
import glob
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ['exp1', 'exp3', 'rules', 'alns', 'ext', 'timematch', 'supp', 'mixw', 'exp2_cp', 'exp2_cp_candidates',
         'exp2b_cp', 'exact_small', 'case']
# 기대 실행 수 (인스턴스 30개 기준): 이름 -> {방법: seed 수}
EXPECTED = {
    'exp1': {'prop': 5, 'sur_rcbs': 5, 'sur_relaxed': 5, 'sur_due_dev': 5},
    'exp3': {m: 3 for m in ['prop_top5p', 'gaga', 'sima_cp', 'tabu_cp', 'sima_eq', 'tabu_eq']},
    'rules': {m: 1 for m in ['edd_cp', 'sst_cp', 'la_cp']},
    'alns': {'alns_cp': 3},
    'ext': {m: 1 for m in ['batc', 'batc_cp', 'cpsat120']},
    'timematch': {'prop_t120': 1, 'alns_t120': 1},
    'supp': {m: 3 for m in ['prop_gbff', 'rkga_b30k', 'brkga_b30k', 'obrkga_b30k']},
    'mixw': {'sur_mix25': 3, 'sur_mix75': 3},
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--src', default='results/v3e')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    src = os.path.join(ROOT, args.src)
    out_dir = os.path.join(src, 'all')
    os.makedirs(out_dir, exist_ok=True)
    parts = sorted(glob.glob(os.path.join(src, 'p[0-9]')))
    print('parts:', [os.path.basename(p) for p in parts])
    for p in parts:
        mt = os.path.join(p, 'machine.txt')
        model = next((l.split(':', 1)[1].strip() for l in open(mt) if l.startswith('Model:')), '?') if os.path.exists(mt) else '?'
        name = next((l.split(':', 1)[1].strip() for l in open(mt) if l.startswith('Model name')), '?') if os.path.exists(mt) else '?'
        steps = len(glob.glob(os.path.join(p, '.done_*')))
        logs = glob.glob(os.path.join(p, '*.log'))
        print(f'  {os.path.basename(p)}: CPU model {model} ({name}), steps done {steps}/12, logs {[os.path.basename(x) for x in logs]}')
    for name in NAMES:
        frames = [pd.read_csv(f, encoding='utf-8-sig') for f in sorted(glob.glob(os.path.join(src, 'p[0-9]', f'{name}.csv')))]
        if not frames:
            continue
        d = pd.concat(frames, ignore_index=True)
        d.to_csv(os.path.join(out_dir, f'{name}.csv'), index=False, encoding='utf-8-sig')
        msg = f'{name}: {len(d)} rows'
        for col in ('valid', 'prop_valid'):
            if col in d:
                msg += f', {col} False/blank {int((d[col].astype(str).str.lower() != "true").sum())}'
        if args.check and name in EXPECTED and 'method' in d:
            missing = []
            for m, seeds in EXPECTED[name].items():
                got = d[(d.method == m) & d['et'].notna()]
                n = len(got.drop_duplicates(['n', 'f', 'problem', 'seed']))
                if n < 30 * seeds:
                    missing.append(f'{m} {n}/{30 * seeds}')
            msg += f'; missing: {missing}' if missing else '; complete'
        print(msg)


if __name__ == '__main__':
    main()
