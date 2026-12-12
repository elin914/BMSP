"""v2(논문 개정) 구성요소 빠른 점검. 모든 해를 검증기로 검사한다 (1분 내외).

    python model/run_checks_v2.py
"""
import contextlib
import io
import json
import os
import sys
import traceback
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pilots import make_cfg, make_instance, run_phase1, top_k_groupings, cp_solve
from validate import validate_batches


def check_surrogates_and_packers():
    for packer in ('ABFF', 'GBFF'):
        for mode in ('rcbs', 'relaxed', 'due_dev', 'both_dev'):
            cfg = make_cfg({'grouper': packer, 'local_grouper': packer, 'grouping_fitness': mode,
                            'GAgrouper_parameter': {'population_size': 60, 'generations': 5}})
            data = make_instance(cfg, 12, 3, 0, shuffle=True)
            _, model_c, bl, _ = run_phase1(cfg, data, 'BRKGA', 42)
            errs = validate_batches(bl, data.job_list, data.machines)
            assert not errs, (packer, mode, errs[:2])
            fit, status, _, ok = cp_solve(cfg, model_c, bl, data, 2)
            assert ok, (packer, mode, 'CP invalid')
    return '묶기 2종 × 1단계 평가 4종 + CP: 검증 통과'


def check_topk():
    cfg = make_cfg({'GAgrouper_parameter': {'population_size': 100, 'generations': 10}})
    data = make_instance(cfg, 20, 3, 0, shuffle=True)
    model_s, model_c, bl, info = run_phase1(cfg, data, 'OBRKGA', 42)
    cands = top_k_groupings(cfg, model_s, data, 5)
    keys = {frozenset(frozenset(pj.job.idx for pj in b.placed_job_list) for b in c[0]) for c in cands}
    assert len(keys) == len(cands), '후보 중복'
    assert all(len(c[0]) == len(cands[0][0]) for c in cands), '후보 배치 수 불일치'
    assert all(cp_solve(cfg, model_c, c[0], data, 1)[3] for c in cands), 'CP 해 검증 실패'
    return f'상위 k개 후보 {len(cands)}개: 서로 다르고 배치 수 같음, CP 해 검증 통과'


def check_exact():
    from exact_cpsat import solve_exact
    from models.integrated_schedulers import assign_machines
    from validate import validate_solution
    cfg = make_cfg()
    data = make_instance(cfg, 8, 2, 0)
    res = solve_exact(data.job_list, data.machines, time_limit=20, workers=2)
    sched = assign_machines(res['batch_list'], data.machines.n_machine)
    errs = validate_solution(res['batch_list'], sched, data.job_list, data.machines, res['et'])
    assert not errs and res['status1'] == 'OPTIMAL', errs[:2]
    return f'정확해(job 8): 배치 {res["bins"]}, E/T {res["et"]} ({res["status2"]}), 검증 통과'


def check_real():
    from real_v2 import load_instance, solve_real_cp, validate_real
    from models.builder import prepare_local_components
    from models.groupers import AdjustedBFFPacker
    inst = load_instance(date(2013, 4, 1), 60)
    cfg = make_cfg()
    prepare_local_components(cfg)
    seq = sorted(range(len(inst.job_list)), key=lambda i: inst.job_list[i].due_date)
    bl, _ = AdjustedBFFPacker().create_batch_list(cfg, inst.job_list, seq, inst.machines)
    fit, status = solve_real_cp(bl, inst, 10, workers=2)
    errs = validate_real(bl, inst, fit)
    assert fit is not None and not errs, errs[:3]
    return f'실데이터 창 2013-04 (job {len(inst.job_list)}): 확장 CP {status}, 실제 제약 전부 만족'


def check_instances():
    path = 'data/instances_v2/n30_f3_p0.json'
    if not os.path.exists(path):
        return 'JSON 인스턴스 없음 (export_instances.py 실행 전) - 건너뜀'
    d = json.load(open(path, encoding='utf-8'))
    cfg = make_cfg()
    data = make_instance(cfg, 30, 3, 0, shuffle=True)
    same = [(j.family, j.width, j.height, j.p_time, j.release_date, j.due_date) for j in data.job_list] == \
           [(j['family'], j['width'], j['height'], j['p'], j['release'], j['due']) for j in d['jobs']]
    assert same, '생성기와 공개 JSON이 다름'
    plain = make_instance(make_cfg(), 30, 3, 0, shuffle=False)
    assert sorted((j.width, j.height, j.due_date) for j in plain.job_list) == \
           sorted((j.width, j.height, j.due_date) for j in data.job_list), '섞기가 job 집합을 바꿈'
    return '공개 JSON = 생성기 출력, job 번호 섞기는 같은 job 집합'


def main():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    failed = 0
    for fn in (check_instances, check_surrogates_and_packers, check_topk, check_exact, check_real):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                msg = fn()
            print(f'OK    {fn.__name__}: {msg}')
        except Exception:
            failed += 1
            print(f'FAIL  {fn.__name__}\n{traceback.format_exc()}')
    print('모두 통과' if not failed else f'{failed}개 실패')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
