"""상위 k개 묶음(grouping)이 구조적으로 얼마나 다른가.

    python model/analyze_topk_structure.py                 # 30개 인스턴스 × seed 1개 -> results/v2/topk_structure.csv
    python model/analyze_topk_structure.py --sizes 30x3 --problems 0 --out <경로>

GA(제안 방법과 같은 설정)가 찾은 배치 수 최소의 서로 다른 묶음 상위 k개(기본 5)에 대해, 1위 묶음과 비교한
- moved      : 1위 묶음을 이 묶음으로 바꾸려면 옮겨야 하는 job 수 (배치끼리 최대 겹침 매칭 후 n - Σ겹침)
- same_batches: 구성이 완전히 같은 배치 수
- diff_batches: 구성이 다른 배치 수 (= 배치 수 - same_batches)
- rcbs, cp   : RCBS 값, CP(2초) 값
"""
import argparse
import csv
import os
import sys

import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pilots
from pilots import SEED, make_cfg, make_instance, run_phase1, top_k_groupings, cp_solve
from run_v2 import ALL_SIZES


def groups(batch_list):
    return [frozenset(pj.job.idx for pj in b.placed_job_list) for b in batch_list]


def compare(a, b, n_jobs):
    overlap = np.array([[len(x & y) for y in b] for x in a])
    rows, cols = linear_sum_assignment(-overlap)
    moved = n_jobs - int(overlap[rows, cols].sum())
    same = len(set(a) & set(b))
    return moved, same


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sizes', nargs='*', default=None)
    parser.add_argument('--problems', nargs='*', type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument('--k', type=int, default=5)
    parser.add_argument('--short', type=float, default=2)
    parser.add_argument('--out', default=None, help='기본: results/v2/topk_structure.csv (rcbs), results/v3/... (그 외)')
    parser.add_argument('--fitness', default=None, help='1단계 기본 평가 (rcbs / mix)')
    args = parser.parse_args()
    if args.fitness:
        pilots.set_default_fitness(args.fitness)
    fitness = pilots.V2_CFG['grouping_fitness']
    args.out = args.out or ('results/v2/topk_structure.csv' if fitness == 'rcbs' else 'results/v3/topk_structure.csv')
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    sizes = [tuple(map(int, s.split('x'))) for s in args.sizes] if args.sizes else ALL_SIZES
    header = ['n', 'f', 'problem', 'seed', 'rank', 'bins', 'moved', 'same_batches', 'diff_batches', 'rcbs', 'cp',
              'valid']
    done = set()
    if os.path.exists(args.out):
        with open(args.out, encoding='utf-8-sig') as fh:
            done = {(r['n'], r['f'], r['problem']) for r in csv.DictReader(fh)}
    else:
        with open(args.out, 'w', newline='', encoding='utf-8-sig') as fh:
            csv.writer(fh).writerow(header)
    for n, f in sizes:
        for p in args.problems:
            if (str(n), str(f), str(p)) in done:
                continue
            cfg = make_cfg()
            data = make_instance(cfg, n, f, p, shuffle=True)
            model_s, model_c, _, _ = run_phase1(cfg, data, 'OBRKGA', SEED)
            cands = top_k_groupings(cfg, model_s, data, args.k)
            base = groups(cands[0][0])
            rows = []
            for rank, (bl, rf, _) in enumerate(cands):
                g = groups(bl)
                moved, same = compare(base, g, len(data.job_list))
                fit, st, _, ok = cp_solve(cfg, model_c, bl, data, args.short)
                rows.append([n, f, p, SEED, rank, len(bl), moved, same, len(bl) - same, rf, fit, ok])
            with open(args.out, 'a', newline='', encoding='utf-8-sig') as fh:
                csv.writer(fh).writerows(rows)
            print(f'[topk] n={n} f={f} p={p} | moved {[r[6] for r in rows]} diff_batches {[r[8] for r in rows]} '
                  f'rcbs {[r[9] for r in rows]} cp {[r[10] for r in rows]}', flush=True)


if __name__ == '__main__':
    main()
