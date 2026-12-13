"""사례연구 본 실험 (실데이터 기반 인스턴스, real_v2.py). 끝난 (창, seed)는 건너뛰므로 이어서 실행 가능.

    python model/run_case.py --seeds 3 --out results/v2/case.csv

한 GA 실행(seed)마다 두 가지 2단계를 같은 CP 총시간으로 비교한다.
- k1   : GA 최고 묶음 1개를 확장 CP로 (60초)
- top5 : 배치 수 최소인 서로 다른 묶음 상위 5개를 각각 확장 CP로 -> 최선.
         기본은 후보마다 top-1과 같은 60초(후보끼리 독립이라 동시에 돌릴 수 있음; top5_wall = 추출 + 가장 긴 후보),
         --split이면 예전 방식(60초를 후보 수로 나눔, results/v3/case.csv)
1단계(GA, HBFF+RCBS)는 실제 제약을 모른다. 모든 해는 validate_real로 검사한다.
"""
import argparse
import csv
import os
import sys
import time
import traceback
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data import Data
import pilots
from pilots import SEED, make_cfg, run_phase1, top_k_groupings
from real_v2 import load_instance, solve_real_cp, validate_real
from run_v2 import git_commit

HEADER = ['window', 'days', 'seed', 'jobs', 'bins', 'P1_time', 'rcbs_et', 'rcbs_violations',
          'k1_et', 'k1_status', 'k1_time', 'top5_et', 'top5_best_rank', 'top5_n_cands', 'top5_time',
          'valid', 'commit', 'fitness', 'ga_fitness', 'top5_optimal', 'top5_wall']


def run_one(start, days, seed, cp_total=60, k=5, split=False):
    inst = load_instance(start, days)
    cfg = make_cfg()
    data = Data()
    data.job_list, data.machines = inst.job_list, inst.machines
    model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', seed)
    # batch_list의 시각은 RCBS 일정 (기본 평가가 mix여도 묶음은 RCBS로 스케줄되어 있음)
    rcbs_et = sum(abs(b.end_time - d) for b in batch_list for d in b.due_date_list)
    row = {'jobs': len(inst.job_list), 'bins': len(batch_list), 'P1_time': info['P1_time'],
           'rcbs_et': rcbs_et, 'ga_fitness': info['P1_fitness'],
           'rcbs_violations': len(validate_real(batch_list, inst))}
    t0 = time.time()
    fit, status = solve_real_cp(batch_list, inst, cp_total)
    valid = fit is not None and not validate_real(batch_list, inst, fit)
    row.update(k1_et=fit, k1_status=status, k1_time=round(time.time() - t0, 1))
    t0 = time.time()
    cands = top_k_groupings(cfg, model_s, data, k)
    extract = time.time() - t0
    vals, times, n_opt = [], [], 0
    for bl, _, _ in cands:
        t1 = time.time()
        v, st = solve_real_cp(bl, inst, cp_total / len(cands) if split else cp_total)
        times.append(time.time() - t1)
        n_opt += st == 'Optimal'
        ok = v is not None and not validate_real(bl, inst, v)
        valid &= ok
        vals.append(v if v is not None else float('inf'))
    row.update(top5_et=min(vals), top5_best_rank=vals.index(min(vals)), top5_n_cands=len(cands),
               top5_time=round(time.time() - t0, 1), valid=valid, top5_optimal=n_opt,
               top5_wall=round(extract + max(times), 1))
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--months', nargs='*', type=int, default=list(range(2, 12)))
    parser.add_argument('--days', type=int, default=60)
    parser.add_argument('--seeds', type=int, default=3)
    parser.add_argument('--out', default=None, help='기본: results/v2/case.csv (rcbs), results/v3/case.csv (그 외)')
    parser.add_argument('--fitness', default=None, help='1단계 기본 평가 (rcbs / mix)')
    parser.add_argument('--split', action='store_true', help='예전 방식: top-5에 CP 60초를 나눔')
    args = parser.parse_args()
    if args.fitness:
        pilots.set_default_fitness(args.fitness)
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    fitness = pilots.V2_CFG['grouping_fitness']
    args.out = args.out or ('results/v2/case.csv' if fitness == 'rcbs' else 'results/v3/case.csv')
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    if not os.path.exists(args.out):
        with open(args.out, 'w', newline='', encoding='utf-8-sig') as f:
            csv.writer(f).writerow(HEADER)
    with open(args.out, encoding='utf-8-sig') as f:
        if next(csv.reader(f)) != HEADER:
            raise SystemExit(f'{args.out}의 열이 현재 형식과 다릅니다(예전 파일). --out으로 새 파일을 지정하세요.')
    with open(args.out, encoding='utf-8-sig') as f:
        done = {(r['window'], r['seed']) for r in csv.DictReader(f)
                if r.get('top5_et') and r.get('fitness', 'rcbs') == fitness}
    commit = git_commit()
    for month in args.months:
        for s in range(args.seeds):
            seed = SEED + s
            window = f'2013-{month:02d}-01'
            if (window, str(seed)) in done:
                continue
            try:
                row = run_one(date(2013, month, 1), args.days, seed, split=args.split)
                row.update(window=window, days=args.days, seed=seed, commit=commit,
                           fitness=pilots.V2_CFG['grouping_fitness'])
                with open(args.out, 'a', newline='', encoding='utf-8-sig') as f:
                    csv.writer(f).writerow([row.get(h, '') for h in HEADER])
                print(f'[case] {window} seed={seed} | jobs {row["jobs"]} bins {row["bins"]} '
                      f'k1 {row["k1_et"]} top5 {row["top5_et"]} valid={row["valid"]}', flush=True)
            except Exception:
                with open(os.path.splitext(args.out)[0] + '.log', 'a', encoding='utf-8') as f:
                    f.write(f'[{datetime.now():%H:%M:%S}] {window} {seed}\n{traceback.format_exc()}\n')
                print(f'   !!! [Error] {window} seed={seed}', flush=True)


if __name__ == '__main__':
    main()
