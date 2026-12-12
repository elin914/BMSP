"""외부 비교 기준 1: 병렬 배치 기계용 배치 디스패칭 규칙(BATC 계열)을 이 문제(2D 패킹, 회전, 시작 시각 중복 금지)에 맞춘 것.

원형: 패밀리가 섞일 수 없는 병렬 배치 기계, job 준비 시각이 다른 경우의 BATC 규칙
(Balasubramanian et al. 2004; Mönch et al. 2005). 기계가 비는 시각 t마다
  1) 패밀리별로 t + Δt까지 준비되는 job을 ATC 지수 순으로 정렬하고, 그 순서대로 한 배치에 2D로 채운다(EMS best-fit, 회전 허용).
  2) 배치 지수 = (채운 면적 비율) × Σ_j (1/p) exp(-max(d_j - p - t - (r_b - t)^+, 0) / (κ1 p̄)) × exp(-(r_b - t)^+ / (κ2 p̄))
     (r_b: 배치 안 가장 늦은 준비 시각, p̄: 남은 job의 평균 처리시간)
  3) 지수가 가장 큰 배치를 가장 먼저 비는 기계에 넣는다. 시작 = max(기계 빈 시각, r_b)
     [+ E/T 변형: 중앙값 납기 - p 보다 이르면 그때까지 늦춤], 이미 쓰인 시작 시각이면 1씩 늦춘다(자원 제약).
κ2 = inf이면 마지막 할인 항이 1이 되어 BATC-II 표준형과 같다(문헌 공식은 원문 확인 필요: docs/literature/external_baselines.md).
파라미터(κ1, κ2, Δt, 늦춤 여부)는 격자에서 인스턴스마다 가장 좋은 해(배치 수, E/T 사전식)를 고른다 — 원 논문들의 방식.
가정·변경 사항(원고에 명시): 용량은 job 수 대신 2D 패킹, 가중치 1, 목적은 E/T이므로 늦춤 변형을 함께 시험.
"""
import math
import time
from itertools import product

from data import Batch
from models.groupers import EMS, BFFPacker, AdjustedBFFPacker
from validate import validate_solution

KAPPA1 = (0.5, 1, 1.5, 2, 3, 4, 5)
KAPPA2 = (0.25, 0.5, 1, 2, float('inf'))   # inf = 준비 시각 추가 할인 없음 (BATC-II 표준형)
LOOKAHEAD = (0, 0.5, 1, 2, 4)    # × p̄ (길수록 더 기다려 배치를 채움)
DELAY = (False, True)


def _pack_one_batch(idx, jobs, machines):
    """주어진 순서대로 한 배치에 넣을 수 있는 job을 넣는다. (배치, 넣은 job 목록)"""
    batch = Batch(idx, machines.width, machines.height)
    batch.ems_list.append(EMS(0, 0, machines.width, machines.height))
    placed = []
    for job in jobs:
        info = BFFPacker.find_best_fit_in_batch_list(job, [batch])
        if info is None:
            continue
        AdjustedBFFPacker.place_job_and_update_ems(job, batch, 0, info)
        placed.append(job)
    return batch, placed


def _atc(job, p, t, r_b, k1, pbar):
    slack = job.due_date - p - t - max(r_b - t, 0)
    return math.exp(-max(slack, 0) / (k1 * pbar)) / p


def dispatch(data, k1, k2, lookahead, delay):
    machines = data.machines
    remaining = list(data.job_list)
    free = [0] * machines.n_machine
    used_starts = set()
    batch_list, schedule_list = [], [[] for _ in range(machines.n_machine)]
    area = machines.width * machines.height
    while remaining:
        m = min(range(machines.n_machine), key=lambda i: free[i])
        pbar = sum(j.p_time for j in remaining) / len(remaining)
        t = max(free[m], min(j.release_date for j in remaining) - lookahead * pbar)
        horizon = t + lookahead * pbar
        best = None
        for fam in sorted({j.family for j in remaining}):
            cands = [j for j in remaining if j.family == fam and j.release_date <= horizon]
            if not cands:
                continue
            p = cands[0].p_time
            # 패밀리 안 순서: job 자신의 준비 시각을 반영한 ATC 지수 (큰 것부터), 동률은 납기 순
            cands.sort(key=lambda j: (-_atc(j, p, t, j.release_date, k1, pbar), j.due_date, j.idx))
            batch, placed = _pack_one_batch(len(batch_list), cands, machines)
            r_b = batch.max_release_date
            fill = sum(j.width * j.height for j in placed) / area
            index = fill * sum(_atc(j, p, t, r_b, k1, pbar) for j in placed) \
                * math.exp(-max(r_b - t, 0) / (k2 * pbar))
            if best is None or index > best[0]:
                best = (index, batch, placed)
        _, batch, placed = best
        start = max(free[m], batch.max_release_date)
        if delay:
            start = max(start, batch.med_due_date - batch.processing_time)
        while start in used_starts:
            start += 1
        batch.start_time, batch.end_time = start, start + batch.processing_time
        used_starts.add(start)
        free[m] = batch.end_time
        schedule_list[m].append(batch.idx)
        batch_list.append(batch)
        ids = {j.idx for j in placed}
        remaining = [j for j in remaining if j.idx not in ids]
    et = sum(abs(b.end_time - d) for b in batch_list for d in b.due_date_list)
    return batch_list, schedule_list, et


def batc_best(data):
    """파라미터 격자에서 (배치 수, E/T)가 가장 좋은 해"""
    start = time.time()
    best = None
    for k1, k2, la, delay in product(KAPPA1, KAPPA2, LOOKAHEAD, DELAY):
        bl, sl, et = dispatch(data, k1, k2, la, delay)
        key = (len(bl), et)
        if best is None or key < best[0]:
            best = (key, bl, sl, (k1, k2, la, delay))
    (_, et), bl, sl, params = best
    ok = not validate_solution(bl, sl, data.job_list, data.machines, et)
    return bl, sl, et, ok, params, round(time.time() - start, 2)
