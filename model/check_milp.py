"""선형 정식화 (1)-(14)를 그대로 CP-SAT으로 풀어, exact_cpsat.solve_exact(5.6절의 모델)와 같은 사전식 최적해를 주는지 확인한다 (6~9 job 인스턴스 15개)."""
import sys, time
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from ortools.sat.python import cp_model
from pilots import make_cfg, make_instance
from exact_cpsat import solve_exact

def milp(jobs, W, H, m, nbar=None, tl=120):
    n = len(jobs); nbar = nbar or n
    F = sorted({j.family for j in jobs}); p = {j.family: j.p_time for j in jobs}
    T0 = max(max(j.due_date for j in jobs), max(j.release_date for j in jobs))
    Tbar = T0 + nbar * max(p.values()) + 1
    T = range(Tbar); B = range(nbar)
    md = cp_model.CpModel()
    x = {(j, b): md.NewBoolVar('') for j in range(n) for b in B}
    v = {(b, f, t): md.NewBoolVar('') for b in B for f in F for t in T}
    rho = [md.NewBoolVar('') for j in range(n)]
    X = [md.NewIntVar(0, W, '') for j in range(n)]; Y = [md.NewIntVar(0, H, '') for j in range(n)]
    P = [(i, j) for i in range(n) for j in range(n) if i < j and jobs[i].family == jobs[j].family]
    s = {pr: md.NewBoolVar('') for pr in P}
    l = {}; a = {}
    for (i, j) in P:
        for k in [(i, j), (j, i)]:
            l[k] = md.NewBoolVar(''); a[k] = md.NewBoolVar('')
    M = Tbar + max(p.values())
    C = [md.NewIntVar(0, M, '') for j in range(n)]
    E = [md.NewIntVar(0, M, '') for j in range(n)]; U = [md.NewIntVar(0, M, '') for j in range(n)]
    y = {b: sum(v[b, f, t] for f in F for t in T) for b in B}
    for j in range(n): md.Add(sum(x[j, b] for b in B) == 1)                     # (1)
    for b in B:
        md.Add(y[b] <= 1)                                                       # (2a)
        for j in range(n): md.Add(x[j, b] <= sum(v[b, jobs[j].family, t] for t in T))  # (2b)
        if b + 1 < nbar: md.Add(y[b] >= y[b + 1])                               # (3a)
        for j in range(n):
            if b > j: md.Add(x[j, b] == 0)                                      # (3b)
    wp = [jobs[j].width + (jobs[j].height - jobs[j].width) * rho[j] for j in range(n)]   # (4)
    hp = [jobs[j].height + (jobs[j].width - jobs[j].height) * rho[j] for j in range(n)]
    for j in range(n): md.Add(X[j] + wp[j] <= W); md.Add(Y[j] + hp[j] <= H)     # (5)
    for (i, j) in P:
        for b in B: md.Add(s[i, j] >= x[i, b] + x[j, b] - 1)                    # (6)
        md.Add(l[i, j] + l[j, i] + a[i, j] + a[j, i] >= s[i, j])                # (7)
        md.Add(X[i] + wp[i] <= X[j] + W * (1 - l[i, j])); md.Add(X[j] + wp[j] <= X[i] + W * (1 - l[j, i]))  # (8)
        md.Add(Y[i] + hp[i] <= Y[j] + H * (1 - a[i, j])); md.Add(Y[j] + hp[j] <= Y[i] + H * (1 - a[j, i]))  # (9)
    for j in range(n):
        for b in B:
            md.Add(sum(v[b, f, t] for f in F for t in T if t < jobs[j].release_date) <= 1 - x[j, b])  # (10)
    for t in T:
        md.Add(sum(v[b, f, tau] for b in B for f in F for tau in range(max(0, t - p[f] + 1), t + 1)) <= m)  # (11)
        md.Add(sum(v[b, f, t] for b in B for f in F) <= 1)                      # (12)
    for j in range(n):
        for b in B:
            cb = sum((t + p[f]) * v[b, f, t] for f in F for t in T)
            md.Add(C[j] - cb <= M * (1 - x[j, b])); md.Add(cb - C[j] <= M * (1 - x[j, b]))  # (13)
        md.Add(E[j] >= jobs[j].due_date - C[j]); md.Add(U[j] >= C[j] - jobs[j].due_date)  # (14)
    sol = cp_model.CpSolver(); sol.parameters.num_workers = 4; sol.parameters.max_time_in_seconds = tl
    md.Minimize(sum(y.values())); st1 = sol.Solve(md); nb = int(round(sol.ObjectiveValue()))
    md.Add(sum(y.values()) == nb); md.Minimize(sum(E) + sum(U)); st2 = sol.Solve(md)
    return nb, int(round(sol.ObjectiveValue())), sol.StatusName(st1), sol.StatusName(st2)

if __name__ == "__main__":
  for n, f in [(6, 2), (7, 2), (8, 2), (8, 3), (9, 3)]:
    for pr in range(3):
        cfg = make_cfg(); data = make_instance(cfg, n, f, pr)
        t = time.time()
        r1 = milp(data.job_list, data.machines.width, data.machines.height, data.machines.n_machine)
        t1 = time.time() - t
        ex = solve_exact(data.job_list, data.machines, time_limit=60, workers=4)
        print(n, f, pr, 'MILP', r1, round(t1, 1), '| CP-SAT exact', ex['bins'], ex['et'], ex['status1'], ex['status2'])
