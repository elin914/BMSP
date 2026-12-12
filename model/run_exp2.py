"""실험 2 (CP 단계 분석) 본 실험: 30개 인스턴스 전체 × seed 3개. 끊겨도 이어서 돌릴 수 있다.

    python model/run_exp2.py                        # results/v2/exp2_cp.csv, exp2_cp_candidates.csv
    python model/run_exp2.py --sizes 30x3 --problems 0 --seeds 1 --k 3 --short 1 --long 2 --out results/v2/exp2_smoke

한 실행(인스턴스, seed)마다
- 1단계: 제안 방법과 같은 OBRKGA(HBFF + RCBS 평가, 조기 종료 30세대), 실험 1·3과 같이 job 번호를 섞은 인스턴스
- 후보: GA가 평가한 해 중 배치 수가 최소인 서로 다른 묶음 상위 k개(기본 10)
- 후보마다 RCBS 값, relaxed 하한(기계·시작 시각 제약 무시), RCBS-S 값(시작 시각 이동 후처리), CP(short초) 값
- 최고 묶음 하나에 대해: CP long초 (v2 기본: 웜스타트 + 넓은 범위), CP long초 (예전 방식: 웜스타트 없음 + 휴리스틱 범위),
  CP 2×long초
- top-5 / top-10 = 앞 5개 / 10개 후보 CP(short초) 값의 최솟값 (총 CP 시간 5×short / 10×short)
모든 CP 해는 validate.py로 검사한다.
"""
import argparse
import copy
import csv
import json
import os
import sys
import time
import traceback
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pilots
from pilots import SEED, make_cfg, make_instance, run_phase1, rcbs_value, cp_solve, spearman
from run_v2 import ALL_SIZES, git_commit
from models.groupers import surrogate_fitness
from models.schedulers import ShiftBackWardScheduler


def top_k_with_seq(cfg, model_s, data, k, scan=5000):
    """pilots.top_k_groupings와 같은 규칙(fitness 순, 최소 배치 수, 서로 다른 묶음)에 job 순서도 함께 돌려준다."""
    cache = model_s.grouping_sequencer.fitness_cache
    ranked = sorted(cache.items(), key=lambda kv: kv[1])
    best_bins, seen, result = None, set(), []
    for i, (seq, fit) in enumerate(ranked):
        if i >= scan:
            break
        batch_list, rcbs_fit = rcbs_value(cfg, model_s, data, seq)
        if best_bins is None:
            best_bins = len(batch_list)
        if len(batch_list) > best_bins:
            continue
        key = frozenset(frozenset(pj.job.idx for pj in b.placed_job_list) for b in batch_list)
        if key in seen:
            continue
        seen.add(key)
        result.append((batch_list, rcbs_fit, seq))
        if len(result) >= k:
            break
    return result


def bws_value(cfg, batch_list, machines):
    """같은 묶음의 RCBS-S 일정 E/T (원래 batch 객체의 시각은 CP 초기해로 쓰이므로 복사본에서 계산)"""
    bl = copy.deepcopy(batch_list)
    order = cfg.heuristic_scheduling_sequencer[0].get_sequence_list(cfg, bl, machines)
    return ShiftBackWardScheduler().get_schedule(cfg, bl, order, machines)[1]


def done_keys(path, fitness='rcbs'):
    """끝난 (n, f, problem, seed). fitness 열이 있으면 같은 기본 평가로 돌린 행만 센다."""
    if not os.path.exists(path):
        return set()
    with open(path, encoding='utf-8-sig') as f:
        return {(r['n'], r['f'], r['problem'], r['seed']) for r in csv.DictReader(f)
                if r.get('k1') and r.get('fitness', 'rcbs') == fitness}


def append(path, header, row):
    """새 파일이면 header로 만들고, 있으면 그 파일의 열 순서를 따른다."""
    new = not os.path.exists(path)
    if not new:
        with open(path, encoding='utf-8-sig') as f:
            header = next(csv.reader(f))
    with open(path, 'a', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerow([row.get(h, '') for h in header])


RUN_HEADER = ['n', 'f', 'problem', 'seed', 'P1_time', 'P1_bins', 'P1_fitness', 'n_eval', 'n_gen', 'n_cands',
              'cand_time', 'rcbs_best', 'relaxed_best', 'bws_best', 'k1', 'k1_status', 'k1_old', 'k1_old_status',
              'k1_2x', 'k1_2x_status', 'top5', 'top10', 'best_cp_rank', 'rho_rcbs', 'rho_relaxed', 'rho_bws',
              'rho_mix', 'valid', 'commit', 'fitness']
CAND_HEADER = ['n', 'f', 'problem', 'seed', 'rank', 'bins', 'rcbs', 'relaxed', 'bws', 'cp_short', 'status', 'valid',
               'fitness']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sizes', nargs='*', default=None)
    parser.add_argument('--problems', nargs='*', type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument('--seeds', type=int, default=3)
    parser.add_argument('--k', type=int, default=10)
    parser.add_argument('--short', type=float, default=2)
    parser.add_argument('--long', type=float, default=10)
    parser.add_argument('--out', default=None, help='기본: results/v2/exp2_cp (rcbs), results/v3/exp2_cp (그 외)')
    parser.add_argument('--fitness', default=None, help='1단계 기본 평가 (rcbs / mix)')
    args = parser.parse_args()
    if args.fitness:
        pilots.set_default_fitness(args.fitness)
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sizes = [tuple(map(int, s.split('x'))) for s in args.sizes] if args.sizes else ALL_SIZES
    fitness = pilots.V2_CFG['grouping_fitness']
    args.out = args.out or ('results/v2/exp2_cp' if fitness == 'rcbs' else 'results/v3/exp2_cp')
    run_path, cand_path = args.out + '.csv', args.out + '_candidates.csv'
    for path in (run_path, cand_path):
        if os.path.exists(path) and fitness != 'rcbs':
            with open(path, encoding='utf-8-sig') as f:
                if 'fitness' not in next(csv.reader(f)):
                    raise SystemExit(f'{path}에는 fitness 열이 없습니다. --out으로 다른 경로를 지정하세요.')
    os.makedirs(os.path.dirname(run_path), exist_ok=True)
    commit = git_commit()
    with open(args.out + '.meta.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps({'commit': commit, 'started': datetime.now().isoformat(timespec='seconds'),
                            'sizes': sizes, 'problems': args.problems, 'seeds': args.seeds, 'k': args.k,
                            'short': args.short, 'long': args.long, 'shuffle': True,
                            'fitness': pilots.V2_CFG['grouping_fitness']}) + '\n')
    done = done_keys(run_path, fitness)
    for n, f in sizes:
        for p in args.problems:
            for s in range(args.seeds):
                seed = SEED + s
                key = (str(n), str(f), str(p), str(seed))
                if key in done:
                    continue
                tag = f'n={n} f={f} p={p} seed={seed}'
                try:
                    cfg = make_cfg()
                    data = make_instance(cfg, n, f, p, shuffle=True)
                    model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', seed)
                    t0 = time.time()
                    cands = top_k_with_seq(cfg, model_s, data, args.k)
                    cand_time = round(time.time() - t0, 2)
                    rows, valid = [], True
                    for rank, (bl, rf, _) in enumerate(cands):
                        relaxed = surrogate_fitness(bl, 'relaxed')
                        bws = bws_value(cfg, bl, data.machines)
                        fit, st, _, ok = cp_solve(cfg, model_c, bl, data, args.short)
                        valid &= ok
                        rows.append({'n': n, 'f': f, 'problem': p, 'seed': seed, 'rank': rank, 'bins': len(bl),
                                     'rcbs': rf, 'relaxed': relaxed, 'bws': bws, 'cp_short': fit, 'status': st,
                                     'valid': ok, 'fitness': fitness})
                    best_bl = cands[0][0]
                    row = {'n': n, 'f': f, 'problem': p, 'seed': seed, **info, 'n_cands': len(cands),
                           'cand_time': cand_time, 'rcbs_best': rows[0]['rcbs'], 'relaxed_best': rows[0]['relaxed'],
                           'bws_best': rows[0]['bws'], 'commit': commit, 'fitness': fitness}
                    for name, lim, warm, hor in [('k1', args.long, True, 'wide'),
                                                 ('k1_old', args.long, False, 'heuristic'),
                                                 ('k1_2x', 2 * args.long, True, 'wide')]:
                        fit, st, _, ok = cp_solve(cfg, model_c, best_bl, data, lim, warm, hor)
                        row[name], row[name + '_status'] = fit, st
                        valid &= ok
                    cp = [r['cp_short'] for r in rows]
                    row['top5'] = min(cp[:5])
                    row['top10'] = min(cp)
                    row['best_cp_rank'] = cp.index(min(cp))
                    mix = [(r['rcbs'] + r['relaxed']) / 2 for r in rows]
                    for name, vals in [('rho_rcbs', [r['rcbs'] for r in rows]),
                                       ('rho_relaxed', [r['relaxed'] for r in rows]),
                                       ('rho_bws', [r['bws'] for r in rows]), ('rho_mix', mix)]:
                        row[name] = spearman(vals, cp)
                    row['valid'] = valid
                    for r in rows:
                        append(cand_path, CAND_HEADER, r)
                    append(run_path, RUN_HEADER, row)   # 실행 행을 마지막에 써서, 끊기면 그 실행을 다시 돈다
                    print(f'[exp2] {tag} | P1 {info["P1_time"]}s bins {info["P1_bins"]} cands {len(cands)} '
                          f'| rcbs {row["rcbs_best"]} k1 {row["k1"]} old {row["k1_old"]} 2x {row["k1_2x"]} '
                          f'top5 {row["top5"]} top10 {row["top10"]} | rho {row["rho_rcbs"]} valid={valid}',
                          flush=True)
                except Exception:
                    with open(args.out + '.log', 'a', encoding='utf-8') as fh:
                        fh.write(f'[{datetime.now():%H:%M:%S}] {tag}\n{traceback.format_exc()}\n')
                    print(f'   !!! [Error] {tag}', flush=True)


if __name__ == '__main__':
    main()
