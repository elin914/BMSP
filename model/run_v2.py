"""v2 본 실험 실행기 (논문 개정용). 끊겨도 이어서 돌릴 수 있게, 끝난 (인스턴스, 방법, seed)는 건너뛴다.

사용법 (저장소 루트에서)
    python model/run_v2.py --list
    python model/run_v2.py exp3 --sizes 60x3 120x6 --problems 0 1 --seeds 3
    python model/run_v2.py exp3 --out results/v2/exp3.csv     # 같은 파일로 다시 실행하면 이어서 진행

방법(METHODS)
    prop        : OBRKGA(HBFF+RCBS 평가) -> 최고 묶음 1개를 CP로 (v2: 웜스타트, 넓은 시작 범위, end_eval)
    prop_topK   : 같은 GA -> 배치 수 최소인 상위 K개 묶음을 CP로 (시간 제한을 K로 나눔) -> 최선
    rkga / brkga: 1단계 GA만 바꾼 prop (실험 2)
    sur_<mode>  : 1단계 평가를 대리 목적함수로 (relaxed / due_dev / both_dev) -> CP (실험 1)
    <rule>_cp   : EDD / SST / LA / SA(면적 오름차순) 순서로 HBFF 묶기 -> CP
    sima_cp / tabu_cp : 1단계 SA / Tabu -> CP
    gaga        : OBRKGA 묶기 -> OBRKGA 배치 순서 + BW 스케줄 (CP 없음)
모든 최종 해는 validate.py로 검사한다 ('valid' 열).
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time
import traceback
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pilots
from pilots import SEED, make_cfg, make_instance, run_phase1, top_k_groupings, cp_solve, rcbs_value
from validate import validate_solution
from models import test_model_builder

CP_LIMIT = 10
STOCHASTIC_SEEDS = 10


def _cp_on(cfg, model_c, batch_list, data, limit=CP_LIMIT):
    fit, status, elapsed, ok = cp_solve(cfg, model_c, batch_list, data, limit)
    return {'bins': len(batch_list), 'et': fit, 'p2_time': elapsed, 'cp_status': status, 'valid': ok}


def m_ga_cp(algorithm, grouping_fitness=None, k=1, budget=None, extra=None, cp_total=None, time_total=None,
            per_cand=2.0, parallel=False):
    """budget: 평가 횟수 예산(조기 종료 끔). None이면 조기 종료 30세대 (v2 기본). extra: 추가 cfg 덮어쓰기
    grouping_fitness: None이면 기본 평가(pilots.V2_CFG, --fitness로 바꿈)
    time_total: 전체 시간(초)을 맞추는 변형. CP 총시간 = time_total - GA 시간 - 후보 추출 시간,
                후보 수 = min(k, CP 총시간 / per_cand) (최소 1개)
    parallel: 후보마다 CP 시간 = CP_LIMIT (상위 1개와 같음). 후보들은 서로 독립이라 동시에 돌릴 수 있으므로
              p2_time = 후보 추출 시간 + 가장 긴 후보의 CP 시간(동시 실행 시 벽시계 시간),
              p2_seq = 후보 추출 시간 + 모든 후보의 CP 시간 합(여기서 실제로 한 개씩 돌린 시간)"""
    def run(n, f, p, seed, shuffle):
        fitness = grouping_fitness or pilots.V2_CFG['grouping_fitness']
        overrides = {'grouping_fitness': fitness, **(extra or {})}
        if budget is not None:
            overrides['GAgrouper_parameter'] = {'early_stop_count': 10 ** 9, 'max_evaluations': budget}
        cfg = make_cfg(overrides)
        data = make_instance(cfg, n, f, p, shuffle)
        model_s, model_c, batch_list, info = run_phase1(cfg, data, algorithm, seed)
        if k == 1 and fitness == 'rcbs':
            res = _cp_on(cfg, model_c, batch_list, data)
        elif k == 1:
            best_seq = min(model_s.grouping_sequencer.fitness_cache.items(), key=lambda kv: kv[1])[0]
            bl, _ = rcbs_value(cfg, model_s, data, best_seq)
            res = _cp_on(cfg, model_c, bl, data)
        else:
            t0 = time.time()
            cands = top_k_groupings(cfg, model_s, data, k)
            elapsed = time.time() - t0  # 후보 추출 시간도 2단계 시간에 포함
            total = cp_total or CP_LIMIT
            if time_total is not None:
                total = max(per_cand, time_total - info['P1_time'] - elapsed)
                cands = cands[:max(1, min(len(cands), int(total // per_cand)))]
            results = []
            for bl, _, _ in cands:
                r = _cp_on(cfg, model_c, bl, data, CP_LIMIT if parallel else total / len(cands))
                results.append(r)
            seq = elapsed + sum(r['p2_time'] for r in results)
            wall = elapsed + max(r['p2_time'] for r in results) if parallel else seq
            best = min(results, key=lambda r: r['et'])
            # valid: 모든 후보의 CP 해가 검증을 통과했는지 (선택된 해만이 아니라)
            res = dict(best, p2_time=round(wall, 2), p2_seq=round(seq, 2), n_cands=len(cands),
                       valid=all(r['valid'] for r in results))
        return {**info, **res}
    return run


def m_rule_cp(sequencer):
    def run(n, f, p, seed, shuffle):
        cfg = make_cfg()
        data = make_instance(cfg, n, f, p, shuffle)
        model_s, model_c, batch_list, info = run_phase1(cfg, data, sequencer, seed)
        return {**info, **_cp_on(cfg, model_c, batch_list, data)}
    return run


# 평가 횟수 예산을 GA(제안 방법)와 맞춘 SA/Tabu: 실험 1의 제안 방법 평가 횟수 중앙값(규모별)에 맞춤
EQ_BUDGET = {30: 35000, 60: 100000, 120: 150000}


def m_meta_eq(sequencer):
    def run(n, f, p, seed, shuffle):
        budget = EQ_BUDGET[n]
        key = 'sa_iterations' if sequencer == 'SimA' else 'tabu_iterations'
        value = budget if sequencer == 'SimA' else budget // 50
        cfg = make_cfg({'GAgrouper_parameter': {key: value}})
        data = make_instance(cfg, n, f, p, shuffle)
        model_s, model_c, batch_list, info = run_phase1(cfg, data, sequencer, seed)
        return {**info, **_cp_on(cfg, model_c, batch_list, data)}
    return run


def m_gaga(n, f, p, seed, shuffle):
    cfg = make_cfg({'scheduling_sequencer': 'OBRKGA', 'GAsequencer_parameter': {'early_stop_count': 30}})
    data = make_instance(cfg, n, f, p, shuffle)
    model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', seed)
    start = time.time()
    schedule_list, fit = model_s.solve_phase2(cfg, batch_list, data.machines)
    ok = not validate_solution(batch_list, schedule_list, data.job_list, data.machines, fit)
    return {**info, 'bins': len(batch_list), 'et': fit, 'p2_time': round(time.time() - start, 2),
            'cp_status': '', 'valid': ok}


def m_batc(with_cp, extended=False):
    """외부 비교 기준: 시간 창 BATC-II 디스패칭(2D 패킹 적용, 파라미터 격자에서 최선, model/baselines.py).
    extended: 준비 대기 할인·이른 배치 늦춤까지 포함한 격자. with_cp면 그 묶음을 CP로 다시 스케줄"""
    def run(n, f, p, seed, shuffle):
        from baselines import batc_best
        cfg = make_cfg()
        data = make_instance(cfg, n, f, p, shuffle)
        bl, sl, et, ok, params, elapsed = batc_best(data, extended)
        info = {'P1_time': elapsed, 'P1_bins': len(bl), 'P1_fitness': et}
        if not with_cp:
            return {**info, 'bins': len(bl), 'et': et, 'p2_time': 0, 'cp_status': str(params), 'valid': ok}
        cfg.grouping_sequencer = 'OBRKGA'   # 빌더 요구사항일 뿐, GA는 돌리지 않음
        model_s, model_c = test_model_builder(cfg)
        res = _cp_on(cfg, model_c, bl, data)
        # CP의 초기해는 같은 묶음의 RCBS 일정이므로, 디스패칭 일정이 더 좋으면 그것을 보고한다(같은 묶음, 둘 다 검증됨)
        if ok and (not res['valid'] or et < res['et']):
            res.update(et=et, valid=ok, cp_status=f"{res['cp_status']}/dispatch kept")
        return {**info, **res}
    return run




def m_alns(n, f, p, seed, shuffle, time_total=None):
    """외부 비교 기준: 묶음 기반 ALNS(Ropke & Pisinger 2006 틀, model/alns.py) -> 최고 묶음을 CP로.
    평가 = 제안 방법과 같은 1단계 평가, 예산 = GA 수준 평가 횟수(EQ_BUDGET)
    time_total: 전체 시간 맞춤 변형. ALNS 시간 제한 = time_total - CP_LIMIT (예산은 상한으로만 남음)"""
    from alns import ALNS
    cfg = make_cfg()
    cfg.grouping_sequencer = 'OBRKGA'   # 빌더 요구사항일 뿐
    data = make_instance(cfg, n, f, p, shuffle)
    model_s, model_c = test_model_builder(cfg)
    limit = None if time_total is None else time_total - CP_LIMIT
    bl, rcbs, info = ALNS(cfg, data, budget=EQ_BUDGET[n], time_limit=limit, seed=seed).solve()
    res = _cp_on(cfg, model_c, bl, data)
    return {'P1_time': info['time'], 'P1_bins': len(bl), 'P1_fitness': rcbs, 'n_eval': info['n_eval'],
            'n_gen': info['iters'], **res}


def m_cpsat(limit):
    """외부 비교 기준: 전체 문제를 한 모델로 푸는 정확해 모델(CP-SAT, 4스레드, 시간 제한).
    배치 수 상한 = BATC 디스패칭 해의 배치 수(우리 방법의 해는 쓰지 않음), 초기해 힌트 없음."""
    def run(n, f, p, seed, shuffle):
        from baselines import batc_best
        from exact_cpsat import solve_exact
        from models.integrated_schedulers import assign_machines
        cfg = make_cfg()
        data = make_instance(cfg, n, f, p, shuffle)
        ub = len(batc_best(data)[0])
        res = solve_exact(data.job_list, data.machines, max_batches=ub, time_limit=limit, workers=4)
        info = {'P1_time': res['time'], 'p2_time': 0, 'P1_bins': ub,
                'cp_status': f"{res['status1']}/{res['status2']}"}
        if not res.get('batch_list'):
            return {**info, 'bins': res['bins'], 'et': '', 'valid': False}
        schedule = assign_machines(res['batch_list'], data.machines.n_machine)
        ok = not validate_solution(res['batch_list'], schedule, data.job_list, data.machines, res['et'])
        return {**info, 'bins': res['bins'], 'et': res['et'], 'P1_fitness': res['et_bound'], 'valid': ok}
    return run


METHODS = {
    'prop': (m_ga_cp('OBRKGA'), True),
    'prop_top5': (m_ga_cp('OBRKGA', k=5), True),     # v3 초안: 상위 5개에 CP 10초를 나눔 (2초씩)
    'prop_top5p': (m_ga_cp('OBRKGA', k=5, parallel=True), True),   # 기본 설정: 상위 5개, 후보마다 10초, 동시 실행 가정
    'prop_top10': (m_ga_cp('OBRKGA', k=10), True),
    'prop_t120': (m_ga_cp('OBRKGA', k=50, time_total=120), True),   # CP-SAT 120초와 같은 전체 시간: 남는 시간을 상위 묶음에 2초씩
    'rkga': (m_ga_cp('RKGA'), True),
    'brkga': (m_ga_cp('BRKGA'), True),
    'rkga_b30k': (m_ga_cp('RKGA', budget=30000), True),
    'brkga_b30k': (m_ga_cp('BRKGA', budget=30000), True),
    'obrkga_b30k': (m_ga_cp('OBRKGA', budget=30000), True),
    'sur_relaxed': (m_ga_cp('OBRKGA', 'relaxed'), True),
    'sur_mix': (m_ga_cp('OBRKGA', 'mix'), True),   # (RCBS + relaxed) / 2
    'sur_rcbs': (m_ga_cp('OBRKGA', 'rcbs'), True),   # RCBS만 (기본 평가를 mix로 바꿨을 때 비교용)
    'sur_mix25': (m_ga_cp('OBRKGA', 'mix', extra={'grouping_mix_weight': 0.25}), True),   # 0.25 RCBS + 0.75 relaxed
    'sur_mix75': (m_ga_cp('OBRKGA', 'mix', extra={'grouping_mix_weight': 0.75}), True),   # 0.75 RCBS + 0.25 relaxed
    # 디코더 개선 후보: HBFF-R(release를 보는 배치 선택), RCBS-S(시작 시각 후처리)
    'prop_rbff': (m_ga_cp('OBRKGA', extra={'grouper': 'RBFF', 'local_grouper': 'RBFF'}), True),
    'prop_bws': (m_ga_cp('OBRKGA', extra={'local_scheduler': 'BWS'}), True),
    'prop_rbff_bws': (m_ga_cp('OBRKGA', extra={'grouper': 'RBFF', 'local_grouper': 'RBFF', 'local_scheduler': 'BWS'}), True),
    # 패커 비교: 납기 근접 배치 우선(HBFF) 대신 모든 열린 배치에서 가장 잘 맞는 공간(GBFF)
    'prop_gbff': (m_ga_cp('OBRKGA', extra={'grouper': 'GBFF', 'local_grouper': 'GBFF'}), True),
    'sur_due_dev': (m_ga_cp('OBRKGA', 'due_dev'), True),
    'sur_both_dev': (m_ga_cp('OBRKGA', 'both_dev'), True),
    'edd_cp': (m_rule_cp('EDD'), False),
    'sst_cp': (m_rule_cp('SST'), False),
    'la_cp': (m_rule_cp('LA'), False),
    'sa_area_cp': (m_rule_cp('SA'), False),
    'sima_cp': (m_rule_cp('SimA'), True),
    'tabu_cp': (m_rule_cp('Tabu'), True),
    'sima_eq': (m_meta_eq('SimA'), True),     # 평가 예산 = GA 수준 (EQ_BUDGET)
    'tabu_eq': (m_meta_eq('Tabu'), True),
    'gaga': (m_gaga, True),
    'batc': (m_batc(False), False),      # 외부 비교 기준: 문헌형 BATC-II (결정적)
    'batc_x': (m_batc(False, True), False),   # 확장형 격자 (E/T용 늦춤 등)
    'batc_cp': (m_batc(True, True), False),   # 확장형 최선 묶음 + CP
    'alns_cp': (m_alns, True),           # 외부 비교 기준: 묶음 기반 ALNS + CP
    'alns_t120': (lambda n, f, p, seed, shuffle: m_alns(n, f, p, seed, shuffle, time_total=120), True),  # 전체 120초
    'cpsat120': (m_cpsat(120), False),   # 외부 비교 기준: 단일 정확해 모델, 120초 (P1_fitness = E/T 하한)
}

ALL_SIZES = [(30, 3), (30, 6), (60, 3), (60, 6), (120, 3), (120, 6)]
EXPERIMENTS = {
    'exp1': ['prop', 'sur_relaxed', 'sur_due_dev', 'sur_both_dev'],
    'exp2': ['rkga_b30k', 'brkga_b30k', 'obrkga_b30k'],   # 평가 예산 동일 (부록용)
    'exp3': ['edd_cp', 'sst_cp', 'la_cp', 'sima_cp', 'tabu_cp', 'gaga', 'prop', 'prop_top5'],
    'exp3_eq': ['sima_eq', 'tabu_eq'],
    'exp3_top5p': ['prop_top5p'],   # 실험 2b 결과로 바꾼 기본 설정 (실험 3과 같은 인스턴스·seed)
    'ext': ['batc', 'batc_cp', 'cpsat120'],
    'ext_batc': ['batc', 'batc_x', 'batc_cp'],   # BATC 수정판 재실행 (문헌 공식 확인 후)
    'ext_alns': ['alns_cp'],   # 외부 비교 기준 (디스패칭, 디스패칭+CP, 단일 정확해 모델)
    'timematch_alns': ['alns_t120'],   # ALNS + CP, 전체 120초 (prop_t120, cpsat120과 같은 시간)
    'mixw': ['sur_mix25', 'sur_mix75', 'sur_mix'],   # mix 가중치 민감도 (w = RCBS 비중)
    'supp': ['prop_gbff', 'rkga_b30k', 'brkga_b30k', 'obrkga_b30k'],   # 부록: 패커 비교 + 같은 예산의 GA 변형(OED 초기해)
    'improve': ['sur_mix', 'prop_rbff', 'prop_bws', 'prop_rbff_bws'],   # 실험 1과 같은 인스턴스·seed로 비교   # 코드 검토 후 추가: SA/Tabu를 GA와 같은 평가 예산으로
}


def git_commit():
    try:
        return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], text=True).strip()
    except Exception:
        return ''


def done_keys(path, fitness='rcbs'):
    """이미 끝난 (n, f, problem, method, seed). fitness 열이 있으면 같은 기본 평가로 돌린 행만 센다."""
    if not os.path.exists(path):
        return set()
    with open(path, encoding='utf-8-sig') as f:
        return {(r['n'], r['f'], r['problem'], r['method'], r['seed']) for r in csv.DictReader(f)
                if r.get('et') and r.get('fitness', 'rcbs') == fitness}


def open_output(path, header, fitness):
    """출력 CSV를 준비하고 실제로 쓸 열 목록을 돌려준다. 새 파일에는 fitness 열을 넣는다.
    fitness 열이 없는 예전 파일(기본 평가 = rcbs)에 다른 기본 평가의 결과를 덧붙이지 않는다."""
    if not os.path.exists(path):
        cols = header + ['fitness']
        with open(path, 'w', newline='', encoding='utf-8-sig') as f:
            csv.writer(f).writerow(cols)
        return cols
    with open(path, encoding='utf-8-sig') as f:
        cols = next(csv.reader(f))
    if 'fitness' not in cols and fitness != 'rcbs':
        raise SystemExit(f'{path}에는 fitness 열이 없습니다(기본 평가 rcbs로 만든 파일). --out으로 다른 파일을 지정하세요.')
    return cols


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('name', nargs='?')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--methods', nargs='*', default=None, help='실험 기본 방법 목록 대신 사용')
    parser.add_argument('--sizes', nargs='*', default=None, help='예: 60x3 120x6')
    parser.add_argument('--problems', nargs='*', type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument('--seeds', type=int, default=STOCHASTIC_SEEDS)
    parser.add_argument('--no-shuffle', action='store_true', help='job 번호를 섞지 않음 (예전 인스턴스와 같게)')
    parser.add_argument('--out', default=None)
    parser.add_argument('--fitness', default=None, help='1단계 기본 평가 (rcbs / mix). sur_* 방법은 영향 없음')
    args = parser.parse_args()
    if args.fitness:
        pilots.set_default_fitness(args.fitness)
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if args.list or not args.name:
        for name, methods in EXPERIMENTS.items():
            print(f'{name}: {methods}')
        print('methods:', list(METHODS))
        return
    methods = args.methods or EXPERIMENTS[args.name]
    sizes = [tuple(map(int, s.split('x'))) for s in args.sizes] if args.sizes else ALL_SIZES
    shuffle = not args.no_shuffle
    fitness = pilots.V2_CFG['grouping_fitness']
    out = args.out or (f'results/v2/{args.name}.csv' if fitness == 'rcbs' else f'results/v3/{args.name}.csv')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    meta = {'commit': git_commit(), 'started': datetime.now().isoformat(timespec='seconds'), 'methods': methods,
            'sizes': sizes, 'problems': args.problems, 'seeds': args.seeds, 'shuffle': shuffle, 'cp_limit': CP_LIMIT,
            'fitness': pilots.V2_CFG['grouping_fitness']}
    header = ['n', 'f', 'problem', 'method', 'seed', 'bins', 'et', 'P1_time', 'p2_time', 'total_time', 'P1_bins',
              'P1_fitness', 'n_eval', 'n_gen', 'cp_status', 'n_cands', 'p2_seq', 'valid', 'commit']
    header = open_output(out, header, fitness)   # 형식이 맞지 않으면 여기서 멈춤 (meta를 쓰기 전)
    with open(os.path.splitext(out)[0] + '.meta.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(meta, ensure_ascii=False) + '\n')
    done = done_keys(out, fitness)
    for n, f in sizes:
        for p in args.problems:
            for method in methods:
                fn, stochastic = METHODS[method]
                for s in range(args.seeds if stochastic else 1):
                    seed = SEED + s
                    key = (str(n), str(f), str(p), method, str(seed))
                    if key in done:
                        continue
                    try:
                        res = fn(n, f, p, seed, shuffle)
                        res['total_time'] = round(res.get('P1_time', 0) + res.get('p2_time', 0), 2)
                        row = {'n': n, 'f': f, 'problem': p, 'method': method, 'seed': seed, **res,
                               'commit': meta['commit'], 'fitness': fitness}
                        with open(out, 'a', newline='', encoding='utf-8-sig') as fh:
                            csv.writer(fh).writerow([row.get(h, '') for h in header])
                        print(f'[{method}] n={n} f={f} p={p} seed={seed} | bins {res["bins"]} et {res["et"]} '
                              f'{res["total_time"]}s valid={res["valid"]}', flush=True)
                    except Exception:
                        with open(os.path.splitext(out)[0] + '.log', 'a', encoding='utf-8') as fh:
                            fh.write(f'[{datetime.now():%H:%M:%S}] {key}\n{traceback.format_exc()}\n')
                        print(f'   !!! [Error] {key}', flush=True)


if __name__ == '__main__':
    main()
