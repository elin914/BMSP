"""실험 2b: 후보마다 top-1과 같은 CP 시간(10초)을 주면 top-5의 이득이 큰 인스턴스에서도 유지되는가.

    python model/run_exp2b.py --sizes 60x3 60x6 120x3 120x6      # results/v3/exp2b_cp.csv (기본: 후보당 10초)
    python model/run_exp2b.py --scaled ...                         # 총시간 T = 10초 × n/30 을 후보 수로 나눔

후보끼리는 독립이라 CP를 동시에 돌릴 수 있으므로, 후보당 시간이 top-1과 같으면 벽시계 시간도 같다고 본다
(실험에서는 차례로 돌린다). 실험 2(results/v3/exp2_cp.csv)와 같은 인스턴스·seed로 GA를 다시 돌린다(seed가 같으면
같은 후보가 나온다: rcbs_best로 확인).
- k1  : 1단계 최고 묶음 하나에 T초 (기본 10초)
- top5: 상위 5개(최소 배치 수, 서로 다른 묶음)에 후보당 per초 -> 최선
모든 CP 해는 validate.py로 검사한다.
"""
import argparse
import json
import os
import sys
import time
import traceback
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pilots
from pilots import SEED, make_cfg, make_instance, run_phase1, cp_solve
from run_v2 import git_commit
from run_exp2 import top_k_with_seq, append, done_keys

HEADER = ['n', 'f', 'problem', 'seed', 'P1_time', 'P1_bins', 'n_cands', 'rcbs_best', 'T', 'k1', 'k1_status',
          'top5', 'top5_rank', 'top5_per_cand', 'top5_optimal', 'valid', 'commit', 'fitness']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sizes', nargs='*', default=['60x3', '60x6', '120x3', '120x6'])
    parser.add_argument('--problems', nargs='*', type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument('--seeds', type=int, default=3)
    parser.add_argument('--base', type=float, default=10.0, help='top-1의 CP 시간이자 후보당 CP 시간 (초)')
    parser.add_argument('--scaled', action='store_true', help='총시간 T = base × n/30 을 후보 수로 나눔')
    parser.add_argument('--k', type=int, default=5)
    parser.add_argument('--out', default='results/v3/exp2b_cp')
    parser.add_argument('--fitness', default='mix')
    args = parser.parse_args()
    pilots.set_default_fitness(args.fitness)
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sizes = [tuple(map(int, s.split('x'))) for s in args.sizes]
    fitness = pilots.V2_CFG['grouping_fitness']
    path = args.out + '.csv'
    commit = git_commit()
    with open(args.out + '.meta.jsonl', 'a', encoding='utf-8') as fh:
        fh.write(json.dumps({'commit': commit, 'started': datetime.now().isoformat(timespec='seconds'),
                             'sizes': sizes, 'problems': args.problems, 'seeds': args.seeds, 'base': args.base,
                             'k': args.k, 'scaled': args.scaled, 'fitness': fitness}) + '\n')
    done = done_keys(path, fitness)
    for n, f in sizes:
        T = args.base * n / 30 if args.scaled else args.base
        for p in args.problems:
            for s in range(args.seeds):
                seed = SEED + s
                if (str(n), str(f), str(p), str(seed)) in done:
                    continue
                tag = f'n={n} f={f} p={p} seed={seed}'
                try:
                    cfg = make_cfg()
                    data = make_instance(cfg, n, f, p, shuffle=True)
                    model_s, model_c, _, info = run_phase1(cfg, data, 'OBRKGA', seed)
                    cands = top_k_with_seq(cfg, model_s, data, args.k)
                    row = {'n': n, 'f': f, 'problem': p, 'seed': seed, 'P1_time': info['P1_time'],
                           'P1_bins': info['P1_bins'], 'n_cands': len(cands), 'rcbs_best': cands[0][1], 'T': T,
                           'commit': commit, 'fitness': fitness}
                    fit, st, _, ok = cp_solve(cfg, model_c, cands[0][0], data, T)
                    row['k1'], row['k1_status'], valid = fit, st, ok
                    per = T / len(cands) if args.scaled else args.base
                    vals, n_opt = [], 0
                    for bl, _, _ in cands:
                        fit, st, _, ok = cp_solve(cfg, model_c, bl, data, per)
                        vals.append(fit)
                        n_opt += st == 'Optimal'
                        valid &= ok
                    row.update(top5=min(vals), top5_rank=vals.index(min(vals)), top5_per_cand=round(per, 2),
                               top5_optimal=n_opt, valid=valid)
                    append(path, HEADER, row)
                    print(f'[exp2b] {tag} | T {T:.0f}s cands {len(cands)} | rcbs {row["rcbs_best"]} '
                          f'k1 {row["k1"]} top5 {row["top5"]} (rank {row["top5_rank"]}) valid={valid}', flush=True)
                except Exception:
                    with open(args.out + '.log', 'a', encoding='utf-8') as fh:
                        fh.write(f'[{datetime.now():%H:%M:%S}] {tag}\n{traceback.format_exc()}\n')
                    print(f'   !!! [Error] {tag}', flush=True)


if __name__ == '__main__':
    main()
