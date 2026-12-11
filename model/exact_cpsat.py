"""2D-PBMSP-TW-RC 정확해 모델 (OR-Tools CP-SAT). 작은 인스턴스에서 최적해/하한을 구해 휴리스틱과 비교하는 용도.

모델 (docs/formulation.md와 같은 문제)
- x[j,b]: job j -> 배치 b (대칭 제거: b <= j), y[b]: 배치 사용(y[b] >= y[b+1]), fam[b,f]: 배치 패밀리
- 2D 패킹: 배치마다 NoOverlap2D (job 좌표 X_j, Y_j는 배치와 무관하게 하나, 배치별 선택적 구간), 90도 회전 rho_j
- 일정: 배치 구간 [S_b, S_b + p_b) 선택적, Cumulative(용량 m), 시작 시각 중복 금지 = 길이 1 구간 NoOverlap
- release: x[j,b] -> S_b >= r_j, 완료: x[j,b] -> C_j = S_b + p_b, 목적: 사전식 (배치 수 -> sum |C_j - d_j|)

    python model/exact_cpsat.py --n 10 --f 2 --problem 0 --time 60
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ortools.sat.python import cp_model

from data import Batch, PlacedJob


def solve_exact(job_list, machines, max_batches=None, time_limit=60.0, workers=8, hint_batches=None):
    """반환: dict(bins, et, status1, status2, et_bound, time, batch_list)
    hint_batches: 휴리스틱 batch_list (있으면 배치 수 상한과 초기해 힌트로 사용)"""
    n = len(job_list)
    W, H, m = machines.width, machines.height, machines.n_machine
    families = sorted({j.family for j in job_list})
    p_of = {}
    for j in job_list:
        p_of[j.family] = j.p_time
    nb = max_batches or (len(hint_batches) if hint_batches else n)
    max_p = max(p_of.values())
    horizon = max(max(j.due_date for j in job_list), max(j.release_date for j in job_list)) + nb * (max_p + 1)

    md = cp_model.CpModel()
    B = range(nb)
    x = {(j, b): md.NewBoolVar(f'x{j}_{b}') for j in range(n) for b in B if b <= j}
    y = [md.NewBoolVar(f'y{b}') for b in B]
    fam = {(b, f): md.NewBoolVar(f'fam{b}_{f}') for b in B for f in families}
    for j in range(n):
        md.AddExactlyOne(x[j, b] for b in B if b <= j)
    for b in B:
        md.Add(sum(fam[b, f] for f in families) == y[b])
        if b + 1 < nb:
            md.Add(y[b] >= y[b + 1])
        for j in range(n):
            if (j, b) in x:
                md.AddImplication(x[j, b], fam[b, job_list[j].family])

    # 2D 패킹
    rho, X, Y, XE, YE, wexp, hexp = {}, {}, {}, {}, {}, {}, {}
    for j, job in enumerate(job_list):
        lo, hi = min(job.width, job.height), max(job.width, job.height)
        if job.width != job.height:
            rho[j] = md.NewBoolVar(f'rho{j}')
            wexp[j] = md.NewIntVar(lo, hi, f'w{j}')
            hexp[j] = md.NewIntVar(lo, hi, f'h{j}')
            md.Add(wexp[j] == job.width + (job.height - job.width) * rho[j])
            md.Add(hexp[j] == job.height + (job.width - job.height) * rho[j])
        else:
            wexp[j], hexp[j] = job.width, job.height
        X[j] = md.NewIntVar(0, W - lo, f'X{j}')
        Y[j] = md.NewIntVar(0, H - lo, f'Y{j}')
        XE[j] = md.NewIntVar(lo, W, f'XE{j}')
        YE[j] = md.NewIntVar(lo, H, f'YE{j}')
        md.Add(XE[j] == X[j] + wexp[j])
        md.Add(YE[j] == Y[j] + hexp[j])
    for b in B:
        xi, yi = [], []
        for j in range(n):
            if (j, b) in x:
                xi.append(md.NewOptionalIntervalVar(X[j], wexp[j], XE[j], x[j, b], f'ix{j}_{b}'))
                yi.append(md.NewOptionalIntervalVar(Y[j], hexp[j], YE[j], x[j, b], f'iy{j}_{b}'))
        if len(xi) > 1:
            md.AddNoOverlap2D(xi, yi)

    # 일정
    S = [md.NewIntVar(0, horizon, f'S{b}') for b in B]
    P = []
    for b in B:
        pb = md.NewIntVar(0, max_p, f'P{b}')
        md.Add(pb == sum(p_of[f] * fam[b, f] for f in families))
        P.append(pb)
    E = [md.NewIntVar(0, horizon + max_p, f'E{b}') for b in B]
    batch_iv, start_iv = [], []
    for b in B:
        md.Add(E[b] == S[b] + P[b])
        batch_iv.append(md.NewOptionalIntervalVar(S[b], P[b], E[b], y[b], f'I{b}'))
        start_iv.append(md.NewOptionalFixedSizeIntervalVar(S[b], 1, y[b], f'U{b}'))
    md.AddCumulative(batch_iv, [1] * nb, m)
    md.AddNoOverlap(start_iv)
    C, dev = [], []
    for j, job in enumerate(job_list):
        c = md.NewIntVar(0, horizon + max_p, f'C{j}')
        for b in B:
            if (j, b) in x:
                md.Add(S[b] >= job.release_date).OnlyEnforceIf(x[j, b])
                md.Add(c == E[b]).OnlyEnforceIf(x[j, b])
        d = md.NewIntVar(0, horizon + max_p, f'dev{j}')
        md.AddAbsEquality(d, c - job.due_date)
        C.append(c)
        dev.append(d)

    start = time.time()
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = workers
    # 1단계: 배치 수 최소
    md.Minimize(sum(y))
    solver.parameters.max_time_in_seconds = time_limit / 2
    st1 = solver.Solve(md)
    if st1 not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {'bins': None, 'et': None, 'status1': solver.StatusName(st1), 'status2': '',
                'et_bound': None, 'time': round(time.time() - start, 2), 'batch_list': None}
    n_bins = int(round(solver.ObjectiveValue()))
    status1 = solver.StatusName(st1)
    # 2단계: 배치 수 고정, E/T 최소 (1단계 해를 힌트로)
    for b in B:
        md.AddHint(y[b], solver.Value(y[b]))
        md.AddHint(S[b], solver.Value(S[b]))
    for key, var in x.items():
        md.AddHint(var, solver.Value(var))
    md.Add(sum(y) == n_bins)
    md.Minimize(sum(dev))
    solver.parameters.max_time_in_seconds = max(1.0, time_limit - (time.time() - start))
    st2 = solver.Solve(md)
    result = {'bins': n_bins, 'status1': status1, 'status2': solver.StatusName(st2),
              'time': round(time.time() - start, 2)}
    if st2 not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        result.update(et=None, et_bound=None, batch_list=None)
        return result
    result['et'] = int(round(solver.ObjectiveValue()))
    result['et_bound'] = int(round(solver.BestObjectiveBound()))

    # 해를 Batch 객체로 (validate.py로 검사할 수 있게)
    batch_list = []
    for b in B:
        if not solver.Value(y[b]):
            continue
        batch = Batch(len(batch_list), W, H)
        for j, job in enumerate(job_list):
            if (j, b) in x and solver.Value(x[j, b]):
                rot = bool(solver.Value(rho[j])) if j in rho else False
                batch.placed_job_list.append(PlacedJob(job, rot, solver.Value(X[j]), solver.Value(Y[j])))
                batch.family = job.family
        batch.update_by_placed_job_list()
        batch.start_time = solver.Value(S[b])
        batch.end_time = solver.Value(E[b])
        batch.delay_time = sum(abs(batch.end_time - d) for d in batch.due_date_list)
        batch_list.append(batch)
    result['batch_list'] = batch_list
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--n', type=int, default=10)
    parser.add_argument('--f', type=int, default=2)
    parser.add_argument('--problem', type=int, default=0)
    parser.add_argument('--time', type=float, default=60)
    parser.add_argument('--workers', type=int, default=8)
    args = parser.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from pilots import make_cfg, make_instance
    from models.integrated_schedulers import assign_machines
    from validate import validate_solution
    cfg = make_cfg()
    data = make_instance(cfg, args.n, args.f, args.problem)
    res = solve_exact(data.job_list, data.machines, time_limit=args.time, workers=args.workers)
    if res['batch_list']:
        schedule = assign_machines(res['batch_list'], data.machines.n_machine)
        errors = validate_solution(res['batch_list'], schedule, data.job_list, data.machines, res['et'])
        res['valid'] = not errors
        if errors:
            print(errors[:5])
    res.pop('batch_list', None)
    print(res)


if __name__ == '__main__':
    main()
