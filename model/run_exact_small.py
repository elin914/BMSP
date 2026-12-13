"""소규모 인스턴스(10~20 job): 정확해 모델(CP-SAT, 사전식 2단계)과 제안 방법(GA + 상위 5개 CP) 비교.
pilots.pilot_exact와 같은 인스턴스(job 번호 섞지 않음)·같은 설정이되, 기본 설정(D35)에 맞춰 후보마다 CP 10초를 준다.
정확해 모델은 --repeats번 따로 풀어 각 결과를 기록한다(원고: 두 번 중 좋은 값과 비교). 끝난 인스턴스는 건너뛴다.

    python model/run_exact_small.py --problems 0 1 2 3 4 --out results/v3e/p0/exact_small.csv
"""
import argparse
import csv
import os
import sys
import time
import traceback
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pilots
from pilots import SEED, make_cfg, make_instance, run_phase1, top_k_groupings, cp_solve
from validate import validate_solution
from run_v2 import git_commit

SIZES = [(10, 2), (10, 3), (15, 2), (15, 3), (20, 2), (20, 3)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--problems', nargs='*', type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument('--repeats', type=int, default=2)
    parser.add_argument('--limit', type=float, default=60, help='정확해 모델 시간 제한 (초)')
    parser.add_argument('--cand-time', type=float, default=10, help='후보 묶음마다 CP 시간 (초)')
    parser.add_argument('--fitness', default='mix')
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    pilots.set_default_fitness(args.fitness)
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from exact_cpsat import solve_exact
    from models.integrated_schedulers import assign_machines
    header = ['n', 'f', 'problem']
    for r in range(1, args.repeats + 1):
        header += [f'exact{r}_bins', f'exact{r}_et', f'exact{r}_bound', f'exact{r}_status1', f'exact{r}_status2',
                   f'exact{r}_time', f'exact{r}_valid']
    header += ['prop_bins', 'prop_k1', 'prop_top5', 'prop_n_cands', 'prop_P1_time', 'prop_cp_wall', 'prop_valid',
               'commit', 'fitness']
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    done = set()
    if os.path.exists(args.out):
        with open(args.out, encoding='utf-8-sig') as f:
            done = {(r['n'], r['f'], r['problem']) for r in csv.DictReader(f)}
    else:
        with open(args.out, 'w', newline='', encoding='utf-8-sig') as f:
            csv.writer(f).writerow(header)
    commit = git_commit()
    for n, f in SIZES:
        for p in args.problems:
            if (str(n), str(f), str(p)) in done:
                continue
            try:
                row = {'n': n, 'f': f, 'problem': p, 'commit': commit, 'fitness': args.fitness}
                for r in range(1, args.repeats + 1):
                    cfg = make_cfg()
                    data = make_instance(cfg, n, f, p)
                    ex = solve_exact(data.job_list, data.machines, time_limit=args.limit, workers=4)
                    ok = ''
                    if ex['batch_list']:
                        sched = assign_machines(ex['batch_list'], data.machines.n_machine)
                        ok = not validate_solution(ex['batch_list'], sched, data.job_list, data.machines, ex['et'])
                    row.update({f'exact{r}_bins': ex['bins'], f'exact{r}_et': ex['et'],
                                f'exact{r}_bound': ex['et_bound'], f'exact{r}_status1': ex['status1'],
                                f'exact{r}_status2': ex['status2'], f'exact{r}_time': ex['time'],
                                f'exact{r}_valid': ok})
                cfg = make_cfg()
                data = make_instance(cfg, n, f, p)
                model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', SEED)
                k1, _, _, ok1 = cp_solve(cfg, model_c, batch_list, data, args.cand_time)
                t0 = time.time()
                cands = top_k_groupings(cfg, model_s, data, 5)
                extract = time.time() - t0
                vals, times, oks = [], [], []
                for bl, _, _ in cands:
                    fit, _, elapsed, ok = cp_solve(cfg, model_c, bl, data, args.cand_time)
                    vals.append(fit)
                    times.append(elapsed)
                    oks.append(ok)
                row.update(prop_bins=len(batch_list), prop_k1=k1, prop_top5=min(vals), prop_n_cands=len(cands),
                           prop_P1_time=info['P1_time'], prop_cp_wall=round(extract + max(times), 2),
                           prop_valid=ok1 and all(oks))
                with open(args.out, 'a', newline='', encoding='utf-8-sig') as fh:
                    csv.writer(fh).writerow([row.get(h, '') for h in header])
                print(f'[exact] n={n} f={f} p={p} | exact ' +
                      ' '.join(f'{row[f"exact{r}_bins"]}/{row[f"exact{r}_et"]}' for r in range(1, args.repeats + 1)) +
                      f' | prop {len(batch_list)}/{k1} top5 {min(vals)}', flush=True)
            except Exception:
                with open(os.path.splitext(args.out)[0] + '.log', 'a', encoding='utf-8') as fh:
                    fh.write(f'[{datetime.now():%H:%M:%S}] {n} {f} {p}\n{traceback.format_exc()}\n')
                print(f'   !!! [Error] n={n} f={f} p={p}', flush=True)


if __name__ == '__main__':
    main()
