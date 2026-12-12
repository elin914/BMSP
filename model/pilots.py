"""논문 개정(v2)용 파일럿 실험.

사용법 (저장소 루트에서)
    python model/pilots.py cp          # CP 단계: 상위 k개 후보, 웜스타트/탐색 범위, RCBS-CP 순위 일치도
    python model/pilots.py oed         # GA 초기화: 평가 횟수를 맞춘 BRKGA vs OBRKGA, job 번호 섞기
    python model/pilots.py surrogate   # 1단계 평가 방식: RCBS vs 대리 목적함수
    python model/pilots.py all         # 위 세 개를 차례로
    --quick : 아주 작게 돌려서 코드만 확인

결과: results/v2_pilots/<이름>_<시각>.csv (실행마다 한 행, 끝날 때마다 바로 기록) + 에러는 .log
모든 최종 해는 validate.py로 검사하고 결과를 'valid' 열에 남긴다.
"""
import argparse
import copy
import csv
import os
import sys
import time
import traceback
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd

from config import Config
from data import Data
from utils import set_random_seed
from models import test_model_builder
from validate import validate_solution

SEED = 42
OUT_DIR = './results/v2_pilots'

# v2 공통 설정: 가상 데이터용 BW/CP, 모든 GA 같은 조기 종료(30), 로그 끔
V2_CFG = {
    'scheduler': 'BW', 'integrated_scheduler': 'CP', 'grouper': 'ABFF', 'local_grouper': 'ABFF',
    'scheduling_sequencer': 'LDD', 'verbose': False, 'cp_log': False,
    'use_starting_point': True, 'cp_horizon': 'wide', 'cp_objective': 'end_eval',
    'GAgrouper_parameter': {'early_stop_count': 30},
    'grouping_fitness': 'rcbs',   # 1단계 기본 평가 (run_* 스크립트의 --fitness로 바꿈: rcbs / mix)
}


def set_default_fitness(mode):
    """모든 실험의 1단계 기본 평가를 바꾼다 (명시적으로 평가를 지정한 방법(sur_*)은 그대로)."""
    if mode not in ('rcbs', 'mix', 'relaxed'):
        raise ValueError(mode)
    V2_CFG['grouping_fitness'] = mode


class RowWriter:
    def __init__(self, name):
        os.makedirs(OUT_DIR, exist_ok=True)
        if V2_CFG.get('grouping_fitness', 'rcbs') != 'rcbs':   # 기본 평가를 바꿨으면 파일 이름에 표시
            name = f"{name}_{V2_CFG['grouping_fitness']}"
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.path = os.path.join(OUT_DIR, f'{name}_{stamp}.csv')
        self.log_path = os.path.splitext(self.path)[0] + '.log'
        self.header = None

    def write(self, row):
        if self.header is None:
            self.header = list(row)
            with open(self.path, 'w', newline='', encoding='utf-8-sig') as f:
                csv.writer(f).writerow(self.header)
        with open(self.path, 'a', newline='', encoding='utf-8-sig') as f:
            csv.writer(f).writerow([row.get(h, '') for h in self.header])

    def error(self, context):
        print(f'   !!! [Error] {context}')
        with open(self.log_path, 'a', encoding='utf-8') as f:
            f.write(f'[{datetime.now():%H:%M:%S}] {context}\n{traceback.format_exc()}\n')


def make_cfg(overrides=None):
    cfg = Config()
    for src in (V2_CFG, overrides or {}):
        for key, value in src.items():
            if isinstance(value, dict) and isinstance(getattr(cfg, key, None), dict):
                getattr(cfg, key).update(copy.deepcopy(value))
            else:
                setattr(cfg, key, copy.deepcopy(value))
    return cfg


def make_instance(cfg, n_jobs, n_families, problem, shuffle=False):
    cfg.data_instance.update(total_n_jobs=n_jobs, n_families=n_families, shuffle_jobs=shuffle)
    cfg.random_seed = SEED + problem
    set_random_seed(cfg.random_seed)
    data = Data()
    data.make_data(cfg)
    return data


def run_phase1(cfg, data, algorithm, algorithm_seed):
    cfg.grouping_sequencer = algorithm
    model_s, model_c = test_model_builder(cfg)
    set_random_seed(algorithm_seed)
    start = time.time()
    batch_list, fitness = model_s.solve_phase1(cfg, data.job_list, data.machines)
    info = {'P1_time': round(time.time() - start, 2), 'P1_bins': len(batch_list), 'P1_fitness': fitness,
            'n_eval': getattr(model_s.grouping_sequencer, 'n_evaluations', ''),
            'n_gen': getattr(model_s.grouping_sequencer, 'n_generations', '')}
    return model_s, model_c, batch_list, info


def rcbs_value(cfg, model_s, data, job_sequence):
    """같은 job 순서로 묶은 결과를 RCBS(LDD+BW) 일정으로 평가 (대리 목적함수 실험에서도 같은 기준으로 비교)"""
    mode = getattr(cfg, 'grouping_fitness', 'rcbs')
    cfg.grouping_fitness = 'rcbs'
    try:
        return model_s.grouper.create_batch_list(cfg, data.job_list, list(job_sequence), data.machines)
    finally:
        cfg.grouping_fitness = mode


def top_k_groupings(cfg, model_s, data, k):
    """GA가 평가한 모든 해 중 fitness 순으로, 배치 수가 최소인 서로 다른 묶음 k개.
    (사전식 목적이라 배치 수가 더 많은 묶음은 CP를 거쳐도 이길 수 없으므로 제외)"""
    cache = model_s.grouping_sequencer.fitness_cache
    ranked = sorted(cache.items(), key=lambda kv: kv[1])
    best_bins = None
    seen, result = set(), list()
    for i, (seq, fit) in enumerate(ranked):
        if i >= 5000:  # 같은 묶음이 다른 순서로 많이 반복될 수 있으므로 검사 개수 상한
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
        result.append((batch_list, rcbs_fit, fit))
        if len(result) >= k:
            break
    return result


def cp_solve(cfg, model_c, batch_list, data, limit, warm=True, horizon='wide'):
    cfg.cp_search_time_limit = limit
    cfg.use_starting_point = warm
    cfg.cp_horizon = horizon
    start = time.time()
    schedule_list, fitness = model_c.solve_phase2(cfg, batch_list, data.machines)
    elapsed = round(time.time() - start, 2)
    errors = validate_solution(batch_list, schedule_list, data.job_list, data.machines, fitness)
    status = getattr(model_c.integrated_scheduler, 'solve_status', '')
    return fitness, status, elapsed, not errors


def spearman(xs, ys):
    if len(xs) < 3 or len(set(xs)) < 2 or len(set(ys)) < 2:
        return ''
    s = pd.DataFrame({'x': xs, 'y': ys})
    return round(s['x'].rank().corr(s['y'].rank()), 3)


# ---------------------------------------------------------------------------------------------------------
def pilot_cp(quick=False):
    """CP 단계 파일럿.
    - k1_old  : 최고 묶음 1개, 10초, 웜스타트 없음, 예전 탐색 범위(휴리스틱 종료 시각) -> 예전 방식
    - k1_10   : 최고 묶음 1개, 10초, 웜스타트 + 넓은 범위 (v2 기본)
    - k1_20   : 최고 묶음 1개, 20초
    - topK_2  : 상위 K개 묶음을 각 2초로 풀고 최선 (K=5면 총 10초, K=10이면 총 20초)
    - spearman: 상위 후보들의 RCBS 값과 CP(2초) 값의 순위 상관
    """
    writer = RowWriter('cp')
    detail = RowWriter('cp_candidates')
    sizes = [(30, 3)] if quick else [(60, 3), (60, 6), (120, 3), (120, 6)]
    problems = [0] if quick else [0, 1]
    seeds = [SEED] if quick else [SEED, SEED + 1, SEED + 2]
    k_max, short = (3, 1) if quick else (10, 2)
    lim1, lim2 = (2, 4) if quick else (10, 20)
    for n, f in sizes:
        for p in problems:
            for s in seeds:
                tag = f'n={n} f={f} p={p} seed={s}'
                try:
                    cfg = make_cfg()
                    data = make_instance(cfg, n, f, p)
                    model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', s)
                    row = {'n': n, 'f': f, 'problem': p, 'seed': s, **info}
                    cands = top_k_groupings(cfg, model_s, data, k_max)
                    row['n_cands'] = len(cands)
                    row['rcbs_best'] = cands[0][1]
                    cp_vals, rcbs_vals, valid = [], [], True
                    for rank, (bl, rf, gf) in enumerate(cands):
                        fit, st, el, ok = cp_solve(cfg, model_c, bl, data, short)
                        valid &= ok
                        cp_vals.append(fit)
                        rcbs_vals.append(rf)
                        detail.write({'n': n, 'f': f, 'problem': p, 'seed': s, 'rank': rank,
                                      'rcbs': rf, 'cp_short': fit, 'status': st, 'valid': ok})
                    best_bl = cands[0][0]
                    for name, lim, warm, hor in [('k1_old', lim1, False, 'heuristic'), ('k1_10', lim1, True, 'wide'),
                                                 ('k1_20', lim2, True, 'wide')]:
                        fit, st, el, ok = cp_solve(cfg, model_c, best_bl, data, lim, warm, hor)
                        row[name], row[name + '_status'] = fit, st
                        valid &= ok
                    for k in (5, 10) if not quick else (2, 3):
                        row[f'top{k}_short'] = min(cp_vals[:k])
                    row['spearman'] = spearman(rcbs_vals, cp_vals)
                    row['valid'] = valid
                    writer.write(row)
                    print(f'[cp] {tag} | P1 {info["P1_time"]}s bins {info["P1_bins"]} rcbs {row["rcbs_best"]} '
                          f'| old {row["k1_old"]} k1_10 {row["k1_10"]} k1_20 {row["k1_20"]} '
                          f'| top-k {[row[c] for c in row if c.startswith("top")]} | rho {row["spearman"]}',
                          flush=True)
                except Exception:
                    writer.error(f'cp {tag}')
    return writer.path


def pilot_oed(quick=False):
    """평가 횟수 예산을 같게 두고(조기 종료 끔) BRKGA vs OBRKGA, 원래 job 번호 vs 섞은 번호."""
    writer = RowWriter('oed')
    sizes = [(30, 3)] if quick else [(60, 3), (60, 6), (120, 3), (120, 6)]
    seeds = [SEED] if quick else [SEED, SEED + 1, SEED + 2]
    budget = 3000 if quick else 30000
    for n, f in sizes:
        for shuffle in (False, True):
            for algorithm in ('BRKGA', 'OBRKGA'):
                for s in seeds:
                    tag = f'n={n} f={f} shuffle={shuffle} {algorithm} seed={s}'
                    try:
                        cfg = make_cfg({'GAgrouper_parameter': {'early_stop_count': 10 ** 9,
                                                                'max_evaluations': budget}})
                        data = make_instance(cfg, n, f, 0, shuffle=shuffle)
                        _, _, _, info = run_phase1(cfg, data, algorithm, s)
                        writer.write({'n': n, 'f': f, 'shuffle': shuffle, 'algorithm': algorithm, 'seed': s,
                                      'budget': budget, **info})
                        print(f'[oed] {tag} | {info}', flush=True)
                    except Exception:
                        writer.error(f'oed {tag}')
    return writer.path


def pilot_surrogate(quick=False):
    """1단계 GA의 평가 방식만 바꾸고(나머지 동일) 최종 CP 결과 비교.
    rcbs = 제안(일정 휴리스틱으로 간접 평가), relaxed = 용량·RC 무시한 배치별 최소 E/T,
    due_dev / both_dev = 배치 안 납기(/release) 쌍별 차이 합 (예전 실험 1의 대리 목적함수)"""
    writer = RowWriter('surrogate')
    sizes = [(30, 3)] if quick else [(60, 3), (60, 6), (120, 3), (120, 6)]
    seeds = [SEED] if quick else [SEED, SEED + 1, SEED + 2]
    limit = 2 if quick else 10
    for n, f in sizes:
        for mode in ('rcbs', 'relaxed', 'due_dev', 'both_dev'):
            for s in seeds:
                tag = f'n={n} f={f} {mode} seed={s}'
                try:
                    cfg = make_cfg({'grouping_fitness': mode})
                    data = make_instance(cfg, n, f, 0)
                    model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', s)
                    best_seq = min(model_s.grouping_sequencer.fitness_cache.items(), key=lambda kv: kv[1])[0]
                    bl, rcbs_fit = rcbs_value(cfg, model_s, data, best_seq)
                    fit, st, el, ok = cp_solve(cfg, model_c, bl, data, limit)
                    writer.write({'n': n, 'f': f, 'mode': mode, 'seed': s, **info, 'bins': len(bl),
                                  'rcbs': rcbs_fit, 'cp': fit, 'cp_status': st, 'cp_time': el, 'valid': ok})
                    print(f'[sur] {tag} | bins {len(bl)} rcbs {rcbs_fit} cp {fit} ({info["P1_time"]}s)', flush=True)
                except Exception:
                    writer.error(f'surrogate {tag}')
    return writer.path


def pilot_packer(quick=False):
    """묶기 규칙 비교: HBFF(납기 근접 배치 우선, ABFF) vs GBFF(모든 배치에서 공간 최적 EMS).
    사전식 목적에서 배치 수가 먼저이므로, HBFF의 납기 우선 선택이 배치 수를 늘리는지 확인."""
    writer = RowWriter('packer')
    sizes = [(30, 3)] if quick else [(60, 3), (60, 6), (120, 3), (120, 6)]
    seeds = [SEED] if quick else [SEED, SEED + 1, SEED + 2]
    limit = 2 if quick else 10
    for n, f in sizes:
        for packer in ('ABFF', 'GBFF'):
            for s in seeds:
                tag = f'n={n} f={f} {packer} seed={s}'
                try:
                    cfg = make_cfg({'grouper': packer, 'local_grouper': packer})
                    data = make_instance(cfg, n, f, 0)
                    model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', s)
                    fit, st, el, ok = cp_solve(cfg, model_c, batch_list, data, limit)
                    writer.write({'n': n, 'f': f, 'packer': packer, 'seed': s, **info, 'bins': len(batch_list),
                                  'cp': fit, 'cp_status': st, 'valid': ok})
                    print(f'[pack] {tag} | bins {len(batch_list)} rcbs {info["P1_fitness"]} cp {fit} '
                          f'({info["P1_time"]}s)', flush=True)
                except Exception:
                    writer.error(f'packer {tag}')
    return writer.path


def pilot_exact(quick=False, problems=None, name='exact'):
    """작은 인스턴스에서 정확해(CP-SAT, 사전식 2단계)와 제안 방법(GA+CP, 상위 5개) 비교."""
    from exact_cpsat import solve_exact
    from models.integrated_schedulers import assign_machines
    writer = RowWriter(name)
    sizes = [(8, 2)] if quick else [(10, 2), (10, 3), (15, 2), (15, 3), (20, 2), (20, 3)]
    problems = problems if problems is not None else [0]
    limit = 10 if quick else 60
    for n, f in sizes:
        for p in problems:
            tag = f'n={n} f={f} p={p}'
            try:
                cfg = make_cfg()
                data = make_instance(cfg, n, f, p)
                ex = solve_exact(data.job_list, data.machines, time_limit=limit, workers=4)
                ok = ''
                if ex['batch_list']:
                    sched = assign_machines(ex['batch_list'], data.machines.n_machine)
                    ok = not validate_solution(ex['batch_list'], sched, data.job_list, data.machines, ex['et'])
                model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', SEED)
                k1, _, _, ok1 = cp_solve(cfg, model_c, batch_list, data, 10)
                cands = top_k_groupings(cfg, model_s, data, 5)
                top5 = min(cp_solve(cfg, model_c, bl, data, 2)[0] for bl, _, _ in cands)
                writer.write({'n': n, 'f': f, 'problem': p, 'exact_bins': ex['bins'], 'exact_et': ex['et'],
                              'exact_bound': ex['et_bound'], 'exact_status1': ex['status1'],
                              'exact_status2': ex['status2'], 'exact_time': ex['time'], 'exact_valid': ok,
                              'prop_bins': len(batch_list), 'prop_k1': k1, 'prop_top5': top5,
                              'prop_time': info['P1_time'], 'prop_valid': ok1})
                print(f'[exact] {tag} | exact {ex["bins"]}/{ex["et"]} ({ex["status1"]},{ex["status2"]}) '
                      f'| prop {len(batch_list)}/{k1} top5 {top5}', flush=True)
            except Exception:
                writer.error(f'exact {tag}')
    return writer.path


def pilot_case(quick=False):
    """실데이터 기반 인스턴스(2013년 매월 1일 시작 60일 창): 1단계는 합성 문제와 같은 GA(HBFF+RCBS),
    실제 시간 제약(달력, 같은 제작처 3일 간격, 바지 정비, 시작일 중복 금지)은 CP에만 추가 (real_v2.py)."""
    from datetime import date
    from real_v2 import load_instance, solve_real_cp, validate_real
    writer = RowWriter('case')
    months = [4] if quick else list(range(2, 12))
    limit = 10 if quick else 60
    for month in months:
        tag = f'2013-{month:02d}-01 60d'
        try:
            inst = load_instance(date(2013, month, 1), 60)
            cfg = make_cfg()
            data = Data()
            data.job_list, data.machines = inst.job_list, inst.machines
            model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', SEED)
            rcbs_violations = len(validate_real(batch_list, inst))
            t0 = time.time()
            fit, status = solve_real_cp(batch_list, inst, limit)
            errors = validate_real(batch_list, inst, fit) if fit is not None else ['no solution']
            writer.write({'window': tag, 'jobs': len(inst.job_list), **info, 'bins': len(batch_list),
                          'rcbs_et': info['P1_fitness'], 'rcbs_violations': rcbs_violations,
                          'cp_et': fit, 'cp_status': status, 'cp_time': round(time.time() - t0, 1),
                          'valid': not errors})
            print(f'[case] {tag} | jobs {len(inst.job_list)} bins {len(batch_list)} rcbs {info["P1_fitness"]} '
                  f'(위반 {rcbs_violations}) -> CP {fit} {status} valid={not errors}', flush=True)
        except Exception:
            writer.error(f'case {tag}')
    return writer.path


def pilot_case_topk(quick=False):
    """실데이터 창에서 같은 CP 총시간(60초)으로 최고 묶음 1개 vs 상위 5개(각 12초)를 확장 CP로 풀어 최선 선택.
    1단계 평가는 실제 제약을 모르므로, 상위 후보를 실제 제약 아래에서 다시 평가하는 효과를 본다."""
    from datetime import date
    from real_v2 import load_instance, solve_real_cp, validate_real
    writer = RowWriter('case_topk')
    months = [4] if quick else list(range(2, 12))
    total = 10 if quick else 60
    for month in months:
        tag = f'2013-{month:02d}-01 60d'
        try:
            inst = load_instance(date(2013, month, 1), 60)
            cfg = make_cfg()
            data = Data()
            data.job_list, data.machines = inst.job_list, inst.machines
            model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', SEED)
            k1, st1 = solve_real_cp(batch_list, inst, total)
            ok1 = not validate_real(batch_list, inst, k1)
            cands = top_k_groupings(cfg, model_s, data, 5)
            vals, oks = [], []
            for bl, _, _ in cands:
                v, st = solve_real_cp(bl, inst, total / len(cands))
                vals.append(v if v is not None else float('inf'))
                oks.append(v is not None and not validate_real(bl, inst, v))
            best_rank = vals.index(min(vals))
            writer.write({'window': tag, 'jobs': len(inst.job_list), 'bins': len(batch_list), 'k1_60s': k1,
                          'top5_12s': min(vals), 'best_rank': best_rank, 'n_cands': len(cands),
                          'cand_values': ' '.join(str(v) for v in vals), 'valid': ok1 and all(oks)})
            print(f'[case_topk] {tag} | k1 {k1} top5 {min(vals)} (최선 후보 순위 {best_rank}) {vals}', flush=True)
        except Exception:
            writer.error(f'case_topk {tag}')
    return writer.path


PILOTS = {'case_topk': pilot_case_topk, 'cp': pilot_cp, 'oed': pilot_oed, 'surrogate': pilot_surrogate, 'packer': pilot_packer,
          'exact': pilot_exact, 'case': pilot_case,
          'exact_full': lambda quick=False: pilot_exact(quick, problems=[0, 1, 2, 3, 4], name='exact_full')}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('name', choices=list(PILOTS) + ['all'])
    parser.add_argument('--quick', action='store_true')
    parser.add_argument('--fitness', default=None, help='1단계 기본 평가 (rcbs / mix)')
    args = parser.parse_args()
    if args.fitness:
        set_default_fitness(args.fitness)
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    names = list(PILOTS) if args.name == 'all' else [args.name]
    for name in names:
        t0 = time.time()
        path = PILOTS[name](args.quick)
        print(f'[*] {name} 끝 ({time.time() - t0:.0f}s): {path}', flush=True)


if __name__ == '__main__':
    main()
